"""Actual banked C49/core/score source equivalence; one numeric receipt.

No host gate, DW patch, E bridge, ROM output or emulator is supplied here.
External retirement/IRQ/lifecycle admission stays explicitly separate.
"""
from pathlib import Path
import json
import traceback

import compose_scrooge_core_1212 as C

N, Pa, Frozen = C.Frozen.N, C.Pa, C.Frozen
ROOT, H, OUT = C.ROOT, C.H, C.OUT


class Bus(Pa.Bus):
    def __init__(self, image, p):
        super().__init__(image, p)
        self.A, self.C, self.E = 0xe6, 0xb1, 0xab
        self.allowed = set()
        for r in p['score']:
            self.allowed.update(range(r['offset'], r['offset'] + len(r['data'])))
        self.score_reads = set()

    def __getitem__(self, at):
        if isinstance(at, int) and 0xa000 <= at < 0xc000:
            physical = C.off(self.A & 127, at)
            assert physical in self.allowed, ('Unplaced Scrooge score read', self.A, hex(at))
            self.score_reads.add(physical)
        return super().__getitem__(at)


def call(m, p, entry, request, index):
    flags = (0x20, 0x24, 0x65, 0xe9)[index % 4]
    m.A, m.C, m.E = 0xe6, 0xb1, 0xab
    for at in range(256):
        list.__setitem__(m, at, (at * 73 + index * 19 + 17) & 255)
    borrowed = bytes(list.__getitem__(m, slice(0, 256)))
    cpu = Pa.CPU(memory=m, pc=p['symbols'][entry])
    cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = request, 0x35, 0xa6, flags, 0xdf
    live = bytes(list.__getitem__(m, slice(0x1e0, 0x200)))
    cpu.stPushWord(0x5aff)
    m.io, m.intents, m.maps = [], [], []
    before = cpu.processorCycles
    minimum_sp = cpu.sp
    for _ in range(30000):
        pc = cpu.pc
        if (pc, cpu.sp) == (0x5b00, 0xdf):
            break
        assert pc != p['symbols']['ScUnreachable'], ('Controlled-domain trap', index)
        assert C.START <= pc < C.START + len(p['images']['SC_CORE']) or 0xf641 <= pc < 0xf6b5, hex(pc)
        assert m.C == 0xb1 and m.E == 0xab
        cpu.step()
        minimum_sp = min(minimum_sp, cpu.sp)
    else:
        raise AssertionError('Bounded C49 call')
    assert (cpu.a, cpu.x, cpu.y, cpu.p) == (request, 0x35, 0xa6, flags | 0x30)
    assert borrowed == bytes(list.__getitem__(m, slice(0, 256)))
    assert live == bytes(list.__getitem__(m, slice(0x1e0, 0x200)))
    assert (m.A, m.C, m.E) == (0xe6, 0xb1, 0xab)
    assert all(at == 0x5115 for at, value in m.maps)
    return tuple(m.intents), cpu.processorCycles - before, minimum_sp


def normalized(m):
    result = bytearray(0x800)
    for at in Frozen.BORROW:
        result[at] = list.__getitem__(m, 0x7400 + at - 0xd0)
    if result[0xdd] >= 0x71:
        result[0xdd] -= 0x71
    for at in range(0x370, 0x3ee):
        result[at] = list.__getitem__(m, at + 0x7100)
    return bytes(result[:0x100]) + bytes(result[0x200:])


