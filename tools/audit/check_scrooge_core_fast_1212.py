"""Final combined six-byte-loan/writer source proof, numeric receipt only."""
from pathlib import Path
from unittest.mock import patch
import json
import traceback

import compose_scrooge_fast_1212 as Final
import compose_scrooge_core_fast_1212 as Writer
import compose_scrooge_core_1212 as Core
import check_scrooge_core_1212 as FrozenCheck
import optimize_scrooge_zp_1212 as Loan

N, Pa = Core.Frozen.N, Core.Pa
ROOT, H = Core.ROOT, Core.H
OUT = ROOT / 'build/scrooge-core-fast-1212/receipt.json'
OriginalCPU = Pa.CPU


class CPU(OriginalCPU):
    def step(self):
        m = self.memory
        for row in m.p['observer_points']:
            if self.pc == row['PC']:
                assert self.a == (15 if row['register'] == 0x4015 else 8)
                m.intents.append((row['register'], self.a))
        return super().step()


def normalized(m):
    result = bytearray(0x800)
    for at in range(0xd0, 0xe7):
        result[at] = list.__getitem__(m, 0x7400 + at - 0xd0)
    result[0xe0:0xe2], result[0xe4:0xe6] = result[0xe4:0xe6], result[0xe0:0xe2]
    if result[0xdd] >= 0x71:
        result[0xdd] -= 0x71
    for at in range(0x370, 0x3ee):
        result[at] = list.__getitem__(m, at + 0x7100)
    return bytes(result[:0x100]) + bytes(result[0x200:])


class Model:
    def __init__(self, m, request):
        self.fields = Pa.program()['symbols']
        s = self.fields
        ranges = [(s['GuestNativeApu'], 24), (s['GuestNativeDirty'], 24), (s['GuestApuLast'], 16),
                  (s['GuestNativeEnable'], 1), (s['GuestCombinedEnable'], 1)]
        self.bytes = {}
        for start, length in ranges:
            for at in range(start, start + length):
                value = (at * 73 + request * 41 + 17) & 255
                list.__setitem__(m, at, value)
                self.bytes[at] = value

    def update(self, events, mask):
        s = self.fields
        hardware = []
        for register, value in events:
            at = register - 0x4000
            if at < 16:
                self.bytes[s['GuestNativeApu'] + at] = value
                if at >= 12 and mask & 8:
                    self.bytes[s['GuestNativeDirty'] + at] = 1
                else:
                    self.bytes[s['GuestApuLast'] + at] = value
                    self.bytes[s['GuestNativeDirty'] + at] = 0
                    hardware.append((register, value))
            else:
                assert at == 21
                self.bytes[s['GuestNativeEnable']] = value
                self.bytes[s['GuestCombinedEnable']] = value | (mask & 8)
                hardware.append((register, value | (mask & 8)))
        return tuple(hardware)

    def verify(self, m):
        assert all(list.__getitem__(m, at) == value for at, value in self.bytes.items()), 'Native/last/dirty/enable shadows'


