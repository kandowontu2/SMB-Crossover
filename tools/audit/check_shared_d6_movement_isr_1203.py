"""Genuine D6 movement changed-cut IRQ/busy-NMI qualification.

One completed cohort is checkpointed at a time. Images and fixtures remain in
memory. Mapper differences require an exact foreground route or a byte-bound
interrupted-own-A restore; no port, status or private-footer mask exists.
"""
import argparse
import ast
from collections import Counter
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
from unittest.mock import patch

import check_shared_d6_movement_callbacks_1203 as Calls
import check_shared_d6_movement_main_1203 as Main
import check_shared_wwf_side_isr_1203 as Engine

Q,T,C=Calls.Q,Calls.T,Calls.C
Clone=Q.Clone
ROOT=Q.ROOT
OUT=ROOT/'build/shared-wwf-side-return-1203/receipt.json'
H=lambda b:sha256(b).hexdigest()
PINS={Q:'8485a02a3ad3124181ee07e925143b781298d95c28af91d54d487eea724c0522',
 Calls:'be051831be5ed5c39e68c484fe7d791cc3cc15f1e1e7d0167129d4fc7ac7cfd5',
 Main:'17767cc8158cc7baf01416e2e9235e646e2429fd861eb5a087ffff80fcf21bf5',
 C:'69f819b60b14f3f432b7bddec521f768306501e9d34b1d150bbe3fad8b0471b9'}
NAMES=Q.NAMES
PENDING={0x15d,0x15f,0x161,0x163,0x166,0x169,0x16b,0x16e,0x16f,0x172,0x175,0x178}


def protocol():
 for m,wanted in PINS.items():assert H(Path(m.__file__).read_bytes())==wanted,(m.__name__,'Frozen dependency changed')
 return {Path(m.__file__).resolve().relative_to(ROOT).as_posix():wanted for m,wanted in PINS.items()}


class Bus(Engine.Bus):
 def __init__(self,*a,**kw):
  self.d6_rows=[];self.d6_pending=None;self.d6_leading_NMI=()
  super().__init__(*a,**kw)


def observe(c):
 m=c.memory;p=T.point(c)
 if m.d6_pending is not None and(c.pc,c.sp)==m.d6_pending['stop']:
  m.d6_pending['end']=len(m.side_hw);m.d6_rows.append(m.d6_pending);m.d6_pending=None
 if p[0]==0xd6 and p[1]in C.OLD and m.d6_pending is None and not m.side_vector_active:
  m.d6_pending=dict(start=len(m.side_hw),entry=p,owner=list.__getitem__(m,0x6002),stop=Q.callback_stop(c))


class CPU(T.AuditCPU):
 def step(self):
  m=self.memory
  if isinstance(m,Bus):
   if self.pc==T.W.address(m.bundle,'IdleLoop'):
    m.d6_leading_NMI=tuple(m.side_hw);m.side_hw=[];m.d6_rows=[];m.d6_pending=None
    m.side_vector_interval=None
   observe(self);m.side_pc=T.point(self)
   m.side_opcode=T.peek(m,self.pc,self.pc+3).hex()
   if m.side_vector_active and m.side_pc in Engine.RESTORES:
    m.side_signature=T.peek(m,self.pc-4,self.pc+3).hex()
  return super().step()


def reset(m):
 T.clear(m);m.side_hw=[];m.side_scopes=[];m.side_active=None
 m.side_vector_interval=None;m.d6_rows=[];m.d6_pending=None;m.d6_leading_NMI=()


def run(c,stop):
 T.execute(c,stop);observe(c);c.memory.joint_last_Main=T.regs(c)


def hardware(pair,label):
 projected=[];rows=[]
 for c in pair:
  m=c.memory;lo,hi=m.side_vector_interval or(0,0)
  events=m.side_hw[:lo]+m.side_hw[hi:]
  ix=lambda n:n-(hi-lo if n>=hi else 0)
  regions=[dict(r,start=ix(r['start']),end=ix(r['end']))for r in m.d6_rows]
  assert m.d6_pending is None,(label,'Complete movement route required')
  projected.append([(at,v)for pc,at,v,op in events]);rows.append(regions)
 if pair[0].memory.side_vector_interval is not None:
  assert pair[0].memory.side_vector_events==pair[1].memory.side_vector_events,(label,'All ordered vector hardware writes',pair[0].memory.side_vector_events,pair[1].memory.side_vector_events)
 assert [(r['entry'],r['owner'])for r in rows[0]]==[(r['entry'],r['owner'])for r in rows[1]],(label,'Actual route identity')
 assert Main.normalized(projected[0],rows[0],True)==Main.normalized(projected[1],rows[1],False),(label,'Every retained foreground hardware transaction')
 return sum(4 for r in rows[0]if r['owner']>=37 and r['owner']!=41)


