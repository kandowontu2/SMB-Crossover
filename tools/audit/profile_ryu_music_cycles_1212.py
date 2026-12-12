"""Measured initialized 9997 source-NMI CPU profile; one aggregate, no ROM.

Modeled 6502 instruction costs exclude native DMA/cadence conclusions. Every
music tick executes normally; profiling adds no emulated instructions.
"""
from bisect import bisect_right
from collections import Counter
from contextlib import ExitStack, contextmanager
import json
from pathlib import Path
from unittest.mock import patch

import review_ryu_irq_music_1212 as I

ROOT, H, C, T = I.ROOT, I.H, I.C, I.T
OUT = ROOT / 'build/ryu-music-cycles-1212/receipt.json'


def save(q):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(q, separators=(',', ':')) + '\n')


@contextmanager
def context(cpu):
    with ExitStack() as stack:
        stack.enter_context(T.context())
        stack.enter_context(patch.object(T.N, 'NesMPU', cpu))
        stack.enter_context(patch.object(T.Q.P.O.UI.F, 'NesMPU', cpu))
        stack.enter_context(patch.object(T.B.Profile, 'normal_nmi', T.normal_nmi))
        cpu.watch = cpu.recorder = None
        yield
        cpu.watch = cpu.recorder = None


class Collector:
    def __init__(self, p):
        self.p = p; self.ry = p['ry']; self.s = self.ry['symbols']
        labels = {}
        for name, pc in self.s.items():
            if name.startswith(('Ry', 'JRy')) and 0xc000 <= pc < 0xd000:
                labels.setdefault(pc, name)
        self.starts = sorted(labels); self.labels = labels
        self.cycles = Counter(); self.steps = Counter(); self.pc_cycles = Counter(); self.pc_steps = Counter()
        self.entries = Counter(); self.api_costs = []; self.pending = None; self.f6_pointers = Counter()

    def label(self, pc):
        at = bisect_right(self.starts, pc) - 1
        return self.labels[self.starts[at]] if at >= 0 else 'unknown'

    def category(self, tag, pc):
        if tag == 0xb7:
            if 0xcc13 <= pc < 0xcee2:
                return 'C55_ZP_loan'
            if 0xcee2 <= pc < 0xcf62:
                return 'C55_dispatch'
            name = self.label(pc)
            if name.startswith('RyApu'):
                return 'C55_APU_writer'
            if name.startswith(('RyRead', 'RyCache', 'RyRaw')):
                return 'C55_pointer_helpers'
            if name.startswith('RyNative'):
                return 'C55_API_setup_teardown'
            if name.startswith('RyDispatch'):
                return 'C55_source_dispatch'
            return 'C55_source_driver'
        if tag == 0xe6:
            if 0xbe58 <= pc < 0xbe8d:
                return 'A102_status_return'
            if 0xbe90 <= pc < 0xbed8:
                return 'A102_late_Play'
            return 'A102_host'
        if tag in (0xed, 0xee):
            return 'E_status_bridge' if 0xed0a <= pc < 0xed25 or 0xfd80 <= pc < 0xfe11 else 'E_other'
        return 'physical_' + format(tag, '02X')

    def before(self, c, tag, pc):
        if tag != 0xb7:
            return
        for name in ('Init', 'Play'):
            if pc == self.ry['APIs'][name]:
                assert self.pending is None
                self.entries[name] += 1
                self.pending = (name, c.processorCycles)
        if pc == self.ry['APIs']['CoreReturn']:
            assert self.pending is not None
            name, clock = self.pending; self.api_costs.append((name, c.processorCycles - clock)); self.pending = None
        if pc == self.s['RyReadF6']:
            m = c.memory; self.f6_pointers[(m[0xe4] | m[0xe5] << 8, c.y)] += 1

    def after(self, tag, pc, cycles):
        key = (tag, pc); group = self.category(tag, pc)
        self.cycles[group] += cycles; self.steps[group] += 1
        self.pc_cycles[key] += cycles; self.pc_steps[key] += 1

    def result(self, frames, costs):
        assert self.pending is None
        return dict(source_NMIs=frames, mean=sum(costs)/len(costs), peak=max(costs), minimum=min(costs),
                    NMI_cycle_histogram=dict(Counter(costs)), instruction_cycles=dict(self.cycles),
                    instruction_steps=dict(self.steps), source_calls=dict(self.entries),
                    API_cycle_histograms={name: dict(Counter(cost for kind, cost in self.api_costs if kind == name)) for name in self.entries},
                    top_instruction_costs=[dict(tag=tag, PC=pc, cycles=cost,
                        steps=self.pc_steps[(tag, pc)], label=self.label(pc) if tag == 0xb7 else None)
                        for (tag, pc), cost in self.pc_cycles.most_common(32)],
                    F6_pointer_and_Y_classes=[dict(pointer=ptr, Y=y, reads=n) for (ptr, y), n in sorted(self.f6_pointers.items())],
                    cycle_accounting_unattributed=sum(costs)-sum(self.cycles.values()))


class CPU(I.CPU):
    collector = None
    def step(self):
        collect = type(self).collector
        if collect is None:
            return super().step()
        tag, pc = T.point(self); clock = self.processorCycles
        collect.before(self, tag, pc)
        result = super().step()
        collect.after(tag, pc, self.processorCycles - clock)
        return result


def profile(image, hero, frames=64, cue=None, program=None):
    p = program or C.program(); CPU.collector = None
    m = T.Q.P.start(image, hero)
    if cue:
        T.N.put(m, AreaMusicQueue=cue, EventMusicQueue=0)
        T.normal_nmi(m)
    collector = Collector(p); CPU.collector = collector
    try:
        costs = [T.normal_nmi(m) for _ in range(frames)]
    finally:
        CPU.collector = None
    result = collector.result(frames, costs)
    result.update(hero=hero, area_queue=cue, initialized=True, Main_interleaving=False)
    return result


def main():
    q = dict(passed=False, source_only=True, Mesen=False, ROM_files=0, Downloads_writes=0, stages={})
    before = I.Status.bindings(); q['bindings'] = before; save(q)
    try:
        _, image, identity = I.images(); assert H(image) == I.PIN
        q['identity'] = identity
        with context(CPU):
            rows = [profile(image, 'RYU HAYABUSA'), profile(image, 'THOMAS'),
                    profile(image, 'RYU HAYABUSA', 32, 2), profile(image, 'RYU HAYABUSA', 32, 8)]
        q['stages']['baseline_profile'] = dict(passed=True, rows=rows,
            scope='Initialized source-model NMIs, 64 ground ticks each for Ryu/Thomas and 32 each after water/castle requests. No Main interleaving, native DMA/cadence/lag, or complete-tune claim.')
        assert all(H((ROOT/name).read_bytes()) == digest for name, digest in before.items())
        q.update(passed=True, bindings_unchanged_at_end=True)
    finally:
        CPU.collector = None; q['writer_stopped'] = True; save(q)
        print('RYU_CYCLES_PROFILE ' + H(OUT.read_bytes()), flush=True)


if __name__ == '__main__':
    main()
