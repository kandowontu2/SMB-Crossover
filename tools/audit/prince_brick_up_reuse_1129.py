"""Reuse the installed standing-Up floor/latch path at exposed brick51 lips.

Only two private Near-worker leaves change. Existing pipe admissions, source
action eligibility, floor tolerance, projection and initializer remain native.
"""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import prince_floating_brick_native_climb_1129 as Base

Contact,Loader,H=Base.Contact,Base.Loader,Base.H
PARENT='b0342498986ae47d71882d4499cb800c5931a51fb800ad47c51799921c741921'
SOURCE='''BrickLeftFraction:
 lda CapColumn
 and #15
 sta NewFraction
 cmp #7
 bcc ExtendedLeft
 cmp #12
 rts
ExtendedLeft:
 lda CapColumn
 ; CMP7 left C0, so SBC6 subtracts the full seven-pixel hand offset.
 sbc #6
 sta CapColumn
 lda CapPage
 sbc #0
 sta CapPage
 rts

BrickCapMaterial:
 cmp #$51
 beq Brick
 pha
 lda $c615
 bne NativeMaterial
 lda NewFraction
 cmp #7
 bcs NativeMaterial
 pla
 lda #0
 jmp NativeCompare
NativeMaterial:
 pla
NativeCompare:
 and #$fd
 cmp #$10
 rts
Brick:
 lda $c615
 bne OriginalBrick
 txa
 pha
 tya
 pha
 jsr CeilingClear
 bcs FailedRoom
 pla
 tay
 pha
 lda ReadTileOperand
 pha
 tax
 and #15
 cmp #15
 bne NextColumn
 txa
 eor #$df
 jmp OutsideColumn
NextColumn:
 ; The masked nibble was less than15, so CMP15 retained C0.
 txa
 adc #1
OutsideColumn:
 sta ReadTileOperand
 jsr SolidTile
 bcs RestoreColumn
 jsr CeilingClear
RestoreColumn:
 pla
 sta ReadTileOperand
 bcs FailedRoom
 pla
 tay
 pla
 lda #$11
 ldx #1
 cmp #$10
 rts
FailedRoom:
 pla
 tay
 pla
 tax
OriginalBrick:
 lda #$51
 jmp NativeCompare
NewFraction:
 nop
'''


@lru_cache(maxsize=8)
def recipe(origin=None):
    parent,parts,ref,ground,start,limit,near,bundle,*_=Contact.context()
    _,_,grab,_=Contact.Cache.Admit.context(parent)
    fields={name:grab[name]for name in('CapColumn','CeilingClear','SolidTile')}
    fields.update(CapPage=grab['CapColumn']+1,ReadTileOperand=grab['ReadTile']+1)
    if origin is not None:start=origin
    code,labels=Loader.Pipe.Cold.Lift.assemble(SOURCE,fields,start)
    code=code[:-1]+bytes(1)
    assert start+len(code)<=limit
    left=near['RightNear']-9
    at=left-0xA000
    old=parts[3][at:at+9]
    assert old[:5]==bytes.fromhex('c90cb0034c')and old[-2]==0xB0,old.hex()
    delta=near['Near']-left-5
    assert -128<=delta<=127
    new=bytes((0x20,labels['BrickLeftFraction']&255,labels['BrickLeftFraction']>>8,
               0xB0,delta&255,0x4C,near['Ordinary']&255,near['Ordinary']>>8,0xEA))
    material=near['FindCap']+3-0xA000
    assert parts[3][material:material+4]==bytes.fromhex('29fdc910')
    mapper=labels['BrickCapMaterial']
    edits=((at,old,new),(material,bytes.fromhex('29fdc910'),bytes((0x20,mapper&255,mapper>>8,0xEA))))
    return start,limit,code,labels,edits


def worker(origin):
    """Return relocatable code/labels for shared authenticated private funding."""
    return recipe(origin)[2:4]


