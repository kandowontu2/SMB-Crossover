"""Clip real pipe-crossing motion before drawing, including released brakes.

Follow-on over frozen3027. Native DFDB already derives direction from its full
previous/current interval; use that direction for canonicalization even when
input has no horizontal bit. A hold latch still requires matching input.
"""

import argparse
from functools import lru_cache
import json
from pathlib import Path

import compose_prince_body_reach_1129 as Body

Geometry,Loader,H=Body.Geometry,Body.Loader,Body.H
PARENT=Body.CANDIDATE
CANDIDATE='4c4384412c3fa27021e02c811190eaf2dd0a7374c0834cde56ff85eeea5f1183'
OLD_GATE=bytes.fromhex('a9bc8d6c01a9ad8d6d01a901205a01ea')
STEP_HIGH=0xD586

SOURCE=Geometry.Sweep.SOURCE
INPUT=''' lda SavedJoypad1Bits
 cmp #1
 beq Horizontal
 cmp #2
 bne Done
'''
assert SOURCE.count(INPUT)==1
SOURCE=SOURCE.replace(INPUT,'')
OLD_GUARD=''' lda Player_State
 bne Done
 lda Player_Y_HighPos
 cmp #1
 bne Done
 lda GameEngineSubroutine
 cmp #8
 bne Done
 lda $c616
 cmp #2
 bcs Done'''
GUARD=''' lda Player_Y_HighPos
 cmp #1
 bne Done
 lda GameEngineSubroutine
 cmp #8
 bne Done
 lda $c6cf
 beq Done
 lda $c618
 cmp #2
 beq Done
 cmp #6
 beq Done
 lda $c616
 cmp #10
 beq Done
 cmp #24
 beq Done
 cmp #28
 beq Done
 cmp #74
 bcs Done'''
assert SOURCE.count(OLD_GUARD)==1
SOURCE=SOURCE.replace(OLD_GUARD,GUARD)
OLD_DIRECTION=''' eor SavedJoypad1Bits
 and #1
 beq RestoreEndpoint
 lda SavedJoypad1Bits
 cmp #1
 beq CanonicalRight'''
NEW_DIRECTION=''' eor StepHigh
 and #1
 bne RestoreEndpoint
 lda StepHigh
 beq CanonicalRight'''
assert SOURCE.count(OLD_DIRECTION)==1
SOURCE=SOURCE.replace(OLD_DIRECTION,NEW_DIRECTION)
OLD_LATCH=''' lda SavedJoypad1Bits
 sta $c08d'''
NEW_LATCH=''' ; StepHigh is0right/FFleft. Latch only matching held direction.
 lda StepHigh
 and #1
 clc
 adc #1
 eor SavedJoypad1Bits
 and #3
 bne ClearHold
 lda SavedJoypad1Bits
 and #3
 bne StoreHold
ClearHold:
 lda #0
StoreHold:
 sta $c08d'''
assert SOURCE.count(OLD_LATCH)==1
SOURCE=SOURCE.replace(OLD_LATCH,NEW_LATCH)
assert SOURCE.count(' jmp Resume')==1
SOURCE=SOURCE.replace(' jmp Resume',' rts')


@lru_cache(maxsize=4)
def worker(reference83,origin):
    _,_,bundle,fields=Geometry.Sweep.worker(reference83,origin)
    metadata=Loader.extract(reference83)[0][1]
    assert metadata[STEP_HIGH-1-0xC800:STEP_HIGH+1-0xC800]==bytes.fromhex('6900')
    writers=[i for i in range(len(metadata)-2)if metadata[i:i+3]==bytes.fromhex('8d86d5')]
    assert writers==[0xD5DD-0xC800]
    fields.update(StepHigh=STEP_HIGH,SweepLow=0x99,SweepHigh=0xA6)
    code,labels=Loader.Pipe.Cold.Lift.assemble(Geometry.Sweep._relax_done(SOURCE),fields,origin)
    return code,labels,bundle


