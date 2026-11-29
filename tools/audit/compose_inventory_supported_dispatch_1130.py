"""Source-funded InventorySupported factoring; preserve its complete AXYP API.

The two old legacy-mode wrappers are unreachable after InventoryLegacyClassic
was flattened.  Reuse only those wrappers and their adjacent supported gates.
The public entry and the original final native classifier retain their PCs.
"""
import argparse
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path

import prince_private_first_1129 as Asm
import check_legacy_ui_weapon_dispatch_1130 as Q
import check_shared_resolver_tail_1130 as Shared

H,N,W=Q.Build.H,Q.N,Q.W
PARENT='cfa01f5a79e937d1337891c685104707724933876a20a6bfbeb676cdd0739332'
CANDIDATE='d66218c3bcb873a3aa6d982b86c9f956e48c380a301d77fb1ca469854a482113'
off=lambda bank,pc:16+bank*8192+(pc&8191)
ROL_OLD=bytes.fromhex('2008b8900218608d6a01a9e18d6c01a9ac8d6d01a9dd4c5a012008b8900218608d6a01a9038d6c01a9ad8d6d01a9dd4c5a01')
LM_OLD=bytes.fromhex('0848200ca090034cffac68288d6a01a9c78d6c01a9ae8d6d01a9d24c5a01682838600848200ca090034c21ad68288d6a01a9128d6c01a9af8d6d01a9d24c5a0168283860')
NATIVE_OLD=bytes.fromhex('8d6a01a9b98d6c01a9b88d6d01a9d54c5a01')

ROL_SOURCE='''Entry:
 lda $6002
 cmp #10
 beq Metal
 cmp #9
 bne Generic
 lda $5feb
 bne Unsupported
Generic:
 sta $016a
 lda #$e1
 sta $016c
 lda #$ac
 sta $016d
 lda #$dd
 jmp $015a
Unsupported:
 clc
 rts
Metal:
 lda $5fe5
 and #$44
 cmp #$40
 bne Generic
 lda #10
 tax
 clc
 rts
'''

LM_SOURCE='''Entry:
 tya
 pha
 lda $6002
 cmp #9
 beq Keep
 sta $016a
Keep:
 cmp #15
 beq Mac
 ldy #0
 and #$fe
 cmp #4
 bne Ready
 iny
Ready:
 lda Lo,y
 sta $016c
 lda Hi,y
 sta $016d
 lda Bank,y
 sta $0162
 pla
 tay
 clc
 jmp $015d
Mac:
 pla
 tay
 lda #15
 sec
 rts
'''


@lru_cache(maxsize=1)
def static_extents(raw=None):
    assemble=Asm.Pipe.Cold.Lift.assemble
    rol,_=assemble(ROL_SOURCE,{},0xbb27)
    assert len(rol)==len(ROL_OLD)==50
    lm,_=assemble(LM_SOURCE,dict(Lo=0xad20,Hi=0xad23,Bank=0xad26),0xace1)
    assert len(lm)==55
    at=0xace1+len(lm)
    lm,_=assemble(LM_SOURCE,dict(Lo=at,Hi=at+2,Bank=at+4),0xace1)
    targets=((197,0xb36c),(210,0xaec7))
    lm+=bytes(p&255 for _,p in targets)+bytes(p>>8 for _,p in targets)+bytes(b for b,_ in targets)
    assert len(lm)==61 and len(LM_OLD)==68
    native=bytearray(NATIVE_OLD)
    native[4],native[9],native[14]=0x27,0xbb,0xce
    return ((off(59,0xa260),NATIVE_OLD,bytes(native)),
            (off(78,0xbb27),ROL_OLD,rol),
            (off(93,0xace1),LM_OLD,lm.ljust(68,b'\xea')))