def endpoint(pair,label):
 diff=Q.differences(*pair);assert Q.exact(diff),(label,diff)
 return hardware(pair,label)


def interrupt(c,kind):
 assert list.__getitem__(c.memory,0x139)==255,('Genuine busy Main capture only',T.point(c))
 Engine.interrupt(c,kind)


def trace(seed,code):
 c=Clone.clone(seed,code);reset(c.memory);stop=Q.callback_stop(seed)
 points=[];cuts={};ordinals=Counter()
 for _ in range(30000):
  if(c.pc,c.sp)==stop:
   observe(c);return c,points,list(cuts.values())
  p=T.point(c);target=T.peek(c.memory,0x16c,0x16e);ordinals[p]+=1
  changed=p[0]==0xd6 and any(lo<=p[1]<lo+len(old)for lo,old in C.OLD.items())
  pending=c.pc in PENDING or p[0]in(0xf7,0xf8,0xfd,0xff)and 0xfe2c<=c.pc<0xfe34
  if changed or pending:
   snap=Clone.clone(c);row=(p,ordinals[p],target,snap);points.append(row)
   cuts.setdefault((p,c.sp,c.p&0xcf,target),row)
  c.step()
 raise AssertionError(('Movement callback instruction bound',T.point(c),c.sp,stop))


def reference(cut,oldpoints,seed):
 p,ordinal,target,c=cut
 if p[0]==0xd6:
  # The changed selector replaces the whole owned prefix. The original
  # matching entry is retained as a genuine trace, not reconstructed flags.
  return oldpoints[0][3],'original genuine selector entry'
 options=[q for q in oldpoints if q[0]==p and q[2]==target and q[3].sp in(c.sp,c.sp-3)]
 if options:
  # Ordinal is local to a target-keyed SFC phase, never a loose RAM-PC match.
  same=[q for q in options if q[1]==ordinal]
  picked=(same or options)[-1]
  return picked[3],'same mapped instruction and literal SFC target; canonical frame delta0/3'
 return oldpoints[0][3],'original genuine selector entry (new transport phase)'


def lifetime(pair,main_stop,label):
 memories=[c.memory for c in pair];typ=type(memories[0]);get,put=typ.__getitem__,typ.__setitem__
 dead={at for at in range(0x17b,0x101+pair[0].sp)if list.__getitem__(memories[0],at)!=list.__getitem__(memories[1],at)}
 written=[set(),set()]
 def side(m):return next((i for i,x in enumerate(memories)if x is m),None)
 def read(m,key):
  i=side(m)
  if i is not None and isinstance(key,int)and 0<=key<0x2000 and key&0x7ff in dead:
   assert key&0x7ff in written[i],(label,'Retired stack read before overwrite',hex(key),getattr(m,'side_pc',None))
  return get(m,key)
 def write(m,key,value):
  i=side(m)
  if i is not None and isinstance(key,int)and 0<=key<0x2000 and key&0x7ff in dead:written[i].add(key&0x7ff)
  return put(m,key,value)
 with patch.object(typ,'__getitem__',read),patch.object(typ,'__setitem__',write):
  for c in pair:run(c,main_stop)
  endpoint(pair,(label,'Full current Main'))
  for m in memories:reset(m);T.B.main_step(m,0,T.Trace())
  diff=Q.differences(*pair)
  # Main_step stores its actual final registers on each memory, rather
  # than mutating the earlier callback CPU object.
  from types import SimpleNamespace
  ends=[]
  for m in memories:
   a,x,y,p,sp,pc=m.joint_last_Main;ends.append(SimpleNamespace(memory=m,a=a,x=x,y=y,p=p,sp=sp,pc=pc))
  endpoint(ends,(label,'Following normal NMI/full Main'))
  assert memories[0].d6_leading_NMI==memories[1].d6_leading_NMI,(label,'All next normal-NMI literal hardware')
 return dead,dead-set.intersection(*(w&dead for w in written))


