"""Return from the private export sweep before publishing RAM3 render caches.

The frozen grounded recipe remains reproducible. This narrowly scoped follow-on
changes its export gateway to a returning call and the private worker's tail
to RTS. The genuine FarCallCommon restores RAM3 before C3DF writes BCFE/BD00.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import compose_prince_grounded_contact_1129 as Grounded
import prince_private_first_1129 as Loader
import compose_prince_export_pipe_sweep_1129 as Sweep


H, PARENT = Grounded.H, Grounded.PARENT
CANDIDATE = 'd17c9d1fc60e9a5160b435c40932226d0e4b9ca14596fb9427cc3a5b64dca888'


def components(raw, reference83, reverse=False):
    chunks, _, _, _ = Loader.extract(raw)
    core, metadata, state, private = chunks
    assert H(reference83) == PARENT
    extra, _, gateway, labels = Grounded.workers(reference83)
    start = labels['sweep']['ExportPipeSweep'] - 0xA000
    tail = start + labels['sweep_bytes'] - 3
    assert extra[-3:] == bytes.fromhex('4cdfc3')
    before_gate = gateway
    after_gate = gateway[:12] + bytes((0x20,)) + gateway[13:]
    assert len(before_gate) == len(after_gate) == 16 and before_gate[12] == 0x4C
    before_tail, after_tail = bytes.fromhex('4cdfc3'), bytes.fromhex('60eaea')
    if reverse:
        before_gate, after_gate = after_gate, before_gate
        before_tail, after_tail = after_tail, before_tail
    at = Sweep.HOOK - 0xC0B0
    assert state[at:at+16] == before_gate
    assert private[tail:tail+3] == before_tail
    state = state[:at] + after_gate + state[at+16:]
    private = private[:tail] + after_tail + private[tail+3:]
    return (core, metadata, state, private), dict(
        gateway=hex(Sweep.HOOK), private_tail=hex(0xA000+tail),
        gateway_before=before_gate.hex(), gateway_after=after_gate.hex(),
        tail_before=before_tail.hex(), tail_after=after_tail.hex(),
        unchanged_core=True, unchanged_metadata=True, unchanged_extents=True,
        reason='Restore RAM3 through actual FarCallCommon before C3DF publishes BCFE..BD01')


def repair(raw, reference83, reverse=False):
    chunks, _ = components(raw, reference83, reverse)
    _, rows, _, _ = Loader.extract(raw)
    return Loader.repack(raw, chunks, rows)


def compose(parent):
    assert H(parent) == PARENT
    raw = repair(Grounded.compose(parent), parent)
    if CANDIDATE:
        assert H(raw) == CANDIDATE
    return raw


def inverse(raw):
    # Normalize the two byte-local edits before invoking the frozen inverse.
    chunks, rows, _, _ = Loader.extract(raw)
    core, metadata, state, private = chunks
    at = Sweep.HOOK - 0xC0B0
    assert state[at+12] == 0x20
    restored_state = state[:at+12] + bytes((0x4C,)) + state[at+13:]
    assert private[-3:] == bytes.fromhex('60eaea')
    restored = Loader.repack(raw, (core, metadata, restored_state,
        private[:-3] + bytes.fromhex('4cdfc3')), rows)
    assert H(restored) == Grounded.CANDIDATE
    return Grounded.inverse(restored)


def static_extents(raw):
    return Grounded.static_extents(raw)


def cpu_case(raw, x, scroll, pose=15):
    """Actual mapper, FarCallCommon, export tail, Prince draw and OAM emitter.

    Explicit geometry is a source component fixture, not a played route. Native
    RAM writes and source CPU instructions are real; no video cadence claim.
    """
    import check_hogan_current_bounded_v1 as N
    from check_ff_stdout_controller_source_1110 import W
    chunks, _, _, _ = Loader.extract(raw)
    core, metadata, state, private = chunks
    bundle = dict(W.Symbols.bundle(), raw=raw)
    mem = N.Bus(bundle)
    mem.ram[3][:len(core)] = core
    mem.ram[2][0x800:0x800+len(metadata)] = metadata
    mem.ram[2][0xB0:0xB0+len(state)] = state
    mem.ram[1][:len(private)] = private
    mem.raw_page(1, 3)
    mem.raw_page(2, 2)
    N.put(mem, CurrentBank=3, CurrentBankC=2, SavedJoypad1Bits=0,
        Player_X_Position=x & 255, Player_PageLoc=x >> 8,
        ScreenLeft_X_Pos=scroll & 255, ScreenLeft_PageLoc=scroll >> 8,
        CurrentOAMOffset=0, GuestOamRotationActive=1, RgOamRotation=0)
    mem.ram[2][0x60F:0x611] = (x+8).to_bytes(2, 'little')
    mem.ram[2][0x611] = 128
    mem.ram[2][0x615] = 255
    mem.ram[2][0x617] = pose
    mem.ram[2][0x89] = 77
    mem.ram[2][0x8A] = 0
    mem.ram[3][0x1CFE:0x1D02] = bytes(4)
    mem.ram[1][0x1CFE:0x1D02] = bytes((0xAA, 0xBB, 0xCC, 0xDD))
    def call(pc, limit=30000, observe=None):
        cpu = N.NesMPU(memory=mem, pc=pc)
        cpu.sp, cpu.p = 224, 0x31
        cpu.stPushWord(0x5AFF)
        for _ in range(limit):
            if cpu.pc == 0x5B00:
                assert cpu.sp == 224
                return
            if observe:
                observe(cpu)
            assert mem[cpu.pc], (hex(cpu.pc), mem.rawtags)
            cpu.step()
        raise AssertionError(('Actual export/draw call bound', hex(cpu.pc), mem.rawtags))
    call(Sweep.HOOK)
    ram3 = bytes(mem.ram[3][0x1CFE:0x1D02])
    ram1 = bytes(mem.ram[1][0x1CFE:0x1D02])
    signature = bytes.fromhex('08488a489848a200b50348e8e008')
    draw_at = core.find(signature)
    assert draw_at >= 0 and core.find(signature, draw_at+1) < 0
    mem[0x200:0x300] = [248, 0, 0, 0]*64
    renderer = W.address(bundle, 'MetaspriteRenderLoop')
    renderer_tag = ((W.location(bundle, 'MetaspriteRenderLoop')-16)//8192)|128
    emissions = []
    def observed(cpu):
        if cpu.pc == renderer and mem.rawtags[1] == renderer_tag:
            if mem[3]+256*mem[4] == 0xC200:
                emissions.append(dict(R0_R7=list(mem[3:11]),
                    count=mem[0xC200], A_bank=mem.rawtags[1], C_bank=mem.rawtags[2]))
    call(0xA000+draw_at, observe=observed)
    assert len(emissions) == 1, emissions
    cells = [[i//4, *mem[0x200+i:0x204+i]] for i in range(0, 256, 4) if mem[0x200+i] < 240]
    expected = (x+8-scroll).to_bytes(2, 'little', signed=True) + bytes((205, 1))
    return dict(x=x, scroll=scroll, pose=pose, expected_cache=list(expected),
        RAM3_cache=list(ram3), RAM1_cache=list(ram1),
        cache_correct=ram3 == expected, native_emitter=emissions[0],
        visible_native_OAM_cells=len(cells), native_OAM=cells,
        final_A_bank=mem.rawtags[1], final_C_bank=mem.rawtags[2], Mesen=False)


def check(parent, frozen, repaired):
    rows = []
    for x, scroll, pose in ((894, 800, 15), (897, 800, 6), (943, 800, 15), (433, 320, 13)):
        old = cpu_case(frozen, x, scroll, pose)
        new = cpu_case(repaired, x, scroll, pose)
        assert old['RAM3_cache'] == [0, 0, 0, 0] and old['RAM1_cache'] == old['expected_cache']
        assert old['visible_native_OAM_cells'] == 0
        assert new['cache_correct'] and new['RAM1_cache'] == [0xAA, 0xBB, 0xCC, 0xDD]
        assert new['visible_native_OAM_cells'] > 0
        assert new['final_A_bank'] == 3 and new['final_C_bank'] == 2
        rows.append(dict(old=old, repaired=new))
    assert inverse(repaired) == parent
    assert repair(repaired, parent, True) == frozen
    return dict(passed=True, source_CPU_cases=len(rows)*2,
        actual_FarCallCommon=True, actual_bank_switches=True, actual_native_Prince_draw=True,
        old_cache_written_into_RAM1=True, repaired_cache_written_into_RAM3=True,
        inverse_exact=True, rows=rows, outputs=2, Mesen=False,
        scope='Seeded source CPU export/draw components; native video and route validation remain separate')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    installed = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    parent = Grounded.recover_installed(installed)
    frozen = Grounded.compose(parent)
    repaired = repair(frozen, parent)
    assert H(repaired) == CANDIDATE
    proof = check(parent, frozen, repaired)
    _, changes = components(frozen, parent)
    proof.update(parent_SHA256=H(parent), frozen_SHA256=H(frozen), candidate_SHA256=H(repaired),
        edits=changes, source_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
        installed=False, candidate_bytes=len(repaired), payload_bytes=Loader.extract(repaired)[3])
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(repaired)
    (args.output/'receipt.json').write_text(json.dumps(proof, indent=2)+'\n')
    print(json.dumps({k:v for k,v in proof.items() if k!='rows'}), flush=True)
