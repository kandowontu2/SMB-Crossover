"""Fresh strict cold/Main pairs for the proposed FF frame cache.

Candidates stay in memory. Only the explicitly proposed07EE field is removed
from application equality. AXYP/SP/live stack, nativepage1, all other RAM,
ordered peripherals, mapper writes, privateWRAM and OAM/PPU remain exact.
This is source timing; Mesen and all-owner RAM qualification are separate.
"""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import argparse
import json

import compose_shared_ff_frame_cache_1203 as C
import check_shared_empty_sfx_mix_1202 as T

ROOT = C.ROOT
H = C.H
PHASES = (('idle', 0, 18), ('Right', 1, 4), ('A', 128, 2), ('B', 64, 2), ('release', 0, 2))
TRIAL = None
COOKIE = None


class Bus(T.AuditBus):
    def __init__(self, *args, **kwargs):
        self.cache_initialized = False
        self.cache_reads = Counter()
        self.cache_writes = Counter()
        self.cache_candidate = False
        super().__init__(*args, **kwargs)
        self.cache_candidate = H(self.bundle['raw']) == TRIAL

    def __getitem__(self, address):
        if isinstance(address, int) and address < 0x2000 and address & 0x7ff == C.LEASE:
            self.cache_reads[address] += 1
            if self.cache_candidate:
                assert self.cache_initialized, ('Cache read before actual initializer', self.audit_fetch)
        return super().__getitem__(address)

    def __setitem__(self, address, value):
        if isinstance(address, int) and address < 0x2000 and address & 0x7ff == C.LEASE:
            self.cache_initialized = True
            self.cache_writes[value & 255] += 1
        return super().__setitem__(address, value)


class Trace(T.Trace):
    def __init__(self):
        super().__init__()
        self.auth = Counter()

    def run(self, cpu, stop):
        def watch(c):
            self.minimum = min(self.minimum, c.sp)
            tag, pc = T.point(c)
            m = c.memory
            if tag == 0xbe and pc == 0xaa2d:
                self.auth['full'] += 1
            if tag == 0xbe and pc in (0xacc5, 0xacc7):
                self.auth['scoped'] += 1
                eligible = (list.__getitem__(m, C.LEASE) == 0x80 and
                            list.__getitem__(m, 0x139) == 255 and
                            list.__getitem__(m, 0x727d) != 25 and
                            list.__getitem__(m, 0x6002) == 22)
                if eligible:
                    assert bytes(m.ram[3][0x1fe0:0x1ff0]) == COOKIE, 'Stale positive scope reached actual cache'
                    self.auth['hit'] += 1
        T.execute(cpu, stop, watch)
        self.end = T.regs(cpu)
        cpu.memory.joint_last_Main = self.end
        cpu.memory.cache_last_trace = self


def compare(a, z, label, ends):
    old_value = list.__getitem__(a, C.LEASE)
    new_value = list.__getitem__(z, C.LEASE)
    try:
        list.__setitem__(z, C.LEASE, old_value)
        T.equal(a, z, label, ends)
    finally:
        list.__setitem__(z, C.LEASE, new_value)
    assert not a.cache_reads, ('Original game read proposed RAM', label, a.cache_reads)
    assert not a.cache_writes, ('Original game wrote proposed RAM', label, a.cache_writes)
    return [i for i in range(0x17b, 0x101 + ends[0][4])
            if list.__getitem__(a, i) != list.__getitem__(z, i)]


def qualify(raw, image, name):
    hist, rows, pending = Counter(), [], set()
    with T.context(), patch.object(T.W, 'ControllerBus', Bus), \
            patch.object(T.J.Scan, 'CompleteMain', Trace), patch.object(T.B.Profile, 'normal_nmi', T.normal_nmi):
        models = []
        for code in (raw, image):
            try:
                models.append(T.Q.P.start(code, name))
            except Exception as error:
                print('FRAME_CACHE_COLD_FAILURE ' + json.dumps(dict(name=name,
                    ROM_SHA256=H(code), candidate=H(code)==H(image),
                    error=repr(error)), separators=(',', ':')), flush=True)
                raise
        cold = [m.joint_last_Main for m in models]
        pending.update(compare(*models, (name, 'cold/menu/Start'), cold))
        print('FRAME_CACHE_COLD ' + name, flush=True)
        for phase, pad, count in PHASES:
            for update in range(count):
                traces, costs = [Trace(), Trace()], []
                for m, tr in zip(models, traces):
                    T.clear(m)
                    costs.append(T.B.main_step(m, pad, tr))
                pending.update(compare(*models, (name, phase, update), [t.end for t in traces]))
                saving = costs[0][0] - costs[1][0]
                hist[saving] += 1
                rows.append(dict(phase=phase, update=update, Main=[q[0] for q in costs],
                                 NMI=[q[1] for q in costs], saved=saving,
                                 auth=[dict(t.auth) for t in traces], minimum_SP=[t.minimum for t in traces]))
    return dict(passed=True, name=name, pairs=len(rows), samples=rows, cycle_savings=dict(hist),
                retired_history=sorted(pending), observed_history_not_claimed_overwritten=True,
                candidate_cache_reads=dict(models[1].cache_reads), candidate_cache_writes=dict(models[1].cache_writes),
                all_baseline_07EE_reads_and_writes_zero=True,
                all_other_RAM_live_stack_AXYP_and_all_ordered_IO_private_WRAM_OAM_PPU_exact=True)


def main():
    global TRIAL, COOKIE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--names', nargs='+', default=['FF FIGHTER', 'MARIO'])
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    raw = C.Begin.ROM.read_bytes()
    image, construction = C.construction(raw)
    TRIAL = H(image)
    COOKIE = raw[C.off(62, 0xaf0e):C.off(62, 0xaf0e) + 16]
    result = dict(passed=False, source_CPU_only=True, Mesen=False, ROM_files=0,
                  parent_SHA256=H(raw), candidate_SHA256=TRIAL, construction=construction, stages={})
    for name in args.names:
        result['stages'][name] = qualify(raw, image, name)
        result['passed'] = len(result['stages']) == len(args.names)
        result['source_SHA256'] = H(Path(__file__).read_bytes())
        args.output.write_text(json.dumps(result, separators=(',', ':')) + '\n', encoding='utf-8')
        print('FRAME_CACHE_MAIN ' + json.dumps(dict(name=name, passed=True,
              histogram=result['stages'][name]['cycle_savings'], receipt_SHA256=H(args.output.read_bytes())),
              separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()
