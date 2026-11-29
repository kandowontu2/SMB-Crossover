"""Use a real exposed54 bank for the original action9 falling alignment.

Original source may query a donor row below the screen and publish Surface299.
Only actual hand-level ground with air outside and above may supply its true
roof before original C40B row arithmetic. Reuse the superseded private sweep.
"""
from functools import lru_cache
from pathlib import Path
import prince_supported_recovery_reach_1129 as Recovery
import compose_prince_used_ledge_grab_1126 as Grab

Motion,Loader,H=Recovery.Motion,Recovery.Loader,Recovery.H
Geometry=Motion.Geometry
PARENT=Recovery.CANDIDATE
CANDIDATE='069ad4c8d62a5bfde68502ff73f0cee21a8eedefca9b40c8ccf1128e62263e77'
HELPER,HOOK,ORIGIN,LIMIT=0xA67A,0xC41D,0xADBC,0xAE4C
OLD=bytes.fromhex('20ffc4')
NEW=bytes.fromhex('207aa6')
LAYOUT_FIELDS=dict(ColumnAddress=0xA4C8,ReadTile=0xA4FB,CapColumn=0xA532,CapPage=0xA533,CapRow=0xA534)
RETIRED=bytes.fromhex(
    '08488a489848a5dc2903c901f007c902f0034c8daea5a4c901f0034c8daea50fc908f0034c8daeadcfc6d0034c8dae'
    'ad18c6c902d0034c8daec906d0034c8daead16c6c90ad0034c8daec918d0034c8daec91cd0034c8daec94a90034c8dae'
    'a57548a55c48a9998d6c01a9a68d6d01a903205a0138e910c906b05045dc2901f04aa5dc2903c901f010a5751869108575'
    'a55c6900855c4c5daea575d002c65cc675a5dc29038d8dc06868a5751869088d0fc6a55c69008d10c6a57538eda7c08d0107'
    '0a0a0a0a85464c8dae68855c68857568a868aa6828a57538ed1f078d5a07ad0fc638ed1f0760')
SOURCE='''GroundBankAlign:
 lda $c4b1
 jsr $c4ff
 lda $c616
 eor #9
 ora $c085
 bne OriginalPrefix
 lda $c084
 cmp #56
 bcc OriginalPrefix
 sec
 sbc #24
 and #$f0
 sbc #32
 sta CapRow
 ldx #0
 lda $c615
 beq LeftHand
 cmp #255
 bne OriginalPrefix
 lda #14
 bne HandOffset
LeftHand:
 dex
 lda #$ef
HandOffset:
 ; The >=56 hand-row guard retained C1 through SBC24/SBC32.
 adc $c60f
 and #$f0
 sta CapColumn
 txa
 adc $c610
 sta CapPage
 jsr ColumnAddress
 ldy CapRow
 jsr ReadTile
 cmp #$54
 bne OriginalPrefix
 tya
 sec
 sbc #16
 bcc OriginalPrefix
 tay
 jsr ReadTile
 bne OriginalPrefix
 lda #15
 ldx #0
 ldy $c615
 beq OutsideOffset
 lda #$ef
 dex
OutsideOffset:
 ; The accepted above-row SBC16 retained C1 through ReadTile.
 adc CapColumn
 sta CapColumn
 txa
 adc CapPage
 sta CapPage
 jsr ColumnAddress
 ldy CapRow
 jsr ReadTile
 bne OriginalPrefix
 lda CapRow
 clc
 adc #32
 sta $c07f
 lda #0
 sta $c080
OriginalPrefix:
 rts
'''


@lru_cache(maxsize=2)
def reference(parent):
    assert H(parent)==PARENT
    return Recovery.context(Recovery.inverse(parent))[0]


