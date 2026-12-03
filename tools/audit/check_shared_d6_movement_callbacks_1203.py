"""Genuine D6 callback seeds plus factored P/A and each full-cookie fault.

Inputs mutated below are labelled source-API fixtures, not natural gameplay
or interrupt seeds. Complete returns keep all private fields and flags exact;
retired stack differences are reported for a separate future-reader proof.
"""
import argparse
from collections import Counter
import sys

import check_shared_d6_movement_1203 as Q
import check_shared_d6_movement_main_1203 as Main
C,T=Q.C,Q.T


def capture(raw,name,warm=16):
 m=T.Q.P.start(raw,name)
 for _ in range(warm):T.B.main_step(m,0,T.Trace())
 trace=Q.Capture();T.B.main_step(m,0,trace)
 assert trace.seeds,(name,'No genuine movement snapshot')
 return trace.seeds[0],trace.stop


def qualify(raw,image,name):
 counts=Counter();hist=Counter();dead=Counter();rows=[]
 with T.context():
  seed,main_stop=capture(raw,name)
  specs=[('natural',None,None)]
  specs.extend(('P',value,None)for value in range(256))
  specs.extend(('A',value,None)for value in range(256))
  specs.extend(('header',bank,at)for bank in(2,3)for at in range(16))
  for kind,value,at in specs:
   pair=[Q.Clone.clone(seed,code)for code in(raw,image)]
   for c in pair:
    if kind=='P':c.p=value
    elif kind=='A':c.a=value
    elif kind=='header':
     c.memory.ram[value][0x1fe0+at]^=1
     for win,tag in enumerate(tuple(c.memory.rawtags)):
      if tag==value:c.memory.raw_page(win,tag)
    T.clear(c.memory)
   costs=[]
   try:
    for c in pair:
     before=c.processorCycles;T.execute(c,Q.callback_stop(seed));costs.append(c.processorCycles-before)
    diff=Q.differences(*pair)
    assert Q.exact(diff),(name,kind,value,at,diff)
    owner=list.__getitem__(seed.memory,0x6002)
    segments=[dict(start=0,end=len(c.memory.joint_io_writes),entry=(0xd6,0xa614),owner=owner)for c in pair]
    assert Main.normalized(pair[0].memory.joint_io_writes,[segments[0]],True)==Main.normalized(pair[1].memory.joint_io_writes,[segments[1]],False),(name,kind,value,at,'Explicit mapper protocol')
    retired=[i for i in range(0x17b,0x101+pair[0].sp)
     if list.__getitem__(pair[0].memory,i)!=list.__getitem__(pair[1].memory,i)]
    dead.update(retired)
    if kind in('natural','header'):
     for c in pair:T.execute(c,main_stop)
     end=Q.differences(*pair);assert Q.exact(end),(name,kind,value,at,'Actual Main continuation',end)
    hist[costs[0]-costs[1]]+=1;counts[kind]+=1
   except (AssertionError,NotImplementedError)as error:
    rows.append(dict(kind=kind,value=value,offset=at,passed=False,error=repr(error)))
    break
 return dict(passed=not rows,name=name,source_CPU_only=True,Mesen=False,
  parent_SHA256=Q.H(raw),candidate_SHA256=Q.H(image),cases=sum(counts.values()),
  case_counts=dict(counts),cycle_saving_histogram=dict(hist),rows=rows,
  retired_stack_cells_observed_different={hex(k):v for k,v in sorted(dead.items())},
  future_retired_stack_reader_proof_pending=True,
  full_private_RAM_native0100_017A_all33SMC_AXYP_SP_live_frames_and_ordered_IO_exact=True,
  scope='One actual warm callback seed per class; independent all256 P/A source-API fixtures and32 single-byte header poisons. Natural plus32faults continue through actual enclosing Main; input P/A mutations are not advertised as genuine IRQ/NMI fixtures.')


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--names',nargs='+',default=list(Q.NAMES));ap.add_argument('--output',type=Q.Path,required=True);args=ap.parse_args()
 if sys.platform=='win32':
  import ctypes
  ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
  ctypes.windll.kernel32.SetPriorityClass.argtypes=(ctypes.c_void_p,ctypes.c_ulong)
  assert ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
 raw=Q.parent();image=C.compose(raw)
 for name in args.names:
  result=qualify(raw,image,name);Q.save(args.output,'callback-domain:'+name,result,raw,image)
  if not result['passed']:raise SystemExit(1)