def far_entries(raw,tag,lo,hi):
    found=[]
    for bank in range(128):
        data=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8177):
            if(data[i]==data[i+5]==data[i+10]==0xa9 and
               data[i+2:i+5]==bytes.fromhex('8d6c01')and data[i+7:i+10]==bytes.fromhex('8d6d01')and
               data[i+11]==tag and data[i+12]in(0x20,0x4c)and data[i+13:i+15]==bytes.fromhex('5a01')):
                target=data[i+1]|data[i+6]<<8
                if lo<=target<hi:found.append((bank,0xa000+i,target))
    return found


def retirement(raw):
    # This exact live entry replaced the sole former legacy-chain caller.
    canonical=bytes.fromhex('8d6a01a9868d6c01a9b58d6d01a9c24c5a01eaea')
    assert raw[off(59,0xa230):off(59,0xa244)]==canonical
    assert far_entries(raw,206,0xbb40,0xbb59)==[]
    assert far_entries(raw,221,0xad03,0xad25)==[(78,0xbb4a,0xad03)]
    assert far_entries(raw,206,0xbb27,0xbb40)==[(85,0xb8c6,0xbb27)]
    assert far_entries(raw,221,0xace1,0xad03)==[(78,0xbb31,0xace1)]
    assert far_entries(raw,213,0xb8b9,0xb8d5)==[(59,0xa263,0xb8b9)]
    for bank,lo,hi in ((78,0xbb27,0xbb59),(93,0xace1,0xad25)):
        data=raw[16+bank*8192:16+(bank+1)*8192]
        for pc in range(lo-128,hi+128):
            if data[pc&8191]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
                delta=data[(pc+1)&8191]
                target=pc+2+(delta if delta<128 else delta-256)
                assert not(lo<=target<hi and not lo<=pc<hi),(bank,hex(pc),hex(target))
        for i in range(8190):
            if data[i]in(0x20,0x4c):
                target=data[i+1]|data[i+2]<<8
                assert not(lo<=target<hi and not lo<=0xa000+i<hi),(bank,hex(i),hex(target))
    public=raw[16+79*8192:16+80*8192]
    for row in range(144):
        ix=public[0x1975+row]
        target=public[0x18e5+row]|public[0x1a05+ix]<<8
        tag=public[0x1a33+ix]
        assert not(tag==206 and 0xbb27<=target<0xbb59)
        assert not(tag==221 and 0xace1<=target<0xad25)
    private=Asm.extract(raw)[0]
    for tag,pc in ((206,0xbb40),(221,0xad03)):
        pattern=bytes([0xa9,pc&255])+bytes.fromhex('8d6c01a9')+bytes([pc>>8])+bytes.fromhex('8d6d01a9')+bytes([tag])
        assert pattern not in raw[1048592:]
        assert all(pattern not in part for part in private)
    assert W.Symbols.bundle()['syms']['RlLegacyDispatch'].get('ref')is None
    return dict(canonical_legacy_API='BB:A230 -> C2:B586 -> C2:B1C2',
                orphaned_root=(206,0xbb40,0xbb59),sole_dead_child=(221,0xad03,0xad25),
                all_native_far_macros_same_bank_near_relative_144_public_targets_checked=True,
                literal_CHR_and_four_decoded_Prince_chunks_have_no_legacy_call_prefix=True,
                compiled_legacy_root_has_zero_source_references=True,
                prospective_retired_Th_supported=(213,0xb8b9,0xb8d5),prospective_retired_bytes=28)


def compose(raw):
    retirement(raw)
    out=bytearray(raw)
    for at,old,new in static_extents():
        assert raw[at:at+len(old)]==old,(hex(at),'supported preimage')
        out[at:at+len(new)]=new
    return bytes(out)


def inverse(image):
    out=bytearray(image)
    for at,old,new in static_extents():
        assert image[at:at+len(new)]==new,(hex(at),'supported inverse')
        out[at:at+len(old)]=old
    raw=bytes(out)
    retirement(raw)
    return raw