def qualify():
    raw = C.parent()
    assert H(raw) == C.PARENT
    p = C.program()
    image = C.compose(raw)
    assert C.inverse(image) == raw and len(raw) == len(image) and raw[:16] == image[:16]
    rows = C.plan(raw)
    q = C.authority()
    source_raw = Frozen.original()
    profiles = []
    total, pause_calls, masked_calls = 0, 0, 0
    for request in range(5):
        source = N.Bus(source_raw)
        source_cpu = N.NesMPU(memory=source)
        shared = dict(code={}, minimum_sp=255, calls=0)
        target = Bus(image, p)
        original_events, _ = N.invoke(source_cpu, 0x8003, request, shared)
        events, init_cost, minimum = call(target, p, 'ScNativeInitTrack', request, request)
        assert events == original_events and tuple(target.io) == original_events
        assert normalized(target) == N.state(source)[:-24]
        track = q['tracks'][request]
        count = track['first'] + 2 * track['full_state_period']
        costs, original_costs = [], []
        split_reads = set()
        for frame in range(count):
            if frame % 257 == 113:
                frozen_state = normalized(target)
                list.__setitem__(target, 0x7420, 1)
                for i in range(3):
                    events, _, depth = call(target, p, 'ScNativePlay', request, frame + i)
                    assert not events and not target.io and normalized(target) == frozen_state
                    pause_calls += 1
                list.__setitem__(target, 0x7420, 0)
            mask = 8 if frame % 997 in range(100, 109) else 0
            list.__setitem__(target, Pa.program()['symbols']['GuestMixMask'], mask)
            original_events, original_cost = N.invoke(source_cpu, 0x8000, profile=shared)
            events, cost, depth = call(target, p, 'ScNativePlay', request, frame)
            assert events == original_events, ('Ordered intents', request, frame)
            assert normalized(target) == N.state(source)[:-24], ('Complete engine RAM', request, frame)
            expected = tuple((at, value | mask if at == 0x4015 else value)
                for at, value in original_events if not (mask and 0x400c <= at <= 0x400f))
            assert tuple(target.io) == expected, ('Shared SFX-mask writer', request, frame)
            masked_calls += bool(mask)
            costs.append(cost)
            original_costs.append(original_cost)
            minimum = min(minimum, depth)
        split_ranges = [range(r['offset'], r['offset'] + len(r['data']))
                        for r in p['score'] if r['virtual_block'] == C.SPLIT_BLOCK]
        halves = [sum(at in target.score_reads for at in extent) for extent in split_ranges]
        profiles.append(dict(request=request, play_calls=count,
            init_cycles=init_cost, original_mean_cycles=sum(original_costs) / count,
            core_mean_cycles=sum(costs) / count, core_peak_cycles=max(costs),
            minimum_sp=minimum, source_intents_and_engine_RAM_exact=True,
            actual_physical_score_reads=len(target.score_reads), split_half_reads=halves,
            caller_AXYP_ZP_live_stack_and_A_C_E_exact=True))
        total += count
        print('SCROOGE_CORE_TRACK ' + json.dumps(profiles[-1], separators=(',', ':')), flush=True)
    # Init validation is part of the public API, and must not touch the engine.
    target = Bus(image, p)
    call(target, p, 'ScNativeInitTrack', 0, 0)
    unchanged = normalized(target)
    for index, request in enumerate((5, 6, 11, 12, 13, 127, 128, 255)):
        events, _, _ = call(target, p, 'ScNativeInitTrack', request, index)
        assert not events and not target.io and normalized(target) == unchanged
    helper_usage = []
    for bank, lo, hi in C.HELPERS:
        start, end = C.off(bank, lo), C.off(bank, hi)
        used = sum(max(0, min(r['offset'] + len(r['data']), end) - max(r['offset'], start)) for r in p['score'])
        helper_usage.append(dict(bank=bank, CPU=[lo, hi], bytes=used))
    bindings = {str(Path(module.__file__).relative_to(ROOT)): H(Path(module.__file__).read_bytes())
                for module in (C, __import__(__name__), Frozen, N)}
    result = dict(passed=True, source_only=True, mounted=False, admission_granted=False,
        ROM_files=0, Mesen=False, Git=False, parent_SHA256=H(raw), candidate_SHA256=H(image),
        authority_SHA256=C.AUTHORITY_SHA, bindings=bindings,
        symbols={name: p['symbols'][name] for name in ('ScNativeInitTrack', 'ScNativePlay', 'ScPaused', 'ScUnreachable')},
        core_bank=49, core_CPU=[C.START, C.START + len(p['images']['SC_CORE'])],
        core_bytes=len(p['images']['SC_CORE']), score_bytes=sum(len(r['data']) for r in p['score']),
        score_fragments=len(p['score']), journal_rows=len(rows),
        journal=[dict(bank=r['bank'], PC=r['PC'], offset=r['offset'], bytes=len(r['after']), role=r['role'],
                      before_SHA256=H(r['before']), after_SHA256=H(r['after'])) for r in rows],
        conditional_helper_usage=helper_usage,
        excluded_A51_helpers=True, excluded_DW_A51_slice=True, excluded_E43_F6CE_F700=True,
        recorder_guards_admitted=0, inverse_exact=True,
        borrowed_ZP_ranges=[[3, 5], [0xd0, 0xe7]], private_RAM=[0x7400, 0x74ee],
        mode_contract=dict(init=12, play=13, JMode=0x7380, JParam=0x731f, requests=[0, 1, 2, 3, 4]),
        new_E_bank_bytes=0, existing_writer=0xf641, DMC_bytes=0,
        play_calls=total, pause_noop_calls=pause_calls, masked_noise_calls=masked_calls,
        invalid_request_cases=8, profiles=profiles,
        admission_pending=['Scrooge stream aliases retired on exact target',
            'DW inline-vector/code-head retirement', 'Old A42/A103 helper ownership retirement',
            'Root E43 bridge/A102 lifecycle/gates', 'Integrated IRQ/SFX/pause-silence/native lag'])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('SCROOGE_CORE_DONE ' + json.dumps(dict(core=result['core_bytes'], score=result['score_bytes'],
        plays=total, candidate_SHA256=H(image), receipt_SHA256=H(OUT.read_bytes())), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    try:
        qualify()
    except Exception:
        traceback.print_exc()
        raise
