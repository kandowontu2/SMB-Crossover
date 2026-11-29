"""Prove the old native floor before sweeping a newly exported pipe crossing.

The endpoint may already be inside the shaft when the late export hook runs.
Only the floor guard temporarily reads the saved previous native X; the real
native sweep still receives both the original start and the exported endpoint.
Bank-return repair and the existing hold/pipe parity rules remain intact.
"""

import argparse
import json
from pathlib import Path

import compose_prince_export_bank_return_1129 as Bank
import compose_prince_grounded_contact_1129 as Grounded
import prince_private_first_1129 as Loader

H, PARENT = Bank.H, Bank.PARENT
CANDIDATE = '9af925121e71dc95b41216f62416cc4f8510b99397f20b13040a5e10f6838593'

SOURCE = '''PreviousFloor:
 lda Player_X_Position
 pha
 lda Player_PageLoc
 pha
 lda $c0a7
 sta Player_X_Position
 lda $c0a8
 sta Player_PageLoc
 jsr GroundedFloor
 pla
 sta Player_PageLoc
 pla
 sta Player_X_Position
 rts
'''


def worker(reference83, origin):
    _, _, _, info = Grounded.workers(reference83)
    bundle = dict(Loader.Pipe.Cold.W.Symbols.bundle(), raw=reference83)
    fields = {name: Loader.Pipe.Cold.W.address(bundle, name) for name in ('Player_X_Position', 'Player_PageLoc')}
    fields['GroundedFloor'] = info['stable']['GroundedFloor']
    code, labels = Loader.Pipe.Cold.Lift.assemble(SOURCE, fields, origin)
    return code, labels, fields


def components(raw, reference83, reverse=False):
    core, metadata, state, private = Loader.extract(raw)[0]
    _, _, _, info = Grounded.workers(reference83)
    old = bytes((0x20, info['stable']['GroundedFloor'] & 255, info['stable']['GroundedFloor'] >> 8))
    start = info['sweep']['ExportPipeSweep'] - 0xA000
    limit = start + info['sweep_bytes']
    if reverse:
        origin = 0xA000 + len(private) - len(worker(reference83, 0xA000)[0])
    else:
        origin = 0xA000 + len(private)
    code, labels, _ = worker(reference83, origin)
    new = bytes((0x20, labels['PreviousFloor'] & 255, labels['PreviousFloor'] >> 8))
    before, after = (new, old) if reverse else (old, new)
    positions = [i for i in range(start, limit-2) if private[i:i+3] == before]
    assert len(positions) == 1, positions
    at = positions[0]
    changed = private[:at] + after + private[at+3:]
    if reverse:
        assert changed[-len(code):] == code
        changed = changed[:-len(code)]
    else:
        changed += code
    return (core, metadata, state, changed), dict(floor_guard_call=hex(0xA000+at),
        helper=hex(origin), helper_bytes=len(code), saved_X='RAM2:C0A7/A8 from actual C386 export prefix',
        unchanged_sweep=True, unchanged_bank_return=True, no_source_Y_or_action_writes=True)


def repair(raw, reference83, reverse=False):
    parts, _ = components(raw, reference83, reverse)
    return Loader.repack(raw, parts, Loader.extract(raw)[1])


def compose(parent):
    assert H(parent) == PARENT
    image = repair(Bank.compose(parent), parent)
    if CANDIDATE:
        assert H(image) == CANDIDATE
    return image


def inverse(image):
    # Decode the fixed26B wrapper to restore its original JSR, then let the
    # pinned bank-return inverse recover83. No installed-ROM dependency.
    core, metadata, state, private = Loader.extract(image)[0]
    helper = private[-26:]
    assert helper[:17] == bytes.fromhex('a57548a55c48ada7c08575ada8c0855c20')
    assert helper[19:] == bytes.fromhex('68855c68857560')
    origin = 0xA000+len(private)-26
    call = bytes((0x20, origin & 255, origin >> 8))
    positions = [i for i in range(len(private)-28) if private[i:i+3] == call]
    assert len(positions)==1
    at=positions[0]
    restored_private = private[:at]+helper[16:19]+private[at+3:-26]
    restored = Loader.repack(image, (core,metadata,state,restored_private),Loader.extract(image)[1])
    assert H(restored) == Bank.CANDIDATE
    parent = Bank.inverse(restored)
    assert repair(restored,parent)==image
    return parent


def static_extents(raw):
    return Bank.static_extents(raw)