def check(raw,*,full=True,cold=True,isr=True):
    image=compose(raw)
    assert inverse(image)==raw
    bundle=W.Symbols.bundle()
    cuts=[];keys=set();costs=Counter();counts=Counter();cases=0
    def one(code,owner,options,capture=False):
        m=Q.seed(code,bundle)
        N.put(m,SelectedCharacter=owner,CrossoverBehaviorVersion=options.get('behavior',1),
              RlVariant=options.get('roll',0),Cv3Variant=options.get('cv3',0),Z2Variant=options.get('z2',0))
        m[0x5fe5]=options.get('flags',0)
        m[0x16a]=options.get('argument',85)
        m[0x16c:0x16e]=(0xa244).to_bytes(2,'little')
        c=N.NesMPU(memory=m,pc=0x15a)
        c.a,c.x,c.y,c.p,c.sp=187,71,37,options.get('p',0x69),224
        c.stPushWord(0x5aff)
        for _ in range(100000):
            if(c.pc,c.sp)==(0x5b00,224):return c,Q.state(m)
            tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else -1
            if capture and((tag==221 and 0xace1<=c.pc<0xad25)or(tag==206 and 0xbb27<=c.pc<0xbb59)or 0x15a<=c.pc<0x17b):
                key=(tag,c.pc,c.sp)
                if key not in keys:keys.add(key);cuts.append(Shared.clone(c))
            assert m[c.pc],('supported BRK',owner,hex(c.pc))
            c.step()
        raise AssertionError(('supported bound',owner,hex(c.pc)))
    rows=[(owner,{})for owner in range(256)]
    if full:
        rows=[(owner,dict(behavior=behavior,p=p))for owner in range(256)for behavior in(0,1,255)for p in(0x20,0x69,0xed)]
        rows += [(owner,{field:value})for owner,field in((9,'roll'),(5,'cv3'),(4,'z2'),(10,'flags'))for value in range(256)]
        rows += [(owner,dict(p=p,argument=arg,behavior=behavior,cv3=1,z2=1,roll=1))
                 for owner in(0,2,4,5,9,10,15,18,19,33)for p in range(256)if p&32
                 for arg in(0,128,255)for behavior in(0,1)]
    for owner,options in rows:
        a,sa=one(raw,owner,options)
        z,sz=one(image,owner,options,capture=isr and owner in(0,2,4,5,9,10,15))
        assert(a.a,a.x,a.y,a.p,a.sp)==(z.a,z.x,z.y,z.p,z.sp),('supported AXYP',owner,options)
        assert sa==sz,('supported application',owner,options)
        costs[owner]+=z.processorCycles-a.processorCycles;counts[owner]+=1;cases+=1
    units=[]
    for owner,options in((0,{}),(2,{}),(9,{}),(9,dict(roll=1)),(9,dict(flags=32)),(10,dict(flags=64)),(15,{}),(4,dict(z2=1)),(5,dict(cv3=1)),(33,{})):
        a,_=one(raw,owner,options);z,_=one(image,owner,options)
        units.append(dict(owner=owner,options=options,delta=z.processorCycles-a.processorCycles))
    proof=dict(passed=True,source_CPU_only=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
               exact_public_entry_AXYP_SP_and_application_pairs=cases,no_flag_or_register_exceptions=True,
               retirement=retirement(raw),unit_deltas=units,
               extents=[dict(file=at,bytes=len(old),old_SHA256=H(old),new_SHA256=H(new))for at,old,new in static_extents()],
               source_SHA256=H(Path(__file__).read_bytes()))
    if isr:proof['ISR']=Shared.interrupts(raw,cuts)
    if cold:proof['cold_openings']=Q.opening(raw,image)
    return image,proof


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--parent',type=Path,default=Path('build/shared-legacy-local-1130/candidate.nes'))
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    image,proof=check(args.parent.read_bytes())
    if args.output:
        args.output.mkdir(parents=True,exist_ok=True)
        candidate=args.output/'candidate.nes'
        if candidate.exists():assert candidate.read_bytes()==image,'Frozen supported candidate differs'
        else:candidate.write_bytes(image)
        (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(proof,separators=(',',':')),flush=True)


if __name__=='__main__':main()
