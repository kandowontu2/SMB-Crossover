"""Actual WWF Snapshot call/return and retired-stack continuation fixtures.

No writer or native runner. The guarded public call uses an actual post-Main
world; only its ordinary public API arguments/frame are constructed.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import check_shared_wwf_proxy_empty_1203 as Q
import check_shared_header_pair_1130 as Clone

T,C=Q.T,Q.C
H=lambda data:sha256(data).hexdigest()


def callback_stop(c):
    assert T.point(c)==(C.BANK,C.START)
    stop=int.from_bytes(T.peek(c.memory,0x101+c.sp,0x103+c.sp),'little')+1,c.sp+2
    assert stop[0] in (0xB349,0xAC8D),('Exact two source callers',stop)
    return stop


class Capture(T.Trace):
    def __init__(self):super().__init__();self.seeds=[];self.stop=None
    def run(self,c,stop):
        self.stop=stop
        def watch(q):
            if T.point(q)==(C.BANK,C.START):
                assert callback_stop(q)[0]==0xB349
                self.seeds.append(Clone.clone(q))
        T.execute(c,stop,watch);self.end=T.regs(c);c.memory.joint_last_Main=self.end


def capture(raw,name,warm=16,buttons=0):
    assert H(raw)==C.PARENT
    m=T.Q.P.start(raw,name)
    for _ in range(warm):T.B.main_step(m,0,T.Trace())
    trace=Capture();main,nmi=T.B.main_step(m,buttons,trace)
    assert len(trace.seeds)==6 and [c.x for c in trace.seeds]==list(range(6))
    assert all(list.__getitem__(c.memory,0x10+c.x)==0 for c in trace.seeds)
    return m,trace,dict(name=name,warm=warm,buttons=buttons,Main_cycles=main,NMI_cycles=nmi,
        snapshot_calls=6,NmiDisable=[list.__getitem__(c.memory,0x139) for c in trace.seeds])


class PublicCaptureCPU(T.AuditCPU):
    def step(self):
        m=self.memory
        if hasattr(m,'proxy_raw_entries') and T.point(self)==(C.BANK,C.START):
            m.proxy_raw_entries+=1
        if getattr(m,'proxy_capture_enabled',False) and T.point(self)==(C.BANK,0xAC45):
            m.proxy_capture_enabled=False
            m.proxy_public_seed=Clone.clone(self)
        return super().step()


def public_seed(raw,name='HULK HOGAN',x=0,status=0x31):
    assert H(raw)==C.PARENT
    with patch.object(T.N,'NesMPU',PublicCaptureCPU):
        m=T.Q.P.start(raw,name)
        for _ in range(4):T.B.main_step(m,0,T.Trace())
        ready=list.__getitem__(m,0x139)
        assert ready==0,('Real normal-ready post-Main public world',ready)
        m.proxy_capture_enabled=True;m.proxy_public_seed=None;m.proxy_raw_entries=0
        T.N.invoke(m,'WfProxySnapshot',a=0xB0,x=x,y=0x59,p=status)
        seed=m.proxy_public_seed
    assert seed is not None and T.point(seed)==(C.BANK,0xAC45)
    assert m.proxy_raw_entries==0, 'Normal-ready guarded public Snapshot declines before Raw prefix'
    assert list.__getitem__(seed.memory,0x139)==ready
    return seed,(0x5B00,224),dict(name=name,x=x,NmiDisable=ready,
        selected=list.__getitem__(seed.memory,0x6002),raw_snapshot_entries=0,
        context='Normal-ready guarded public Snapshot declines at original AuthC2 before Raw prefix')


def public_pair(seed,raw,image,stop,label):
    pair=[Clone.clone(seed),Clone.clone(seed,image)]
    for c in pair:T.clear(c.memory);T.execute(c,stop)
    endpoint(*pair,(label,'Complete declined guarded public call'))
    assert all(c.memory.proxy_raw_entries==0 for c in pair)
    assert T.peek(pair[0].memory,0x100,0x200)==T.peek(pair[1].memory,0x100,0x200)
    traces=[FollowingTrace(),FollowingTrace()]
    for c,tr in zip(pair,traces):T.clear(c.memory);T.B.main_step(c.memory,0,tr)
    assert traces[0].end==traces[1].end
    T.J.equal(pair[0].memory,pair[1].memory,(label,'Following normal NMI and Main'))
    for field in ('joint_reads','joint_io_writes','joint_oam_dma','ppu_log','ram_writes'):
        assert getattr(pair[0].memory,field)==getattr(pair[1].memory,field),(label,'Next',field)


def endpoint(a,z,label):
    assert T.regs(a)==T.regs(z),(label,'Complete raw AXYP/PC/SP',T.regs(a),T.regs(z))
    T.J.equal(a.memory,z.memory,label)
    assert T.peek(a.memory,0x100,0x17B)==T.peek(z.memory,0x100,0x17B)
    assert T.peek(a.memory,0x101+a.sp,0x200)==T.peek(z.memory,0x101+z.sp,0x200)
    for field in ('joint_reads','joint_io_writes','joint_oam_dma','ppu_log','ram_writes'):
        assert getattr(a.memory,field)==getattr(z.memory,field),(label,field)
    assert not a.memory.blocked and not z.memory.blocked


class FollowingTrace(T.Trace):
    def run(self,c,stop):
        T.execute(c,stop,lambda q:setattr(q.memory,'proxy_running_pc',T.point(q)))
        self.end=T.regs(c);c.memory.joint_last_Main=self.end


def callback_pair(seed,raw,image,label,status=None,continuation_stop=None):
    pair=[Clone.clone(seed),Clone.clone(seed,image)]
    if status is not None:
        for c in pair:c.p=status
    stop=callback_stop(pair[0]);entry_sp=pair[0].sp
    for c in pair:T.clear(c.memory);T.execute(c,stop)
    endpoint(*pair,(label,'Snapshot true caller return'))
    memories=[c.memory for c in pair]
    dead={i for i in range(0x17B,0x101+pair[0].sp)
          if list.__getitem__(memories[0],i)!=list.__getitem__(memories[1],i)}
    assert dead<=set(range(0x101+entry_sp-12,0x101+entry_sp))
    written=[set(),set()];events=[Counter(),Counter()]
    if continuation_stop is not None:
        kind=type(memories[0]);get,put=kind.__getitem__,kind.__setitem__
        def locate(m,key):
            if not isinstance(key,int) or not 0<=key<0x2000:return None
            side=next((i for i,n in enumerate(memories) if n is m),None)
            address=key&0x7FF
            return (side,address) if side is not None and address in dead else None
        def read(m,key):
            found=locate(m,key)
            if found is not None:
                side,address=found
                assert address in written[side],(label,'Retired frame read before overwrite',hex(key),hex(address),getattr(m,'proxy_running_pc',None))
                events[side]['reads']+=1
            return get(m,key)
        def write(m,key,value):
            found=locate(m,key)
            if found is not None:
                side,address=found;written[side].add(address);events[side]['writes']+=1
            return put(m,key,value)
        with patch.object(kind,'__getitem__',read),patch.object(kind,'__setitem__',write):
            for c in pair:
                T.execute(c,continuation_stop,lambda q:setattr(q.memory,'proxy_running_pc',T.point(q)))
                c.memory.joint_last_Main=T.regs(c)
            endpoint(*pair,(label,'Complete current Main or guarded public callback'))
            for m in memories:T.clear(m)
            traces=[FollowingTrace(),FollowingTrace()]
            costs=[T.B.main_step(m,0,tr) for m,tr in zip(memories,traces)]
            assert traces[0].end==traces[1].end and costs[0][1]==costs[1][1]
            T.J.equal(*memories,(label,'Next normal NMI and Main'))
            assert T.peek(memories[0],0x100,0x17B)==T.peek(memories[1],0x100,0x17B)
            for field in ('joint_reads','joint_io_writes','joint_oam_dma','ppu_log','ram_writes'):
                assert getattr(memories[0],field)==getattr(memories[1],field),(label,'Next',field)
    return dict(passed=True,dead=sorted(dead),
        remaining_unread_dead=sorted(dead-set.intersection(*written)) if continuation_stop is not None else sorted(dead),
        dead_read_before_overwrite=0 if continuation_stop is not None else None,
        continued=continuation_stop is not None,watch_events=[dict(q) for q in events])


def qualify(raw,names=Q.NAMES,all_status=True):
    image=C.compose(raw);rows=[];cases=0;continued=0;tracked=set();unread=set()
    with T.context():
        for name in names:
            completed,trace,baseline=capture(raw,name)
            for index,seed in enumerate(trace.seeds):
                result=callback_pair(seed,raw,image,(name,'Main Snapshot',index),continuation_stop=trace.stop)
                tracked.update(result['dead']);unread.update(result['remaining_unread_dead']);cases+=1;continued+=1
            if all_status:
                for status in range(256):
                    callback_pair(trace.seeds[0],raw,image,(name,'AllP',status),status=status);cases+=1
            seed,stop,public=public_seed(raw,name)
            public_pair(seed,raw,image,stop,(name,'Normal-ready public'));cases+=1;continued+=1
            rows.append(dict(name=name,actual_Main_calls=6,all_status_pairs=256 if all_status else 0,
                             normal_public=public,baseline=baseline))
    return dict(passed=True,source_CPU_only=True,Mesen=False,parent_SHA256=C.PARENT,candidate_SHA256=H(image),
        rows=rows,cases=cases,complete_current_and_next_NMI_Main_continuations=continued,
        explicit_retired_frame_bytes=sorted(tracked),remaining_unread_dead_history=sorted(unread),
        mirror_normalized_dead_read_before_overwrite=0,no_native_SMC_private_or_footer_waivers=True,
        exact_all_mapper_PPU_OAM_and_private_store_transactions=True,
        source_SHA256=H(Path(__file__).read_bytes()),qualified=False,
        scope='Actual Main Snapshot calls plus guarded public Snapshot on real normal-ready world. Finite detached API domains and changed-cut ISR are separate gates.')
