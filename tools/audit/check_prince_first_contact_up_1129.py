"""World-projected actual source reach fixture and cd16-only candidate build."""
import argparse
from functools import lru_cache
import json
from pathlib import Path

from py65.devices.mpu6502 import MPU

import compose_prince_first_contact_up_1129 as Fix


@lru_cache(maxsize=2)
def material(cd16):
    return Fix.Landing.inverse(cd16), *Fix.components(cd16)


def primitive(cd16, *, projected=True, side=1, foot_delta=2, action=1, pose=5,
              top=144, layout='pipe', actual_bank=False):
    reference, parts, proof = material(cd16)
    origin = proof['worker_origin']
    ordinary = proof['cap_ordinary_resume']
    if projected:
        code, labels, _, _ = Fix.worker(reference, origin, ordinary)
    else:
        code, labels, _, _ = Fix.Up.worker(reference, origin, ordinary)
        parts = (*parts[:3], parts[3][:origin - 0xA000] + code)
    memory, native_x = Fix.Up.Stop.fixture(cd16, left=912, top=top, side=side,
                                         native_state=2, foot_delta=foot_delta,
                                         layout=layout)
    fixed = 16 + 126 * 8192
    memory[0x8000:0xA000] = cd16[fixed:fixed + 8192]
    memory[0xA000:0xA000 + len(parts[3])] = parts[3]
    memory[0xC800:0xC800 + len(parts[1])] = parts[1]
    memory[0xC0B0:0xC0B0 + len(parts[2])] = parts[2]
    for at, value in ((0xC60F, native_x + 8), (0xC084, 208 + foot_delta),
                      (0xC086, 208), (0xC089, 77)):
        memory[at:at + 2] = value.to_bytes(2, 'little')
    memory[0xC611] = memory[0xC08B] = 128
    memory[0xC088] = 3 + foot_delta
    memory[0xC615] = 255 if side == 1 else 0
    memory[0xC616:0xC619] = bytes((action, pose, 1))
    memory[0xDC] = 8
    banks = {1: bytearray(memory[0xA000:0xC000]),
             3: bytearray(parts[0].ljust(8192, bytes((0,))))}
    if actual_bank:
        import check_hogan_current_bounded_v1 as Native
        from check_ff_stdout_controller_source_1110 import W
        bus = Native.Bus(dict(W.Symbols.bundle(), raw=cd16))
        bus[0:0x100] = memory[0:0x100]
        bus[0x300:0x800] = memory[0x300:0x800]
        bus.ram[1][:] = banks[1]
        bus.ram[3][:] = banks[3]
        bus.ram[2][:] = memory[0xC000:0xE000]
        bus.raw_page(1, 1)
        bus.raw_page(2, 2)
        Native.put(bus, CurrentBank=1, CurrentBankC=2)
        memory = bus
        cpu = Native.NesMPU(memory=memory, pc=labels['FlushUpControls'])
    else:
        cpu = MPU(memory=memory, pc=labels['FlushUpControls'])
    cpu.sp = 224
    cpu.stPushWord(0x5AFF)
    active, returning, calls, trace = 1, [], [], []
    for steps in range(50_000):
        if actual_bank:
            active = memory.rawtags[1]
        while returning and (cpu.pc, cpu.sp) == returning[-1][:2]:
            _, _, restored = returning.pop()
            banks[active][:] = memory[0xA000:0xC000]
            memory[0xA000:0xC000] = banks[restored]
            active = restored
        if cpu.pc in (0xC383, ordinary):
            break
        if cpu.pc == 0x015A:
            selected = cpu.a
            target = int.from_bytes(memory[0x16C:0x16E], 'little')
            assert selected in banks, (selected, hex(target))
            calls.append((selected, target))
            if not actual_bank:
                ret = (int.from_bytes(memory[0x101 + cpu.sp:0x103 + cpu.sp], 'little') + 1) & 65535
                returning.append((ret, cpu.sp + 2, active))
                banks[active][:] = memory[0xA000:0xC000]
                memory[0xA000:0xC000] = banks[selected]
                active, cpu.pc = selected, target
        if active == 3 and cpu.pc in (0xA484, 0xA490, 0xA51B, 0xA553, 0xA5B6, 0xA563):
            trace.append(dict(pc=hex(cpu.pc), A=cpu.a, grid=memory[0xC4B1],
                raw_x=int.from_bytes(memory[0xC078:0xC07A], 'little'),
                foot=int.from_bytes(memory[0xC084:0xC086], 'little'),
                delta=memory[0xC088], surface=memory[0xC07F],
                action=memory[0xC616]))
        assert memory[cpu.pc], ('Original reach BRK', hex(cpu.pc), active)
        cpu.step()
    else:
        raise AssertionError(('Original reach instruction bound', hex(cpu.pc), trace))
    return dict(projected=projected, side=side, starting_action=action, actual_bank=actual_bank,
        starting_pose=pose, starting_foot=208 + foot_delta, final_action=memory[0xC616],
        final_pose=memory[0xC617], final_mode=memory[0xC618],
        source_x=int.from_bytes(memory[0xC60F:0xC611], 'little'),
        source_y=memory[0xC611], delta=memory[0xC088],
        foot=int.from_bytes(memory[0xC084:0xC086], 'little'),
        calls=calls, trace=trace, steps=steps, exit=hex(cpu.pc))