def stage(raw,name,limit=None):
 bindings=protocol();assert H(raw)==C.PARENT
 image=C.compose(raw);assert H(image)=='d018313a9c2f374b39c3d2936a2266be48bde113be9882b423a615ad5ecc8b46'
 with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.W,'ControllerBus',Bus):
  seed,main_stop=Calls.capture(raw,name);assert list.__getitem__(seed.memory,0x139)==255
  old,oldpoints,_=trace(seed,raw);new,newpoints,cuts=trace(seed,image)
  endpoint((old,new),(name,'Uninterrupted callback'))
  selected=cuts if limit is None else cuts[:limit]
  counts=Counter();witness=[];dead_all=set();unread=set();restores=Counter()
  for cut in selected:
   oldseed,why=reference(cut,oldpoints,seed);newseed=cut[3]
   witness.append(dict(new_PC=cut[0],ordinal=cut[1],target=cut[2].hex(),old_PC=T.point(oldseed),old_SP=oldseed.sp,new_SP=newseed.sp,reference=why))
   for kind in('irq','nmi'):
    if kind=='irq'and(oldseed.p|newseed.p)&4:counts['masked_irq']+=1;continue
    pair=[Clone.clone(oldseed,raw),Clone.clone(newseed,image)]
    for c in pair:
     T.clear(c.memory);c.memory.side_vector_interval=None
     # The trace starts mid-selector/SFC; retain the actual full callback
     # window so only its four proven mapper transactions can disappear.
     if c.memory.d6_pending is None:
      c.memory.d6_pending=dict(start=0,entry=(0xd6,seed.pc),owner=list.__getitem__(seed.memory,0x6002),stop=Q.callback_stop(seed))
     interrupt(c,kind);run(c,Q.callback_stop(seed))
    endpoint(pair,(name,kind,cut[0],'Callback'))
    d,u=lifetime(pair,main_stop,(name,kind,cut[0]));dead_all.update(d);unread.update(u)
    for c in pair:restores.update(str(p)for i,p in getattr(c.memory,'side_own_restores',()))
    counts[kind]+=1
 return dict(passed=True,qualification_complete=limit is None,source_CPU_only=True,Mesen=False,
  name=name,parent_SHA256=H(raw),candidate_SHA256=H(image),actual_NmiDisable=255,
  genuine_Main_seed=T.regs(seed),main_stop=main_stop,available_cuts=len(cuts),tested_cuts=len(selected),
  vectors=dict(counts),phase_witnesses=witness,retired_cells=sorted(dead_all),remaining_unread=sorted(unread),
  mirror_normalized_read_before_overwrite=0,exact_callback_current_and_next_Main=True,
  native0100_017A_all33SMC_liveframes_fullprivate_ordered_IO_exact=True,
  interrupted_own_A_restore_sites=dict(restores),individual_RTI_B_only=True,
  endpoint_P_masks=[],footer_masks=[],mapper_port_masks=[],source_bindings=bindings)


def save(data):
 OUT.parent.mkdir(exist_ok=True)
 with OUT.open('w',encoding='utf-8',newline='\n')as stream:
  json.dump(data,stream,separators=(',',':'));stream.write('\n');stream.flush();os.fsync(stream.fileno())
 print('D6_ISR_CHECKPOINT '+json.dumps(dict(passed=data['passed'],stages=list(data['stages']),SHA256=H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--names',nargs='+',default=list(NAMES));ap.add_argument('--limit',type=int);args=ap.parse_args()
 ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
 ctypes.windll.kernel32.SetPriorityClass.argtypes=(ctypes.c_void_p,ctypes.c_ulong)
 assert ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
 raw=Q.parent();source=H(Path(__file__).read_bytes())
 if args.limit is not None:
  print('D6_ISR_SMOKE '+json.dumps(stage(raw,args.names[0],args.limit),separators=(',',':')),flush=True)
 else:
  data=json.loads(OUT.read_text())if OUT.exists()else dict(passed=False,qualification_complete=False,
   parent_SHA256=H(raw),candidate_SHA256=H(C.compose(raw)),planned=list(NAMES),stages={},
   source_CPU_only=True,Mesen=False,ISR_source_SHA256=source)
  assert data['ISR_source_SHA256']==source
  for name in args.names:
   if name in data['stages']:continue
   data['stages'][name]=stage(raw,name)
   data['owned_Main_ISR_subset_complete']=set(data['stages'])==set(NAMES)
   # Source reader/admission/public-entry complements are separate gates;
   # completing these real Main cohorts alone cannot qualify the component.
   data['passed']=data['qualification_complete']=False
   data['bindings']=Q.bindings();data['executed_ISR_source']=Path(__file__).read_text()
   assert H(Path(__file__).read_bytes())==source;save(data)
