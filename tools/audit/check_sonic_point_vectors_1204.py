"""Actual Sonic Shape/Sweep cuts with supported busy NMI and native IRQ.

Every cut comes from a genuine cold/menu/Start Main, not fabricated inputs.
Point outputs stay strict at callback and Main endpoints. Their transient
values may differ; an interrupt reader watch rejects any consumption.
"""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import argparse
import json

import check_shared_sonic_point_main_1204 as M
import check_shared_header_pair_1130 as Clone

C, T, H, ROOT = M.C, M.T, M.H, M.ROOT
OUT = ROOT / 'build/sonic-point-vectors-1204/receipt.json'
CAPTURE = None


class Bus(T.AuditBus):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.point_vector = False
        self.point_vector_reads = []
        self.point_dead = set()
        self.point_dead_reads = []

    def __getitem__(self, key):
        value = super().__getitem__(key)
        if isinstance(key, int) and getattr(self, 'audit_fetch', None):
            if 0 <= key < 0x2000 and (key & 0x7ff) in self.point_dead:
                self.point_dead_reads.append((key, self.audit_fetch))
                raise AssertionError(('Retired ISR history read before overwrite', key, self.audit_fetch))
            if self.point_vector and 0x8000 <= key < 0x10000:
                if self.rawtags[(key - 0x8000) // 8192] == 2 and 0x104 <= (key & 8191) < 0x116:
                    self.point_vector_reads.append((key, self.audit_fetch))
                    raise AssertionError(('Interrupt consumed partial Point outputs', key, self.audit_fetch))
        return value

    def __setitem__(self, key, value):
        if isinstance(key, int) and 0 <= key < 0x2000 and hasattr(self, 'point_dead'):
            self.point_dead.discard(key & 0x7ff)
        return super().__setitem__(key, value)


class CPU(T.AuditCPU):
    def step(self):
        if CAPTURE is not None:
            CAPTURE(self)
        return super().step()


def snap(cpu):
    return Clone.clone(cpu)


def leaf_stop(cpu):
    word = T.peek(cpu.memory, 0x101 + cpu.sp, 0x103 + cpu.sp)
    return ((int.from_bytes(word, 'little') + 1) & 65535, (cpu.sp + 2) & 255)


def capture(raw, image, name):
    global CAPTURE
    result, main_stops = [], []
    for code, entry in ((raw, C.START), (image, C.program()['fast'])):
        memory = T.Q.P.start(code, name)
        seeds = {}
        def collect(cpu):
            if T.point(cpu) == (3, entry):
                target = leaf_stop(cpu)[0]
                assert target in (0xb7ed, 0xbaee)
                if target not in seeds:
                    seeds[target] = snap(cpu)
        class Trace(T.Trace):
            def run(self, cpu, stop):
                self.stop = stop
                return super().run(cpu, stop)
        T.clear(memory)
        CAPTURE = collect
        trace = Trace()
        try:
            T.B.main_step(memory, 0, trace)
        finally:
            CAPTURE = None
        assert seeds and all(cpu.memory[0x139] == 255 for cpu in seeds.values())
        result.append(seeds)
        main_stops.append(trace.stop)
    assert result[0].keys() == result[1].keys() and main_stops[0] == main_stops[1]
    return result, main_stops[0]


def cuts(seed):
    cpu = snap(seed)
    T.clear(cpu.memory)
    found = {}
    stop = leaf_stop(cpu)
    heads = {row['pc'] for row in C.program()['instructions']}
    for _ in range(2500):
        if (cpu.pc, cpu.sp) == stop:
            return cpu, found
        if T.point(cpu)[0] == 3 and cpu.pc in heads:
            assert cpu.pc not in range(C.START + C.program()['used'], C.END)
            # No recursive/deeper stack frame exists in PointRead. One cut
            # per actual instruction head suffices for this genuine path.
            if cpu.pc not in found:
                found[cpu.pc] = snap(cpu)
        cpu.step()
    raise AssertionError(('Actual query bound', T.point(cpu), cpu.sp))


def vector(cpu, kind, pending):
    memory = cpu.memory
    if kind == 'irq':
        list.__setitem__(memory, 0x5204, pending)
        if cpu.p & 4:
            return None
    assert memory[0x139] == 255, 'Only genuine busy-NMI source cuts are admitted'
    before = T.regs(cpu)
    end = cpu.pc, cpu.sp
    live = T.peek(memory, 0x101 + cpu.sp, 0x200)
    smc = T.peek(memory, 0x15a, 0x17b)
    maps = tuple(memory.rawtags)
    shadows = T.peek(memory, 0x140, 0x15a)
    outputs = bytes(memory.ram[2][0x104:0x116])
    cycles = cpu.processorCycles
    memory.point_vector = True
    try:
        getattr(cpu, kind)()
        T.execute(cpu, end)
    finally:
        memory.point_vector = False
    assert T.regs(cpu) == before, ('Complete RTI AXYP/PC/SP', kind)
    assert T.peek(memory, 0x101 + cpu.sp, 0x200) == live
    assert T.peek(memory, 0x15a, 0x17b) == smc
    assert tuple(memory.rawtags) == maps and T.peek(memory, 0x140, 0x15a) == shadows
    assert bytes(memory.ram[2][0x104:0x116]) == outputs
    assert not memory.point_vector_reads
    return dict(reads=list(memory.joint_reads), writes=list(memory.joint_io_writes),
                dma=list(memory.joint_oam_dma), cycles=cpu.processorCycles - cycles)


def compare(pair, raw, image, label):
    dead = M.equal([c.memory for c in pair], raw, image, label, [T.regs(c) for c in pair])
    for cpu in pair:
        cpu.memory.point_dead.update(dead)
    return dead


def qualify(raw, image, name, limit):
    seeds, main_stop = capture(raw, image, name)
    rows, seen, retired, unread = [], set(), set(), set()
    count = Counter()
    for caller in seeds[0]:
        old_end, _ = cuts(seeds[0][caller])
        new_end, points = cuts(seeds[1][caller])
        compare([old_end, new_end], raw, image, (name, caller, 'uninterrupted query'))
        selected = list(points.items())[:limit] if limit is not None else list(points.items())
        for pc, cut in selected:
            seen.add(pc)
            for kind, pending in (('nmi', 0), ('irq', 0), ('irq', 128)):
                pair = [snap(seeds[0][caller]), snap(cut)]
                for cpu in pair:
                    T.clear(cpu.memory)
                events = [vector(cpu, kind, pending) for cpu in pair]
                assert (events[0] is None) == (events[1] is None)
                if events[0] is None:
                    count['masked_irq'] += 1
                    continue
                assert events[0] == events[1], (name, hex(caller), hex(pc), kind, 'Literal vector I/O and cycles')
                stop = leaf_stop(seeds[0][caller])
                for cpu in pair:
                    T.execute(cpu, stop)
                retired.update(compare(pair, raw, image, (name, caller, pc, kind, 'query end')))
                for cpu in pair:
                    T.execute(cpu, main_stop)
                retired.update(compare(pair, raw, image, (name, caller, pc, kind, 'Main end')))
                ends = []
                for cpu in pair:
                    T.clear(cpu.memory)
                    tr = T.Trace()
                    T.B.main_step(cpu.memory, 0, tr)
                    ends.append(tr.end)
                extra = M.equal([c.memory for c in pair], raw, image,
                    (name, caller, pc, kind, 'next scheduled normal NMI/Main'), ends)
                retired.update(extra)
                for cpu in pair:
                    unread.update(cpu.memory.point_dead)
                    assert not cpu.memory.point_dead_reads
                count[kind + '_' + str(pending)] += 1
                rows.append(dict(caller=caller, new_PC=pc, vector=kind, pending=pending))
        print('SONIC_POINT_VECTOR_CALLER ' + json.dumps(dict(name=name,
            caller=caller, reached_heads=len(points), tested_heads=len(selected),
            completed_vectors=len(rows)), separators=(',', ':')), flush=True)
    return dict(passed=True, name=name, qualification_complete=limit is None,
        actual_callers=sorted(seeds[0]), changed_instruction_heads=sorted(seen),
        counts=dict(count), vectors=len(rows), rows=rows,
        retired_cells=sorted(retired), remaining_unwritten_unread=sorted(unread),
        partial_output_reads_in_vectors=0, retired_read_before_overwrite=0,
        scope='Genuine first idle Main Shape/Sweep success paths only; busy NMI and both native IRQ statuses. No forced normal NMI inside Main, no all-reject-vector or arbitrary-state theorem.',
        all18_final_outputs_and_other_app_state_strict=True,
        all33SMC_native_globals_live_stack_maps_RTIs_and_ordered_vector_IO_exact=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limit', type=int)
    parser.add_argument('--names', nargs='+', default=['SONIC', 'SUPER SONIC'])
    args = parser.parse_args()
    raw = C.ROM.read_bytes()
    assert H(raw) == C.PARENT
    image = C.compose(raw)
    data = dict(passed=False, source_CPU_only=True, Mesen=False, ROM_files=0,
        parent_SHA256=H(raw), candidate_SHA256=H(image), rows=[])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    assert not OUT.exists()
    def save():
        OUT.write_text(json.dumps(data, separators=(',', ':')) + '\n')
    save()
    with T.context(), patch.object(T.W, 'ControllerBus', Bus), \
            patch.object(T.N, 'NesMPU', CPU), patch.object(T.Q.P.O.UI.F, 'NesMPU', CPU):
        for name in args.names:
            data['rows'].append(qualify(raw, image, name, args.limit))
            save()
    data['passed'] = True
    data['qualification_complete'] = args.limit is None
    data['bindings'] = {str(Path(p).relative_to(ROOT)): H(Path(p).read_bytes())
        for p in (__file__, M.__file__, M.Q.__file__, C.__file__, T.__file__, Clone.__file__)}
    assert C.ROM.read_bytes() == raw
    save()
    print('SONIC_POINT_VECTORS_RECEIPT ' + H(OUT.read_bytes()), flush=True)


if __name__ == '__main__':
    main()
