"""Test the standing reach together with early pipe contact and cap landing."""

import argparse
import json
from pathlib import Path

import compose_prince_first_contact_up_1129 as Reach
import compose_prince_swept_cap_1129 as Cap

Loader = Reach.Loader
H = Loader.H
PARENT = Cap.Ground.PARENT
CANDIDATE = '7b8dcb58caf35253841fe93ab7fce4cb1cbd6191d3f810c0ec9dc036ba6310a3'


def compose(parent):
    assert H(parent) == PARENT
    base = Cap.compose(parent)
    (core, metadata, state, private), rows, _, _ = Loader.extract(base)
    controls = Reach.Up.Grab.worker(parent)[4] - 0xA000
    original = private[controls:controls + len(Reach.PREFIX)]
    assert original[0] == 0x4C and original[3:] == bytes(2)
    cap_entry = int.from_bytes(original[1:3], 'little')
    origin = 0xA000 + len(private)
    code, _, _, _ = Reach.worker(parent, origin, cap_entry + len(Reach.PREFIX))
    gate = bytes((0x4C, origin & 255, origin >> 8, 0xEA, 0xEA))
    updated = private[:controls] + gate + private[controls + len(gate):] + code
    image = Loader.repack(base, (core, metadata, state, updated), rows)
    if CANDIDATE:
        assert H(image) == CANDIDATE
    return image


def inverse(image):
    if CANDIDATE:
        assert H(image) == CANDIDATE
    parts, rows, _, _ = Loader.extract(image)
    core, metadata, state, private = parts
    controls = 0xA535
    at = controls - 0xA000
    gate = private[at:at+len(Reach.PREFIX)]
    assert gate[0] == 0x4C and gate[3:] == bytes((0xEA, 0xEA))
    origin = int.from_bytes(gate[1:3], 'little')
    assert private[-4] == 0x4C and private[-1] == 0
    cap_entry = int.from_bytes(private[-3:-1], 'little') - len(Reach.PREFIX)
    assert 0xA000 <= cap_entry < origin < 0xA000 + len(private)
    old = bytes((0x4C, cap_entry & 255, cap_entry >> 8, 0, 0))
    restored = private[:origin-0xA000]
    restored = restored[:at]+old+restored[at+len(old):]
    capped = Loader.repack(image, (core, metadata, state, restored), rows)
    parent = Cap.inverse(capped)
    assert H(parent) == PARENT
    code, _, _, actual_controls = Reach.worker(parent, origin, cap_entry+len(Reach.PREFIX))
    assert actual_controls == controls and private[origin-0xA000:] == code
    assert Cap.compose(parent) == capped
    return parent


def static_extents(image):
    return (*Cap.static_extents(image), *Reach.static_extents(image))


def _model(image):
    import check_hogan_current_bounded_v1 as N
    from check_ff_stdout_controller_source_1110 import W
    core, metadata, state, private = Loader.extract(image)[0]
    mem = N.Bus(dict(W.Symbols.bundle(), raw=image))
    mem.ram[3][:len(core)] = core
    mem.ram[2][0x800:0x800+len(metadata)] = metadata
    mem.ram[2][0xB0:0xB0+len(state)] = state
    mem.ram[1][:len(private)] = private
    mem.raw_page(1,1);mem.raw_page(2,2)
    N.put(mem,CurrentBank=1,CurrentBankC=2,SelectedCharacter=38,GameEngineSubroutine=8,
          Player_Y_HighPos=1,FrameCounter=16)
    mem.ram[2][0xA9:0xAB]=bytes((16,1))
    for page in range(2):
        for row in range(13):
            for col in range(16):
                x,y=page*256+col*16,row*16+32
                tile=0x54 if y>=208 else 0
                if (x-912)%512<32 and 144<=y<208:
                    tile=(0x12 if x==912%512 else 0x13) if y==144 else (0x14 if x==912%512 else 0x15)
                mem[0x300+page*208+row*16+col]=tile
    return N,mem


