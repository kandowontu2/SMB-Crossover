"""Carry an authentic exposed brick grab's edge into original C40B alignment.

Only the left-facing action8/pose78/mode2 alignment consumes the cached edge.
The original reverse helper still owns reach, exposed-edge and headroom proof;
the original C40B vertical arithmetic and action10 animation remain intact.
"""
from functools import lru_cache
import argparse
import json
from pathlib import Path
import prince_supported_recovery_reach_1129 as Parent
import compose_prince_floating_brick_reach_1129 as Admit

Loader,H=Parent.Loader,Parent.H
PARENT=Parent.CANDIDATE
CANDIDATE=None
RETIRED_START,ALIGN_ORIGIN,RETIRED_END=0xADBC,0xAE4A,0xAEA4
GATEWAY,HOOK=0xA67A,0xC41D
HOOK_OLD=bytes.fromhex('20ffc4')
SOURCE='''FloatingBrickCap:
 cmp #$51
 bne OriginalMaterial
 lda CapColumn
 clc
 adc #16
 sta Target
 lda CapPage
 adc #0
 sta TargetHigh
 lda #$51
 jmp OriginalCap
OriginalMaterial:
 lda #0
 sta TargetValid
 cmp #$11
 beq AcceptedPipe
 jmp OriginalNextHalf
AcceptedPipe:
 jmp OriginalCap
Target:
 nop
TargetHigh:
 nop
TargetValid:
 nop
'''
# The ordinary pipe comparison must retain the queried material in A.
SOURCE=SOURCE.replace(' lda #0\n sta TargetValid\n cmp #$11',
                      ' pha\n lda #0\n sta TargetValid\n pla\n cmp #$11')
SOURCE=SOURCE.replace(' sta TargetHigh\n lda #$51',
                      ' sta TargetHigh\n lda #1\n sta TargetValid\n lda #$51')

ALIGN='''FloatingBrickPreAlign:
 cpy #58
 bne OriginalOperand
 lda $c615
 bne OriginalOperand
 lda $c616
 cmp #8
 bne OriginalOperand
 lda $c618
 cmp #2
 bne OriginalOperand
 lda $c617
 cmp #78
 bne OriginalOperand
 lda TargetValid
 beq OriginalOperand
 lda $c60f
 sec
 sbc Target
 tax
 lda $c610
 sbc TargetHigh
 pha
 txa
 clc
 adc #16
 tax
 pla
 adc #0
 bne OriginalOperand
 cpx #33
 bcs OriginalOperand
 lda Target
 sec
 sbc $c07d
 ldx #64
 rts
OriginalOperand:
 tya
 ldx #64
 rts
'''


@lru_cache(maxsize=4)
def classifier(raw,origin):
    hook,old,labels,_=Admit.context(raw)
    fields=dict(OriginalNextHalf=hook+4,OriginalCap=labels['Cap'],
                CapColumn=labels['CapColumn'],CapPage=labels['CapColumn']+1)
    code,emitted=Loader.Pipe.Cold.Lift.assemble(SOURCE,fields,origin)
    code=code[:-3]+bytes(3)
    return code,emitted,hook,old


@lru_cache(maxsize=8)
def prealign(raw,origin,cache):
    return Loader.Pipe.Cold.Lift.assemble(ALIGN,
        dict(Target=cache,TargetHigh=cache+1,TargetValid=cache+2),origin)


@lru_cache(maxsize=8)
def peeralign(raw,origin,cache):
    """Post-Cell peer for shared C41D gateway; all other alignment stays native."""
    text=ALIGN.replace(' cpy #58',' lda $c0a1\n cmp #58')
    text=text.replace(' ldx #64\n rts\nOriginalOperand:\n tya\n ldx #64\n rts',
                      ' sta $c0a1\nOriginalOperand:\n rts')
    return Loader.Pipe.Cold.Lift.assemble(text,
        dict(Target=cache,TargetHigh=cache+1,TargetValid=cache+2),origin)


@lru_cache(maxsize=8)
def postcell(raw,origin,cache):
    # FarCall consumes A for the target bank. Restore the original Cell input.
    prefix=bytes.fromhex('adb1c420ffc4')
    code,labels=peeralign(raw,origin+len(prefix),cache)
    return prefix+code,dict(labels,FloatingBrickPostCell=origin)


