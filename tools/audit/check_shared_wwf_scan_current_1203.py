"""Current738 WWF scan cold/Main rebind with physical buffered-PPU origins.

One aggregate only; candidates stay in memory. The separate DAAC component
proof remains required. This proves composition with the delivered FF body,
not a substitute for its six-role callback/ISR/producer qualification.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json
import os

import compose_shared_wwf_scan_current_1203 as C
import check_shared_wwf_scan_used_1203 as Q

T=Q.T
ROOT=Q.ROOT
OUT=ROOT/'build/shared-wwf-current-source-1203/receipt.json'
H=lambda b:sha256(b).hexdigest()
EXECUTED=Path(__file__).read_text()
CHR_AT=C.Prototype.Prior.CHR+649*1024+(C.START&1023)
TARGETS=set(range(CHR_AT,CHR_AT+165))


class OriginBus(T.AuditBus):
 def __init__(self,*args,**kwargs):
  self.scan_buffer_origin=None;self.scan_source_reads=[]
  super().__init__(*args,**kwargs)
 def __getitem__(self,at):
  if not(isinstance(at,int)and at==0x2007):return super().__getitem__(at)
  ppu=self.ppu_addr
  physical=None
  if ppu<8192:
   slot=ppu//1024;slot=8+slot%4 if self.lastset else slot
   physical=1048592+1024*self.chr_latches[slot]+(ppu&1023)
  returned_origin=None if ppu>=0x3f00 else self.scan_buffer_origin
  index=len(self.joint_reads)
  value=super().__getitem__(at)
  self.scan_buffer_origin=physical
  if returned_origin in TARGETS:
   assert value==self.bundle['raw'][returned_origin],('Buffered source byte',returned_origin,value)
   assert self.joint_reads[index]==(0x2007,value)
   self.scan_source_reads.append((index,returned_origin,value))
  return value


def cold(a,b,raw,image,name):
 assert a.joint_last_Main==b.joint_last_Main,(name,'Cold AXYP/SP/PC')
 assert Q.normal_state(a,raw,image)==Q.normal_state(b,raw,image),(name,'All cold application state')
 assert T.peek(a,0x100,0x17b)==T.peek(b,0x100,0x17b)
 sp=a.joint_last_Main[4];assert T.peek(a,0x101+sp,0x200)==T.peek(b,0x101+sp,0x200)
 for field in('joint_io_writes','joint_oam_dma','ppu_log'):
  assert getattr(a,field)==getattr(b,field),(name,'Cold literal hardware',field)
 ar={i:(pos,v)for i,pos,v in a.scan_source_reads}
 br={i:(pos,v)for i,pos,v in b.scan_source_reads}
 assert ar.keys()==br.keys()
 assert len(a.joint_reads)==len(b.joint_reads)
 changed=0;origins=Counter()
 for index,(left,right)in enumerate(zip(a.joint_reads,b.joint_reads)):
  if index in ar:
   pos,value=ar[index];other,trial=br[index]
   assert pos==other and pos in TARGETS
   assert left==(0x2007,raw[pos])==(0x2007,value)
   assert right==(0x2007,image[pos])==(0x2007,trial)
   changed+=value!=trial;origins[pos]+=1
  else:assert left==right,(name,'Read outside declared source bytes',index,left,right)
 if origins:
  assert set(origins)==TARGETS and len(set(origins.values()))==1
  assert next(iter(origins.values()))in(1,2)
 return dict(passed=True,read_count=len(a.joint_reads),declared_physical_source_half_open=[CHR_AT,CHR_AT+165],
  source_read_count=sum(origins.values()),changed_source_reads=changed,
  unique_source_bytes=len(origins),uniform_copies=next(iter(origins.values()))if origins else 0,
  buffered_return_origin_not_current_fetch_address=True,
  source_reads_SHA256=H(json.dumps(a.scan_source_reads).encode()),
  trial_source_reads_SHA256=H(json.dumps(b.scan_source_reads).encode()),
  every_other_read_and_all_ordered_hardware_and_state_exact=True)


def qualify(raw,name,updates=18):
 raw=bytes(raw);assert H(raw)==C.PARENT
 image=C.compose(raw);rows=[]
 with patch.object(Q,'C',C),patch.object(T,'AuditBus',OriginBus),T.context():
  original=T.B.main_step
  def startup(m,pad,trace=None):return original(m,pad,T.Trace())
  with patch.object(T.B,'main_step',startup):models=[T.Q.P.start(blob,name)for blob in(raw,image)]
  constructor=cold(*models,raw,image,name)
  hist=Counter();nmis=Counter();calls=0
  for index in range(updates):
   for m in models:T.clear(m);m.scan_source_reads.clear()
   traces=[Q.Capture(),Q.Capture()];pad=0 if index<16 else 1
   costs=[T.B.main_step(m,pad,traces[i])for i,m in enumerate(models)]
   Q.endpoint_memory(*models,raw,image,(name,'Current composition Main',index,pad))
   assert costs[0][1]==costs[1][1]
   hist[costs[0][0]-costs[1][0]]+=1;nmis[costs[0][1]]+=1
   if traces[0].seed is not None:
    assert traces[1].seed is not None
    for side,m in enumerate(models):
     seen=[v for bank,at,v in m.ram_writes if bank==2 and at==0x1eb7]
     assert seen==Q.visible_oracle(traces[side].seed,bool(side))
    calls+=1
  rows.append(dict(name=name,paired_Main=updates,source_Main_savings=dict(hist),
   normal_NMI_costs=dict(nmis),LateDispatch_calls=calls,constructor=constructor))
 return dict(passed=True,source_CPU_only=True,Mesen=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
  rows=rows,full_AXYP_native0100_017A_SMC_live_stack_private_maps_IO_OAM=True,
  source_composition=C.describe(raw),source_summary_only_not_native_or_full_stage=True)


def save(name,result):
 data=json.loads(OUT.read_text())if OUT.exists()else{}
 assert data.get('parent_SHA256',C.PARENT)==C.PARENT
 assert data.get('candidate_SHA256',C.CANDIDATE)==C.CANDIDATE
 assert Path(__file__).read_text()==EXECUTED
 bindings=Q.bindings()
 for filename in(__file__,C.__file__,ROOT/'tools/audit/arthur_cache_host_controls_v1.py'):
  p=Path(filename).resolve();bindings[p.as_posix()]=H(p.read_bytes())
 data.update(passed=False,source_CPU_only=True,Mesen=False,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
  stage_scope='Current composition supplement; separate complete DAAC component gates required.')
 assert name not in data.setdefault('stages',{})
 data['stages'][name]=dict(result=result,bindings=bindings,executed_checker_SHA256=H(EXECUTED.encode()))
 data['executed_checker_source']=EXECUTED
 OUT.parent.mkdir(exist_ok=True)
 with OUT.open('w',encoding='utf-8',newline='\n')as f:
  json.dump(data,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print('WWF_SCAN_CURRENT '+json.dumps(dict(name=name,passed=result['passed'],
  SHA256=H(OUT.read_bytes()),rows=result['rows'])),flush=True)


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('names',nargs='+');a=ap.parse_args();raw=T.ROM.read_bytes()
 for name in a.names:save(name,qualify(raw,name))