def control_fixture(image, side, *, completed_climb=False):
    N,mem=_model(image)
    x=(899 if side==1 else 941) if completed_climb else (897 if side==1 else 943)
    y=113 if completed_climb else 176
    N.put(mem,Player_X_Position=x&255,Player_PageLoc=x>>8,Player_Y_Position=y,
          SavedJoypad1Bits=0 if completed_climb else 8)
    mem.ram[2][0x60F:0x611]=(x+8).to_bytes(2,'little')
    mem.ram[2][0x611]=128
    mem.ram[2][0x615]=255 if side==1 else 0
    mem.ram[2][0x616:0x619]=bytes((10,15,0) if completed_climb else (1,8,1))
    mem.ram[2][0x84:0x86]=(145 if completed_climb else 208).to_bytes(2,'little')
    mem.ram[2][0x88:0x8C]=bytes((3,77,0,128))
    cpu=N.NesMPU(memory=mem,pc=0xA535)
    cpu.sp,cpu.p=224,0x31;cpu.stPushWord(0x5AFF)
    calls=[]
    for _ in range(40000):
        if completed_climb and cpu.pc==0xA53A and mem.rawtags[1]==1:break
        if not completed_climb and cpu.pc==0xC383 and mem.rawtags[2]==2:break
        if cpu.pc in (0xBD06,0xAAB8) and mem.rawtags[1]==3:
            calls.append(hex(cpu.pc))
        assert mem[cpu.pc],(hex(cpu.pc),mem.rawtags)
        cpu.step()
    else:raise AssertionError(('Combined real controls CPU bound',hex(cpu.pc),mem.rawtags))
    after=mem[0x75]+256*mem[0x5C]
    source=int.from_bytes(mem.ram[2][0x60F:0x611],'little')
    actor=list(mem.ram[2][0x616:0x619])
    if completed_climb:
        assert after==(910 if side==1 else 930) and source==after+8
        assert actor==[10,15,0] and cpu.sp==219 and not calls
    else:
        assert calls==['0xbd06','0xaab8'] and actor[1:]==[15,255] and cpu.sp==222,(calls,actor,cpu.sp)
        assert after==x
    return dict(side=side,kind='completed-cap' if completed_climb else 'standing-reach',
        before=x,after=after,source_x=source,actor=actor,real_calls=calls,
        stack_pointer=cpu.sp,stop=hex(cpu.pc),A_bank=mem.rawtags[1],C_bank=mem.rawtags[2])


def check(parent,image):
    import compose_prince_export_first_crossing_1129 as Cross
    import compose_prince_export_bank_return_1129 as Bank
    crossings=[]
    for left,top in ((448,176),(608,160),(736,144),(912,144)):
        for side,before,after,expected in ((1,left-18,left-2,left-15),(2,left+50,left+28,left+31)):
            q=Cross.fixture(image,parent,before,after,side,left=left,top=top)
            assert q['native']==expected and q['source_x']==expected+8 and q['hold']==side,q
            assert q['real_calls'][0]['native_x']==before and any(r['pc']=='0xdfdb' for r in q['real_calls'])
            crossings.append(q)
    negatives=[]
    for pad in (0,2,8,128):
        negatives.append(Cross.fixture(image,parent,894,910,pad))
    for layout in ('empty','brick'):
        negatives.append(Cross.fixture(image,parent,894,910,1,layout=layout))
    for action in (7,17,20,49):
        negatives.append(Cross.fixture(image,parent,894,910,1,action=action))
    assert all(q['native']==910 and q['source_x']==918 and q['hold']==0 for q in negatives)
    # Rebuild exactcd16 in memory; never use an installed ROM as an implicit
    # baseline, since root can deliver a new nightly during a source check.
    cd16=Reach.Landing.compose(parent)
    renders=[]
    for x,scroll,pose in ((433,320,15),(479,320,13),(897,800,6),(943,800,15)):
        old=Bank.cpu_case(cd16,x,scroll,pose)
        new=Bank.cpu_case(image,x,scroll,pose)
        assert old['native_OAM']==new['native_OAM'] and old['RAM3_cache']==new['RAM3_cache']
        assert new['cache_correct'] and new['visible_native_OAM_cells']>0
        assert new['RAM1_cache']==[170,187,204,221]
        renders.append(dict(x=x,scroll=scroll,pose=pose,cache=new['RAM3_cache'],
            visible_parts=new['visible_native_OAM_cells'],exact_vs_cd16=True))
    proven_reach=Reach.compose(cd16)
    controls=[]
    for cap in (False,True):
        for side in (1,2):
            old=control_fixture(proven_reach,side,completed_climb=cap)
            new=control_fixture(image,side,completed_climb=cap)
            assert old==new,(old,new)
            controls.append(dict(new,exact_vs_proven_ff5585=True))
    assert inverse(image)==parent
    return dict(passed=True,paired_first_crossings=len(crossings),negative_controls=len(negatives),
        paired_real_native_render_cases=len(renders),actual_reach_and_cap_cases=len(controls),
        crossings=crossings,negative_cases=negatives,renders=renders,controls=controls,
        inverse_exact=True,reference83_SHA256=H(parent),render_baseline_cd16_SHA256=H(cd16),
        actual_mapper_FarCall_native_sweep_and_draw=True,Mesen=False,outputs=2,
        scope='Seeded source CPU components; root owns native video and input-only route qualification')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    installed=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    if H(installed)==Reach.CANDIDATE:
        parent=Reach.Landing.inverse(Reach.inverse(installed))
    elif H(installed)==Reach.Landing.CANDIDATE:
        parent=Reach.Landing.inverse(installed)
    else:
        assert H(installed)==PARENT
        parent=installed
    image=compose(parent)
    proof=check(parent,image)
    proof.update(candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        payload_bytes=Loader.extract(image)[3],private_bytes=len(Loader.extract(image)[0][3]),installed=False)
    args.output.mkdir(exist_ok=True)
    candidate=args.output/'candidate.nes'
    if not candidate.exists() or candidate.read_bytes()!=image:
        candidate.write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps({k:v for k,v in proof.items() if k not in ('crossings','negative_cases','renders','controls')}),flush=True)
