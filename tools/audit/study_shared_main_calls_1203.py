"""Actual source-Main inclusive/exclusive call costs; no candidate/output API.

Completed JSR scopes use actual PC/SP return boundaries. Optimized frames
that are deliberately elided are reported separately rather than assigned a
false full-return cost. Nested inclusive totals must not be added together.
"""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path

import check_shared_empty_sfx_mix_1202 as T
from py65.disassembler import Disassembler
from py65.devices.mpu6502 import MPU

H=lambda data:sha256(data).hexdigest()


class Calls:
 def __init__(self):
  self.end=None;self.active=[];self.closed=defaultdict(Counter);self.elided=defaultdict(Counter)
  self.banks=Counter();self.regions=Counter();self.far=Counter();self.admissions=Counter();self.descriptors=[];self.minimum=255;self.begin=0
 def settle(self,c):
  stop=c.pc,c.sp
  while self.active:
   found=next((i for i in range(len(self.active)-1,-1,-1)if self.active[i]['stop']==stop),None)
   if found is not None:
    while len(self.active)>found+1:self.retire(c,False)
    self.retire(c,True)
   elif c.sp>self.active[-1]['stop'][1]:self.retire(c,False)
   else:break
 def retire(self,c,returned):
  frame=self.active.pop();out=(self.closed if returned else self.elided)[frame['target']]
  out['calls']+=1;out['inclusive']+=c.processorCycles-frame['begin'];out['exclusive']+=frame['exclusive']
 def run(self,c,stop):
  self.begin=c.processorCycles
  for _ in range(2500000):
   self.settle(c)
   if(c.pc,c.sp)==stop:
    assert not self.active,self.active
    self.end=T.regs(c);c.memory.joint_last_Main=self.end;return
   self.minimum=min(self.minimum,c.sp);here=T.point(c);m=c.memory;op=m[c.pc]
   if c.pc==0x161:
    assert op==0xa9,'Actual NextBank LDA-immediate boundary'
    self.admissions[m.rawtags[1],list.__getitem__(m,0x162),list.__getitem__(m,0x16c)|list.__getitem__(m,0x16d)<<8]+=1
   if here==(3,0xb4a3):self.descriptors.append(dict(A=c.a,X=c.x,Y=c.y,P=c.p,SP=c.sp))
   if c.pc==0x16b:
    target=m[c.pc+1]|m[c.pc+2]<<8
    b=m.rawtags[(target-0x8000)//8192]if target>=0x8000 else-1
    self.far[b,target]+=1
   if op==0x20:
    target=m[c.pc+1]|m[c.pc+2]<<8
    b=m.rawtags[(target-0x8000)//8192]if target>=0x8000 else-1
    self.active.append(dict(target=(b,target),stop=((c.pc+3)&65535,c.sp),begin=c.processorCycles,exclusive=0))
   before=c.processorCycles;c.step();cycles=c.processorCycles-before
   if self.active:self.active[-1]['exclusive']+=cycles
   self.banks[here[0]]+=cycles;self.regions[here[0],here[1]&0xffe0]+=cycles
  raise AssertionError(('Main call profile bound',T.point(c),c.sp))


def summary(counter,limit):
 rows=[]
 for(tag,pc),value in sorted(counter.items(),key=lambda p:p[1]['inclusive'],reverse=True)[:limit]:
  rows.append(dict(tag=tag,PC=f'{pc:04X}',**value,
   inclusive_per_call=round(value['inclusive']/value['calls'],2),
   exclusive_per_call=round(value['exclusive']/value['calls'],2)))
 return rows


def qualify(raw,names=('MARIO','SONIC','HULK HOGAN','FF FIGHTER'),warm_updates=0):
 rows=[]
 with T.context():
  for name in names:
   m=T.Q.P.start(raw,name)
   for _ in range(warm_updates):T.B.main_step(m,0,Calls())
   assert all(T.N.get(m,'Enemy_Flag',i)==0 for i in range(6))
   trace=Calls();main,nmi=T.B.main_step(m,0,trace)
   assert sum(trace.banks.values())==main-trace.begin
   assert sum(trace.admissions.values())==sum(trace.far.values())
   row=dict(name=name,warm_updates=warm_updates,Main_cycles=main,NMI_cycles=nmi,minimum_SP=trace.minimum,
    exclusive_instruction_cycles_by_tag=dict(trace.banks),
    exclusive_top32B=[dict(tag=b,PC=f'{pc:04X}',cycles=n)for(b,pc),n in trace.regions.most_common(18)],
    completed_JSR_targets=summary(trace.closed,36),elided_JSR_scopes=summary(trace.elided,12),
    actual_SFC_targets=[dict(tag=b,PC=f'{pc:04X}',calls=n)for(b,pc),n in trace.far.most_common(24)],
    actual_SFC_calls=sum(trace.far.values()),
    SFC_admission_calls=sum(trace.admissions.values()),
    same_physical_bank_admissions=[dict(source=a,target=b,PC=f'{pc:04X}',calls=n)
      for(a,b,pc),n in trace.admissions.items()if a>=0 and(a&127)==(b&127)],
    FF_descriptor_calls=trace.descriptors,
    notes='One genuine idleMain after stated warmup. Nestedinclusive totals overlap. Elided scopes are partial, not full callback costs.')
   rows.append(row);print('SHARED_MAIN_CALLS '+json.dumps(row,separators=(',',':')),flush=True)
 return dict(source_CPU_only=True,Mesen=False,input_SHA256=H(raw),rows=rows,
  source_SHA256=H(Path(__file__).read_bytes()),output_files=0,ROM_copies=0,candidate_qualified=False)


def decode(raw,tag,pc,size):
 memory=[0]*65536
 memory[0xa000:0xc000]=raw[16+(tag&127)*8192:16+((tag&127)+1)*8192]
 d=Disassembler(MPU(memory=memory));out=[];end=pc+size
 while pc<end:
  length,text=d.instruction_at(pc);out.append((f'{pc:04X}',text));pc+=length
 return out


def ff_suffix_census(raw):
 """Candidate-byte budget only; opcode-looking matches are not yet ownership."""
 bank=raw[16+62*8192:16+63*8192];groups=defaultdict(list)
 for i in range(len(bank)-7):
  if bank[i]==0xa9 and bank[i+2:i+8]==bytes.fromhex('8d6d014c0dac'):
   groups[bank[i+1]].append(0xa000+i)
 return dict(groups={f'{hi:02X}':[f'{pc:04X}'for pc in pcs]for hi,pcs in groups.items()},
  gross_reclaimable_if_all_are_owned_instruction_heads=5*sum(len(pcs)-1 for pcs in groups.values()),
  per_reached_funder_extra_cycles=3,qualified=False)


if __name__=='__main__':
 print('SHARED_MAIN_CALL_STUDY '+json.dumps(qualify(T.ROM.read_bytes()),separators=(',',':')),flush=True)