def components(parent):
    assert H(parent)==PARENT
    reference83=Body.reference83(Body.inverse(parent))
    core,metadata,state,private=Loader.extract(parent)[0]
    origin=0xA000+len(private)
    code,labels,bundle=worker(reference83,origin)
    gate=Loader.Pipe.Cold.Lift.gateway(labels['ExportPipeSweep'],bundle)
    gate=gate[:12]+bytes((0x20,))+gate[13:]+b'\xea'
    at=0xC3CF-0xC0B0
    assert state[at:at+16]==OLD_GATE
    state=state[:at]+gate+state[at+16:]
    return (core,metadata,state,private+code),dict(origin=origin,bytes=len(code),worker_SHA256=H(code),
        source_SHA256=H(SOURCE.encode()),old_private_bytes=len(private),gateway=0xC3CF,
        gateway_before=OLD_GATE.hex(),gateway_after=gate.hex(),direction_operand=STEP_HIGH,
        direction_preimage='ADC#0 atD585; soleSTA D586 atD5DD; read only after actualpipehit',
        core_metadata_private_prefix_unchanged=True,
        motion_includes='Released andUp-only action13 braking; real swept interval independent ofpad',
        protected_actions=(10,24,28),protected_modes=(2,6),Mesen=False)


def compose(parent):
    parts,_=components(parent)
    image=Loader.repack(parent,parts,Loader.extract(parent)[1])
    if CANDIDATE:assert H(image)==CANDIDATE
    return image


def inverse(image):
    core,metadata,state,private=Loader.extract(image)[0]
    at=0xC3CF-0xC0B0;gate=state[at:at+16]
    assert gate[0]==gate[5]==0xA9 and gate[12]==0x20
    origin=gate[1]+256*gate[6]
    assert 0<origin-0xA000<len(private)
    restored_state=state[:at]+OLD_GATE+state[at+16:]
    parent=Loader.repack(image,(core,metadata,restored_state,private[:origin-0xA000]),Loader.extract(image)[1])
    assert H(parent)==PARENT
    reference83=Body.reference83(Body.inverse(parent))
    assert private[origin-0xA000:]==worker(reference83,origin)[0]
    assert components(parent)[0]==(core,metadata,state,private)
    return parent


def static_extents(image):
    return Body.static_extents(image)


