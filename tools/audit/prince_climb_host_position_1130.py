"""Keep source-owned hoist X through native side separation and host drawing.

No native ROM, state RAM allocation, input, action or animation changes.  An
authentic action10 vertical hoist retains the source coordinate, which is
normally mirrored to native X by export.  Native wall ejection cannot become
the following update's source origin; the draw path republishes the same X.
"""
import argparse
from functools import lru_cache
import json
from pathlib import Path

import prince_private_first_1129 as Loader
import prince_floating_brick_contact_1129 as Contact

H=Loader.H
PARENT='5b31c83e27ab9206e7680e3c255b77d3270c6fe03aa7f0a7a344eb3f3e8d9937'
GATE,ORIGIN,LIMIT=0xA689,0xA827,0xA900
IMPORT_AT=0xA033
IMPORT=bytes.fromhex('a5751869088d0fc6a55c69008d10c660')
DRAW_SIGNATURE=bytes.fromhex('08488a489848a200b50348e8e008')
SOURCE='''HoistImport:
 jsr MirrorHoist
 lda $75
 clc
 adc #8
 sta $c60f
 lda $5c
 adc #0
 sta $c610
 rts
HoistDraw:
 jsr MirrorHoist
 rts
MirrorHoist:
 lda $c616
 cmp #10
 bne MirrorDone
 lda $c618
 cmp #1
 bne MirrorDone
 lda $c617
 sec
 sbc #137
 cmp #7
 bcs MirrorDone
 lda $c60f
 sec
 sbc #8
 sta $75
 lda $c610
 sbc #0
 sta $5c
MirrorDone:
 rts
'''
COMPACT_SOURCE=SOURCE.replace(''' jsr MirrorHoist
 lda $75
 clc
 adc #8
 sta $c60f
 lda $5c
 adc #0
 sta $c610
 rts
HoistDraw:
 jsr MirrorHoist
 rts
MirrorHoist:''',''' jsr MirrorHoist
 lda $75
 clc
 jmp $a036
HoistDraw:
MirrorHoist:''')
assert COMPACT_SOURCE!=SOURCE


@lru_cache(maxsize=1)
def baseline():
    raw=Path('build/prince-supported-recovery-reach-1129/candidate.nes').read_bytes()
    assert H(raw)==PARENT
    return raw


@lru_cache(maxsize=8)
def worker(origin=ORIGIN,compact=False):
    code,labels=Loader.Pipe.Cold.Lift.assemble(COMPACT_SOURCE if compact else SOURCE,{},origin)
    assert origin+len(code)<=LIMIT
    return code,labels


@lru_cache(maxsize=1)
def recipe():
    _,parts,ref,_,start,limit,*_=Contact.context()
    assert (start,limit)==(ORIGIN,LIMIT)
    core=parts[0];pos=core.find(DRAW_SIGNATURE)
    assert pos>=0 and core.find(DRAW_SIGNATURE,pos+1)<0
    hook=0xA000+pos+16
    saved=core[hook-0xA000:hook-0xA000+16]
    assert saved[:3]==bytes.fromhex('a200bc')
    assert saved[5:]==bytes.fromhex('b9000148e8e005d0f4a900')
    assert core[GATE-0xA000:GATE-0xA000+15]==bytes((0xEA,))*15
    code,labels=worker()
    bundle=Contact.context()[7]
    gate=Loader.Pipe.Cold.Lift.gateway(labels['HoistDraw'],bundle)
    return code,labels,gate,hook,parts[3][ORIGIN-0xA000:LIMIT-0xA000]


