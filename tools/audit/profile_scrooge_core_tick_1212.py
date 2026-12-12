"""Numeric hot-path profile of frozen C49 Scrooge core; no integration."""
from collections import Counter
from pathlib import Path
import json

import compose_scrooge_core_1212 as C

N, Pa = C.Frozen.N, C.Pa
ROOT, H = C.ROOT, C.H
OUT = ROOT / 'build/scrooge-cost-1212/receipt.json'
REGIONS = {}


class Source(N.Bus):
    def reset_access(self):
        self.before_write, self.written = set(), set()

    def __getitem__(self, at):
        if isinstance(at, int) and 0xd0 <= at <= 0xe6 and at not in self.written:
            self.before_write.add(at)
        return super().__getitem__(at)

    def __setitem__(self, at, value):
        if isinstance(at, int) and 0xd0 <= at <= 0xe6:
            self.written.add(at)
        return super().__setitem__(at, value)


def classify(p, pc):
    if pc in REGIONS:
        return REGIONS[pc]
    result = classify_uncached(p, pc)
    REGIONS[pc] = result
    return result


def classify_uncached(p, pc):
    s = p['symbols']
    if 0xf641 <= pc < 0xf6b5:
        return 'shared_E_writer'
    if s['ScNativeInitTrack'] <= pc < s['ScUnreachable']:
        if s['ScBorrowLoop'] <= pc < s['ScRunPlay']:
            return 'wrapper_borrow'
        if s['ScRestoreLoop'] <= pc < s['ScHostReturn']:
            return 'wrapper_restore'
        return 'wrapper_other'
    if s['ScReadD2'] <= pc < s['ScNativeInitTrack']:
        return 'score_reader'
    writers = min(value for name, value in s.items() if name.startswith('ScWrite'))
    if writers <= pc < s['ScReadD2']:
        return 'writer_stubs'
    dispatch = min(value for name, value in s.items() if name.startswith('ScDispatch'))
    if dispatch <= pc < writers:
        return 'typed_dispatch'
    return 'native_kernel'


def invoke(m, p, entry, request=0):
    cpu = Pa.CPU(memory=m, pc=p['symbols'][entry])
    cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = request, 0x35, 0xa6, 0x24, 0xdf
    cpu.stPushWord(0x5aff)
    costs, heads = Counter(), Counter()
    m.intents, m.io, m.maps = [], [], []
    for _ in range(30000):
        if (cpu.pc, cpu.sp) == (0x5b00, 0xdf):
            break
        pc = cpu.pc
        assert pc != p['symbols']['ScUnreachable']
        before = cpu.processorCycles
        cpu.step()
        costs[classify(p, pc)] += cpu.processorCycles - before
        heads[pc] += 1
    else:
        raise AssertionError('Profile call bound')
    assert (m.A, m.C, m.E) == (0xe6, 0xb1, 0xab)
    return costs, heads


def run():
    frozen = (ROOT / 'docs/qa/scrooge-core-1212.json').read_bytes()
    proof = json.loads(frozen)
    assert proof['passed'] and proof['candidate_SHA256'] == 'c1aa37663a816b704639532cd308363dab600b4b1daff774c8e69dbd81fdd3ac'
    for path, digest in proof['bindings'].items():
        assert H((ROOT / path).read_bytes()) == digest
    p = C.program()
    import compose_scrooge_fast_1212 as Final
    raw = Final.parent()
    image = C.compose(raw)
    source_raw = C.Frozen.original()
    rows = []
    for request, track in enumerate(C.authority()['tracks'][:5]):
        m = Pa.Bus(image, p)
        m.A, m.C, m.E = 0xe6, 0xb1, 0xab
        source = Source(source_raw)
        source.reset_access()
        cpu = N.NesMPU(memory=source)
        shared = dict(code={}, minimum_sp=255, calls=0)
        N.invoke(cpu, 0x8003, request, shared)
        invoke(m, p, 'ScNativeInitTrack', request)
        sums, heads, registers = Counter(), Counter(), Counter()
        read_first, writes, values = set(), set(), {}
        period = track['APU_period']
        for frame in range(track['first'] + period):
            source.reset_access()
            original_events, _ = N.invoke(cpu, 0x8000, profile=shared)
            costs, reached = invoke(m, p, 'ScNativePlay', request)
            assert tuple(m.intents) == original_events
            if frame < track['first']:
                continue
            sums.update(costs)
            heads.update(reached)
            registers.update(at for at, value in m.intents)
            read_first.update(source.before_write)
            writes.update(source.written)
            for at in range(0xd0, 0xe7):
                values.setdefault(at, set()).add(source.peek(at))
        native_values = {str(at): sorted(v) for at, v in values.items() if len(v) <= 2}
        row = dict(request=request, frames=period,
            mean_cycles=sum(sums.values()) / period,
            mean_cycles_by_region={name: count / period for name, count in sums.items()},
            mean_APU_writes={str(at): count / period for at, count in registers.items()},
            source_ZP_read_before_write=N.ranges(read_first),
            source_ZP_written=N.ranges(writes), source_constant_ZP_values=native_values,
            hot_instructions=sorted(([pc, count / period] for pc, count in heads.items()), key=lambda row: -row[1])[:20])
        rows.append(row)
        print('SCROOGE_TICK_PROFILE ' + json.dumps(dict(request=request, mean=row['mean_cycles'], regions=row['mean_cycles_by_region']), separators=(',', ':')), flush=True)
    result = dict(passed=True, source_only=True, ROM_files=0, Mesen=False,
        integrated=False, core_changed=False, public_entry_PC_changed=False,
        frozen_core_receipt_SHA256=H(frozen), frozen_candidate_SHA256=proof['candidate_SHA256'],
        bindings={str(Path(__file__).relative_to(ROOT)): H(Path(__file__).read_bytes()),
                  str(Path(C.__file__).relative_to(ROOT)): H(Path(C.__file__).read_bytes())},
        profiles=rows,
        candidates=[
            'Use source-proved constant sweep08 and enable0F stores to specialize three generic writer calls.',
            'A guarded Play-only loan can omit Init-onlyZP and source-proved constant fields; quantify code room before changes.',
            'Keep all native score/timbre/timer/envelope writes and exact hardware/guest-shadow policy.'])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('SCROOGE_TICK_DONE ' + json.dumps(dict(receipt_SHA256=H(OUT.read_bytes())), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    run()