@lru_cache(maxsize=8)
def worker(ref=None,peer_entry=None):
    fields=dict(LAYOUT_FIELDS)
    gateway=bytes.fromhex('a9bc8d6c01a9ad8d6d01a9014c5a01')
    if ref is not None:
        _,labels,_,bundle,_,_=Grab.worker(ref)
        actual={n:labels[n]for n in('ColumnAddress','ReadTile','CapColumn')}
        actual.update(CapPage=labels['CapColumn']+1,CapRow=labels['CapColumn']+2)
        assert actual==fields
        assert Loader.Pipe.Cold.Lift.gateway(ORIGIN,bundle)==gateway
    source=SOURCE
    if peer_entry is not None:
        fields['PeerEntry']=peer_entry
        source=source.replace('OriginalPrefix:\n rts','OriginalPrefix:\n jmp PeerEntry')
    code,emitted=Loader.Pipe.Cold.Lift.assemble(source,fields,ORIGIN)
    assert ORIGIN+len(code)<=LIMIT,(len(code),hex(LIMIT-ORIGIN))
    assert len(gateway)==15
    return code,emitted,gateway,fields


def retirement(parent,ref):
    parts=Loader.extract(parent)[0]
    old,labels,_=Geometry.sweep_worker(ref,ORIGIN)
    assert old==RETIRED
    assert labels['ExportPipeSweep']==ORIGIN and len(old)==0xAEA4-ORIGIN
    assert parts[3][ORIGIN-0xA000:0xAEA4-0xA000]==old
    state=parts[2];at=0xC3CF-0xC0B0
    target=state[at+1]+256*state[at+6]
    assert target==0xAEA4
    for needle in (bytes((0x20,ORIGIN&255,ORIGIN>>8)),bytes((0x4C,ORIGIN&255,ORIGIN>>8))):
        assert needle not in parts[3],needle.hex()
    for index,data in enumerate(parts):
        needle=bytes((0xA9,ORIGIN&255,0x8D,0x6C,1,0xA9,ORIGIN>>8))
        assert needle not in data,(index,needle.hex())
    return old,dict(superseded_origin=ORIGIN,superseded_end=0xAEA4,superseded_bytes=len(old),
        superseded_SHA256=H(old),actual_export_gateway=0xC3CF,actual_motion_target=target,
        absolute_or_farcall_entry_references=0)


def components(raw,base_parts=None,reverse=False,reference83=None,peer_entry=None):
    ref=reference83
    code,labels,gateway,fields=worker(ref,peer_entry)
    core,metadata,state,private=Loader.extract(raw)[0]if base_parts is None else base_parts
    if ref is not None:assert Geometry.sweep_worker(ref,ORIGIN)[0]==RETIRED
    original=RETIRED[:len(code)]
    a,b,c=HELPER-0xA000,HOOK-0xC0B0,ORIGIN-0xA000
    old_gate=bytes((0xEA,))*len(gateway)
    pairs=((core,a,old_gate,gateway),(state,b,OLD,NEW),(private,c,original,code))
    changed=[]
    for blob,at,before,after in pairs:
        if reverse:before,after=after,before
        assert blob[at:at+len(before)]==before,(hex(at),len(before))
        changed.append(blob[:at]+after+blob[at+len(before):])
    return (changed[0],metadata,changed[1],changed[2]),dict(origin=ORIGIN,end=ORIGIN+len(code),
        worker_bytes=len(code),worker_SHA256=H(code),source_SHA256=H(SOURCE.encode()),
        hook=HOOK,hook_before=OLD.hex(),hook_after=NEW.hex(),gateway=HELPER,
        gateway_before=old_gate.hex(),gateway_after=gateway.hex(),scratch=fields,
        scratch_scope='Existing CapColumn/CapPage/CapRow, synchronous action9 only; no new allocation',
        guard='action9, 8bit physical hand row, facing0/255, actual54 inside, exactair outside+above',
        preserved_original_C40E_row_arithmetic=True,no_action_pose_health_or_source_clock_writes_added=True,Mesen=False)


def compose(parent):
    assert H(parent)==PARENT
    ref=reference(parent);retirement(parent,ref)
    image=Loader.repack(parent,components(parent,reference83=ref)[0],Loader.extract(parent)[1])
    if CANDIDATE:assert H(image)==CANDIDATE
    return image