def fixture(reference83,parts,*,side=1,pad=0,action=13,mode=1,foot=208,
            before=None,after=None,left=448,top=176,layout='pipe',pose=15,draw=False):
    N,mem=Geometry._model(reference83,parts,left=left,top=top,layout=layout)
    face=left-15 if side==1 else left+31
    before=face if before is None else before
    after=face+(14 if side==1 else -14)if after is None else after
    scroll=max(0,before-116)
    N.put(mem,Player_X_Position=before&255,Player_PageLoc=before>>8,
        Player_Y_Position=foot-32,SavedJoypad1Bits=pad,
        ScreenLeft_X_Pos=scroll&255,ScreenLeft_PageLoc=scroll>>8,
        CurrentOAMOffset=0,GuestOamRotationActive=1,RgOamRotation=0)
    mem.ram[2][0x60F:0x611]=(after+8).to_bytes(2,'little')
    sy=foot-80
    for at,value in {0x611:sy,0x615:255 if side==1 else 0,0x616:action,0x617:pose,
                    0x618:mode,0x88:3,0x89:77,0x8A:0,0x8B:sy}.items():mem.ram[2][at]=value
    def call(pc,observe=None):
        c=N.NesMPU(memory=mem,pc=pc);c.sp,c.p=224,0x31;c.stPushWord(0x5AFF)
        for _ in range(25000):
            if c.pc==0x5B00:break
            if observe:observe(c)
            assert mem[c.pc],(hex(c.pc),mem.rawtags)
            c.step()
        else:raise AssertionError(('Motion sweep/export/draw bound',hex(c.pc)))
        assert c.sp==224 and mem.rawtags[1]==3 and mem.rawtags[2]==2
    call(0xC383)
    native=mem[0x75]+256*mem[0x5C]
    source=int.from_bytes(mem.ram[2][0x60F:0x611],'little')
    cache=int.from_bytes(mem.ram[3][0x1CFE:0x1D00],'little')
    assert cache==source-scroll
    assert mem.ram[2][0x611]==sy and int.from_bytes(mem.ram[2][0x84:0x86],'little')==foot
    q=dict(side=side,pad=pad,action=action,mode=mode,foot=foot,before=before,exported=after,
        native=native,source_x=source,render_world_anchor=cache+scroll,hold=mem.ram[2][0x8D])
    if draw:
        from check_ff_stdout_controller_source_1110 import W
        core=parts[0];signature=bytes.fromhex('08488a489848a200b50348e8e008')
        entry=core.find(signature);assert entry>=0
        renderer=W.address(mem.bundle,'MetaspriteRenderLoop')
        tag=((W.location(mem.bundle,'MetaspriteRenderLoop')-16)//8192)|128
        anchors=[]
        def observe(c):
            if c.pc==renderer and mem.rawtags[1]==tag and mem[3]+256*mem[4]==0xC200:
                anchors.append(mem[7]+256*mem[8]+scroll)
        mem[0x200:0x300]=[248,0,0,0]*64
        call(0xA000+entry,observe)
        cells=[list(mem[0x200+i:0x204+i])for i in range(0,256,4)if mem[0x200+i]<240]
        assert anchors==[source] and cells
        q.update(native_emitter_world_anchor=anchors[0],native_OAM=cells)
    return q


def check(parent,image):
    ref=Body.reference83(Body.inverse(parent));old=Loader.extract(parent)[0];new=Loader.extract(image)[0]
    cases=[];controls=[];renders=[]
    for left,top in ((448,176),(608,160),(736,144),(912,144)):
        for side in (1,2):
            for pad in (0,8,side,side|128):
                q=fixture(ref,new,left=left,top=top,side=side,pad=pad)
                face=left-15 if side==1 else left+31
                assert q['native']==face and q['source_x']==face+8 and q['render_world_anchor']==face+8,q
                assert q['hold']==(side if pad&3==side else 0)
                cases.append(q)
    for side in (1,2):
        face=433 if side==1 else 479
        sign=1 if side==1 else -1
        for pad in (0,8,3-side):
            q=fixture(ref,new,side=side,pad=pad,before=face,after=face-3*sign)
            assert q['native']==face-3*sign and q['source_x']==q['native']+8,q
            controls.append(q)
        q=fixture(ref,new,side=side,pad=0,before=face-16*sign,after=face-3*sign)
        assert q['native']==face-3*sign and q['source_x']==q['native']+8,q
        controls.append(q)
        for action,mode in ((10,1),(24,255),(28,255),(1,2),(1,6),(91,1)):
            q=fixture(ref,new,side=side,action=action,mode=mode,pad=8)
            assert q['native']==q['exported'] and q['source_x']==q['exported']+8,q
            controls.append(q)
        for layout in ('empty','brick'):
            q=fixture(ref,new,side=side,pad=0,layout=layout)
            assert q['native']==q['exported'] and q['hold']==0,q
            controls.append(q)
        for foot in (200,208):
            for pad in (0,8,side|128):
                q=fixture(ref,new,side=side,pad=pad,action=3,mode=4,foot=foot)
                assert q['native']==face and q['source_x']==face+8,q
                controls.append(q)
        for pose in (4,15,50,125):
            a=fixture(ref,old,side=side,pad=0,pose=pose,draw=True)
            b=fixture(ref,new,side=side,pad=0,pose=pose,draw=True)
            assert a['native']==a['exported'] and b['native']==face,(a,b)
            assert a['native_emitter_world_anchor']-b['native_emitter_world_anchor']==14*sign
            assert len(a['native_OAM'])==len(b['native_OAM'])
            for x,y in zip(a['native_OAM'],b['native_OAM']):
                assert x[:3]==y[:3] and x[3]-y[3]==14*sign
            renders.append(dict(old=a,new=b))
    assert inverse(image)==parent
    return dict(passed=True,first_four_both_side_motion_cases=len(cases),retreat_tap_air_grab_nonpipe_controls=len(controls),
        paired_real_native_render_cases=len(renders),cases=cases,controls=controls,renders=renders,
        inverse3027_exact=True,source_CPU_with_real_mapper_sweep_export_and_emitter=True,Mesen=False,outputs=2)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    parent=Path('build/prince-body-reach-1129/candidate.nes').read_bytes();assert H(parent)==PARENT
    image=compose(parent);proof=check(parent,image)
    proof.update(parent_SHA256=H(parent),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        worker=components(parent)[1],payload_bytes=Loader.extract(image)[3],installed=False)
    args.output.mkdir(exist_ok=True)
    rom=args.output/'candidate.nes'
    if not rom.exists()or rom.read_bytes()!=image:rom.write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps({k:v for k,v in proof.items()if k not in ('cases','controls','renders')}),flush=True)
