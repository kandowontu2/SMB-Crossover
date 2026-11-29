"""Actual banked motor-phase comparisons for pipes versus authored stairs."""
import argparse
import json
from pathlib import Path

import compose_prince_pipe_only_hold_1129 as Fix


def phase(image, *, left=448, side=1, tile=0x14, action=1, timer=12,
          latch=None, pad=None):
    N, mem = Fix.Near.Combined._model(image)
    x = left - 15 if side == 1 else left + 31
    pad = side if pad is None else pad
    N.put(mem, CurrentBank=3, CurrentBankC=2, SavedJoypad1Bits=pad,
        Player_X_Position=x & 255, Player_PageLoc=x >> 8,
        Player_Y_Position=176, Player_Y_HighPos=1)
    mem.raw_page(1, 3)
    mem.raw_page(2, 2)
    mem[0x782], mem[0x6EBA] = timer, side
    mem.ram[2][0x615] = 255 if side == 1 else 0
    mem.ram[2][0x616:0x619] = bytes((action, 5, 1))
    mem.ram[2][0x6CF] = 5
    mem.ram[2][0x84:0x86] = (208).to_bytes(2, 'little')
    mem.ram[2][0x8D] = side if latch is None else latch
    mem.ram[2][0xA6] = 3
    for page in range(2):
        for row in range(13):
            for col in range(16):
                wx, wy = page * 256 + col * 16, row * 16 + 32
                value = 0x54 if wy >= 208 else 0
                if (wx - left) % 512 < 32 and 176 <= wy < 208:
                    value = tile + ((wx - left) % 512) // 16 if 0x10 <= tile <= 0x14 else tile
                mem[0x300 + page * 208 + row * 16 + col] = value
    assert mem[0xEF36 + tile] & 1
    cpu = N.NesMPU(memory=mem, pc=Fix.PHASE_GATE)
    cpu.sp, cpu.x, cpu.y, cpu.p = 224, 71, 109, 0x61
    cpu.stPushWord(0x5AFF)
    for count in range(3000):
        if cpu.pc == 0x5B00:
            break
        assert mem[cpu.pc], (hex(cpu.pc), mem.rawtags)
        cpu.step()
    else:
        raise AssertionError(('Real phase wrapper CPU bound', hex(cpu.pc), mem.rawtags))
    assert (cpu.sp, cpu.x, cpu.y) == (224, 71, 109)
    assert mem.rawtags[1] == 3 and mem.rawtags[2] == 2
    return dict(left=left, side=side, material=tile, action=action, timer=timer,
        pad=pad, phase=cpu.a, latch=mem.ram[2][0x8D], instructions=count,
        source_health=mem.ram[2][0x6CF], native_x=mem[0x75] + 256 * mem[0x5C])


def check(parent, image):
    cases = []
    for side in (1, 2):
        for action in (1, 30, 32):
            for timer in (0, 12):
                for tile in (0x10, 0x12, 0x14, 0x51, 0x61):
                    left = 2144 if tile == 0x61 else 448
                    old = phase(parent, left=left, side=side, tile=tile, action=action, timer=timer)
                    new = phase(image, left=left, side=side, tile=tile, action=action, timer=timer)
                    pipe = tile in (0x10, 0x12, 0x14)
                    assert old['phase'] == 1 and old['latch'] == side, old
                    assert (new['phase'], new['latch']) == ((1, side) if pipe else (3, 0)), new
                    assert new['native_x'] == old['native_x'] and new['source_health'] == 5
                    cases.append(dict(previous=old, scoped=new))
    assert Fix.inverse(image) == parent
    return dict(passed=True, paired_phase_cases=len(cases), cases=cases,
        actual_mapper_FarCallCommon=True, pipe_stable_phase_retained=True,
        nonpipe_original_phase_restored=True, source_actions_health_positions_unchanged=True,
        inverse996a_exact=True, Mesen=False,
        scope='Explicit native pipe/brick/stair collision components; root owns actual stage route')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', required=True, type=Path)
    ap.add_argument('--quick', action='store_true')
    args = ap.parse_args()
    parent = Path('build/prince-near-floor-up-1129/candidate.nes').read_bytes()
    assert Fix.H(parent) == Fix.PARENT
    image = Fix.compose(parent)
    if args.quick:
        rows = [phase(v, left=left, tile=tile) for left, tile in ((448, 0x14), (2144, 0x61))
                for v in (parent, image)]
        assert [(r['phase'], r['latch']) for r in rows] == [(1, 1), (1, 1), (1, 1), (3, 0)]
        proof = dict(passed=True, phase_cases=rows, actual_mapper_FarCallCommon=True,
                     inverse996a_exact=Fix.inverse(image) == parent, Mesen=False)
    else:
        proof = check(parent, image)
    proof.update(parent_SHA256=Fix.H(parent), candidate_SHA256=Fix.H(image),
        components=Fix.components(parent)[1], payload_bytes=Fix.Loader.extract(image)[3])
    args.output.mkdir(exist_ok=True)
    (args.output / 'candidate.nes').write_bytes(image)
    (args.output / 'receipt.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps({k:v for k,v in proof.items() if k != 'cases'}), flush=True)


if __name__ == '__main__':
    main()