def inverse(image,reference83=None):
    ref=reference83
    restored=Loader.repack(image,components(image,reverse=True,reference83=ref)[0],Loader.extract(image)[1])
    assert H(restored)==PARENT
    if ref is None:ref=reference(restored)
    assert components(restored,reference83=ref)[0]==Loader.extract(image)[0]
    return restored


def static_extents(image):
    core,_,state,private=Loader.extract(image)[0]
    return (*Recovery.static_extents(image),(3,HELPER-0xA000,core[HELPER-0xA000:HELPER-0xA000+15]),
        (2,HOOK-0xC000,state[HOOK-0xC0B0:HOOK-0xC0B0+3]),
        (1,ORIGIN-0xA000,private[ORIGIN-0xA000:LIMIT-0xA000]))


def fixture(ref,parts,*,side=1,edge=1424,top=208,action=9,foot=237,source_high=0,
            tile=0x54,roof=False,continuous=False,empty=False,facing=None,normal=False):
    N,mem=Geometry._model(ref,parts,layout='empty')
    x=edge-15 if side==1 else edge-1
    sx=edge-7 if side==1 else edge+7
    sy=max(0,foot-82)
    native_y=foot-32
    scroll=max(0,x-116)
    N.put(mem,Player_X_Position=x&255,Player_PageLoc=x>>8,Player_Y_Position=native_y,
        Player_Y_HighPos=1,Player_State=2,PlayerFacingDir=side,Player_MovingDir=side,
        SavedJoypad1Bits=9 if side==1 else 10,ScreenLeft_X_Pos=scroll&255,ScreenLeft_PageLoc=scroll>>8)
    mem[0x300:0x4A0]=bytes(416)
    def block(xx,yy):return 0x300+((xx//256)&1)*208+((yy-32)//16)*16+((xx//16)&15)
    for xx in range(edge-64,edge+64,16):
        solid=(xx>=edge)if side==1 else(xx<edge)
        if continuous:solid=True
        if solid and not empty:
            for yy in range(top,240,16):mem[block(xx,yy)]=tile
            if roof:mem[block(xx,top-16)]=0x54
    for at,value in {0x611:sy,0x615:(255 if side==1 else 0)if facing is None else facing,
                    0x616:action,0x617:105,0x618:2,0x7A:9,0x7C:2,0x81:2,0x82:0,0x83:1,
                    0x88:5,0x89:77,0x8A:0,0x8B:sy,0x4B1:29}.items():mem.ram[2][at]=value
    mem.ram[2][0x60F:0x611]=sx.to_bytes(2,'little')
    mem.ram[2][0x78:0x7A]=(edge-15).to_bytes(2,'little')
    mem.ram[2][0x7F:0x81]=(299).to_bytes(2,'little')
    mem.ram[2][0x84:0x88]=bytes((foot,source_high,223,0))
    def call(pc,a=25,xx=63,yy=25):
        c=N.NesMPU(memory=mem,pc=pc);c.a,c.x,c.y,c.p,c.sp=a,xx,yy,0x61,224
        c.stPushWord(0x5AFF);calls=[]
        for count in range(25000):
            if c.pc==0x5B00:break
            if c.pc in (HELPER,ORIGIN,0xC4FF,0xC427):calls.append([hex(c.pc),mem.rawtags[1]])
            assert mem[c.pc],(hex(c.pc),mem.rawtags)
            c.step()
        else:raise AssertionError(('Bank source align CPU bound',hex(c.pc)))
        assert c.sp==224 and mem.rawtags[1]==3 and mem.rawtags[2]==2
        return (c.a,c.x,c.y,c.p,c.sp),calls,count
    regs,calls,count=call(0xC40B if normal else 0xC40E)
    aligned=dict(source_x=int.from_bytes(mem.ram[2][0x60F:0x611],'little'),source_y=mem.ram[2][0x611],
        surface=int.from_bytes(mem.ram[2][0x7F:0x81],'little'),row=mem.ram[2][0x7C],surface_row=mem.ram[2][0x81],
        align_x=mem.ram[2][0xA1],align_y=mem.ram[2][0xA2])
    call(0xC383)
    return dict(side=side,edge=edge,top=top,action=action,foot=foot,source_high=source_high,
        tile=tile,roof=roof,continuous=continuous,empty=empty,facing=facing,normal=normal,
        aligned=aligned,regs=regs,calls=calls,instructions=count,
        native_x=N.get(mem,'Player_X_Position')+256*N.get(mem,'Player_PageLoc'),
        native_y=N.get(mem,'Player_Y_Position'),native_y_high=N.get(mem,'Player_Y_HighPos'),
        exported_foot=int.from_bytes(mem.ram[2][0x84:0x86],'little'),
        action_after=mem.ram[2][0x616],pose_after=mem.ram[2][0x617],mode_after=mem.ram[2][0x618],
        render_cache_bank3=list(mem.ram[3][0x1CFE:0x1D02]))


def check(parent,image,ref=None):
    ref=reference(parent)if ref is None else ref
    old,new=Loader.extract(parent)[0],Loader.extract(image)[0]
    admitted=[];preserved=[]
    for edge in(1424,1536,256,512):
        for side in(1,2):
            for normal in(False,True):
                a=fixture(ref,old,edge=edge,side=side,normal=normal)
                b=fixture(ref,new,edge=edge,side=side,normal=normal)
                assert a['aligned']['surface']==299 and b['aligned']['surface']==208,(a,b)
                assert a['aligned']['source_y']-b['aligned']['source_y']==91,(a,b)
                assert (a['native_y_high'],b['native_y_high'])==(2,1),(a,b)
                assert b['native_y']in(177,178)and b['exported_foot']in(209,210),b
                assert a['aligned']['source_x']==b['aligned']['source_x']and a['regs']==b['regs'],(a,b)
                assert (b['action_after'],b['pose_after'],b['mode_after'])==(9,105,2),b
                admitted.append(dict(old=a,new=b))
    for side in(1,2):
        for options in(dict(tile=0x51),dict(tile=0x12),dict(tile=0x14),dict(roof=True),
                       dict(continuous=True),dict(empty=True),dict(action=21),dict(action=10),
                       dict(action=24),dict(action=28),dict(action=4),dict(source_high=1),
                       dict(foot=48),dict(facing=1),dict(top=224)):
            a=fixture(ref,old,side=side,**options);b=fixture(ref,new,side=side,**options)
            assert {k:v for k,v in a.items()if k not in('instructions','calls')}=={k:v for k,v in b.items()if k not in('instructions','calls')},(a,b)
            preserved.append(b)
    assert old[1]==new[1]and len(old[3])==len(new[3])
    assert components(image,reverse=True,reference83=ref)[0]==old
    assert inverse(image,ref)==parent
    return dict(passed=True,actual_custom_or_standard_alignment_cases=len(admitted),
        protected_or_no_real_bank_cases=len(preserved),admitted=admitted,preserved=preserved,
        actual_mapper_original_Cell_alignment_and_final_export=True,
        root_observation='5b31 takeoff1300; a9/m2 custom25/63, raw1409,index29,row2,surface299,source1417/155,foot237',
        inverse5b31_exact=True,Mesen=False)


if __name__=='__main__':
    import argparse,json
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    parent=Path('build/prince-supported-recovery-reach-1129/candidate.nes').read_bytes();assert H(parent)==PARENT
    ref=reference(parent);image=compose(parent);proof=check(parent,image,ref)
    proof.update(parent_SHA256=H(parent),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        worker=components(parent,reference83=ref)[1],retirement=retirement(parent,ref)[1],
        payload_bytes=Loader.extract(image)[3],installed=False)
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps({k:v for k,v in proof.items()if k not in('admitted','preserved')}),flush=True)
