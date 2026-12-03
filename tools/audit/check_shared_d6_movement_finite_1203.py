"""Factored native-code selector/ABI proof, stopping before owning services.

All256 selectors and alternate bytes, all256 P and independent all256 A/X/Y
domains are covered without pretending an arbitrary tuple is a cold world.
The high route deliberately has a three-byte shallower C1 entry; its complete
return/lifetime proof is separate. No RAM, private packet or output ROM.
"""
import argparse
from collections import Counter
import json
import sys

import check_shared_d6_movement_1203 as Q
C,T=Q.C,Q.T
PARENTS={(0xdd,0xa0b0),(0xd1,0xa0b2),(0xd7,0xa352),(0xd5,0xb400),
 (0xd4,0xb420),(0xc1,0xb08c)}


class NativeBus(list):
 def __init__(self,raw,template):
  super().__init__([0]*65536);self.raw=raw;self.writes=[]
  self.rawtags=[0xfe,0xd6,0xf0,0xff]
  for win,tag in enumerate(self.rawtags):self.map(win,tag)
  list.__setitem__(self,slice(0x15a,0x17b),template)
 def map(self,win,tag):
  self.rawtags[win]=tag
  at=C.OFF(tag,0xa000);lo=0x8000+8192*win
  list.__setitem__(self,slice(lo,lo+8192),self.raw[at:at+8192])
 def __setitem__(self,at,value):
  if isinstance(at,int):
   value&=255;self.writes.append((at,value))
   if 0x5114<=at<=0x5117:self.map(at-0x5114,value)
  return list.__setitem__(self,at,value)


def expected(entry,owner,alt):
 if owner==41:return 0xd4,0xb420
 if entry==0xa614 and owner==10 and alt&0x44==0x40:return 0xd5,0xb400
 if owner==14:return 0xd1,0xa0b2
 if owner==19:return 0xd7,0xa352
 if owner>=37:return 0xc1,0xb08c
 return 0xdd,0xa0b0


def seed(m,entry,owner,alt,regs):
 a,x,y,p=regs
 m.map(1,0xd6)
 list.__setitem__(m,slice(0,0x8000),bytes((i*37+19)&255 for i in range(0x8000)))
 list.__setitem__(m,slice(0x15a,0x17b),m.template)
 list.__setitem__(m,0x145,0xd6)
 list.__setitem__(m,0x6002,owner);list.__setitem__(m,0x5fe5,alt)
 c=T.Strict.Strict(memory=m,pc=entry);c.a,c.x,c.y,c.p,c.sp=a,x,y,p,233
 c.stPushWord(0xa51d);m.writes.clear()
 return c


def run(c,target):
 for _ in range(1500):
  if T.point(c)==target:return
  assert c.memory[c.pc],('Prefix BRK',T.point(c),c.sp)
  c.step()
 raise AssertionError(('Prefix bound',T.point(c),target))


def qualify(raw,image):
 C.guard(raw);C.guard(image,True);assert C.inverse(image,C.PARENT)==raw
 with T.context():
  world=T.Q.P.start(raw,'SONIC')
  template=T.peek(world,0x15a,0x17b)
  pair=[NativeBus(code,template)for code in(raw,image)]
  for m in pair:m.template=template
  costs=Counter();targets=Counter();cases=0;hist={}
  def check(entry,owner,alt,regs,label):
   nonlocal cases
   target=expected(entry,owner,alt)
   cpus=[seed(m,entry,owner,alt,regs)for m in pair]
   for c in cpus:run(c,target)
   a,z=cpus;high=target==(0xc1,0xb08c)
   assert T.regs(a)[:4]==T.regs(z)[:4],(label,'AXYP',T.regs(a),T.regs(z))
   assert a.sp+(3 if high else 0)==z.sp,(label,'Exact typed stack delta')
   assert T.peek(a.memory,0x101+z.sp,0x200)==T.peek(z.memory,0x101+z.sp,0x200),(label,'Common absolute live frame')
   before=T.peek(a.memory,0,0x17b)+T.peek(a.memory,0x200,0x8000)
   after=T.peek(z.memory,0,0x17b)+T.peek(z.memory,0x200,0x8000)
   assert before==after,(label,'Native0100..017A/SMC/application')
   assert a.memory.rawtags==z.memory.rawtags,(label,'Final maps')
   allowed={0x145,0x162,0x16a,0x16c,0x16d,0x179,0x5115}
   for c in cpus:
    assert not[(at,v)for at,v in c.memory.writes if at not in allowed and not 0x17b<=at<0x200],(label,'Unexpected application write')
   old=tuple(e for e in a.memory.writes if e[0]==0x5115)
   new=tuple(e for e in z.memory.writes if e[0]==0x5115)
   assert old==(((0x5115,0xdd),(0x5115,0xfc),(0x5115,0xcf),(0x5115,0xc1))if high else((0x5115,target[0]),)),(label,'Old mapper',old)
   assert new==((0x5115,target[0]),),(label,'New mapper',new)
   delta=a.processorCycles-z.processorCycles
   costs[delta]+=1;targets[str(target)]+=1;cases+=1
   hist.setdefault(str((entry,owner,alt)),set()).add(delta)
  seeds=((0,0,0,0x20),(0x55,7,14,0x69),(255,255,255,0xe1),(0x81,5,9,0x25))
  for entry in C.OLD:
   for owner in range(256):
    for r in seeds:check(entry,owner,0,r,('all owners',entry,owner,r))
   for alt in range(256):
    for r in seeds:check(entry,10,alt,r,('all alt',entry,alt,r))
   for p in range(256):
    for owner in(0,10,14,19,37,41,43,255):
     check(entry,owner,0x40,(0x81,0x55,0xa7,p),('all P',entry,owner,p))
   for value in range(256):
    for owner in(0,43):
     for r in((value,0x55,0xa7,0x61),(0x81,value,0xa7,0x61),(0x81,0x55,value,0x61)):
      check(entry,owner,0,r,('independent AXY',entry,owner,value,r))
 return dict(passed=True,cases=cases,source_CPU_only=True,Mesen=False,
  parent_SHA256=Q.H(raw),candidate_SHA256=Q.H(image),all256_selected_owner_values=True,
  all256_alternate_bytes_for_only_dependent_raw10=True,all256P_each_eight_route_classes_both_entries=True,
  all256_A_X_Y_independent_for_low_and_high_routes_both_entries=True,
  entry_points=['D6:A614','D6:A73D'],untouched_Mini15=True,
  target_counts=dict(targets),cycle_saving_histogram=dict(costs),
  exact_AXYP_native0100_017A_all33SMCs_maps_and_common_live_payload=True,
  owning_C1_sp_delta=3,
  scope='Native-code finite prefix only; actual owner/auth body, complete return, interrupts and future retired stack lifetime are separate gates. No arbitrary all-pointer or cross-product input claim.')


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Q.Path,required=True);args=ap.parse_args()
 if sys.platform=='win32':
  import ctypes
  ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
  ctypes.windll.kernel32.SetPriorityClass.argtypes=(ctypes.c_void_p,ctypes.c_ulong)
  assert ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
 raw=Q.parent();image=C.compose(raw);result=qualify(raw,image)
 Q.save(args.output,'finite-prefix',result,raw,image)
 print('D6_FINITE '+json.dumps({k:v for k,v in result.items()if k!='target_counts'},separators=(',',':')),flush=True)