def controls(cd16):
    reference, parts, proof = material(cd16)
    _, labels, _, _ = Fix.worker(reference, proof['worker_origin'], proof['cap_ordinary_resume'])
    ordinary, checks = labels['OriginalResume'], 0
    for side in (1, 2):
        for change in (dict(pad=0), dict(pad=side), dict(pad=136), dict(pad=12),
                       dict(pad=10 if side == 1 else 9), dict(high=2),
                       dict(layout='brick'), dict(layout='empty'), dict(top=160), dict(top=176)):
            options = dict(left=912, top=144, side=side)
            options.update(change)
            memory, _ = Fix.Up.Stop.fixture(cd16, **options)
            memory[0xA000:0xA000 + len(parts[3])] = parts[3]
            if 'pad' not in options:
                memory[0xDC] = 8
            cpu = MPU(memory=memory, pc=labels['FlushUpControls'])
            cpu.sp = 224
            cpu.stPushWord(0x5AFF)
            for _ in range(1200):
                if cpu.pc == ordinary:
                    checks += 1
                    break
                assert cpu.pc != 0x15A, (side, change)
                cpu.step()
            else:
                raise AssertionError(('Ordinary controls bound', side, change))
        memory, _ = Fix.Up.Stop.fixture(cd16, left=912, top=144, side=side)
        memory[0xA000:0xA000 + len(parts[3])] = parts[3]
        for pad, expected in ((8, 0x15A), (8, ordinary), (0, ordinary), (8, 0x15A)):
            memory[0xDC] = pad
            memory[0xC616:0xC619] = bytes((1, 5, 1))
            cpu = MPU(memory=memory, pc=labels['FlushUpControls'])
            cpu.sp = 224
            cpu.stPushWord(0x5AFF)
            for _ in range(1200):
                if cpu.pc in (ordinary, 0x15A):
                    assert cpu.pc == expected
                    if cpu.pc == 0x15A:
                        assert cpu.a == 3 and memory[0x16C:0x16E] == bytes.fromhex('06bd')
                    checks += 1
                    break
                cpu.step()
            else:
                raise AssertionError('Up hold latch bound')
    return dict(ordinary_controls=20, hold_release_transitions=8, total=checks)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', required=True, type=Path)
    args = ap.parse_args()
    cd16 = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    if Fix.H(cd16) == Fix.CANDIDATE:
        cd16 = Fix.inverse(cd16)
    if Fix.H(cd16) == Fix.CANDIDATE:
        cd16 = Fix.inverse(cd16)
    assert Fix.H(cd16) == Fix.PARENT
    cases = [primitive(cd16, projected=p, side=s, foot_delta=d, actual_bank=True)
             for s in (1, 2) for d in (0, 1, 2) for p in (False, True)]
    for row in cases:
        if row['projected']:
            assert row['delta'] == 3 and row['foot'] == 208
            assert any(q['pc'] == '0xa553' for q in row['trace'])
            if row['side'] == 1:
                queries = [q for q in row['trace'] if q['pc'] == '0xa490']
                assert [(q['raw_x'], q['A'], q['foot']) for q in queries] == [(893, 0, 208), (896, 1, 208)]
        elif row['side'] == 1 and row['starting_foot'] > 208:
            assert row['final_action'] == 14
            assert not any(q['pc'] == '0xa553' for q in row['trace'])
    print('ACTUAL_REACH_CASES ' + str(len(cases)), flush=True)
    candidate = Fix.compose(cd16)
    assert Fix.inverse(candidate) == cd16
    import check_prince_complete_contact_cold_1129 as Cold
    cold = Cold.check(candidate)
    admission = controls(cd16)
    proof = dict(parent_SHA256=Fix.H(cd16), candidate_SHA256=Fix.H(candidate),
        inverse_exact=True, components=Fix.components(cd16)[1], cases=cases,
        actual_source_reach=True, actual_mapper_and_FarCallCommon=True,
        cold=cold, admission=admission, native_Mesen=False,
        scope='Seeded real CPU reach queries and unseeded cold decoder; subsequent climb and physical rendering are separately qualified by root.')
    args.output.mkdir(exist_ok=True)
    (args.output / 'candidate.nes').write_bytes(candidate)
    (args.output / 'receipt.json').write_text(json.dumps(proof, indent=2) + '\n')
    print('CANDIDATE ' + Fix.H(candidate), flush=True)


if __name__ == '__main__':
    main()
