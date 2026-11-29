"""Bounded real-CPU admission transitions for held Up after pipe landing."""
import argparse
import json
from pathlib import Path

import compose_prince_recovery_up_1129 as Fix


def fixture(image, reference, side):
    N, mem = Fix.Combined._model(image)
    private = Fix.Loader.extract(image)[0][3]
    origin = int.from_bytes(private[0x536:0x538], 'little')
    resume = int.from_bytes(private[-3:-1], 'little')
    _, labels, _, _ = Fix.worker(reference, origin, resume)
    return N, mem, labels


def step(N, mem, labels, side, action, mode, *, pad=8, y=176, foot=208, pose=5):
    x = 897 if side == 1 else 943
    N.put(mem, Player_X_Position=x & 255, Player_PageLoc=x >> 8,
        Player_Y_Position=y, Player_Y_HighPos=1, SavedJoypad1Bits=pad,
        CurrentBank=1, CurrentBankC=2)
    mem.raw_page(1, 1)
    mem.raw_page(2, 2)
    mem.ram[2][0x60F:0x611] = (x + 8).to_bytes(2, 'little')
    mem.ram[2][0x611] = 128
    mem.ram[2][0x615] = 255 if side == 1 else 0
    mem.ram[2][0x616:0x619] = bytes((action, pose, mode))
    mem.ram[2][0x84:0x86] = foot.to_bytes(2, 'little')
    mem.ram[2][0x88:0x8C] = bytes((foot - 205, 77, 0, 128))
    cpu = N.NesMPU(memory=mem, pc=0xA535)
    cpu.sp, cpu.p = 224, 0x31
    cpu.stPushWord(0x5AFF)
    calls = []
    for count in range(40000):
        if cpu.pc == labels['OriginalResume'] and mem.rawtags[1] == 1:
            accepted = False
            break
        if cpu.pc == 0xC383 and mem.rawtags[2] == 2:
            accepted = True
            break
        if cpu.pc in (0xBD06, 0xAAB8) and mem.rawtags[1] == 3:
            calls.append(hex(cpu.pc))
        assert mem[cpu.pc], (hex(cpu.pc), mem.rawtags)
        cpu.step()
    else:
        raise AssertionError(('Recovery controls CPU bound', hex(cpu.pc), mem.rawtags))
    latch = mem.ram[1][labels['FlushUpLatch'] - 0xA000]
    return dict(side=side, starting_action=action, starting_mode=mode,
        native_x=x, native_y=y, starting_foot=foot, pad=pad,
        admitted=accepted, latch=latch, calls=calls,
        final_source_y=mem.ram[2][0x611], final_foot=int.from_bytes(mem.ram[2][0x84:0x86], 'little'),
        final_action=mem.ram[2][0x616], SP=cpu.sp, instructions=count)


def check(combined, image):
    reference = Fix.Combined.inverse(combined)
    rows, transition = [], []
    for side in (1, 2):
        for action in (0, 1, 7, 10, 14, 17, 20, 28, 30, 32, 47, 49):
            N, mem, labels = fixture(image, reference, side)
            q = step(N, mem, labels, side, action, 5 if action == 20 else 1,
                     y=177 if action == 20 else 176, foot=209 if action == 20 else 208)
            expected = action in (0, 1, 30, 32)
            assert q['admitted'] == expected and q['latch'] == int(expected), q
            assert q['calls'] == (['0xbd06', '0xaab8'] if expected else []), q
            rows.append(q)
        for action in (0, 1, 30, 32):
            for y in (177, 178):
                N, mem, labels = fixture(image, reference, side)
                q = step(N, mem, labels, side, action, 255 if action == 30 else 1,
                         y=y, foot=y + 32)
                assert q['admitted'] and q['final_source_y'] == 128 and q['final_foot'] == 208, q
                rows.append(q)
        N, mem, labels = fixture(image, reference, side)
        for args, expected in ((dict(action=20, mode=5, y=177, foot=209), False),
                               (dict(action=20, mode=5, y=176, foot=209), False),
                               (dict(action=30, mode=255, y=177, foot=209), True),
                               (dict(action=1, mode=1), False),
                               (dict(action=1, mode=1, pad=0), False),
                               (dict(action=1, mode=1), True)):
            q = step(N, mem, labels, side, **args)
            assert q['admitted'] == expected, q
            transition.append(q)
    capped = [Fix.Combined.control_fixture(image, side, completed_climb=True) for side in (1, 2)]
    assert Fix.inverse(image) == combined
    old_parts = Fix.Loader.extract(combined)[0]
    new_parts = Fix.Loader.extract(image)[0]
    assert new_parts[:3] == old_parts[:3]
    origin = Fix.components(combined)[1]['origin'] - 0xA000
    assert new_parts[3][:origin] == old_parts[3][:origin]
    return dict(passed=True, actual_mapper_and_FarCallCommon=True,
        admission_cases=len(rows), held_recovery_transition_cases=len(transition),
        cap_cases=capped, cases=rows, transitions=transition,
        inverse_exact=True, unchanged_core_metadata_state=True,
        unchanged_private_before_Up=True, Mesen=False,
        scope='Explicit real-CPU landing/action admission transitions; native recovery timing and input-only traversal remain for root.')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', required=True, type=Path)
    ap.add_argument('--quick', action='store_true')
    args = ap.parse_args()
    combined = Path('build/prince-swept-reach-1129/candidate.nes').read_bytes()
    assert Fix.H(combined) == Fix.PARENT
    image = Fix.compose(combined)
    if args.quick:
        reference = Fix.Combined.inverse(combined)
        cases = []
        for side in (1, 2):
            N, mem, labels = fixture(image, reference, side)
            q = step(N, mem, labels, side, 20, 5, y=177, foot=209)
            assert not q['admitted'] and q['latch'] == 0, q
            q = step(N, mem, labels, side, 30, 255, y=177, foot=209)
            assert q['admitted'] and q['final_source_y'] == 128 and q['final_foot'] == 208, q
            cases.append(q)
            N, mem, labels = fixture(image, reference, side)
            q = step(N, mem, labels, side, 1, 1, y=178, foot=210)
            assert q['admitted'] and q['final_source_y'] == 128 and q['final_foot'] == 208, q
            cases.append(q)
        proof = dict(passed=True, quick_contact_comparisons=cases, Mesen=False,
            inverse_exact=True, scope='Real CPU20→30 held-Up transition and Y177/178 standing floor projection, both faces')
    else:
        proof = check(combined, image)
    proof.update(parent_SHA256=Fix.H(combined), candidate_SHA256=Fix.H(image),
        components=Fix.components(combined)[1], payload_bytes=Fix.Loader.extract(image)[3],
        source_SHA256=Fix.H(Path(__file__).read_bytes()), installed=False)
    args.output.mkdir(exist_ok=True)
    (args.output / 'candidate.nes').write_bytes(image)
    (args.output / 'receipt.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps({k:v for k,v in proof.items() if k not in ('cases', 'transitions')}), flush=True)


if __name__ == '__main__':
    main()
