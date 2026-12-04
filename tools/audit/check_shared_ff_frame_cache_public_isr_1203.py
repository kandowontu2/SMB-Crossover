"""All twelve packed public-prefix IRQ/busy-NMI checks, before workers.

The world/caller frame is captured from actual FF Main. Only APIentryPC and
its incoming SFC target are changed. No privateworker or fabricated mode is
executed. Transient R0/R1 and Arg/Target publication permutations are typed
source phases; every ownRTI and finalprefix comparison is literal.
"""
import argparse
from collections import Counter
import ctypes
import json
import os
from pathlib import Path
from unittest.mock import patch

import check_shared_ff_frame_cache_isr_1203 as Core
import check_shared_ff_frame_cache_stack_1203 as Stack

C,T,ROOT,H=Core.C,Core.T,Core.ROOT,Core.H
OUT=Core.OUT
FIELDS=(3,4,0x16a,0x16c,0x16d)
CORE_SHA='897603804c4e22d8fdace2ea285ef8425d2dc2d801b4ee44deb87bbf060cd586'
STOP=0xac0d


def api(seed,head):
    c=Core.snap(seed);c.pc=head
    list.__setitem__(c.memory,0x16c,head&255)
    list.__setitem__(c.memory,0x16d,head>>8)
    T.clear(c.memory)
    assert T.point(c)==(0xbe,head)and list.__getitem__(c.memory,0x139)==255
    return c


def values(c):return tuple(list.__getitem__(c.memory,i)for i in FIELDS)


def maps(c):
    m=c.memory
    return tuple(m.rawtags),list.__getitem__(m,0x145),list.__getitem__(m,0x7da1),c.p&4


def projected_app(c):
    state,short=Core.app(c.memory);state=list(state)
    zp=bytearray(state[0]);zp[3:5]=bytes(2);state[0]=bytes(zp)
    smc=bytearray(state[1])
    for at in(0x16a,0x16c,0x16d):smc[at-0x140]=0
    state[1]=bytes(smc)
    return tuple(state),short


def snapshot(c,publications):return Core.snap(c),tuple(publications)


def trace(seed,metadata,head,new):
    c=Core.snap(seed);T.clear(c.memory);publications=[];points=[];cuts=[];seen=set()
    packs=[(start,start+n)for name,start,n in metadata['helpers']if name.startswith('PublicPACK')]
    initial=dict(zip(FIELDS,values(seed)));minimum=c.sp
    for _ in range(6000):
        if T.point(c)==(0xbe,STOP):
            assert c.sp==seed.sp
            target=int.from_bytes(c.memory.bundle['raw'][C.off(62,head)+3:C.off(62,head)+5],'little')if new else None
            return c,points,cuts,publications,minimum
        p=T.point(c);assert p[0]==0xbe,('Public prefix stays in nativeBE beforeworker',p)
        changed=p[1]==head or any(a<=p[1]<z for a,z in packs)
        key=(p,c.sp,maps(c),values(c),tuple(c.memory.joint_io_writes))
        if key not in seen:
            seen.add(key);row=snapshot(c,publications);points.append(row)
            if new and changed:cuts.append(row)
        op=c.memory[c.pc];mn,mode=c.disassemble[op];n=T.SIZES[mode]
        publication=None
        if mn in('STA','STX','STY')and mode in('abs','zpg'):
            address=int.from_bytes(T.peek(c.memory,c.pc+1,c.pc+n),'little')
            if address in FIELDS:publication=address
        c.step();minimum=min(minimum,c.sp)
        if publication is not None:publications.append((publication,list.__getitem__(c.memory,publication)))
        expected=dict(initial)
        for address,value in publications:expected[address]=value
        assert values(c)==tuple(expected[i]for i in FIELDS),('Unclassified prefix fieldwriter',head,T.point(c),values(c),publications)
    raise AssertionError(('Prefix bound beforeAC0D',head,T.point(c),c.sp))