def components(raw,base_parts=None,reverse=False,origin=None):
    original=Loader.extract(raw)[0]if base_parts is None else base_parts
    core,meta,state,private=original
    start,limit,code,labels,edits=recipe(origin)
    first,last=start-0xA000,limit-0xA000
    before,after=(code.ljust(limit-start,b'\0'),bytes(limit-start))if reverse else(bytes(limit-start),code.ljust(limit-start,b'\0'))
    assert private[first:last]==before
    private=private[:first]+after+private[last:]
    for at,a,b in edits:
        x,y=(b,a)if reverse else(a,b)
        assert private[at:at+len(x)]==x,(hex(at),x.hex())
        private=private[:at]+y+private[at+len(x):]
    return (core,meta,state,private),dict(origin=start,worker_bytes=len(code),limit=limit,
        hooks=[0xA000+at for at,_,_ in edits],new_source_actions=0,
        original_floor_eligibility_latch_projection_and_initializer=True,
        brick_guards='left facing; native51; real exposed outside column; two rows clear inside and outside',
        high_fraction_pipe_path_unchanged=True,low_fraction_pipe_admission_disabled=True,
        worker_SHA256=H(code),Mesen=False)


def compose(parent):
    assert H(parent)==PARENT
    return Loader.repack(parent,components(parent)[0],Loader.extract(parent)[1])


def inverse(image):
    raw=Loader.repack(image,components(image,reverse=True)[0],Loader.extract(image)[1])
    assert H(raw)==PARENT
    return raw


def static_extents(raw):
    private=Loader.extract(raw)[0][3]
    return tuple((1,at,private[at:at+len(b)])for at,_,b in recipe()[4])


def step(parts,*,x=1280,action=1,covered=False,extended=False,pad=8):
    import check_prince_near_floor_up_1129 as Check
    N,mem=Contact.model(parts,covered=covered,extended=extended)
    mem.ram[2][0x6CF]=4
    return Check.step(N,mem,Contact.context()[6],2,action=action,mode=1,
        y=176,foot=208,source_y=128,pose=5,pad=pad,x=x)


def check(parent,parts):
    import check_prince_near_floor_up_1129 as Check
    old=Loader.extract(parent)[0];admitted=[];rejected=[];pipes=[]
    for x in(1279,1280,1283):
        q=step(parts,x=x)
        assert q['admitted'] and q['calls']==['0xbd06','0xaab8'] and q['final_action']==8,q
        assert (q['final_source_y'],q['final_foot'])==(128,208),q
        admitted.append(q)
    for options in(dict(covered=True),dict(extended=True),dict(pad=0),dict(pad=128),dict(x=1300),dict(action=7)):
        q=step(parts,**options)
        assert not q['admitted'] and q['latch']==0,q
        rejected.append(q)
    for side in(1,2):
        for action in(1,49):
            rows=[]
            for current in(old,parts):
                N,mem=Contact.Parent.Motion.Geometry._model(parent,current,left=912,top=144,layout='pipe')
                q=Check.step(N,mem,Contact.context()[6],side,action=action,mode=1,
                    y=176,foot=208,source_y=128,pose=5,pad=8)
                rows.append({k:v for k,v in q.items()if k!='instructions'})
            assert rows[0]==rows[1],(side,action,rows)
            pipes.append(rows[1])
    return dict(passed=True,original_action8_brick_grabs=len(admitted),noncontact_rejections=len(rejected),
        exact_previous_pipe_admissions=len(pipes),admitted=admitted,rejected=rejected,pipes=pipes,
        scope='Current mapper/source code under declared native geometry; no cold ROM or Mesen claim',Mesen=False)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    # Rebuild the exact pinned packet in memory; its superseded generated ROM
    # is disposable after the source checkpoint.
    parent=Base.compose(Contact.Cache.baseline()[0])
    assert H(parent)==PARENT
    parts,proof=components(parent)
    proof['CPU']=check(parent,parts)
    proof['packed_delta']=len(Loader.Pipe.Packet.encode(parts[3]))-len(Loader.Pipe.Packet.encode(Loader.extract(parent)[0][3]))
    print(json.dumps(proof),flush=True)
    try:image=compose(parent)
    except AssertionError as error:
        proof['carrier_bound']=str(error)
        proof['buildable_ROM']=False
        args.output.mkdir(exist_ok=True)
        (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
        print(json.dumps(proof),flush=True)
        return
    proof.update(candidate_SHA256=H(image),payload_bytes=Loader.extract(image)[3],inverse_exact=inverse(image)==parent)
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(proof),flush=True)


if __name__=='__main__':main()