def fixture(raw, reference83, before, after, side, *, left=912, top=144, layout='pipe', action=1):
    import check_hogan_current_bounded_v1 as N
    from check_ff_stdout_controller_source_1110 import W
    core, metadata, state, private = Loader.extract(raw)[0]
    bundle = dict(W.Symbols.bundle(), raw=raw)
    mem = N.Bus(bundle)
    mem.ram[3][:len(core)] = core
    mem.ram[2][0x800:0x800+len(metadata)] = metadata
    mem.ram[2][0xB0:0xB0+len(state)] = state
    mem.ram[1][:len(private)] = private
    mem.raw_page(1, 3);mem.raw_page(2, 2)
    scroll = max(0, before-120)
    N.put(mem, CurrentBank=3, CurrentBankC=2, SavedJoypad1Bits=side,
        Player_X_Position=before & 255, Player_PageLoc=before >> 8,
        Player_Y_Position=176, Player_Y_HighPos=1, GameEngineSubroutine=8,
        ScreenLeft_X_Pos=scroll & 255, ScreenLeft_PageLoc=scroll >> 8,
        CurrentOAMOffset=0, GuestOamRotationActive=1, RgOamRotation=0, FrameCounter=16)
    mem.ram[2][0x60F:0x611] = (after+8).to_bytes(2, 'little')
    for at, value in {0x611:128, 0x615:255 if side!=2 else 0, 0x616:action, 0x617:6,
        0x618:1, 0x88:3, 0x89:77, 0x8A:0, 0x8B:128, 0xA9:16, 0xAA:1, 0x6CF:5}.items():
        mem.ram[2][at] = value
    for page in range(2):
        for row in range(13):
            for col in range(16):
                wx, wy = page*256+col*16, row*16+32
                tile = 0x54 if wy>=208 else 0
                if (wx-left)%512 < 32 and top<=wy<208:
                    tile = (0x12 if wx==left%512 else 0x13) if wy==top else (0x14 if wx==left%512 else 0x15)
                    if layout == 'empty':tile=0
                    if layout == 'brick':tile=0x51
                mem[0x300+page*208+row*16+col]=tile
    _, _, _, info = Grounded.workers(reference83)
    floor_pc = info['stable']['GroundedFloor']
    sweep_pc = 0xDFDB
    trace = []
    cpu = N.NesMPU(memory=mem, pc=0xC383)
    cpu.sp, cpu.p = 224, 0x31;cpu.stPushWord(0x5AFF)
    for _ in range(30000):
        if cpu.pc == 0x5B00:break
        if (cpu.pc == floor_pc and mem.rawtags[1] == 1) or (cpu.pc == sweep_pc and mem.rawtags[2] == 2):
            trace.append(dict(pc=hex(cpu.pc),native_x=mem[0x75]+256*mem[0x5C],
                previous_x=int.from_bytes(mem.ram[2][0xA7:0xA9], 'little'),
                source_x=int.from_bytes(mem.ram[2][0x60F:0x611], 'little')))
        assert mem[cpu.pc], (hex(cpu.pc), mem.rawtags)
        cpu.step()
    else:raise AssertionError(('Full export crossing CPU bound', hex(cpu.pc)))
    assert cpu.sp==224 and mem.rawtags[1]==3 and mem.rawtags[2]==2
    native = mem[0x75]+256*mem[0x5C]
    sx = int.from_bytes(mem.ram[2][0x60F:0x611], 'little')
    expected_cache = (sx-scroll).to_bytes(2, 'little')+bytes((205,1))
    assert bytes(mem.ram[3][0x1CFE:0x1D02])==expected_cache
    return dict(before=before,exported=after,side=side,layout=layout,action=action,
        native=native,source_x=sx,hold=mem.ram[2][0x8D],real_calls=trace,
        RAM3_render_cache=list(expected_cache),previous_x=int.from_bytes(mem.ram[2][0xA7:0xA9],'little'))


def check(parent, old, new):
    cases=[]
    for left,top in ((448,176),(608,160),(736,144),(912,144)):
        for side,before,after,expected in ((1,left-18,left-2,left-15),(2,left+50,left+28,left+31)):
            a=fixture(old,parent,before,after,side,left=left,top=top)
            b=fixture(new,parent,before,after,side,left=left,top=top)
            assert b['native']==expected and b['source_x']==expected+8 and b['hold']==side,(a,b)
            assert b['real_calls'][0]['native_x']==before and any(r['pc']=='0xdfdb' for r in b['real_calls'])
            assert b['previous_x']==before
            if side==1:assert a['native']==after and not any(r['pc']=='0xdfdb' for r in a['real_calls'])
            cases.append(dict(old=a,repaired=b))
    controls=[]
    for pad in (0,2,8,128):
        q=fixture(new,parent,894,910,pad)
        assert q['native']==910 and q['source_x']==918 and q['hold']==0,q
        controls.append(q)
    for layout in ('empty','brick'):
        q=fixture(new,parent,894,910,1,layout=layout)
        assert q['native']==910 and q['source_x']==918 and q['hold']==0,q
        controls.append(q)
    for action in (7,17,20,49):
        q=fixture(new,parent,894,910,1,action=action)
        assert q['native']==910 and q['source_x']==918 and q['hold']==0,q
        controls.append(q)
    assert repair(new,parent,True)==old
    assert inverse(new)==parent
    return dict(passed=True,actual_export_entry='C383 (includes previous-X capture C386)',
        actual_FarCallCommon_and_native_sweep=True,paired_pipe_approaches=len(cases),
        release_reverse_nonpipe_air_controls=len(controls),cases=cases,controls=controls,
        inverse_exact=True,Mesen=False,outputs=2)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    parent=Grounded.recover_installed(Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes())
    old=Bank.compose(parent);new=repair(old,parent)
    assert H(new)==CANDIDATE
    proof=check(parent,old,new)
    proof.update(parent_SHA256=H(parent),bank_return_SHA256=H(old),candidate_SHA256=H(new),
        source_SHA256=H(Path(__file__).read_bytes()),worker=components(old,parent)[1],
        payload_bytes=Loader.extract(new)[3],installed=False)
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(new)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps({k:v for k,v in proof.items() if k not in ('cases','controls')}),flush=True)