def alignment(image,*,edge=1280,source=None,actor=8,pose=78,mode=2,facing=0,
              operand=58,valid=1,cache_delta=0):
    """Actual C40B/mapper/Cell fixture, not a forced climb or native route."""
    Model=Parent.Motion.Geometry.Combined
    N,mem=Model._model(image)
    source=edge+2 if source is None else source
    N.put(mem,CurrentBank=3,CurrentBankC=2,Player_X_Position=(source-8)&255,
          Player_PageLoc=(source-8)>>8,Player_Y_Position=173,Player_Y_HighPos=1)
    mem.raw_page(1,3);mem.raw_page(2,2)
    values={0x60F:source&255,0x610:source>>8,0x611:125,0x615:facing,
            0x616:actor,0x617:pose,0x618:mode,0x84:205,0x85:0,
            0x88:3,0x89:77,0x8A:0,0x8B:125,0x6CF:4,
            0x78:(edge-32)&255,0x79:(edge-32)>>8,0x7A:9,0x4B1:19,
            0x7D:((edge-32)&0xFFE0)&255,0x7E:((edge-32)&0xFFE0)>>8,0x7F:208,0x80:0,
            0x81:1,0x82:0,0x6D1:5}
    for at,v in values.items():mem.ram[2][at]=v
    private=Loader.extract(image)[0][3]
    hook=Admit.context(image)[0]-0xA000
    if private[hook]==0x4C:
        origin=int.from_bytes(private[hook+1:hook+3],'little')
        _,labels,_,_=classifier(image,origin)
        cache=labels['Target']-0xA000
        mem.ram[1][cache:cache+3]=(edge+cache_delta).to_bytes(2,'little')+bytes((valid,))
    c=N.NesMPU(memory=mem,pc=0xC40B);c.a,c.x,c.y,c.p,c.sp=43,19,operand,0x61,224
    c.stPushWord(0x5AFF)
    for count in range(12000):
        if c.pc==0x5B00:break
        assert mem[c.pc],('Alignment BRK',hex(c.pc),mem.rawtags)
        c.step()
    else:raise AssertionError(('Alignment CPU bound',hex(c.pc),mem.rawtags))
    assert c.sp==224 and mem.rawtags[1]==3 and mem.rawtags[2]==2
    return dict(source_x=int.from_bytes(mem.ram[2][0x60F:0x611],'little'),
        source_y=mem.ram[2][0x611],cell_x=int.from_bytes(mem.ram[2][0x7D:0x7F],'little'),
        regs=(c.a,c.x,c.y,c.p,c.sp),action=mem.ram[2][0x616],pose=mem.ram[2][0x617],
        mode=mem.ram[2][0x618],align_operand=mem.ram[2][0xA1],instructions=count)


def check(parent,image):
    accepted=[];preserved=[]
    for edge in (1280,512,256,496):
        a,b=alignment(parent,edge=edge),alignment(image,edge=edge)
        assert a['source_x']==((edge-32)&0xFFE0)+58 and b['source_x']==edge,(a,b)
        assert b['cell_x']==((edge-32)&0xFFE0) and b['source_y']==a['source_y'],(a,b)
        for key in ('regs','action','pose','mode'):assert a[key]==b[key],(key,a,b)
        accepted.append(dict(edge=edge,old=a,new=b,entry_native_x=edge-8,
                             scope='Original tail/physical landing must be observed in Mesen'))
    for options in (dict(actor=28,pose=15,mode=0),dict(actor=9),dict(pose=15),dict(mode=0),
                    dict(facing=255),dict(operand=24),dict(valid=0),dict(cache_delta=64)):
        a,b=alignment(parent,**options),alignment(image,**options)
        assert {k:v for k,v in a.items()if k!='instructions'}=={k:v for k,v in b.items()if k!='instructions'},(options,a,b)
        preserved.append(b)
    assert inverse(image)==parent
    return dict(passed=True,actual_C40B_geometry_cases=len(accepted),unchanged_other_alignments=len(preserved),
        admitted=accepted,preserved=preserved,scope='Mapper/Cell/source alignment only; root owns natural reach, climb, landing, rendering',Mesen=False)


@lru_cache(maxsize=1)
def baseline():
    raw=Path('build/prince-supported-recovery-reach-1129/candidate.nes').read_bytes()
    assert H(raw)==PARENT
    return raw,Loader.extract(raw)[0]


