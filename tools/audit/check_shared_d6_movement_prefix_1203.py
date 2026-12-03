"""Source-bound skipped-prefix read/key bridge on actual near-call ancestry."""
import argparse
from collections import Counter
from py65.devices.mpu6502 import MPU
import sys

import check_shared_d6_movement_callbacks_1203 as Calls
import check_shared_d6_movement_finite_1203 as Finite
Q,C,T=Calls.Q,Calls.C,Calls.T
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)


class Bus(Finite.NativeBus):
 def __init__(self,raw,source):
  super().__init__(raw,T.peek(source,0x15a,0x17b))
  list.__setitem__(self,slice(0,0x8000),T.peek(source,0,0x8000))
  self.fetch=None;self.reads=[];self.transport=[]
 def __getitem__(self,at):
  value=list.__getitem__(self,at)
  if isinstance(at,int)and self.fetch:
   pc,end,where=self.fetch
   if not pc<=at<end:self.reads.append((where,at,value))
   elif at in(0x15e,0x162,0x16a,0x16c,0x16d,0x179):self.transport.append((where,at,value))
  return value


def run(c):
 m=c.memory;heads={};keys=[]
 for _ in range(1200):
  where=T.point(c)
  if where==(0xc1,0xb08c):return heads,keys
  op=list.__getitem__(m,c.pc);mode=c.disassemble[op][1]
  assert op and c.disassemble[op][0]!='???',(where,op)
  size=SIZES[mode];heads[where]=bytes(list.__getitem__(m,slice(c.pc,c.pc+size))).hex()
  if where==(0xfc,0xa1cc):
   keys.append(dict(phase='dispatch',SP=c.sp,return_word=list.__getitem__(m,0x101+c.sp)|(list.__getitem__(m,0x102+c.sp)<<8)))
  if where==(0xfc,0xa4fb):keys.append(dict(phase='rare_entry',A=c.a,X=c.x,Y=c.y,SP=c.sp))
  if where==(0xfc,0xa504):keys.append(dict(phase='lookup',A=c.a,X=c.x,Y=c.y,C=c.p&1,SP=c.sp))
  m.fetch=(c.pc,c.pc+size,where)
  try:c.step()
  finally:m.fetch=None
 raise AssertionError(('C1 entry bound',T.point(c)))


def qualify(raw,image):
 C.guard(raw);C.guard(image,True)
 assert raw[C.OFF(0xfc,0xa4fb):C.OFF(0xfc,0xa504)]==bytes.fromhex('8aa8babd01017d0201')
 allreads=[set(),set()];alltransport=[set(),set()];heads=[{},{}];keys_seen=set();hist=Counter();cases=0
 with T.context():
  seed,unused=Calls.capture(raw,'SONIC');assert Q.callback_stop(seed)==(0xa51e,233)
  assert T.peek(seed.memory,0x101+seed.sp,0x103+seed.sp)==bytes.fromhex('1da5')
  assert T.peek(seed.memory,0x15d,0x160)==bytes.fromhex('ad4501')
  specs=[(owner,seed.a,seed.p)for owner in range(37,256)if owner!=41]
  specs.extend((43,seed.a,p)for p in range(256));specs.extend((43,a,seed.p)for a in range(256))
  for owner,arg,status in specs:
   pair=[]
   for index,code in enumerate((raw,image)):
    m=Bus(code,seed.memory);list.__setitem__(m,0x6002,owner)
    c=T.Strict.Strict(memory=m,pc=seed.pc);c.a,c.x,c.y,c.p,c.sp=arg,seed.x,seed.y,status,seed.sp
    h,k=run(c);heads[index].update(h)
    allreads[index].update(m.reads);alltransport[index].update(m.transport);pair.append(c)
    if index==0:
     assert k[0]['phase']=='dispatch'and k[0]['return_word']==0xa0e8,(owner,arg,status,k)
     lookup=[q for q in k if q['phase']=='lookup'];assert len(lookup)==1 and lookup[0]['A']==0x89 and lookup[0]['C']==1,(owner,arg,status,k)
     keys_seen.add((k[0]['return_word'],lookup[0]['A']))
    else:assert not k
   a,z=pair
   assert T.regs(a)[:4]==T.regs(z)[:4]and a.sp+3==z.sp
   assert T.peek(a.memory,0,0x17b)+T.peek(a.memory,0x200,0x8000)==T.peek(z.memory,0,0x17b)+T.peek(z.memory,0x200,0x8000)
   assert T.peek(a.memory,0x101+z.sp,0x200)==T.peek(z.memory,0x101+z.sp,0x200)
   hist[a.processorCycles-z.processorCycles]+=1;cases+=1
 mutable=[]
 for trial,reads in enumerate(allreads):
  found=sorted({at for where,at,value in reads if at<0x8000})
  assert all(at in(0x6002,0x16c,0x145)or 0x17b<=at<0x200 for at in found),('Unexpected mutable prefix reader',trial,found)
  assert all(where==(-1,0x15d)for where,at,value in reads if at==0x145),('CurrentBank is only the canonical SFC saved-bank read',trial)
  mutable.append(found)
 return dict(passed=True,parent_SHA256=Q.H(raw),candidate_SHA256=Q.H(image),source_CPU_only=True,Mesen=False,
  cases=cases,all_high_selectors_37_255_except41=True,independent_all256P_and_all256A=True,
  actual_near_caller='D6:A51B JSR A614 / returnA51E',genuine_entry_AXYP_SP_PC=T.regs(seed),
  fixed_old_key_witness=sorted(keys_seen),
  mutable_data_read_addresses=mutable,read_records=[sorted(q)for q in allreads],
  mutable_SFC_instruction_operand_reads=[sorted(q)for q in alltransport],
  reached_instruction_bytes=[[(tag,pc,encoded)for(tag,pc),encoded in sorted(h.items())]for h in heads],
  prefix_saving_histogram=dict(hist),C1_entry_AXYP_all33SMC_Y_and_common_live_frame_exact=True,C1_entry_SP_delta=3,
  no_mutable_header_cache_ready_retirement_or_argument_reject_read_before_same_C1_entry=True,
  argument_and_flags_factoring='InitialA is staged before selection and reloaded only as transportedA. InitialP is saved/restored around owner compares. Selected loads/CMP dominate branch inputs; fixed returnA0E8 plus CMP27-producedC1 gives legal key89 independently of inputP/A. Full raw/alt routing and independent A/X/Y/P domains are additionally checked by finiteB701.',
  corruption_guard_scope='Old key membership/BRK remains atFC. Shortcut covers only the source-proven fixed Movement JSR return and nonwrapped valid near/SFC frame; arbitrary corrupt stack returns/directA1CC entry are not admitted.')


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Q.Path,required=True);args=ap.parse_args()
 if sys.platform=='win32':
  import ctypes
  ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
  ctypes.windll.kernel32.SetPriorityClass.argtypes=(ctypes.c_void_p,ctypes.c_ulong)
  assert ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
 raw=Q.parent();image=C.compose(raw);Q.save(args.output,'skipped-prefix-read-key-bridge',qualify(raw,image),raw,image)
