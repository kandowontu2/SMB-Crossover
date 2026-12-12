"""Actual typed voice writers vs retained original generic writer, in memory.

No ROM, RAM lease, mapper change, or native approval. Shared-state equivalence
uses an exact write footprint, so untouched RAM is not hidden by a score mask.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import traceback

import compose_kirby_smb3_host_1211 as C

T=C.Old.T;ROOT=C.ROOT
OUT=ROOT/'build/kirby-voice-writer-review-1211/receipt.json'
CANDIDATE='709e8aa39958852f7a8d52735baea0e33d2b43c77bb8a4e53ff056462774d0eb'


def setup(image):
    p=C.program();s=p['symbols'];source=C.WRITERS
    local=set(re.findall(r'(?m)^(\w+):',source))
    decl=C.declarations({name:value for name,value in s.items()if name not in local})
    old=C.Kirby.V1.assemble(decl+source,{'JWRITERS':(0xc000,0x1000)})
    code=p['c']['source'];typed=C.Voices.transform(source)
    assert code.count(typed)==1
    assert code.count('B323WriteApu:\njmp JWriteAllX')==1
    for label in('JWrite0X','JWrite4X','JWrite8X'):
        assert code.count('jsr '+label+'\n')==1
    assert 'JWriteAllX:' in typed
    # The entire original generic dispatch/body remains literal. The only
    # old0X change is its private label; SMB3 jumps to that retained body.
    generic=source[source.index('JWrite0X:\n'):source.index('JWrite4X:\n')].replace('JWrite0X:','JWriteAllX:',1)
    assert typed.count(generic)==1
    assert typed[typed.index('JWriteCX:\n'):]==source[source.index('JWriteCX:\n'):]
    rows=[]
    for label,offset in(('JWrite0X',0),('JWrite4X',4),('JWrite8X',8)):
        body=typed[typed.index(label+':\n'):].split('\nrts\n',1)[0]+'\nrts\n'
        assert body==f'''{label}:
php
pha
sta GuestNativeApu+{offset},x
sta ${0x4000+offset:04x},x
sta GuestApuLast+{offset},x
lda #0
sta GuestNativeDirty+{offset},x
pla
plp
rts
'''
        rows.append(dict(label=label,offset=offset,CPU=s[label],old_CPU=old['symbols'][label]))
    original,_=C.Kirby.V1.source();heads=C.Kirby.V1.closure(original)
    loops=((0x81c3,0x81c5,0x81c7,0x81dc,0x81dd,0x81de,0x81d8),
           (0x81e3,0x81e5,0x81e7,0x81fc,0x81fd,0x81fe,0x81f8),
           (0x8203,0x8205,0x8207,0x821c,0x821d,0x821e,0x8218))
    for xstart,ystart,body,inc,dec,branch,store in loops:
        assert(heads[xstart]['op'],heads[xstart]['operand'])==('LDX',0)
        assert(heads[ystart]['op'],heads[ystart]['operand'])==('LDY',3)
        assert heads[inc]['op']=='INX'and heads[dec]['op']=='DEY'and heads[branch]['op']=='BPL'
        assert branch+2+heads[branch]['operand']-256==body
        assert not any(r['op']in('LDX','TAX','TSX','INX','DEX','JSR')for pc,r in heads.items()if body<=pc<inc)
        assert heads[store]['op']=='STA'and heads[store]['mode']=='abx'
    oldbus=T.FlatBus(image);newbus=T.FlatBus(image)
    at=C.off(108,0xc000);core=image[at:at+8192]
    list.__setitem__(oldbus,slice(0xc000,0xe000),core);list.__setitem__(newbus,slice(0xc000,0xe000),core)
    list.__setitem__(oldbus,slice(0xc000,0xc000+len(old['images']['JWRITERS'])),old['images']['JWRITERS'])
    cpus=[C.Kirby.NesMPU(memory=m)for m in(oldbus,newbus)]
    return p,old,rows,cpus,dict(passed=True,source_X_domain=[0,3],source_loops=[list(row)for row in loops],
        only_three_typed_private_source_calls=True,SMB3_JMP_retains_generic_JWriteAllX=True,
        generic_remainder_literal=True,new_typed_bodies_literal=True)


def qualify(image,quick=False):
    p,old,rows,cpus,proof=setup(image);s=p['symbols'];hist=Counter();cases=0;ys=set();minimum=255
    native,last,dirty=[s[name]for name in('GuestNativeApu','GuestApuLast','GuestNativeDirty')]
    shared=(s['GuestNativeEnable'],s['GuestCombinedEnable'],s['GuestMixMask'])
    def case(label,offset,a,x,y,flags,generic=False):
        nonlocal cases,minimum
        frames=[];footprints=[];costs=[];sp=(176,192,224,255)[(a+flags)&3]
        patterns=(bytes((17*i+a)&255 for i in range(16)),bytes((29*i+flags)&255 for i in range(16)),
                  bytes((31*i+(a^flags))&255 for i in range(16)))
        stack=bytes((37*i+a+flags)&255 for i in range(0x85))
        for side,c in enumerate(cpus):
            m=c.memory
            for base,data in zip((native,last,dirty),patterns):list.__setitem__(m,slice(base,base+16),data)
            for base,value in zip(shared,((a^flags)&31,(a+flags)&31,(a+flags+x)&255)):list.__setitem__(m,base,value)
            list.__setitem__(m,s['SelectedCharacter'],17 if generic else 13)
            list.__setitem__(m,slice(0x17b,0x200),stack)
            entry=old['symbols']['JWrite0X'if generic else label]if not side else s['JWriteAllX'if generic else label]
            c.pc,c.a,c.x,c.y,c.p,c.sp=entry,a,x,y,flags,sp;c.processorCycles=0;c.stPushWord(0x5aff)
            live=bytes(list.__getitem__(m,slice(0x101+sp,0x200)));ret=bytes(list.__getitem__(m,slice(0xff+sp,0x101+sp)))
            m.writes.clear()
            for _ in range(200):
                if(c.pc,c.sp)==(0x5b00,sp):break
                c.step();minimum=min(minimum,c.sp)
            else:raise AssertionError(('Actual voice callback bound',label,generic,hex(c.pc)))
            assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(a,x,y,flags&0xcf,sp),('STA callback physical AXYP/SP',label,a,x,y,flags,c.a,c.x,c.y,c.p,c.sp)
            assert bytes(list.__getitem__(m,slice(0x101+sp,0x200)))==live
            assert bytes(list.__getitem__(m,slice(0xff+sp,0x101+sp)))==ret
            assert all(0x17b<=at<=sp+0xfe for at,v in m.writes if 0x100<=at<0x200),'Only dead callee stack cells written'
            nonstack=[(at,v)for at,v in m.writes if not 0x100<=at<0x200]
            assert not any(0x5114<=at<=0x5117 for at,v in nonstack)
            footprints.append(nonstack)
            frames.append(tuple(bytes(list.__getitem__(m,slice(base,base+16)))for base in(native,last,dirty))+
                tuple(list.__getitem__(m,at)for at in shared))
            costs.append(c.processorCycles)
        assert frames[0]==frames[1]and footprints[0]==footprints[1],('Complete shared image/dirty/ordered stores',label,a,x,y,flags,footprints)
        if not generic:
            expected=[(native+offset+x,a),(0x4000+offset+x,a),(last+offset+x,a),(dirty+offset+x,0)]
            assert footprints[1]==expected,('Exact state-independent footprint',footprints[1],expected)
        hist[costs[0]-costs[1]]+=1;ys.add(y);cases+=1
    flags=range(256)if not quick else(0,1,4,8,64,128,255)
    for row in rows:
        for a in range(256):
            for status in flags:
                for x in range(4):case(row['label'],row['offset'],a,x,(a^status^x)&255,status)
        print('VOICE_MATRIX '+json.dumps(dict(label=row['label'],cases=cases)),flush=True)
    matrix=cases
    for row in rows:
        for y in range(256):
            for a,status in((0,0),(0,255),(255,0),(255,255)):
                for x in range(4):case(row['label'],row['offset'],a,x,y,status)
    Ycases=cases-matrix
    before=cases
    for x in range(24):
        for a in range(256):
            for status in(0,255):case('JWriteAllX',0,a,x,a^x,status,True)
    assert ys==set(range(256))
    return dict(passed=True,complete_all_A_P_product=not quick,all_A=256,all_P=256 if not quick else list(flags),
        typed_source_X_values=[0,1,2,3],all_Y=256,typed_A_P_product_cases=matrix,dedicated_Y_cases=Ycases,
        retained_generic_cases=cases-before,total_pairs=cases,cycle_savings_histogram=dict(hist),minimum_fixture_SP=minimum,
        physical_flags='CZIDVN; virtual B/U alone excluded',caller_live_stack_and_return_bytes_exact=True,
        exact_ordered_IO_shared_images_last_dirty_and_enable=True,unwritten_RAM_identity_from_exact_write_footprints=True,
        shared_image_dirty_values_cover_all256_bytes=True,no_mapper_or_new_RAM=True,static=proof,
        writer_symbols=rows,generic_symbol=s['JWriteAllX'],
        scope='Actual assembled functions with identical arbitrary shared-state fixtures. Generic0..23 is source I/O algebra; no physical DMA/native timing or IRQ acceptance.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--quick',action='store_true');ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args()
    paths=[__file__,C.__file__,C.Voices.__file__,C.Relax.__file__,C.Relax.V1.__file__,C.Kirby.__file__,C.Kirby.V1.__file__,T.__file__]
    bindings={Path(p).resolve().relative_to(ROOT).as_posix():C.H(Path(p).read_bytes())for p in paths}
    raw=C.parent();image=C.compose(raw);assert C.H(image)==CANDIDATE
    q=dict(passed=False,candidate_SHA256=CANDIDATE,parent_SHA256=C.H(raw),source_only=True,Mesen=False,ROM_files=0,bindings=bindings)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    def save():args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        q['equivalence']=qualify(image,args.quick)
        for name,digest in bindings.items():assert C.H((ROOT/name).read_bytes())==digest,('Source changed during voice review',name)
        q['passed']=True;q['complete']=not args.quick;q['writer_stopped']=not args.quick
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('VOICE_REVIEW '+C.H(args.output.read_bytes()),flush=True)


if __name__=='__main__':main()