def components(raw,base_parts=None,reverse=False,*,gateway=False,fund=False):
    """Portable brick component; a peer can chain prealign without our gateway.

    Standalone composition reuses the whole retired Q sweep for compression.
    Peer composition should fund the retired span centrally, then pass fund=False
    and gateway=False to retain the ground-bank worker and its common gateway.
    """
    assert not(reverse and base_parts is not None)
    original=Loader.extract(raw)[0]if base_parts is None else base_parts
    core,metadata,state,private=original
    before=baseline()[1]
    hook,old,_,bundle=Admit.context(raw)
    at=hook-0xA000
    if reverse:
        assert private[at]==0x4C and private[at+3]==0xEA
        origin=int.from_bytes(private[at+1:at+3],'little')
    else:
        assert private[at:at+4]==old
        origin=0xA000+len(private)
    classifier_code,labels,_,_=classifier(raw,origin)
    align_code,align_labels=(postcell if gateway else peeralign)(raw,ALIGN_ORIGIN,labels['Target'])
    assert ALIGN_ORIGIN+len(align_code)<=RETIRED_END
    start=(RETIRED_START if fund else ALIGN_ORIGIN)-0xA000
    end=RETIRED_END-0xA000
    old_retired=before[3][start:end]
    new_retired=bytearray(end-start)
    offset=ALIGN_ORIGIN-0xA000-start
    new_retired[offset:offset+len(align_code)]=align_code
    if reverse:
        assert private[origin-0xA000:]==classifier_code
        assert private[start:end]==new_retired
        private=private[:origin-0xA000]
        private=private[:start]+old_retired+private[end:]
        private=private[:at]+old+private[at+4:]
    else:
        assert private[start:end]==old_retired
        private=private[:start]+bytes(new_retired)+private[end:]
        entry=labels['FloatingBrickCap']
        private=private[:at]+bytes((0x4C,entry&255,entry>>8,0xEA))+private[at+4:]+classifier_code
    edits=[]
    if gateway:
        gate=Loader.Pipe.Cold.Lift.gateway(align_labels['FloatingBrickPostCell'],bundle)
        edits=[(0,GATEWAY-0xA000,bytes((0xEA,))*len(gate),gate),
               (2,HOOK-0xC0B0,HOOK_OLD,bytes((0x20,GATEWAY&255,GATEWAY>>8)))]
    chunks=[core,metadata,state]
    for index,where,old_bytes,new_bytes in edits:
        a,b=(new_bytes,old_bytes)if reverse else(old_bytes,new_bytes)
        assert chunks[index][where:where+len(a)]==a,(index,hex(where))
        chunks[index]=chunks[index][:where]+b+chunks[index][where+len(a):]
    return (*chunks,private),dict(classifier_origin=origin,classifier_bytes=len(classifier_code),
        align_origin=ALIGN_ORIGIN,align_bytes=len(align_code),cache=labels['Target'],
        retired_half_open=(start+0xA000,RETIRED_END),standalone_gateway=gateway,
        original_horizontal_operand=58,canonical_source_anchor='actual exposed right edge',
        original_vertical_alignment_and_climb_script=True,Mesen=False)


def compose(parent):
    assert H(parent)==PARENT
    parts,_=components(parent,gateway=True,fund=True)
    image=Loader.repack(parent,parts,Loader.extract(parent)[1])
    assert inverse(image)==parent
    if CANDIDATE:assert H(image)==CANDIDATE
    return image


def inverse(image):
    parts,_=components(image,reverse=True,gateway=True,fund=True)
    restored=Loader.repack(image,parts,Loader.extract(image)[1])
    assert H(restored)==PARENT
    return restored


def static_extents(image):
    core,_,state,private=Loader.extract(image)[0]
    at=Admit.context(image)[0]-0xA000
    return ((1,at,private[at:at+4]),(3,GATEWAY-0xA000,core[GATEWAY-0xA000:GATEWAY-0xA000+15]),
            (2,HOOK-0xC000,state[HOOK-0xC0B0:HOOK-0xC0B0+3]))


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();parent=baseline()[0];image=compose(parent)
    proof=components(parent,gateway=True,fund=True)[1]
    proof['CPU']=check(parent,image)
    proof.update(parent_SHA256=H(parent),candidate_SHA256=H(image),inverse_exact=True,
        payload_bytes=Loader.extract(image)[3],source_SHA256=H(Path(__file__).read_bytes()),installed=False)
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(proof),flush=True)


if __name__=='__main__':main()