def run():
    modules = (__import__(__name__), Final, Final.Base, Final.Host, Final.Dw, Loan, Writer, Core, FrozenCheck, N)
    bindings = {str(Path(mod.__file__).resolve().relative_to(ROOT)): H(Path(mod.__file__).read_bytes()) for mod in modules}
    raw = Final.parent()
    image = Final.compose(raw)
    p = Final.program()['sc']
    assert Final.inverse(image) == raw
    assert p['symbols']['ScNativeInitTrack'] == 0xc797 and p['symbols']['ScNativePlay'] == 0xc7c4
    q = Core.authority()
    source_raw = Core.Frozen.original()
    profiles = []
    total, pauses, masks, extra_mask_bits = 0, 0, 0, 0
    fields = Pa.program()['symbols']
    print('SCROOGE_FINAL_START ' + json.dumps(dict(candidate_SHA256=H(image), observers=p['observer_points']), separators=(',', ':')), flush=True)
    with patch.object(Pa, 'CPU', CPU):
        for request in range(5):
            source = N.Bus(source_raw)
            source_cpu = N.NesMPU(memory=source)
            shared = dict(code={}, minimum_sp=255, calls=0)
            target = FrozenCheck.Bus(image, p)
            model = Model(target, request)
            events, _ = N.invoke(source_cpu, 0x8003, request, shared)
            actual, init_cycles, depth = FrozenCheck.call(target, p, 'ScNativeInitTrack', request, request)
            assert actual == events and tuple(target.io) == model.update(events, 0)
            model.verify(target)
            assert normalized(target) == N.state(source)[:-24]
            track = q['tracks'][request]
            count = track['first'] + 2 * track['full_state_period']
            costs, native_costs = [], []
            for frame in range(count):
                if frame % 257 == 113:
                    frozen = normalized(target)
                    list.__setitem__(target, 0x7420, 1)
                    for i in range(3):
                        actual, _, current_depth = FrozenCheck.call(target, p, 'ScNativePlay', request, frame + i)
                        assert not actual and not target.io and normalized(target) == frozen
                        model.verify(target)
                        pauses += 1
                    list.__setitem__(target, 0x7420, 0)
                position = frame % 997
                mask = 0xff if 100 <= position < 109 else 0xf7 if 400 <= position < 409 else 0
                list.__setitem__(target, fields['GuestMixMask'], mask)
                events, native_cost = N.invoke(source_cpu, 0x8000, profile=shared)
                actual, cost, current_depth = FrozenCheck.call(target, p, 'ScNativePlay', request, frame)
                assert actual == events, ('All ordered native intents', request, frame)
                assert tuple(target.io) == model.update(events, mask), ('Actual hardware effects', request, frame)
                model.verify(target)
                assert normalized(target) == N.state(source)[:-24], ('Full normalized source RAM', request, frame)
                masks += bool(mask & 8)
                extra_mask_bits += mask == 0xf7
                costs.append(cost)
                native_costs.append(native_cost)
                depth = min(depth, current_depth)
            profiles.append(dict(request=request, play_calls=count, mean_cycles=sum(costs) / count,
                peak_cycles=max(costs), source_mean_cycles=sum(native_costs) / count,
                prior_core_mean_cycles=0, init_cycles=init_cycles, minimum_sp=depth,
                all_source_RAM_intents_hardware_and_guest_shadows_exact=True,
                caller_256_bytes_AXYP_live_stack_and_A_C_E_exact=True))
            total += count
            print('SCROOGE_FINAL_TRACK ' + json.dumps(profiles[-1], separators=(',', ':')), flush=True)
    prior = json.loads(Core.OUT.read_bytes())
    for row, old in zip(profiles, prior['profiles'], strict=True):
        row['prior_core_mean_cycles'] = old['core_mean_cycles']
        row['mean_cycles_saved'] = old['core_mean_cycles'] - row['mean_cycles']
    for path, digest in bindings.items():
        assert H((ROOT / path).read_bytes()) == digest, ('Source changed during long proof', path)
    result = dict(passed=True, source_only=True, ROM_files=0, Mesen=False, installed=False,
        parent_SHA256=H(raw), candidate_SHA256=H(image), bindings=bindings,
        core_bank=49, core_CPU=[Core.START, Core.START + len(p['images']['SC_CORE'])],
        core_bytes=len(p['images']['SC_CORE']), score_bytes=sum(len(r['data']) for r in p['score']),
        public_PC=[p['symbols']['ScNativeInitTrack'], p['symbols']['ScNativePlay']],
        observer_points=p['observer_points'], loan_ZP=[0xdc, 0xe2],
        source_projection_swaps=[[0xe0, 0xe2], [0xe4, 0xe6]],
        working_pointer_high_bias=0x71, caller_ZP_bytes_verified=256,
        source_play_calls=total, pause_noop_calls=pauses, masked_noise_calls=masks,
        non_noise_mask_bits_cases=extra_mask_bits, profiles=profiles,
        all_native_dirty_last_enable_shadows_checked=True,
        hardware_state_assumptions=False, inverse_exact=True,
        prior_core_receipt_SHA256=H(Core.OUT.read_bytes()),
        remaining_scope=['Integrated IRQ cuts and host control proofs are separate', 'Root owns native Mesen/lag/delivery'])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('SCROOGE_FINAL_DONE ' + json.dumps(dict(calls=total, candidate_SHA256=H(image), receipt_SHA256=H(OUT.read_bytes())), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    try:
        run()
    except Exception:
        traceback.print_exc()
        raise
