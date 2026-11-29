"""Combine genuine brick admission/edge alignment with the verified bank repair.

The original completed-climb helper is retained unchanged. Native a10 side
ejection is an independent portable component, composed after this image.
"""
import argparse
import json
from pathlib import Path
from functools import lru_cache
import prince_floating_brick_contact_1129 as Contact

Cache,Bank,Loader,H=Contact.Cache,Contact.Bank,Contact.Loader,Contact.H
PARENT=Contact.PARENT
ORIGIN=0xAE4C


@lru_cache(maxsize=1)
def recipe():
    parent,old,ref,_,start,limit,*_=Contact.context()
    classifier,_,_,edits,proof=Contact.workers(False)
    text=Cache.ALIGN.replace(' cpy #58',' lda $c0a1\n cmp #58')
    text=text.replace(' lda TargetValid\n beq OriginalOperand\n','')
    text=text.replace(' ldx #64\n rts\nOriginalOperand:\n tya\n ldx #64\n rts',
                      ' sta $c0a1\nOriginalOperand:\n rts')
    code,labels=Loader.Pipe.Cold.Lift.assemble(text,
        dict(Target=proof['cache'],TargetHigh=proof['cache']+1),ORIGIN)
    assert ORIGIN+len(code)<=0xAEA4
    return classifier,code,edits[0],proof


def components(raw,reverse=False):
    parent,old,ref,_,start,limit,*_=Contact.context()
    classifier,anchor,admission,proof=recipe()
    current=Loader.extract(raw)[0]
    a,b,c=admission
    if reverse:
        core,metadata,state,private=current
        assert private[len(old[3]):]==classifier
        assert private[a:a+len(c)]==c
        private=private[:len(old[3])]
        private=private[:a]+b+private[a+len(c):]
        assert private[start-0xA000:limit-0xA000]==bytes(limit-start)
        private=private[:start-0xA000]+old[3][start-0xA000:limit-0xA000]+private[limit-0xA000:]
        offset=ORIGIN-0xA000
        assert private[offset:0xEA4]==anchor.ljust(0xAEA4-ORIGIN,b'\0')
        private=private[:offset]+old[3][offset:0xEA4]+private[0xEA4:]
        changed,_=Bank.components(raw,base_parts=(core,metadata,state,private),reverse=True,
                                  reference83=ref,peer_entry=ORIGIN)
        assert changed==old
    else:
        assert H(raw)==PARENT
        Bank.retirement(parent,ref)
        changed,bank=Bank.components(raw,reference83=ref,peer_entry=ORIGIN)
        core,metadata,state,private=changed
        private=private[:start-0xA000]+bytes(limit-start)+private[limit-0xA000:]
        offset=ORIGIN-0xA000
        private=private[:offset]+anchor.ljust(0xAEA4-ORIGIN,b'\0')+private[0xEA4:]
        assert private[a:a+len(b)]==b
        private=private[:a]+c+private[a+len(b):]+classifier
        changed=(core,metadata,state,private)
        proof=dict(proof,bank=bank)
    return changed,dict(proof,anchor_origin=ORIGIN,anchor_bytes=len(anchor),
        completed_cap_bytes_unchanged=True,early_running_Up=False,
        retained_original_action10_ascent=True,Mesen=False)


def compose(parent):
    assert H(parent)==PARENT
    image=Loader.repack(parent,components(parent)[0],Loader.extract(parent)[1])
    assert inverse(image)==parent
    return image


def inverse(image):
    restored=Loader.repack(image,components(image,reverse=True)[0],Loader.extract(image)[1])
    assert H(restored)==PARENT
    return restored


def static_extents(image):
    core,_,state,private=Loader.extract(image)[0]
    at=recipe()[2][0]
    return (*Bank.static_extents(image),(1,at,private[at:at+4]))


def check(parent,image):
    parts=Loader.extract(image)[0];cases=[]
    for edge in (1280,512,496):
        N,mem=Contact.model(parts,edge=edge)
        mem.raw_page(1,3);N.put(mem,CurrentBank=3)
        sx=edge+2
        mem.ram[2][0x60F:0x611]=sx.to_bytes(2,'little')
        for at,v in {0x611:125,0x615:0,0x616:8,0x617:78,0x618:2,
                     0x78:(edge-32)&255,0x79:(edge-32)>>8,0x7A:9,0x4B1:19,
                     0x7F:208,0x80:0,0x81:1,0x82:0,0x89:77,0x8A:0,0x6D1:5}.items():
            mem.ram[2][at]=v
        at=recipe()[3]['cache']-0xA000
        mem.ram[1][at:at+2]=edge.to_bytes(2,'little')
        cpu=N.NesMPU(memory=mem,pc=0xC40B);cpu.y=58;cpu.sp=224;cpu.stPushWord(0x5AFF)
        for count in range(10000):
            if cpu.pc==0x5B00:break
            assert mem[cpu.pc],(hex(cpu.pc),mem.rawtags)
            cpu.step()
        else:raise AssertionError(('Native climb alignment CPU bound',hex(cpu.pc)))
        x=int.from_bytes(mem.ram[2][0x60F:0x611],'little')
        assert x==edge and mem.ram[2][0x611]==128 and cpu.sp==224,(edge,x,mem.ram[2][0x611])
        cases.append(dict(edge=edge,source_x=x,source_y=mem.ram[2][0x611],instructions=count))
    assert inverse(image)==parent
    return dict(passed=True,actual_mapper_original_Cell_edge_cases=cases,
        scope='Source alignment and exact inverse only; native a10 ejection remains separate',Mesen=False)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();parent=Cache.baseline()[0]
    image=compose(parent);proof=components(parent)[1]
    proof.update(CPU=check(parent,image),parent_SHA256=H(parent),candidate_SHA256=H(image),
        payload_bytes=Loader.extract(image)[3],inverse_exact=True,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()))
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(proof),flush=True)


if __name__=='__main__':main()