def components(raw,base_parts=None,reverse=False,*,origin=ORIGIN,reference_parts=None,compact=False):
    core,metadata,state,private=Loader.extract(raw)[0]if base_parts is None else base_parts
    _,_,_,draw,old_retired=recipe()
    code,labels=worker(origin,compact)
    gate=Loader.Pipe.Cold.Lift.gateway(labels['HoistDraw'],Contact.context()[7])
    a,b=origin-0xA000,LIMIT-0xA000
    retired=old_retired[origin-ORIGIN:]
    newspan=code.ljust(LIMIT-origin,b'\0')
    if reverse and reference_parts is not None:
        expected,proof=components(raw,base_parts=reference_parts,origin=origin,compact=compact)
        assert (core,metadata,state,private)==expected
        return reference_parts,proof
    import_hook=bytes((0x4C,labels['HoistImport']&255,labels['HoistImport']>>8))
    # Preserve both original save orders before entering another bank.  The
    # FB..FF counter reads the same five SMC offsets, then wraps to0.  Removing
    # CPX5 and replacing the later LDA0 with TXA funds the once-per-draw call.
    draw_old=core[draw-0xA000:draw-0xA000+16]
    smc_offsets=int.from_bytes(draw_old[3:5],'little')
    if reverse:
        original_core=Loader.extract(baseline())[0][0]
        draw_old=original_core[draw-0xA000:draw-0xA000+16]
        smc_offsets=int.from_bytes(draw_old[3:5],'little')
    draw_hook,_=Loader.Pipe.Cold.Lift.assemble(''' ldx #$fb
SmcLoop:
 ldy OffsetBase,x
 lda $0100,y
 pha
 inx
 bne SmcLoop
 jsr DrawGateway
 txa
''',dict(DrawGateway=GATE,OffsetBase=smc_offsets-251),draw)
    assert len(draw_hook)==16
    edits=[(0,GATE-0xA000,bytes((0xEA,))*15,gate),
           (0,draw-0xA000,draw_old,draw_hook),
           (3,IMPORT_AT-0xA000,IMPORT[:3],import_hook)]
    blobs=[core,metadata,state,private]
    if reverse:
        assert blobs[3][a:b]==newspan
        # The standalone recipe retires the exact old sweep.  Portable callers
        # use restore_parts() with their own preimages instead of this inverse.
        blobs[3]=blobs[3][:a]+retired+blobs[3][b:]
    else:
        assert blobs[3][a:b]in(retired,bytes(b-a))
        blobs[3]=blobs[3][:a]+newspan+blobs[3][b:]
    for which,at,old,new in edits:
        x,y=(new,old)if reverse else(old,new)
        assert blobs[which][at:at+len(x)]==x,(which,hex(at))
        blobs[which]=blobs[which][:at]+y+blobs[which][at+len(x):]
    return tuple(blobs),dict(origin=origin,end=origin+len(code),worker_bytes=len(code),compact=compact,
        worker_SHA256=H(code),gateway=GATE,draw_hook=draw,import_hook=IMPORT_AT,
        predicate='original a10 / mode1 / poses137..143',
        no_state_RAM_allocation=True,no_native_ROM_change=True,
        controls_actions_pose_health_unchanged=True,
        retired_original_sweep_span=(ORIGIN,LIMIT),Mesen=False)


def restore_parts(parent,changed):
    original=Loader.extract(parent)[0]
    expected=components(parent,base_parts=original)[0]
    assert changed==expected
    return original


def compose(parent,compact=False):
    assert H(parent)==PARENT
    image=Loader.repack(parent,components(parent,compact=compact)[0],Loader.extract(parent)[1])
    assert inverse(image)==parent
    return image


def inverse(image):
    private=Loader.extract(image)[0][3]
    compact=private[ORIGIN-0xA000:LIMIT-0xA000]==worker(compact=True)[0].ljust(LIMIT-ORIGIN,b'\0')
    restored=Loader.repack(image,components(image,reverse=True,compact=compact)[0],Loader.extract(image)[1])
    assert H(restored)==PARENT
    return restored


def static_extents(image):
    core,_,_,private=Loader.extract(image)[0]
    code,_,gate,draw,_=recipe()
    return ((3,GATE-0xA000,core[GATE-0xA000:GATE-0xA000+15]),
        (3,draw-0xA000,core[draw-0xA000:draw-0xA000+16]),
        (1,IMPORT_AT-0xA000,private[IMPORT_AT-0xA000:IMPORT_AT-0xA000+3]),
        (1,ORIGIN-0xA000,code))