def reference(cut,oldpoints):
    z,pubs=cut
    options=[q for q in oldpoints if maps(q[0])==maps(z)and Core.prefix(q[0].memory)==Core.prefix(z.memory)
        and projected_app(q[0])==projected_app(z)]
    assert options,('No literal mapped/I/application phase',T.point(z),maps(z),pubs)
    def rank(q):
        old,oldpubs=q
        # Prefer the corresponding number of completed transport field
        # publications, then closest canonical frame depth/retainedPC.
        n=lambda rows:sum(at in(0x16a,0x16c,0x16d)for at,value in rows)
        return abs(n(oldpubs)-n(pubs)),abs(old.sp-z.sp),T.point(old)!=T.point(z)
    return min(options,key=rank)


def interrupt(c,kind,pending,entry_sp,has_stub):
    m=c.memory;before=T.regs(c);resume=c.pc,c.sp
    assert list.__getitem__(m,0x139)==255
    pointer=T.peek(m,3,5);smc=T.peek(m,0x15a,0x17b);live=T.peek(m,0x101+c.sp,0x200)
    hardware=tuple(m.rawtags);a_shadow=list.__getitem__(m,0x145);c_shadow=list.__getitem__(m,0x7da1)
    stub=(0x100+entry_sp-1,0x100+entry_sp)
    stub_live=has_stub and min(stub)>0x100+c.sp
    word=tuple(list.__getitem__(m,i)for i in stub)
    if kind=='irq':
        list.__setitem__(m,0x5204,pending)
        if c.p&4:return None
    begin=len(m.joint_io_writes);minimum=c.sp
    getattr(c,kind)()
    def watch(cpu):
        nonlocal minimum
        minimum=min(minimum,cpu.sp)
    T.execute(c,resume,watch)
    after=T.regs(c);arch=lambda q:q[:3]+(q[3]&~0x10,)+q[4:]
    assert arch(before)==arch(after),('Exact individual RTI hardwareB only',before,after)
    assert pointer==T.peek(m,3,5),('R0/R1 not preserved',T.point(c),pointer.hex(),T.peek(m,3,5).hex())
    assert smc==T.peek(m,0x15a,0x17b)and live==T.peek(m,0x101+c.sp,0x200)
    assert tuple(m.rawtags)==hardware and list.__getitem__(m,0x145)==a_shadow and list.__getitem__(m,0x7da1)==c_shadow
    if stub_live:assert word==tuple(list.__getitem__(m,i)for i in stub),('Own live stub returnword',stub,word)
    return dict(begin=begin,end=len(m.joint_io_writes),minimum_SP=minimum,
        P_before_after=[before[3],after[3]],R0R1=pointer.hex(),candidate_own_stub_frame=has_stub,
        stub_live=stub_live,stub_word=word if has_stub else None)


def retire(pair):
    a,z=pair
    assert a.sp==z.sp
    return {at for at in range(0x17b,0x101+a.sp)if list.__getitem__(a.memory,at)!=list.__getitem__(z.memory,at)}


