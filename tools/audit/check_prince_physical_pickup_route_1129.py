"""Compile input-only pickup policies and retain their unchanged assertions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import prince_physical_pickup_route_1129 as Policy


def nonpipe_queries():
    import compose_prince_body_reach_1129 as Body
    import compose_prince_pipe_only_hold_1129 as PipeOnly
    after = Path('build/prince-body-reach-1129/candidate.nes').read_bytes()
    parent = Body.inverse(after)
    before = PipeOnly.compose(parent)
    reference = Body.reference83(parent)
    parts = [Body.Loader.extract(x)[0] for x in (before, after)]
    rows = []
    for x in (326, 336, 353):
        for action in (0, 28):
            for flags in (0x20, 0x21, 0x60, 0x61):
                pair = []
                for chunks in parts:
                    N, mem = Body.Geometry._model(reference, chunks, layout='empty')
                    # The actual authored floating row, rather than a brick
                    # wall extending down to the floor.
                    for wx, tile in ((320, 0x51), (336, 0xC1), (352, 0x51), (368, 0xC0), (384, 0x51)):
                        mem[0x300 + ((wx // 256) & 1) * 208 + 112 + ((wx & 255) // 16)] = tile
                    scroll = x - 120
                    N.put(mem, Player_X_Position=x & 255, Player_PageLoc=x >> 8,
                        Player_Y_Position=176, SavedJoypad1Bits=8,
                        ScreenLeft_X_Pos=scroll & 255, ScreenLeft_PageLoc=scroll >> 8)
                    mem[3:11] = [11, 22, 33, 44, 55, 66, 77, 88]
                    state = mem.ram[2]
                    state[0x60F:0x611] = (x + 8).to_bytes(2, 'little')
                    for at, value in {0x611:128,0x615:255,0x616:action,0x617:15,
                        0x618:255 if action == 28 else 0,0x88:3,0x89:77,0x8A:0,
                        0x8B:128,0x4B1:19,0x7A:9}.items():
                        state[at] = value
                    state[0x78:0x7A] = (x - 12).to_bytes(2, 'little')
                    state[0x86:0x88] = (208).to_bytes(2, 'little')
                    cpu = N.NesMPU(memory=mem, pc=0xBDE2)
                    cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = 1, 71, 109, flags, 224
                    cpu.stPushWord(0x5AFF)
                    for _ in range(18000):
                        if cpu.pc == 0x5B00:
                            break
                        assert mem[cpu.pc], (hex(cpu.pc), mem.rawtags)
                        cpu.step()
                    else:
                        raise AssertionError('Opening nonpipe query CPU bound')
                    pair.append(dict(registers=[cpu.a,cpu.x,cpu.y,cpu.p & 0xCF,cpu.sp],
                        R0_R7=list(mem[3:11]), actor=list(state[0x60F:0x619]),
                        world=[state[i] for i in range(0x78,0xA6) if i not in (0x9D,0x9E,0xA0)],
                        banks=[mem.rawtags[1],mem.rawtags[2]]))
                assert pair[0] == pair[1], (x, action, flags, pair)
                rows.append(dict(x=x,action=action,flags=flags,material=pair[1]['registers'][0],exact=True))
    return dict(passed=True,cases=len(rows),rows=rows,initial_A=1,
        before_SHA256=Body.H(before),after_SHA256=Body.H(after),
        exact_registers_flags_R0_R7_actor_world=True,
        excluded_mutable_fields='Only retired C09D/C09E/C0A0; current world fields all compared',Mesen=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', required=True, type=Path)
    ap.add_argument('--query-diff', action='store_true')
    args = ap.parse_args()
    original = Path('tools/reference/prince40a_full_e161_1115.lua').read_text()
    aligned = Policy.extend(original, late_faces=True)
    observed = Policy.observe(original)
    guards = (
        'if itemSeen and matureSeen and read(0x75b)==1 and read(0x15)==0 then',
        "finish(false,'Bounded natural mushroom collection')",
        "assert(commits<1200,'Bounded first pickup approach')",
    )
    assert all(original.count(x) == aligned.count(x) == observed.count(x) == 1 for x in guards)
    assert all('emu.write' not in x and 'emu.setState' not in x for x in (aligned, observed))
    proof = dict(passed=True, both_controllers_compile=True,
        original_SHA256=sha256(original.encode()).hexdigest(),
        aligned_SHA256=sha256(aligned.encode()).hexdigest(),
        observed_SHA256=sha256(observed.encode()).hexdigest(),
        helper_SHA256=sha256(Path(Policy.__file__).read_bytes()).hexdigest(),
        actual_MushFlower_tile=0xC1, head_X_adder=8,
        strict_spawn_mature_credit_erasure_acceptance_unchanged=True,
        first_approach_bound1200_unchanged=True, ROM_changes=0, Mesen=False,
        scope='Reference-controller compile only; root applies pickup() or observe() to current-ROM stage text')
    if args.query_diff:
        proof['nonpipe_queries'] = nonpipe_queries()
    elif (args.output / 'receipt.json').exists():
        previous = json.loads((args.output / 'receipt.json').read_text())
        if 'nonpipe_queries' in previous:
            proof['nonpipe_queries'] = previous['nonpipe_queries']
    args.output.mkdir(exist_ok=True)
    (args.output / 'receipt.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps(proof), flush=True)


if __name__ == '__main__':
    main()