def check(parent,image):
    import compose_prince_swept_reach_1129 as Model
    N,old=Model._model(parent);_,new=Model._model(image)
    old_draw=recipe()[3]-16
    smc_table=int.from_bytes(Loader.extract(parent)[0][0][recipe()[3]-0xA000+3:recipe()[3]-0xA000+5],'little')
    smc_offsets=Loader.extract(parent)[0][0][smc_table-0xA000:smc_table-0xA000+5]
    def case(seed,*,x=1232,native=None,side=2,facing=255,pose=138,action=10,mode=1,do_import=True):
        mem=N.fork(seed);native=x+15 if native is None else native
        scroll=max(0,x-120)
        mem.ram[2][0x60F:0x611]=(x+8).to_bytes(2,'little')
        mem.ram[2][0x611]=96
        mem.ram[2][0x615:0x619]=bytes((facing,action,pose,mode))
        mem.ram[2][0x89:0x8B]=bytes((77,0))
        N.put(mem,Player_X_Position=native&255,Player_PageLoc=native>>8,Player_Y_Position=142,
            CurrentOAMOffset=0,GuestOamRotationActive=1,RgOamRotation=0,
            ScreenLeft_X_Pos=scroll&255,ScreenLeft_PageLoc=scroll>>8)
        mem.ram[3][0x1CFE:0x1D02]=(x+8-scroll).to_bytes(2,'little')+bytes((173,1))
        def call(pc,bank,limit=40000):
            mem.raw_page(1,bank);N.put(mem,CurrentBank=bank)
            c=N.NesMPU(memory=mem,pc=pc);c.a,c.x,c.y,c.p,c.sp=83,19,71,0x61,224;c.stPushWord(0x5AFF)
            for count in range(limit):
                if c.pc==0x5B00:break
                assert mem[c.pc],('Hoist ordering BRK',hex(c.pc),mem.rawtags)
                c.step()
            else:raise AssertionError(('Hoist ordering bound',hex(c.pc)))
            assert c.sp==224 and mem.rawtags[1]==bank and mem.rawtags[2]==2
            return(c.a,c.x,c.y,c.p,c.sp)
        if do_import:call(IMPORT_AT,1)
        after_import=dict(native=mem[0x75]+256*mem[0x5C],source=int.from_bytes(mem.ram[2][0x60F:0x611],'little'))
        # A fresh native wall receipt after source export is the real ordering
        # that generated the reported +15px first shove.
        mem[3]=side;mem[5]=112;mem[6]=0x51
        mem.raw_page(1,3);N.put(mem,CurrentBank=3,Player_X_Speed=0)
        N.invoke(mem,'SamusStopAtWall',a=38,x=19,y=71,p=0x61)
        before_draw=mem[0x75]+256*mem[0x5C]
        mem[0x200:0x300]=[248,0,0,0]*64
        saved_smc=bytes(mem[0x100+n]for n in smc_offsets)
        call(old_draw,3)
        assert bytes(mem[0x100+n]for n in smc_offsets)==saved_smc,'Original draw caller SMC is preserved'
        return dict(imported=after_import,after_native_wall=before_draw,
            after_draw_native=mem[0x75]+256*mem[0x5C],
            source=int.from_bytes(mem.ram[2][0x60F:0x611],'little'),
            OAM=bytes(mem[0x200:0x300]),state=bytes(mem.ram[2]),SMC=saved_smc)
    rows=[]
    for x in(1232,1274,255,256):
        for side in(1,2):
            for facing in(0,255):
                a,b=case(old,x=x,side=side,facing=facing),case(new,x=x,side=side,facing=facing)
                clean=case(old,x=x,native=x,side=side,facing=facing,do_import=False)
                assert b['imported']==dict(native=x,source=x+8),(a,b)
                assert b['after_draw_native']==x and b['source']==x+8,(a,b)
                assert b['OAM']==clean['OAM'] and any(b['OAM'][i]<240 for i in range(0,256,4)),(x,side,facing)
                rows.append(dict(x=x,side=side,facing=facing,old=a['after_draw_native'],new=b['after_draw_native'],
                    source=b['source'],exact_original_emitted_pose=True))
    protected=[]
    for opts in(dict(action=1),dict(action=7),dict(mode=0),dict(mode=2),dict(pose=15),dict(pose=136),dict(pose=144)):
        a,b=case(old,**opts),case(new,**opts)
        assert a==b,opts
        protected.append(opts)
    assert inverse(image)==parent
    return dict(passed=True,actual_import_native_wall_then_draw=rows,protected_cases=protected,
        original_pose_OAM_exact=True,original_mapper_FarCall_and_stack=True,
        no_state_RAM_allocation=True,route_executed=False,Mesen=False)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    parent=baseline();image=compose(parent);proof=components(parent)[1]
    proof.update(CPU=check(parent,image),parent_SHA256=H(parent),candidate_SHA256=H(image),
        payload_bytes=Loader.extract(image)[3],inverse_exact=True,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()))
    compact=compose(parent,compact=True)
    proof['compact_option']=dict(candidate_SHA256=H(compact),payload_bytes=Loader.extract(compact)[3],
        worker_bytes=len(worker(compact=True)[0]),CPU=check(parent,compact),inverse_exact=True)
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(proof),flush=True)


if __name__=='__main__':main()
