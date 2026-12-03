"""UNQUALIFIED source-only WWF proxy prefix study, with one durable receipt.

All CPU fixtures/images stay in memory. Primitive dead stack history is
reported explicitly; complete callback/ISR lifetime is a separate gate.
"""
import argparse
from collections import Counter
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import compose_shared_wwf_proxy_empty_1203 as C
import check_shared_empty_sfx_mix_1202 as T

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/shared-wwf-side-study-1203/receipt.json'
H=lambda data:sha256(data).hexdigest()
NAMES=('HULK HOGAN','TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN',
       'RANDY SAVAGE','ANDRE THE GIANT')


def bindings():
    out={}
    for module in tuple(sys.modules.values()):
        name=getattr(module,'__file__',None)
        if not name:continue
        path=Path(name).resolve()
        if path.suffix=='.py' and (path.is_relative_to(ROOT) or module.__name__.startswith('py65')):
            key=path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()
            out[key]=H(path.read_bytes())
    return out


def save_stage(key,value):
    assert value['passed'] and value['source_CPU_only'] and not value['Mesen']
    value=dict(value,parent_SHA256=C.PARENT,source_SHA256=bindings(),
               executed_checker_SHA256=H(Path(__file__).read_bytes()))
    data=json.loads(OUT.read_text()) if OUT.exists() else dict(
        passed=False,source_CPU_only=True,Mesen=False,ROM_copies=0,qualified=False,
        parent_SHA256=C.PARENT,candidate_SHA256=value['candidate_SHA256'],stages={})
    assert not data['passed'] and data['parent_SHA256']==C.PARENT
    assert data['candidate_SHA256']==value['candidate_SHA256'] and key not in data['stages']
    data['stages'][key]=value
    data['pending']=['Independent ingress/reader and IRQ scratch domains',
                     'Complete callback and changed-cut ISR lifetime',
                     'Root private native/Downloads qualification']
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open('w',encoding='utf-8',newline='\n') as stream:
        json.dump(data,stream,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    return dict(path=OUT.relative_to(ROOT).as_posix(),SHA256=H(OUT.read_bytes()),
                passed=False,stages=list(data['stages']))


def fit(raw):
    image=C.compose(raw);p=C.program()
    return dict(passed=True,source_CPU_only=True,Mesen=False,candidate_SHA256=H(image),
        changed_extents=[dict(offset=at,bytes=len(old),old=old.hex(),new=new.hex())
                         for at,old,new in C.static_extents(raw)],
        actual_owned_prefix_bytes=53,used=53,spare=0,labels=p['labels'],
        occupied_307_bytes_unchanged=image[C.off(C.BANK,C.SLOW):C.off(C.BANK,C.END)]==raw[C.off(C.BANK,C.SLOW):C.off(C.BANK,C.END)],
        inverse_exact=C.inverse(image)==raw,all_CHR_private_packets_unchanged=image[1048592:]==raw[1048592:],
        new_RAM_bytes=0,ROM_files=0,
        scope='Only AEC2..AEF7. No long-reject reflow, table, packet, loader or owning admission change.')


class Flat(list):
    def __init__(self,raw):
        super().__init__([0]*65536);self.writes=[];self.rawtags=[0xFE,0xE0,2,0xFF]
        for bank,start in ((126,0x8000),(96,0xA000),(127,0xE000)):
            at=16+bank*8192;list.__setitem__(self,slice(start,start+8192),raw[at:at+8192])
    def __setitem__(self,key,value):
        if isinstance(key,int):self.writes.append((key,value&255))
        return super().__setitem__(key,value)


def primitive_pair(raw,image):
    return [T.Strict.Strict(memory=Flat(code),pc=C.START) for code in (raw,image)]


def primitive_seed(c,x,p,flag,scenario):
    m=c.memory
    # Explicit API fixture, not a naturally earned world state.
    for at in range(0x17B,0x200):list.__setitem__(m,at,(at*17+p)&255)
    for at in range(3,11):list.__setitem__(m,at,(at*37+p+x)&255)
    for at in (0xC810,0xC81F,0xC831):list.__setitem__(m,at,0xA5)
    for i in range(6):
        for base,value in ((0x10,flag),(0x17,0),(0x1F,0),(0xA5,1),(0x646,0),
                           (0x76,64),(0x5D,0),(0xCE,176),(0x46,1)):
            list.__setitem__(m,base+i,value)
    for at,value in ((0x75,48),(0x5C,0),(0xBD,176),(0xC02E,0),(0xC07A,200)):
        list.__setitem__(m,at,value)
    if x<6:
        edits={'ID8':(0x17+x,8),'ID12':(0x17+x,12),'ID21':(0x17+x,21),
               'state20':(0x1F+x,0x20),'Yhigh0':(0xA5+x,0),
               'box21':(0x646+x,21),'distant':(0x5D+x,3)}
        if scenario in edits:list.__setitem__(m,*edits[scenario])
    c.pc,c.sp,c.a,c.x,c.y,c.p=C.START,0xE0,(p*13+x)&255,x,(p*29+x)&255,p
    c.stPushWord(0x5AFF);c.processorCycles=0;m.writes.clear()
    return c.sp


def primitive_run(c):
    for _ in range(3000):
        if c.pc==0x5B00:return
        c.step()
    raise AssertionError(('Proxy API primitive bound',c.pc,c.sp))


def primitives(raw,kind):
    assert kind in ('zero','negative','positive')
    image=C.compose(raw);pair=primitive_pair(raw,image);hist=Counter();cases=0;dead=set()
    patterns=(('valid',1),('valid',127),('ID8',1),('ID12',1),('ID21',1),
              ('state20',1),('Yhigh0',1),('box21',1),('distant',1)) if kind=='positive' else (('valid',0 if kind=='zero' else 128),)
    xs=range(6) if kind=='positive' else range(256)
    with T.context():
        for scenario,flag in patterns:
            for x in xs:
                for status in range(256):
                    entry_sp=None;initial_R=None
                    for c in pair:
                        entry_sp=primitive_seed(c,x,status,flag,scenario)
                        initial_R=tuple(c.memory[3:11]);primitive_run(c)
                    a,z=pair;label=(kind,scenario,x,status,flag)
                    assert T.regs(a)==T.regs(z),(label,'Full AXYP/SP/PC',T.regs(a),T.regs(z))
                    assert tuple(a.memory[3:11])==tuple(z.memory[3:11])==initial_R
                    touched={at for c in pair for at,value in c.memory.writes}
                    differences={at for at in touched if a.memory[at]!=z.memory[at]}
                    retired=set(range(0x101+entry_sp-12,0x101+entry_sp))
                    assert differences<=retired,(label,'Only concrete retired local frame may differ',differences-retired)
                    dead.update(differences)
                    assert not any(0x100<=at<0x17B for at in differences)
                    assert a.memory[0x101+a.sp:0x200]==z.memory[0x101+z.sp:0x200]
                    private=lambda c:[q for q in c.memory.writes if 0xC000<=q[0]<0xE000]
                    assert private(a)==private(z),(label,'Ordered complete proxy/state stores')
                    assert private(z)[:4]==[(0xC821,x),(0xC810,0),(0xC81F,0),(0xC831,0)]
                    assert not any(0x2000<=at<0xC000 for at in touched),(label,'No MMIO/ROM writes')
                    hist[a.processorCycles-z.processorCycles]+=1;cases+=1
    return dict(passed=True,source_CPU_only=True,Mesen=False,candidate_SHA256=H(image),kind=kind,
        cases=cases,status_domain=list(range(256)),slot_domain=list(xs),patterns=patterns,
        cycle_saving_histogram=dict(hist),full_AXYP_and_live_frame_exact=True,
        all_native0100_017A_and_ordered_private_stores_exact=True,
        no_R_or_private_endpoint_waiver=True,retired_local_stack_differences=sorted(dead),
        dead_history_following_callback_lifetime_pending=bool(dead),
        scope='Declared source API primitive. Concrete retired local stack differences are reported, not a complete callback/ISR liveness proof.')


class Trace(T.Trace):
    def __init__(self):super().__init__();self.proxy=Counter()
    def run(self,c,stop):
        def watch(q):
            if T.point(q)==(C.BANK,C.START):self.proxy[q.x]+=1
        T.execute(c,stop,watch);self.end=T.regs(c);c.memory.joint_last_Main=self.end


def mains(raw,names=NAMES,warm=16,updates=2):
    image=C.compose(raw);rows=[]
    with T.context():
        for name in names:
            pair=[T.Q.P.start(code,name) for code in (raw,image)];hist=Counter();captures=Counter()
            for index in range(warm+updates):
                button=0 if index<warm or index%2==0 else 1
                traces=[Trace(),Trace()]
                costs=[T.B.main_step(m,button,tr) for m,tr in zip(pair,traces)]
                assert traces[0].end==traces[1].end,(name,index,'Main AXYP/SP/PC')
                assert T.J.state(pair[0])==T.J.state(pair[1]),(name,index,'All native/private state')
                assert T.peek(pair[0],0x100,0x17B)==T.peek(pair[1],0x100,0x17B)
                sp=traces[0].end[4]
                assert T.peek(pair[0],0x101+sp,0x200)==T.peek(pair[1],0x101+sp,0x200)
                for field in ('joint_io_writes','joint_reads','joint_oam_dma','ppu_log','ram_writes'):
                    assert getattr(pair[0],field)==getattr(pair[1],field),(name,index,field)
                assert not pair[0].blocked and not pair[1].blocked
                assert traces[0].proxy==traces[1].proxy
                assert costs[0][1]==costs[1][1],(name,index,'Leading native NMI unchanged')
                hist[costs[0][0]-costs[1][0]]+=1;captures.update(traces[1].proxy)
            rows.append(dict(name=name,paired_Main=warm+updates,saving_histogram=dict(hist),
                             actual_snapshot_calls_by_slot=dict(captures),warm=warm,measured_updates=updates))
    return dict(passed=True,source_CPU_only=True,Mesen=False,candidate_SHA256=H(image),rows=rows,
        full_native0100_017A_liveframe_private_SMC_hardware_exact=True,
        scope='Actual cold/menu/start, serial idle/Right Main; no ISR-cut, occupied gameplay or native-cadence qualification.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fit',action='store_true')
    parser.add_argument('--primitive',choices=('zero','negative','positive'))
    parser.add_argument('--names',nargs='+')
    parser.add_argument('--warm',type=int,default=16)
    parser.add_argument('--updates',type=int,default=2)
    args=parser.parse_args()
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=C.current_parent(T.ROM.read_bytes())
    if args.fit:
        print('WWF_PROXY_STAGE '+json.dumps(save_stage('fit',fit(raw)),separators=(',',':')),flush=True)
    if args.primitive:
        value=primitives(raw,args.primitive)
        print('WWF_PROXY_RESULT '+json.dumps(value,separators=(',',':')),flush=True)
        print('WWF_PROXY_STAGE '+json.dumps(save_stage('primitive_'+args.primitive,value),separators=(',',':')),flush=True)
    for name in args.names or ():
        value=mains(raw,names=(name,),warm=args.warm,updates=args.updates)
        print('WWF_PROXY_RESULT '+json.dumps(value,separators=(',',':')),flush=True)
        print('WWF_PROXY_STAGE '+json.dumps(save_stage('mains_'+name,value),separators=(',',':')),flush=True)
