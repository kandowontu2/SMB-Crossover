"""Separate genuine cold/menu/Main D6 pairs and explicit mapper edit ledger."""
import argparse
from collections import Counter
from types import SimpleNamespace
from unittest.mock import patch
import sys

import check_shared_d6_movement_1203 as Q
C,T=Q.C,Q.T


class Trace(T.Trace):
 def __init__(self):super().__init__();self.pending=None;self.rows=[]
 def run(self,c,stop):
  def watch(q):
   m=q.memory;p=T.point(q)
   if self.pending is not None and(q.pc,q.sp)==self.pending['stop']:
    self.pending['end']=len(m.joint_io_writes)
    self.pending['cycles']=q.processorCycles-self.pending.pop('start_cycles')
    self.rows.append(self.pending);self.pending=None
   if p[0]==0xd6 and p[1]in C.OLD:
    assert self.pending is None,('Unexpected recursive movement selector',p)
    self.pending=dict(start=len(m.joint_io_writes),entry=p,owner=list.__getitem__(m,0x6002),
     stop=Q.callback_stop(q),start_cycles=q.processorCycles)
  T.execute(c,stop,watch);assert self.pending is None
  self.end=T.regs(c);c.memory.joint_last_Main=self.end


def normalized(events,rows,old):
 result=[];end=0
 for row in rows:
  start,stop=row['start'],row['end'];assert end<=start<=stop<=len(events)
  result.extend(events[end:start]);part=events[start:stop]
  if row['owner']>=37 and row['owner']!=41:
   if old:
    assert part[:4]==[(0x5115,0xdd),(0x5115,0xfc),(0x5115,0xcf),(0x5115,0xc1)],('Old exact prefix',row,part[:4])
    assert part[-2:]==[(0x5115,0xcf),(0x5115,0xd6)],('Old exact return',row,part[-2:])
    part=part[3:-2]+part[-1:]
   else:
    assert part[0]==(0x5115,0xc1)and part[-1]==(0x5115,0xd6),('New exact prefix/return',row,part)
  result.extend(part);end=stop
 result.extend(events[end:]);return result


def endpoint(models,traces,label):
 cpus=[]
 for m in models:
  a,x,y,p,sp,pc=m.joint_last_Main
  cpus.append(SimpleNamespace(memory=m,a=a,x=x,y=y,p=p,sp=sp,pc=pc))
 diff=Q.differences(*cpus);assert Q.exact(diff),(label,diff)
 assert [(q['entry'],q['owner'])for q in traces[0].rows]==[(q['entry'],q['owner'])for q in traces[1].rows],(label,'Same actual queries')
 assert normalized(models[0].joint_io_writes,traces[0].rows,True)==normalized(models[1].joint_io_writes,traces[1].rows,False),(label,'Literal ordered I/O except four exact eliminated maps/query')
 return dict(passed=True,queries=len(traces[0].rows),
  old_callback_cycles=[q['cycles']for q in traces[0].rows],new_callback_cycles=[q['cycles']for q in traces[1].rows],
  eliminated_maps=sum(4 for q in traces[0].rows if q['owner']>=37 and q['owner']!=41),
  AXYP_liveframe_native0100_017A_all33SMC_allprivate_and_ordered_peripherals_exact=True)


def qualify(raw,image,name,updates=18):
 with T.context():
  original=T.B.main_step;last=[]
  def startup(m,pad,trace=None):
   # Each final cold Main is checked with its leading real normal NMI;
   # earlier cold transactions are not relabelled as a whole-cold I/O proof.
   T.clear(m);q=Trace();result=original(m,pad,q);m.d6_cold_trace=q;return result
  with patch.object(T.B,'main_step',startup):models=[T.Q.P.start(code,name)for code in(raw,image)]
  cold=endpoint(models,[m.d6_cold_trace for m in models],(name,'Actual cold end'))
  hist=Counter();nmis=Counter();calls=0;costs=[]
  for update in range(updates):
   for m in models:T.clear(m)
   traces=[Trace(),Trace()];pad=0 if update<16 else 1
   measured=[T.B.main_step(m,pad,traces[i])for i,m in enumerate(models)]
   result=endpoint(models,traces,(name,'Main',update,pad))
   assert measured[0][1]==measured[1][1],(name,update,'Normal NMI cost')
   delta=measured[0][0]-measured[1][0];hist[delta]+=1;nmis[measured[0][1]]+=1;calls+=result['queries']
   costs.append(dict(update=update,pad=pad,saved=delta,**result))
 return dict(passed=True,name=name,parent_SHA256=Q.H(raw),candidate_SHA256=Q.H(image),
  source_CPU_only=True,Mesen=False,paired_Main=updates,source_Main_savings=dict(hist),
  normal_NMI_costs=dict(nmis),actual_D6_queries=calls,cold_end=cold,rows=costs,
  scope='Separate genuine cold/menu/Start endpoints plus16idle+2Right Main. Literal I/O ledger removes only DD/FC/CF prefix maps and CF return map. No normal-Main cadence or universal all-stage claim.')


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--names',nargs='+',default=list(Q.NAMES));ap.add_argument('--output',type=Q.Path,required=True);args=ap.parse_args()
 if sys.platform=='win32':
  import ctypes
  ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
  ctypes.windll.kernel32.SetPriorityClass.argtypes=(ctypes.c_void_p,ctypes.c_ulong)
  assert ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
 raw=Q.parent();image=C.compose(raw)
 for name in args.names:
  result=qualify(raw,image,name);Q.save(args.output,'Main:'+name,result,raw,image)
