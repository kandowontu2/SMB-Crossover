"""Unsupported high selectors keep the original complete C1 fallback.

These are explicit source-API corruption fixtures based on one genuine frame,
not playable roster identities or invented cold worlds.
"""
import argparse
from collections import Counter
import sys

import check_shared_d6_movement_callbacks_1203 as Calls
Q,Main,C,T=Calls.Q,Calls.Main,Calls.C,Calls.T


def qualify(raw,image):
 counts=Counter();hist=Counter();dead=set();fail=[]
 with T.context():
  seed,unused=Calls.capture(raw,'SONIC')
  cases=[(owner,None)for owner in range(44,256)]
  cases.extend((owner,p)for owner in(44,255)for p in range(256))
  for owner,status in cases:
   pair=[Q.Clone.clone(seed,code)for code in(raw,image)]
   costs=[]
   for c in pair:
    c.memory[0x6002]=owner
    if status is not None:c.p=status
    T.clear(c.memory)
   try:
    for c in pair:
     before=c.processorCycles;T.execute(c,Q.callback_stop(seed));costs.append(c.processorCycles-before)
    diff=Q.differences(*pair);assert Q.exact(diff),(owner,status,diff)
    segments=[dict(start=0,end=len(c.memory.joint_io_writes),entry=(0xd6,0xa614),owner=owner)for c in pair]
    assert Main.normalized(pair[0].memory.joint_io_writes,[segments[0]],True)==Main.normalized(pair[1].memory.joint_io_writes,[segments[1]],False),(owner,status,'Exact retained mapper protocol')
    for i in range(0x17b,0x101+pair[0].sp):
     if list.__getitem__(pair[0].memory,i)!=list.__getitem__(pair[1].memory,i):dead.add(i)
    counts['all_unsupported'if status is None else'all_P']+=1;hist[costs[0]-costs[1]]+=1
   except(AssertionError,NotImplementedError)as error:
    fail.append(dict(owner=owner,P=status,error=repr(error)));break
 return dict(passed=not fail,cases=sum(counts.values()),case_counts=dict(counts),
  parent_SHA256=Q.H(raw),candidate_SHA256=Q.H(image),source_CPU_only=True,Mesen=False,
  all_high_unsupported_selectors_44_255=True,all256P_at44_and255=True,
  cycle_saving_histogram=dict(hist),rows=fail,retired_stack_cells_observed_different=sorted(dead),
  scope='Complete callback only, under a real near/SFC frame with unsupported source-API selector mutation. No gameplay identity, interrupt or future-reader qualification is claimed.')


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Q.Path,required=True);args=ap.parse_args()
 if sys.platform=='win32':
  import ctypes
  ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
  ctypes.windll.kernel32.SetPriorityClass.argtypes=(ctypes.c_void_p,ctypes.c_ulong)
  assert ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
 raw=Q.parent();image=C.compose(raw);result=qualify(raw,image)
 Q.save(args.output,'unsupported-high-callbacks',result,raw,image)
 if not result['passed']:raise SystemExit(1)
