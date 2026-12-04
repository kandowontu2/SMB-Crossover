"""Genuine busy-Main frame-cache IRQ/NMI and retired-history qualification.

No image files or emulator. Old references have the same literal hardware
maps, mapper shadows, I/SFC phase, completed application state and ordered
hardware prefix. Cookie comparisons are readonly; no mapper port is masked.
Only the newly proposed07EE field is outside old/new state equality.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

import check_shared_ff_frame_cache_main_1203 as Main
import check_shared_header_pair_1130 as Clone

C,T=Main.C,Main.T
ROOT=C.ROOT
OUT=ROOT/'build/ff-lease-ram-source-1203/receipt.json'
H=lambda q:sha256(q).hexdigest()
PINS={C:'1afc8376d2bad04b469ea49c0db26f97406fc49cc057d5a6458b18f57c4cdaeb',
 Main:'c9ddf77c298987117e37482aa856b668559d87141b62927aeaa975d28c8580b9'}
ROOTS={'heartbeat':(0xbe,0xb457),'movement_miss':(0xbe,0xb400),
       'head_hit':(0xbe,0xb41e),'graphics_hit':(0xbe,0xb403),'end':(0xbf,0xb400)}
CAPTURE=None


class Bus(Main.Bus):
    def __init__(self,*a,**kw):
        self.frame_pc=None;self.frame_vector=False
        super().__init__(*a,**kw)


class CPU(T.AuditCPU):
    def step(self):
        m=self.memory
        if isinstance(m,Bus):
            m.frame_pc=T.point(self)
            if CAPTURE is not None:CAPTURE(self)
        return super().step()


@contextmanager
def context(image):
    Main.TRIAL=H(image)
    with T.context(),patch.object(T.W,'ControllerBus',Bus),\
         patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
         patch.object(T.J.Scan,'CompleteMain',Main.Trace),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
        yield


def pins():
    for module,digest in PINS.items():assert H(Path(module.__file__).read_bytes())==digest,(module.__name__,'Frozen source')
    return {str(Path(m.__file__).resolve()):h for m,h in PINS.items()}


def execution_bindings():
    result=pins()
    for module in tuple(sys.modules.values()):
        name=getattr(module,'__file__',None)
        if name:
            path=Path(name).resolve()
            if path.is_relative_to(ROOT)and path.suffix=='.py'and path.is_file():result[path.as_posix()]=H(path.read_bytes())
    return result


def snap(c):
    z=Clone.clone(c)
    # Clone clears four generic observation arrays. Preserve the exact
    # completed prefix for phase matching and interrupted full callbacks.
    for name in('writes','ram_writes','ppu_log','blocked'):
        setattr(z.memory,name,list(getattr(c.memory,name)))
    return z


def app(m):
    before=list.__getitem__(m,C.LEASE)
    try:
        list.__setitem__(m,C.LEASE,0)
        return T.J.state(m),T.peek(m,0x100,0x140)
    finally:list.__setitem__(m,C.LEASE,before)


def phase(c):
    m=c.memory
    return (tuple(m.rawtags),list.__getitem__(m,0x145),list.__getitem__(m,0x7da1),c.p&4,
            T.peek(m,0x15a,0x17b),list.__getitem__(m,0x139))


def prefix(m):
    return tuple(m.joint_io_writes),tuple(m.joint_reads),tuple(m.ppu_log),tuple(m.ram_writes),tuple(m.joint_oam_dma)


def capture(raw,image,name='FF FIGHTER'):
    global CAPTURE
    models=[];seeds=[];stops=[]
    Main.COOKIE=raw[C.off(62,0xaf0e):C.off(62,0xaf0e)+16]
    for code in(raw,image):
        m=T.Q.P.start(code,name)
        for _ in range(16):T.B.main_step(m,0,Main.Trace())
        local={}
        def collect(c):
            for key,p in ROOTS.items():
                # BF:B400 also admits the Main-begin forwarding arm. The
                # real end caller suppliesA0/Z1 and takes its BEQB41B.
                eligible=key!='end' or(c.a==0 and c.p&2)
                if eligible and key not in local and T.point(c)==p:local[key]=snap(c)
        CAPTURE=collect
        class Captured(Main.Trace):
            def run(self,cpu,stop):self.stop=stop;return super().run(cpu,stop)
        tr=Captured()
        try:T.clear(m);T.B.main_step(m,0,tr)
        finally:CAPTURE=None
        assert set(local)==set(ROOTS),(name,'Missing genuine Main roots',set(ROOTS)-set(local))
        assert all(list.__getitem__(s.memory,0x139)==255 for s in local.values())
        models.append(m);seeds.append(local);stops.append(tr.stop)
    assert stops[0]==stops[1]
    Main.compare(*models,(name,'Actual warm16 capture Main'),[m.joint_last_Main for m in models])
    return seeds,stops[0]


def callback_stop(c):
    word=int.from_bytes(T.peek(c.memory,0x101+c.sp,0x103+c.sp),'little')
    return ((word+1)&0xffff,(c.sp+2)&255)


def trace(seed,metadata,new):
    c=snap(seed);T.clear(c.memory);stop=callback_stop(seed);points=[];cuts=[];seen=set();ordinals=Counter()
    changed=[(tag,start,start+n) for tag in(0xbe,) for _,start,n in metadata['helpers']]
    changed+=[(0xbf,C.End.START,C.End.END)]
    changed+=[(0xbe,pc,pc+3)for pc in(0xb457,0xb48e,0xb057,0xb0d9,0xb127,0xb31d)]
    for _ in range(90000):
        if(c.pc,c.sp)==stop:return c,points,cuts
        p=T.point(c);ordinals[p]+=1
        relevant=(p[0]==0xbe and(0xaa2d<=p[1]<0xaa80 or any(tag==p[0]and lo<=p[1]<hi for tag,lo,hi in changed)))or\
                 (p[0]==0xbf and 0xb400<=p[1]<0xb45f)
        if relevant:
            key=(p,c.sp,phase(c),tuple(c.memory.joint_io_writes))
            if key not in seen:
                seen.add(key);s=snap(c);points.append((p,ordinals[p],s))
                if new and any(tag==p[0]and lo<=p[1]<hi for tag,lo,hi in changed):cuts.append((p,ordinals[p],s))
        c.step()
    raise AssertionError(('Actual callback bound',T.point(c),c.sp,stop))


def match(cut,oldpoints,key):
    p,ordinal,z=cut
    options=[q for q in oldpoints if phase(q[2])==phase(z)and prefix(q[2].memory)==prefix(z.memory)]
    options=[q for q in options if app(q[2].memory)==app(z.memory)]
    assert options,('No genuine old map/I/SFC/application/prefix phase',key,p,ordinal,phase(z),
        [(q[0],q[2].sp,phase(q[2]))for q in oldpoints][:8])
    # Same unchanged instruction first; then the closest canonical stack
    # depth. The selected exact mappedPC/ordinal is retained per vector.
    q=min(options,key=lambda q:(q[0]!=p,abs(q[2].sp-z.sp),q[0][1]!=0xaa69,q[1]))
    return q


def interrupt(c,kind,pending):
    m=c.memory;before=T.regs(c);stop=(c.pc,c.sp)
    live=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x15a,0x17b)
    maps=tuple(m.rawtags);shadows=T.peek(m,0x140,0x15a)
    cshadow=list.__getitem__(m,0x7da1);nd=list.__getitem__(m,0x139)
    assert nd in(0,255),'Only actual reached busy/just-published Main state'
    if kind=='irq':
        list.__setitem__(m,0x5204,pending)
        if c.p&4:return None
    start=len(m.joint_io_writes);m.frame_vector=True
    try:getattr(c,kind)();T.execute(c,stop)
    finally:m.frame_vector=False
    after=T.regs(c)
    arch=lambda q:q[:3]+(q[3]&~0x10,)+q[4:]
    assert arch(before)==arch(after),('Individual RTI (hardwareB only)',kind,before,after)
    assert T.peek(m,0x101+c.sp,0x200)==live and T.peek(m,0x15a,0x17b)==smc
    assert tuple(m.rawtags)==maps and T.peek(m,0x140,0x15a)==shadows and list.__getitem__(m,0x7da1)==cshadow
    return (start,len(m.joint_io_writes)),(before[3],after[3]),nd


def endpoint(pair,label):
    Main.compare(*(c.memory for c in pair),label,[T.regs(c)for c in pair])


def lifetime(pair,stop,label):
    memories=[c.memory for c in pair];typ=type(memories[0]);read,write=typ.__getitem__,typ.__setitem__
    cells={at for at in range(0x17b,0x101+pair[0].sp)if list.__getitem__(memories[0],at)!=list.__getitem__(memories[1],at)}
    written=[set(),set()]
    def locate(m,key):
        if not isinstance(key,int)or not 0<=key<0x2000 or key&0x7ff not in cells:return None
        side=next((i for i,q in enumerate(memories)if m is q),None)
        return None if side is None else(side,key&0x7ff)
    def rd(m,key):
        q=locate(m,key)
        if q is not None:assert q[1]in written[q[0]],(label,'Retired read before overwrite',hex(key),m.frame_pc)
        return read(m,key)
    def wr(m,key,value):
        q=locate(m,key)
        if q is not None:written[q[0]].add(q[1])
        return write(m,key,value)
    with patch.object(typ,'__getitem__',rd),patch.object(typ,'__setitem__',wr):
        for c in pair:T.execute(c,stop);c.memory.joint_last_Main=T.regs(c)
        endpoint(pair,(label,'Complete current Main'))
        traces=[]
        for m in memories:
            tr=Main.Trace();T.clear(m);T.B.main_step(m,0,tr);traces.append(tr)
        Main.compare(*memories,(label,'Following normal NMI/Main'),[tr.end for tr in traces])
    return cells,cells-set.intersection(*written)


def stage(raw,image,metadata,key,seeds,main_stop,limit=None):
    old,points,_=trace(seeds[0][key],metadata,False)
    new,_,cuts=trace(seeds[1][key],metadata,True)
    assert callback_stop(seeds[0][key])==callback_stop(seeds[1][key])
    endpoint((old,new),(key,'Uninterrupted actual callback'))
    assert cuts,(key,'No changed cut reached')
    rows=[];counts=Counter();retired=set();unread=set()
    for p,ordinal,z in cuts if limit is None else cuts[:limit]:
        oldp,oldordinal,a=match((p,ordinal,z),points,key)
        for kind,pending in(('nmi',0),('irq',0),('irq',128)):
            pair=[snap(a),snap(z)]
            vectors=[interrupt(c,kind,pending)for c in pair]
            assert(vectors[0]is None)==(vectors[1]is None)
            if vectors[0]is None:counts['masked_irq']+=1;continue
            v0,v1=vectors
            assert pair[0].memory.joint_io_writes[slice(*v0[0])]==pair[1].memory.joint_io_writes[slice(*v1[0])],(key,p,'Every literal vector hardware transaction')
            for c in pair:T.execute(c,callback_stop(seeds[0][key]))
            label=(key,p,ordinal,kind,pending)
            endpoint(pair,(label,'Complete callback'))
            d,u=lifetime(pair,main_stop,label);retired.update(d);unread.update(u)
            counts[f'{kind}_{pending}']+=1
            rows.append(dict(candidate_PC=p,candidate_ordinal=ordinal,original_PC=oldp,original_ordinal=oldordinal,
                original_SP=a.sp,candidate_SP=z.sp,phase=list(phase(z)[:4]),vector=kind,pending=pending,
                NmiDisable=v1[2],individual_P_before_after=[v0[1],v1[1]],retired=sorted(d),remaining_unread=sorted(u)))
        if len(rows)%18==0:print('FRAME_CACHE_ISR_PROGRESS '+json.dumps(dict(stage=key,vectors=dict(counts))),flush=True)
    return dict(passed=True,qualification_complete=limit is None,stage=key,tested_cuts=len(cuts if limit is None else cuts[:limit]),
        available_cuts=len(cuts),vectors=dict(counts),witnesses=rows,retired_cells=sorted(retired),remaining_unread=sorted(unread),
        literal_all_mapper_and_hardware_events_exact=True,individual_RTI_only_hardware_B=True,
        exact_all_native0100_017A_SMC33_liveframe_private_and_callback_current_next_Main=True,
        mirror_normalized_retired_read_before_overwrite=0,state_exclusion_only_dedicated_07EE=True)


def save(data):
    OUT.parent.mkdir(parents=True,exist_ok=True)
    with OUT.open('w',encoding='utf-8',newline='\n')as stream:
        json.dump(data,stream,separators=(',',':'));stream.write('\n');stream.flush();os.fsync(stream.fileno())
    print('FRAME_CACHE_ISR_CHECKPOINT '+json.dumps(dict(stages=list(data['stages']),SHA256=H(OUT.read_bytes()),passed=data['passed'])),flush=True)


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser();ap.add_argument('--stages',nargs='+',default=list(ROOTS));ap.add_argument('--limit',type=int);args=ap.parse_args()
    before=pins();raw=C.Begin.ROM.read_bytes();image,metadata=C.construction(raw)
    assert metadata['candidate_SHA256'].startswith('4163414f')
    with context(image):
        seeds,stop=capture(raw,image)
        executed=execution_bindings();source=Path(__file__).read_bytes()
        for key in args.stages:
            result=stage(raw,image,metadata,key,seeds,stop,args.limit)
            assert pins()==before
            if args.limit is not None:print('FRAME_CACHE_ISR_SMOKE '+json.dumps(result,separators=(',',':')),flush=True);continue
            data=json.loads(OUT.read_text())if OUT.exists()else dict(passed=False,qualification_complete=False,
                parent_SHA256=H(raw),candidate_SHA256=H(image),planned=list(ROOTS),stages={},source_CPU_only=True,Mesen=False,
                ROM_files=0,output_files=1,source_SHA256=H(source),bindings=executed,
                executed_checker_source=source.decode(),metadata=metadata,
                scope='Real warm16 FF Main heartbeat, scoped miss/hits and actual Main-end publication. Public/cold/previous25 complements are separately owned. Old references require exact literal A/C hardware/shadows, I/SFC, application and completed ordered-I/O phase; no mapper-value normalization.',
                metadata_symbols_SHA256=H(json.dumps(T.W.Symbols.bundle(),sort_keys=True,default=str).encode()))
            assert data['source_SHA256']==H(Path(__file__).read_bytes())
            assert all(H(Path(p).read_bytes())==h for p,h in executed.items())
            assert key not in data['stages'];data['stages'][key]=result;save(data)


if __name__=='__main__':main()