def stage(raw,image,metadata,head,seeds,limit=None):
    starts=[api(seed,head)for seed in seeds]
    old,points,_,oldpubs,oldmin=trace(starts[0],metadata,head,False)
    new,_,cuts,newpubs,newmin=trace(starts[1],metadata,head,True)
    Core.endpoint((old,new),(head,'Literal uninterrupted positive prefixAC0D'))
    target=int.from_bytes(image[C.off(62,head)+3:C.off(62,head)+5],'little')
    original=dict(zip(FIELDS,values(starts[0])))
    assert values(starts[0])==values(starts[1])
    assert oldpubs==[(0x16a,starts[0].a),(0x16c,target&255),(0x16d,target>>8)]
    assert newpubs==[(3,(head+2)&255),(4,(head+2)>>8),(0x16c,target&255),
        (0x16d,target>>8),(4,original[4]),(3,original[3]),(0x16a,starts[1].a)]
    counts=Counter();witness=[];retired=retire((old,new));minimum=min(oldmin,newmin)
    for z,pubs in cuts if limit is None else cuts[:limit]:
        a,oldphase=reference((z,pubs),points)
        for kind,pending in(('nmi',0),('irq',0),('irq',128)):
            pair=[Core.snap(a),Core.snap(z)]
            vectors=[interrupt(c,kind,pending,starts[i].sp,i==1)for i,c in enumerate(pair)]
            assert(vectors[0]is None)==(vectors[1]is None)
            if vectors[0]is None:counts['masked_irq']+=1;continue
            v0,v1=vectors
            assert pair[0].memory.joint_io_writes[v0['begin']:v0['end']]==pair[1].memory.joint_io_writes[v1['begin']:v1['end']],(head,T.point(z),'All literal vectorhardware')
            for c in pair:T.execute(c,(STOP,starts[0].sp))
            assert all(T.point(c)==(0xbe,STOP)for c in pair)
            Core.endpoint(pair,(head,T.point(z),kind,pending,'Full positiveprefix beforeworker'))
            d=retire(pair);retired.update(d);minimum=min(minimum,*(v['minimum_SP']for v in vectors))
            counts[kind+'_'+str(pending)]+=1
            witness.append(dict(candidate_PC=T.point(z),original_PC=T.point(a),original_SP=a.sp,candidate_SP=z.sp,
                original_publications=list(oldphase),candidate_publications=list(pubs),
                old_new_field_values=[values(a),values(z)],kind=kind,pending=pending,vector=vectors,
                retired_cells=sorted(d)))
    return dict(passed=True,qualification_complete=limit is None,head=head,target=target,
        actual_world_entry_registers=[T.regs(c)for c in starts],available_cuts=len(cuts),tested_cuts=len(cuts if limit is None else cuts[:limit]),
        vectors=dict(counts),witnesses=witness,retired_cells=sorted(retired),minimum_SP=minimum,
        source_old_new_publications=[oldpubs,newpubs],actual_worker_executed=False,
        all_R0R1_native0100_017A_SMC33_AXYP_SP_outerliveframe_private_hardware_exact_at_AC0D=True,
        every_own_RTI_R0R1_SMC_liveframe_and_live_stub_returnword_preserved=True,
        old_new_mapper_or_hardware_value_normalizations=[],endpoint_state_exclusions_only_07EE=True)


def save(data):
    OUT.parent.mkdir(parents=True,exist_ok=True)
    with OUT.open('w',encoding='utf-8',newline='\n')as f:
        json.dump(data,f,separators=(',',':'));f.write('\n');f.flush();os.fsync(f.fileno())
    print('PUBLIC_PACK_ISR_CHECKPOINT '+json.dumps(dict(stages=list(data['stages']),SHA256=H(OUT.read_bytes()),passed=data['passed'])),flush=True)


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser();ap.add_argument('--heads',nargs='+',type=lambda s:int(s,0));ap.add_argument('--limit',type=int);args=ap.parse_args()
    assert H(Path(Core.__file__).read_bytes())==CORE_SHA
    raw=C.Begin.ROM.read_bytes();image,metadata=C.construction(raw)
    heads=sorted(C.COLD)if args.heads is None else args.heads
    with Core.context(image):
        captured,stop=Core.capture(raw,image);seeds=[q['movement_miss']for q in captured]
        before=Core.execution_bindings();source=Path(__file__).read_bytes()
        for head in heads:
            assert head in C.COLD
            result=stage(raw,image,metadata,head,seeds,args.limit)
            if args.limit is not None:print('PUBLIC_PACK_ISR_SMOKE '+json.dumps(result,separators=(',',':')),flush=True);continue
            data=json.loads(OUT.read_text())if OUT.exists()else dict(passed=False,qualification_complete=False,
                parent_SHA256=H(raw),candidate_SHA256=H(image),planned=sorted(C.COLD),stages={},
                source_SHA256=H(source),executed_source=source.decode(),bindings=before,
                source_CPU_only=True,Mesen=False,ROM_files=0,worker_executions=0,
                scope='Twelve source-API positive publicgate prefixes on actual warm16 FF busyWorld frame. OnlyentryPC/incoming016C/Dretargeted; noOperMode0, foreignowner, previous25 or privateworker execution.')
            assert data['source_SHA256']==H(source)and str(head)not in data['stages']
            data['stages'][str(head)]=result
            data['all12_prefixes_complete']=set(map(int,data['stages']))==set(C.COLD)
            assert all(H(Path(p).read_bytes())==h for p,h in before.items())and Path(__file__).read_bytes()==source
            save(data)


if __name__=='__main__':main()
