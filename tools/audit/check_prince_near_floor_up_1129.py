"""Execute the measured incoming landing/reach window with actual banking."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import compose_prince_near_floor_up_1129 as Fix
import check_prince_recovery_up_1129 as Previous


def step(N, mem, labels, side, *, action=30, mode=1, y=174, foot=206,
         pose=121, source_y=126, pad=8, x=None):
    x = (897 if side == 1 else 943) if x is None else x
    N.put(mem, Player_X_Position=x & 255, Player_PageLoc=x >> 8,
        Player_Y_Position=y, Player_Y_HighPos=1, SavedJoypad1Bits=pad,
        CurrentBank=1, CurrentBankC=2)
    mem.raw_page(1, 1)
    mem.raw_page(2, 2)
    mem.ram[2][0x60F:0x611] = (x + 8).to_bytes(2, 'little')
    mem.ram[2][0x611] = source_y
    mem.ram[2][0x615] = 255 if side == 1 else 0
    mem.ram[2][0x616:0x619] = bytes((action, pose, mode))
    mem.ram[2][0x84:0x86] = foot.to_bytes(2, 'little')
    mem.ram[2][0x88:0x8C] = bytes((foot - source_y - 77, 77, 0, source_y))
    cpu = N.NesMPU(memory=mem, pc=0xA535)
    cpu.sp, cpu.p = 224, 0x31
    cpu.stPushWord(0x5AFF)
    calls, queries = [], []
    for count in range(40000):
        if cpu.pc == labels['OriginalResume'] and mem.rawtags[1] == 1:
            accepted = False
            break
        if cpu.pc == 0xC383 and mem.rawtags[2] == 2:
            accepted = True
            break
        if mem.rawtags[1] == 3:
            if cpu.pc in (0xBD06, 0xAAB8):
                calls.append(hex(cpu.pc))
            if cpu.pc == 0xA490:
                queries.append(dict(result=cpu.a, foot=int.from_bytes(mem.ram[2][0x84:0x86], 'little')))
        assert mem[cpu.pc], (hex(cpu.pc), mem.rawtags)
        cpu.step()
    else:
        raise AssertionError(('Near-floor controls CPU bound', hex(cpu.pc), mem.rawtags))
    return dict(side=side, starting_action=action, starting_mode=mode,
        native_x=x, native_y=y, starting_foot=foot, starting_source_y=source_y,
        pose=pose, pad=pad, admitted=accepted,
        latch=mem.ram[1][labels['FlushUpLatch'] - 0xA000], calls=calls, queries=queries,
        final_source_y=mem.ram[2][0x611], final_foot=int.from_bytes(mem.ram[2][0x84:0x86], 'little'),
        final_action=mem.ram[2][0x616], SP=cpu.sp, instructions=count)


def check(parent, image, quick=False):
    reference = Fix.Combined.inverse(Fix.Base.inverse(parent))
    rows = []
    with patch.object(Previous, 'Fix', Fix):
        for side in (1, 2):
            N, mem, labels = Previous.fixture(image, reference, side)
            # Actual source ordering: landing20→recovery30, then Up arrives
            # during pose121's two-pixel bob before source X can retreat.
            for options in (dict(action=20, mode=5, y=177, foot=209, pose=107, pad=8),
                            dict(action=30, mode=255, y=176, foot=209, pose=107, pad=1),
                            dict()):
                q = step(N, mem, labels, side, **options)
                assert q['admitted'] == (options == {}), q
                if q['admitted']:
                    assert q['calls'] == ['0xbd06', '0xaab8'], q
                    assert (q['final_source_y'], q['final_foot']) == (128, 208), q
                    if side == 1:
                        assert [(t['result'], t['foot']) for t in q['queries']] == [(0, 208), (1, 208)], q
                else:
                    assert q['latch'] == 0 and not q['calls'], q
                rows.append(q)
        if not quick:
            for side in (1, 2):
                for y in range(172, 181):
                    N, mem, labels = Previous.fixture(image, reference, side)
                    q = step(N, mem, labels, side, y=y, foot=y + 32)
                    assert q['admitted'] == (173 <= y <= 179), q
                    if q['admitted']:
                        assert (q['final_source_y'], q['final_foot']) == (128, 208), q
                    rows.append(q)
                for foot in (204, 205, 208, 211, 212):
                    N, mem, labels = Previous.fixture(image, reference, side)
                    q = step(N, mem, labels, side, y=174, foot=foot,
                             source_y=foot - 80)
                    assert q['admitted'] == (205 <= foot <= 211), q
                    rows.append(q)
                for action in (7, 17, 20, 28, 47, 49):
                    N, mem, labels = Previous.fixture(image, reference, side)
                    q = step(N, mem, labels, side, action=action)
                    assert not q['admitted'] and q['latch'] == 0 and not q['calls'], q
                    rows.append(q)
    assert Fix.inverse(image) == parent
    old_parts, new_parts = Fix.Loader.extract(parent)[0], Fix.Loader.extract(image)[0]
    assert old_parts[:3] == new_parts[:3]
    origin = Fix.components(parent)[1]['origin'] - 0xA000
    assert old_parts[3][:origin] == new_parts[3][:origin]
    return dict(passed=True, cases=rows, source_CPU_cases=len(rows),
        actual_mapper_FarCallCommon_and_source_queries=True,
        inverse37ed_exact=True, unchanged_core_metadata_state_and_private_prefix=True,
        Mesen=False, scope='Explicit measured landing-pose admission window; root owns native input-only traversal')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', required=True, type=Path)
    ap.add_argument('--quick', action='store_true')
    args = ap.parse_args()
    parent = Path('build/prince-recovery-up-1129/candidate.nes').read_bytes()
    assert Fix.H(parent) == Fix.PARENT
    image = Fix.compose(parent)
    proof = check(parent, image, args.quick)
    proof.update(parent_SHA256=Fix.H(parent), candidate_SHA256=Fix.H(image),
        components=Fix.components(parent)[1], payload_bytes=Fix.Loader.extract(image)[3],
        source_SHA256=Fix.H(Path(__file__).read_bytes()), installed=False)
    args.output.mkdir(exist_ok=True)
    (args.output / 'candidate.nes').write_bytes(image)
    (args.output / 'receipt.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps({k:v for k,v in proof.items() if k != 'cases'}), flush=True)


if __name__ == '__main__':
    main()
