"""UNQUALIFIED staged FF body proof; one durable aggregate, no ROM writer.

Each completed stage retains its full result, exact executed checker text,
and flat source/dependency hashes. No earlier exploratory result is relabelled.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

import compose_shared_ff_body_decode_1203 as C
import check_shared_ff_four_lane_auth_1202 as Auth
import check_shared_ff_side_transport_1202 as F

Study=C.Study
T=F.T
Clone=F.Clone
H=C.H
ROOT=Path(__file__).resolve().parents[2]
OUTPUT=ROOT/'build/shared-ff-body-1203/receipt.json'
FF=('FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF')
CONTROLS=('MARIO','MINI MARIO','SONIC','HULK HOGAN','BASS')
EXECUTED_SOURCE=Path(__file__).read_text()


def bindings():
 paths={Path(__file__).resolve(),Path(C.__file__).resolve(),Path(Study.__file__).resolve()}
 for name,module in tuple(sys.modules.items()):
  filename=getattr(module,'__file__',None)
  if filename:
   p=Path(filename).resolve()
   if p.suffix=='.py'and(p.is_relative_to(ROOT)or name.startswith('py65')):paths.add(p)
 for name in('src/final_fantasy_render.s','src/final_fantasy_art.inc',
  'src/final_fantasy_state.inc','src/mmc5.s','src/music_drivers/audio.s',
  'src/guest_audio.s','tools/audit/ff_wram_loader_v3.s',
  'tools/audit/ff_joint_typed_services_v1.s',
  'tools/reference/final_fantasy_host_render_v6.s'):
  paths.add(ROOT/name)
 return {p.relative_to(ROOT).as_posix()if p.is_relative_to(ROOT)else p.as_posix():H(p.read_bytes())for p in sorted(paths)}


def flush(name,result):
 data=json.loads(OUTPUT.read_text())if OUTPUT.exists()else{}
 assert data.get('parent_SHA256',C.PARENT)==C.PARENT
 assert data.get('candidate_SHA256',C.CANDIDATE)==C.CANDIDATE
 source=EXECUTED_SOURCE;digest=H(source.encode())
 assert Path(__file__).read_text()==source,'Checker source changed during execution'
 data.update(passed=False,source_CPU_only=True,Mesen=False,parent_SHA256=C.PARENT,
  candidate_SHA256=C.CANDIDATE,ROM_copies=0,output_files=1)
 data.setdefault('executed_checker_sources',{})[digest]=source
 if name in data.get('stages',{}):data.setdefault('superseded_stages',{}).setdefault(name,[]).append(data['stages'][name])
 data.setdefault('stages',{})[name]=dict(result=result,executed_checker_SHA256=digest,
  executed_bindings=bindings())
 OUTPUT.parent.mkdir(parents=True,exist_ok=True)
 with OUTPUT.open('w',encoding='utf-8',newline='\n')as stream:
  json.dump(data,stream,sort_keys=True,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
 print('FF_BODY_STAGE '+json.dumps(dict(stage=name,passed=result.get('passed',False),
  receipt=OUTPUT.as_posix(),SHA256=H(OUTPUT.read_bytes())),separators=(',',':')),flush=True)
 return result


def prepare(raw):
 assert H(raw)==C.PARENT
 image=C.compose(raw);assert C.inverse(image,C.PARENT)==raw
 description=C.describe(raw)
 assert C.kernel(raw)[C.KERNEL_START:C.KERNEL_END]==C.program()['old']
 assert C.kernel(image)[C.KERNEL_START:C.KERNEL_END]==C.program()['new']
 assert raw[16+62*8192:C.COOKIE]==image[16+62*8192:C.COOKIE]
 assert raw[C.COOKIE+16:16+63*8192]==image[C.COOKIE+16:16+63*8192]
 return dict(passed=True,composition=description,
  native_BE_code_all_unchanged_except_expected_build_cookie=True,
  all_other_private_packets_and_native_fixed_interrupts_byte_exact=True,
  original_study_not_relabelled=dict(source_SHA256=C.STUDY_SHA256,
   earlier393216_primitives_are_exploratory=True,fresh_frozen_primitives_pending=True),
  timing_note='Inherited py65 CE DECabs is3 rather than6. Study four-call3216 is3219 with that correction. This rewrite retains DECabs counts; native timings remain separate.')


def primitive_stage(raw):
 return dict(passed=True,ALU=Study.primitives(raw),attribute=Study.attribute_primitive(raw),
  zero_window=Study.zero_window_primitive(raw),cases=393216,
  executed_frozen_study_SHA256=C.STUDY_SHA256,earlier_results_not_reused=True)


class Flat(bytearray):
 rawtags=(254,3,221,255)
 def __init__(self,raw,trial=False):
  super().__init__(65536);self.writes=[];self.art_reads=[]
  self[0xa000:0xc000]=C.kernel(raw)
  self[0xc000:0xe000]=raw[16+93*8192:16+94*8192]
  self.writes.clear();self.art_reads.clear()
 def __getitem__(self,at):
  value=super().__getitem__(at)
  if isinstance(at,int)and 0xc000<=at<0xe000:self.art_reads.append((at,value))
  return value
 def __setitem__(self,at,value):
  if isinstance(at,int):self.writes.append((at,value&255))
  return super().__setitem__(at,value)


def finite_stage(raw):
 image=C.compose(raw);pair=[T.Strict.Strict(memory=Flat(q),pc=C.START)for q in(raw,image)]
 hist=Counter();cases=0;statuses=set();actual_reads=0
 for entry in range(158):
  for chunk in(*range(9),255):
   for slot in range(3):
    for window in range(4):
     for outlines in(0,255):
      status=(cases*73+entry*19)&255;statuses.add(status)
      for cpu in pair:
       m=cpu.memory
       m[0x5c00:0x5c80]=bytes((i*37+cases*11)&255 for i in range(128))
       m[0x100:0x200]=bytes((i*29+cases)&255 for i in range(256))
       m[3:16]=bytes((i*31+cases*7)&255 for i in range(13))
       m[0x5c0f]=slot;m[0x7eb8]=outlines
       cpu.pc,cpu.sp,cpu.a,cpu.x,cpu.y,cpu.p=C.START,224,entry,chunk,window,status
       cpu.processorCycles=0;cpu.stPushWord(0x5aff);m.writes.clear();m.art_reads.clear()
       T.execute(cpu,(0x5b00,224),bound=20000)
      a,b=pair;label=('All actual FF art inputs',entry,chunk,slot,window,outlines,status)
      assert T.regs(a)==T.regs(b),(label,'Full AXYP/PC/SP')
      assert a.memory[:C.START]==b.memory[:C.START]and a.memory[C.END:]==b.memory[C.END:],(label,'All memory except declared immutable code')
      assert a.memory.art_reads==b.memory.art_reads,(label,'All ordered immutable art reads')
      io=lambda m:[(at,v)for at,v in m.writes if 0x2000<=at<0x5140]
      assert io(a.memory)==io(b.memory),(label,'Ordered hardware writes')
      # Literal buffer stores are ordinary ExRAM writes, not mapper I/O.
      changed=[(at,v)for at,v in a.memory.writes if at>=0x8000]
      assert not changed and not any(at>=0x8000 for at,v in b.memory.writes),(label,'Read-only kernel/art')
      hist[a.processorCycles-b.processorCycles]+=1;actual_reads+=len(a.memory.art_reads);cases+=1
  if entry%32==31:print('FF_BODY_FINITE '+json.dumps(dict(entries=entry+1,pairs=cases)),flush=True)
 assert cases==37920 and statuses==set(range(256))
 return dict(passed=True,pairs=cases,all158_real_art_entries=True,chunks=[*range(9),255],
  slots=[0,1,2],windows=[0,1,2,3],outlines_zero_and_nonzero=True,
  input_P_values=len(statuses),all_256_P_local_lemmas_are_separate=True,
  exact_AXYP_PC_SP_all_native_and_live_stack_private_data=True,
  all_ordered_art_reads=actual_reads,ordered_hardware_exact=True,
  cookie_loader_real_mapper_and_ISR_are_separate=True,
  cycle_saving_histogram=dict(sorted(hist.items())),
  minimum_saved=min(hist),maximum_saved=max(hist),
  timing='DECabs raw3-cycle model retained equally; no DECabs count changes.')


class ProofBus(T.AuditBus):
 def __init__(self,*a,**k):
  super().__init__(*a,**k);self.ff_source_reads=[];self.ff_source_writes=[];self.ff_header_xors=()


class ProofCPU(T.AuditCPU):
 cold_sink=None
 def step(self):
  m=self.memory;where=T.point(self);symbols=Auth.C.program()['new_load']['symbols']
  if where==(0xbe,Auth.C.LOAD)and type(self).cold_sink:type(self).cold_sink(self)
  phase=None;write=None
  if where in((0xbe,symbols['FwCopy256']),(0xbe,symbols['FwVerify256'])):
   phase='copy'if self.pc==symbols['FwCopy256']else'verify'
   offset=(m[3]|m[4]<<8)+self.y-0xc000
   assert 0<=offset<8192 and T.peek(m,self.pc,self.pc+3)==bytes.fromhex('ad0720')
   read_at=len(m.joint_reads)
  elif where==(0xbe,symbols['FwCopy256']+3):
   offset=(m[3]|m[4]<<8)+self.y-0xc000
   assert 0<=offset<8192 and self.a==C.kernel(m.bundle['raw'])[offset]
   write=('copy',offset,self.a,len(m.ram_writes))
  elif where==(0xbe,symbols['FwPublishCookie']+3):
   assert 0<self.x<16 and self.a==C.cookie(m.bundle['raw'])[self.x]
   write=('cookie',0x1fe0+self.x,self.a,len(m.ram_writes))
  result=super().step()
  if phase:
   assert len(m.joint_reads)==read_at+1 and m.joint_reads[-1]==(0x2007,self.a)
   assert self.a==C.kernel(m.bundle['raw'])[offset],('Actual FF cold physical read',phase,offset,self.a)
   m.ff_source_reads.append((read_at,phase,offset,self.a))
  if write:
   kind,offset,value,index=write
   assert len(m.ram_writes)==index+1 and m.ram_writes[-1]==(3,offset,value)
   m.ff_source_writes.append((index,kind,offset,value))
  return result


@contextmanager
def context(cold_sink=None):
 with T.context(),patch.object(T.N,'NesMPU',ProofCPU),\
  patch.object(T.Q.P.O.UI.F,'NesMPU',ProofCPU),patch.object(T.W,'ControllerBus',ProofBus),\
  patch.object(T.Q.P.E,'Cold',T.Trace),patch.object(ProofCPU,'cold_sink',cold_sink):
  yield


def normalized(m):
 q=T.N.fork(m);raw=m.bundle['raw'];trial=H(raw)==C.CANDIDATE
 assert H(raw)in(C.PARENT,C.CANDIDATE)
 old=C.program()['old'];code=C.program()['new']if trial else old
 actual=bytes(q.ram[3][C.KERNEL_START:C.KERNEL_END]);owned=actual==code
 if owned:q.ram[3][C.KERNEL_START:C.KERNEL_END]=old
 header=bytes(q.ram[3][0x1fe0:0x1ff0]);expected=bytearray(C.cookie(raw))
 original=bytearray(C.kernel(raw));original[C.KERNEL_START:C.KERNEL_END]=old
 canonical=bytearray(C.derived_cookie(bytes(original),C.cookie(raw)[:4]))
 for offset,value in getattr(m,'ff_header_xors',()):expected[offset]^=value;canonical[offset]^=value
 forms=[(bytes(expected),bytes(canonical),'full_or_explicit_poison')]
 expected[0]=canonical[0]=0;forms.append((bytes(expected),bytes(canonical),'retired_or_failed'))
 header_kind='other'
 if owned:
  for before,after,kind in forms:
   if header==before:q.ram[3][0x1fe0:0x1ff0]=after;header_kind=kind;break
 return q,owned,header_kind


def clear(m):
 T.clear(m);m.ff_source_reads.clear();m.ff_source_writes.clear()


def equal(a,b,label,endpoints=None,cold=False):
 astate,acode,ah=normalized(a);bstate,bcode,bh=normalized(b)
 assert(acode,ah)==(bcode,bh),(label,'Exact owned code/header domain',acode,bcode,ah,bh)
 assert T.J.state(astate)==T.J.state(bstate),(label,'Native/private/mapper/peripheral state')
 assert T.peek(a,0x100,0x140)==T.peek(b,0x100,0x140),(label,'Native0100..013F')
 endpoints=endpoints or(a.joint_last_Main,b.joint_last_Main)
 assert endpoints[0]==endpoints[1],(label,'Full AXYP/PC/SP',endpoints)
 sp=endpoints[0][4];assert T.peek(a,0x101+sp,0x200)==T.peek(b,0x101+sp,0x200),(label,'Live stack')
 if cold:
  assert len(a.joint_reads)==len(b.joint_reads)
  ar={i:(phase,offset,v)for i,phase,offset,v in a.ff_source_reads}
  br={i:(phase,offset,v)for i,phase,offset,v in b.ff_source_reads}
  assert ar.keys()==br.keys()
  for i,(left,right)in enumerate(zip(a.joint_reads,b.joint_reads)):
   if i in ar:
    phase,offset,value=ar[i];other=br[i]
    assert(phase,offset)==other[:2]and left==(0x2007,value)and right==(0x2007,other[2])
   else:assert left==right,(label,'Unchanged non-FF-source read',i,left,right)
  assert len(a.ram_writes)==len(b.ram_writes)
  aw={i:(kind,offset,v)for i,kind,offset,v in a.ff_source_writes}
  bw={i:(kind,offset,v)for i,kind,offset,v in b.ff_source_writes}
  assert aw.keys()==bw.keys()
  for i,(left,right)in enumerate(zip(a.ram_writes,b.ram_writes)):
   if i in aw:
    kind,offset,value=aw[i];other=bw[i]
    assert(kind,offset)==other[:2]and left==(3,offset,value)and right==(3,offset,other[2])
   else:assert left==right,(label,'Unchanged non-source private write',i,left,right)
 else:
  assert a.joint_reads==b.joint_reads,(label,'All ordered hardware reads')
  assert a.ram_writes==b.ram_writes,(label,'All ordered private writes')
 for field in('joint_io_writes','joint_oam_dma','ppu_log'):
  assert getattr(a,field)==getattr(b,field),(label,field)
 assert not a.blocked and not b.blocked and not a.code_data_reads and not b.code_data_reads


def cold_stage(raw,names=FF):
 image=C.compose(raw);rows=[]
 with context():
  for name in names:
   models=[T.Q.P.start(code,name)for code in(raw,image)]
   equal(*models,(name,'Separate genuine cold/menu/Start'),cold=True)
   rows.append(dict(name=name,passed=True,source_copy_and_verify_reads=[len(m.ff_source_reads)for m in models],
    source_copy_and_cookie_writes=[len(m.ff_source_writes)for m in models],
    complete_source_read_and_write_correspondence=True))
 return dict(passed=True,rows=rows,classes=len(rows),separate_cold_menu_Start_images=2*len(rows),
  complete_native_0100_017A_live_stack_maps_private_data_and_ordered_IO=True,
  only_exact_source_function_and_derived_build_cookie_normalized=True)


class MainTrace(T.Trace):
 def __init__(self,capture=False):
  super().__init__();self.capture=capture;self.seeds=[];self.entries=Counter()
 def run(self,c,stop):
  original=c.step
  def step():
   if T.point(c)==(3,C.START):
    m=c.memory
    key=(c.a,c.x,c.y,m[0x5c0f],m[0x7eb8],m[0x139],c.p,c.sp)
    self.entries[key]+=1
    if self.capture:self.seeds.append((Clone.clone(c),stop))
   return original()
  c.step=step
  try:return super().run(c,stop)
  finally:c.step=original


def main_stage(raw,names=(*FF,*CONTROLS)):
 image=C.compose(raw);rows=[]
 with context():
  for name in names:
   models=[T.Q.P.start(code,name)for code in(raw,image)]
   equal(*models,(name,'Cold/menu/Start'),cold=True)
   samples=[];hist=Counter()
   for phase,pad,count in(('idle',0,18),('Right',1,4),('A',128,2),('B',64,2),('release',0,2)):
    for update in range(count):
     traces=[MainTrace(),MainTrace()];cost=[]
     for m,trace in zip(models,traces):clear(m);cost.append(T.B.main_step(m,pad,trace))
     equal(*models,(name,phase,update),[t.end for t in traces])
     assert cost[0][1]==cost[1][1],(name,phase,update,'NMI rate/cost')
     saving=cost[0][0]-cost[1][0];hist[saving]+=1
     assert traces[0].entries==traces[1].entries,(name,phase,update,'Actual function input/ND domains')
     samples.append(dict(phase=phase,update=update,Main=[v[0]for v in cost],NMI=cost[0][1],saved=saving,
      function_entries=[dict(A=k[0],X=k[1],Y=k[2],slot=k[3],outlines=k[4],NmiDisable=k[5],P=k[6],SP=k[7],calls=v)
       for k,v in traces[0].entries.items()]))
   row=dict(name=name,passed=True,paired_Main=len(samples),samples=samples,savings=dict(sorted(hist.items())))
   rows.append(row);flush('main_'+name.replace(' ','_'),row)
   print('FF_BODY_MAIN '+json.dumps(dict(name=name,pairs=len(samples),savings=row['savings'])),flush=True)
 return dict(passed=True,rows=rows,paired_Main=sum(q['paired_Main']for q in rows),
  actual_separate_cold_menu_Start=True,full_AXYP_PC_SP_0100_017A_live_stack_private_data_maps_IO_OAM=True,
  native_Mesen_cadence_or_catalog_claim=False)


def call_public(m,target,status=0x79,index=0):
 m[0x16a]=(index*17+85)&255;m[0x16c:0x16e]=target.to_bytes(2,'little')
 c=T.N.NesMPU(memory=m,pc=0x15a)
 c.a,c.x,c.y,c.p,c.sp=0xbe,(index*29)&255,(index*43)&255,status,224
 c.stPushWord(0x5aff);T.execute(c,(0x5b00,224));return c


def header_fault_stage(raw,names=FF):
 image=C.compose(raw);rows=[];total=0
 with context():
  for name in names:
   models=[T.Q.P.start(q,name)for q in(raw,image)]
   for m in models:clear(m)
   swap=tuple((i,a^b)for i,(a,b)in enumerate(zip(C.cookie(raw),C.cookie(image)))if a!=b)
   vectors=[(p,())for p in range(256)]
   vectors +=[(0x79,((i,xor),))for i in range(16)for xor in range(1,256)]
   vectors.append((0x79,swap))
   hist=Counter()
   for index,(status,edits)in enumerate(vectors):
    pair=[]
    for seed in models:
     m=T.N.fork(seed);m.ff_header_xors=edits
     for i,value in edits:m.ram[3][0x1fe0+i]^=value
     clear(m);pair.append(call_public(m,0xaa2d,status,index))
    a,b=pair;label=(name,'Real mapped public FwCheck',status,edits)
    equal(a.memory,b.memory,label,[T.regs(c)for c in pair])
    assert bool(a.p&1)==bool(b.p&1)==(not edits),label
    hist[a.processorCycles-b.processorCycles]+=1
   count=len(vectors);total+=count
   row=dict(name=name,passed=True,pairs=count,all256_input_P_valid=True,
    all16_header_bytes_all255_nonzero_xors=True,other_build_stale_cookie_rejected=True,
    genuine_SFC_public_entry='015A -> BE:AA2D',real_mapper_and_saved_C=True,
    cycle_saving_histogram=dict(hist))
   rows.append(row);flush('headers_'+name.replace(' ','_'),row)
 return dict(passed=True,rows=rows,pairs=total,full_AXYP_PC_SP_0100_017A_live_stack_data_maps_ordered_IO=True)


def cold_seeds(raw,name):
 found=[]
 def sink(c):
  if not found:found.append(Clone.clone(c))
 with context(sink):T.Q.P.start(raw,name)
 assert len(found)==1
 seed=found[0];assert T.point(seed)==(0xbe,Auth.C.LOAD)
 assert T.N.get(seed.memory,'NmiDisable')==255
 return seed


def cold_fault_stage(raw,names=('FF FIGHTER',)):
 image=C.compose(raw);rows=[]
 with context():
  for name in names:
   seeds=[cold_seeds(q,name)for q in(raw,image)]
   first=len(rows)
   sp=seeds[0].sp;ret=seeds[0].memory[0x101+sp]|seeds[0].memory[0x102+sp]<<8;stop=((ret+1)&65535,sp+2)
   assert stop==((seeds[1].memory[0x101+sp]|seeds[1].memory[0x102+sp]<<8)+1,sp+2)
   for offset in(0,0x3ff,0x1000,C.KERNEL_START,C.KERNEL_END-1,0x17ff,0x1fe0,0x1fff):
    pair=[Clone.clone(c)for c in seeds]
    for c in pair:
     clear(c.memory);c.memory.corrupt_at=(3,offset);T.execute(c,stop)
    a,b=pair;equal(a.memory,b.memory,(name,'Actual full-loader verification fault',offset),[T.regs(c)for c in pair],cold=True)
    assert not(a.p|b.p)&1 and a.memory.ram[3][0x1fe0]==b.memory.ram[3][0x1fe0]==0
    rows.append(dict(name=name,offset=offset,passed=True,reads=[len(c.memory.ff_source_reads)for c in pair],
     source_failure_return_Cclear=True,validity_zero=True))
   flush('cold_faults_'+name.replace(' ','_'),dict(passed=True,rows=rows[first:],pairs=len(rows)-first))
 return dict(passed=True,rows=rows,pairs=len(rows),actual_cold_forcedblank_ingress=True,
  no_partial_cache_execution=True,complete_source_read_and_private_write_correspondence=True,
  exact_full_AXYP_PC_SP_0100_017A_live_stack_native_private_maps_and_ordered_IO=True)


def body_stop(c):
 m=c.memory;sp=c.sp
 return((m[0x101+sp]|m[0x102+sp]<<8)+1,sp+2)


def body_path(seed,trial):
 c=Clone.clone(seed);stop=body_stop(c);p=C.program();sy=p['new_symbols'if trial else'old_symbols'];rows=[];unique={}
 for _ in range(20000):
  if(c.pc,c.sp)==stop:return rows,list(unique.values())
  if T.point(c)[0]==3 and C.START<=c.pc<C.END:
   row=dict(pc=c.pc,sp=c.sp,y=c.y,r5=c.memory[8],r6=c.memory[9],p=c.p,shadow=c.memory[10]&32)
   rows.append(row)
   if 0xb570<=c.pc<=sy['Coordinates']or sy['Empty']<=c.pc<C.END:
    unique.setdefault((c.pc,c.p&5,row['shadow']),row)
  c.step()
 raise AssertionError('Bounded actual body path')


def counterpart(row,trial,p):
 """Map only changed arithmetic/attribute phases; no native map is retired."""
 pc=row['pc'];old=p['old_symbols'];new=p['new_symbols']
 if trial:
  if pc==0xb570:return 0xb570
  if 0xb572<=pc<0xb58b:return pc+1
  if pc==0xb58b:return 0xb58c
  if 0xb58e<=pc<new['WindowMerged']:return 0xb58f
  if new['WindowMerged']<=pc<0xb59b:return pc
  if 0xb59b<=pc<new['Face']:return 0xb59b
  if pc>=new['Face']:return pc+1
 else:
  if pc in(0xb570,0xb571):return 0xb570
  if 0xb573<=pc<0xb58c:return pc-1
  if pc==0xb58c:return 0xb58b
  if 0xb58f<=pc<0xb595:return 0xb58e
  if 0xb595<=pc<0xb59b:return pc
  if 0xb59b<=pc<old['Face']:
   return new['Face']if pc>=0xb5a5 and not row['shadow']else 0xb59b
  if pc>=old['Face']:return pc-1
 raise AssertionError(('Unmapped changed body cut',trial,row))


def locate_cut(seed,row,target=None):
 c=Clone.clone(seed);pc=row['pc']if target is None else target
 for _ in range(20000):
  if T.point(c)==(3,pc)and(c.sp,c.y,c.memory[8],c.memory[9])==(row['sp'],row['y'],row['r5'],row['r6']):return c
  c.step()
 raise AssertionError(('Missing body cut correspondence',row,hex(pc),T.point(c),c.sp))


def inject(c,kind,disable,pending=0):
 m=c.memory;T.N.put(m,NmiDisable=disable)
 if kind=='irq':list.__setitem__(m,0x5204,pending)
 before=T.regs(c);stop=c.pc,c.sp;live=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x15a,0x17b)
 assert c.p&16,'Real captured B-set model status; no per-ISR flag mask'
 if kind=='irq'and c.p&4:return False
 memory_type=type(m);read=memory_type.__getitem__;write=memory_type.__setitem__
 def checked_read(q,at):
  assert not(q is m and isinstance(at,int)and 0x5c40<=at<0x5c7d),('ISR descriptor consumer',kind,hex(at),T.point(c))
  return read(q,at)
 def checked_write(q,at,value):
  assert not(q is m and isinstance(at,int)and 0x5c40<=at<0x5c7d),('ISR descriptor writer',kind,hex(at),T.point(c))
  return write(q,at,value)
 with patch.object(memory_type,'__getitem__',checked_read),patch.object(memory_type,'__setitem__',checked_write):
  getattr(c,kind)();T.execute(c,stop)
 assert T.regs(c)==before,('Individual exact full RTI AXYP/PC/SP',kind,before,T.regs(c))
 assert T.peek(m,0x101+c.sp,0x200)==live and T.peek(m,0x15a,0x17b)==smc
 return True


def isr_stage(raw,name='FF FIGHTER',pose='idle',call_index=0,limit=None):
 image=C.compose(raw);models=[];traces=[];costs=[]
 with context():
  for q in(raw,image):
   m=T.Q.P.start(q,name)
   for _ in range(16):clear(m);T.B.main_step(m,0,T.Trace())
   clear(m);trace=MainTrace(True);costs.append(T.B.main_step(m,2 if pose=='Left'else 0,trace));models.append(m);traces.append(trace)
  equal(*models,(name,pose,'ISR source complete Main'),[t.end for t in traces])
  assert len(traces[0].seeds)==len(traces[1].seeds)==4
  seeds=[t.seeds[call_index][0]for t in traces];main_stop=traces[0].seeds[call_index][1]
  assert main_stop==traces[1].seeds[call_index][1]
  for c in seeds:assert T.N.get(c.memory,'NmiDisable')==255
  paths=[body_path(c,bool(i))for i,c in enumerate(seeds)]
  p=C.program();vectors=[]
  for trial,(all_rows,cuts)in enumerate(paths):
   for row in cuts:
    other=counterpart(row,bool(trial),p)
    vectors.append((row,other,bool(trial)))
  if limit is not None:vectors=vectors[:limit]
  counts=Counter();minimum=255
  for index,(row,other,trial)in enumerate(vectors):
   for kind,disable,pending in(('irq',255,0),('irq',255,128),('nmi',255,0),('nmi',0,0)):
    pair=[locate_cut(seeds[i],row,None if bool(i)==trial else other)for i in range(2)]
    if kind=='irq'and any(c.p&4 for c in pair):
     assert all(c.p&4 for c in pair);continue
    for c in pair:
     clear(c.memory);minimum=min(minimum,c.sp)
     assert inject(c,kind,disable,pending)
     T.execute(c,body_stop(seeds[0]));c.memory.joint_last_Main=T.regs(c)
    label=(name,pose,call_index,index,row['pc'],other,kind,disable,pending)
    equal(*(c.memory for c in pair),(label,'Complete actual callback'),[T.regs(c)for c in pair])
    for c in pair:T.execute(c,main_stop);c.memory.joint_last_Main=T.regs(c)
    equal(*(c.memory for c in pair),(label,'Whole interrupted Main'),[T.regs(c)for c in pair])
    for c in pair:clear(c.memory);T.B.main_step(c.memory,0,T.Trace())
    equal(*(c.memory for c in pair),(label,'Next normal NMI and Main'))
    counts[f'{kind}_ND{disable}_status{pending}']+=1
   if index%32==31:print('FF_BODY_ISR '+json.dumps(dict(name=name,pose=pose,call_index=call_index,cuts=index+1,vectors=dict(counts))),flush=True)
  return dict(passed=limit is None,name=name,pose=pose,call_index=call_index,
   changed_cut_classes=len(vectors),available_cut_classes=sum(len(q[1])for q in paths),vectors=dict(counts),
   exact_individual_RTI_full_P_no_B_mask=True,complete_callback_and_current_next_Main=True,
   full_0100_017A_live_stack_native_private_data_maps_ordered_IO_OAM=True,
   actual_captured_Main_NmiDisable=255,synthetic_normal0_is_separate_not_genuine_Main_ingress=True,
   pending_IRQ_status128_is_explicit_hardware_model_fixture=True,
   no_descriptor_reads_or_writes_during_each_actual_ISR=True,
   reader_catalog_source_closure_is_separate=True,minimum_source_SP=minimum,
   candidate_SHA256=C.CANDIDATE,diagnostic_limit=limit)


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--stage',choices=('prepare','primitives','finite','cold','main','headers','cold_faults','isr'),required=True)
 ap.add_argument('--names',nargs='+')
 ap.add_argument('--pose',choices=('idle','Left'),default='idle');ap.add_argument('--call-index',type=int,choices=range(4),default=0)
 ap.add_argument('--limit',type=int)
 args=ap.parse_args();raw=T.ROM.read_bytes();assert H(raw)==C.PARENT
 value=prepare(raw)if args.stage=='prepare'else primitive_stage(raw)if args.stage=='primitives'else finite_stage(raw)if args.stage=='finite'else cold_stage(raw,args.names or FF)if args.stage=='cold'else header_fault_stage(raw,args.names or FF)if args.stage=='headers'else cold_fault_stage(raw,args.names or('FF FIGHTER',))if args.stage=='cold_faults'else isr_stage(raw,(args.names or FF)[0],args.pose,args.call_index,args.limit)if args.stage=='isr'else main_stage(raw,args.names or(*FF,*CONTROLS))
 stage=f'isr_{(args.names or FF)[0]}_{args.pose}_{args.call_index}_'+('probe'if args.limit is not None else'complete')if args.stage=='isr'else args.stage
 flush(stage,value)
