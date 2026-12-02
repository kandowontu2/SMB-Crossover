"""Strict source-only qualification of the funded mixer/empty-SFX candidate.

Fixtures and candidates stay in memory. --output accumulates completed stages
in one aggregate only while every bound source remains exact; passed requires
all five stages. No emulator, ROM copy or installation API.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import random
from unittest.mock import patch

import compose_shared_empty_sfx_mix_1202 as C
import check_shared_callback_joint_1130 as J
import check_shared_d5_epoch_inline_1130 as D
import check_shared_tail_residency_1130 as Residency
import check_shared_mix_owner_interleave_1202 as Interleave
import check_shared_nmi_admission_1130 as Admission

Q=D.Q
N,W,B=Q.N,Q.W,Q.B
Strict=J.Strict
ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,
           abs=3,abx=3,aby=3,ind=3)
COHORTS=('MARIO','BASS','SAMUS ARAN','ROGUE DAWN','MINI MARIO','SONIC',
 'HULK HOGAN','TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN',
 'RANDY SAVAGE','ANDRE THE GIANT','FF FIGHTER','FF WHITE MAGE',
 'FF BLACK MAGE','FF THIEF','SHINOBI','BUB','PRINCE PERSIA')
PHASES=(('idle',0,2,{}),('Right',1,2,{}),
 ('fireball',0,1,dict(Square1SoundQueue=1)),
 ('coin',0,1,dict(Square2SoundQueue=1)),
 ('brick',0,1,dict(NoiseSoundQueue=1)),
 ('held_effects',0,3,{}),('pause',0,1,dict(GamePauseStatus=1)),
 ('resume',0,1,dict(GamePauseStatus=0,PauseSoundQueue=2)),
 ('release',0,2,{}))
H=lambda data:sha256(data).hexdigest()
peek=Strict.peek
point=Q.point


def regs(cpu):
 return cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp,cpu.pc


def execute(cpu,stop,watch=None,bound=2500000):
 for _ in range(bound):
  if (cpu.pc,cpu.sp)==stop:return
  if watch:watch(cpu)
  assert cpu.memory[cpu.pc]!=0,('BRK before source execution',point(cpu),cpu.sp)
  cpu.step()
 raise AssertionError(('strict bound',point(cpu),cpu.sp,stop))


class FlatBus(list):
 def __init__(self,raw):
  super().__init__([0]*65536)
  self.rawtags=[0xfe,0x9d,0xf0,0xff]
  self.writes=[]
  for tag,lo in ((0xfe,0x8000),(0x9d,0xa000),(0xff,0xe000)):
   at=16+(tag&127)*8192
   list.__setitem__(self,slice(lo,lo+8192),raw[at:at+8192])
 def __setitem__(self,address,value):
  if isinstance(address,int):self.writes.append((address,value&255))
  return super().__setitem__(address,value)


def flat_pair(raw,image):
 return [Strict.Strict(memory=FlatBus(code),pc=C.START)for code in(raw,image)]


def seed_flat(cpu,entry,status,index=0,sp=224):
 cpu.memory[0x17b:0x200]=bytes((37*i+index*11)&255 for i in range(0x85))
 cpu.pc,cpu.sp,cpu.a,cpu.x,cpu.y,cpu.p=entry,sp,(index*17)&255,(index*29)&255,(index*43)&255,status
 cpu.processorCycles=0
 cpu.stPushWord(0x5aff)
 cpu.memory.writes.clear()


def flat_equal(pair,label,dead=()):
 a,z=pair
 assert regs(a)==regs(z),(label,'AXYP/SP/PC',regs(a),regs(z))
 left,right=bytearray(peek(a.memory,0,0x8000)),bytearray(peek(z.memory,0,0x8000))
 for address in dead:
  assert not 0x140<=address<0x17b,(label,'software SMC may not be masked',hex(address))
  left[address]=right[address]=0
 assert left==right,(label,'native RAM/MMIO',[(hex(i),x,y)for i,(x,y)in enumerate(zip(left,right))if x!=y][:10])
 assert peek(a.memory,0x101+a.sp,0x200)==peek(z.memory,0x101+z.sp,0x200),(label,'live stack')
 io=lambda m:[(at,v)for at,v in m.writes if 0x2000<=at<=0x5130]
 assert io(a.memory)==io(z.memory),(label,'ordered hardware writes')
 assert not any(0x5114<=at<=0x5117 for m in(a.memory,z.memory)for at,v in m.writes),(label,'unexpected mapper write')
 return a.processorCycles-z.processorCycles


def mixed_primitives(raw,image):
 pair=flat_pair(raw,image)
 gen=random.Random(0xa58ea845)
 hist=Counter()
 masks=set();statuses=set()
 cases=0
 for index in range(6144):
  status=index&255
  mask=(0,4,8,12,15,255,128,240)[index>>8&7]if index<2048 else gen.randrange(256)
  changed=gen.randrange(256)
  masks.add(mask);statuses.add(status)
  native=bytes(gen.randrange(256)for _ in range(16))
  fx=bytes(gen.randrange(256)for _ in range(16))
  previous=bytes(v if gen.randrange(2)else v^gen.randrange(1,256)for v in native)
  nd=bytes((0,1,128,255)[gen.randrange(4)]for _ in range(16))
  fd=bytes(gen.randrange(256)for _ in range(16))
  for cpu in pair:
   m=cpu.memory
   for name,data in (('GuestNativeApu',native),('GuestFxApu',fx),
    ('GuestApuLast',previous),('GuestNativeDirty',nd),('GuestFxDirty',fd)):
    at=C.FIELDS[name];m[at:at+len(data)]=data
   m[C.FIELDS['GuestMixMask']]=mask
   m[C.FIELDS['GuestMixChanged']]=changed
   for name in ('GuestMixOwner','GuestMixValue','GuestMixRegister','GuestMixChannel'):
    m[C.FIELDS[name]]=(index*73)&255
   seed_flat(cpu,C.START,status,index)
   execute(cpu,(0x5b00,224),bound=2000)
  hist[flat_equal(pair,('mixed arbitrary arrays',index))]+=1;cases+=1
 assert cases==6144 and hist and masks==statuses==set(range(256))
 return dict(passed=True,cases=cases,all256P=True,
  arbitrary_native_FX_last_and_dirty_arrays=True,all256mask_values=True,
  ordered_hardware_and_complete_native_RAM_exact=True,
  cycle_saving_histogram=dict(sorted(hist.items())))


def sfx_primitives(raw,image):
 pair=flat_pair(raw,image)
 hist=Counter()
 fast=slow=0
 for status in range(256):
  for pause in range(256):
   index=status*256+pause
   sp=(128,160,192,224)[status&3]
   for side,cpu in enumerate(pair):
    m=cpu.memory
    m[0x771]=1+(status&1)
    for name in C.EMPTY_FIELDS:m[C.FIELDS[name]]=0
    m[C.FIELDS['PauseSoundQueue']]=pause
    m[0x158]=(status^pause)&255
    seed_flat(cpu,0xa000 if side==0 else C.GUARD,status,index,sp)
    execute(cpu,(0x5b00,sp),bound=4000)
   dead=(0x100+sp-2,0x100+sp-3)
   delta=flat_equal(pair,('typed SFX all P/pause',status,pause),dead)
   hist[delta]+=1
   if pause!=1:fast+=1;assert delta==76,(status,pause,delta)
   else:slow+=1;assert delta==-48,(status,pause,delta)
 # One control byte is enough to force the identical old SFX body.
 vectors=[]
 for name in C.EMPTY_FIELDS:
  for value in (1,2,4,8,16,32,64,128,255):
   vectors.append((name,value))
 for status in range(256):
  for number,(name,value)in enumerate(vectors):
   for side,cpu in enumerate(pair):
    m=cpu.memory;m[0x771]=1
    for field in C.EMPTY_FIELDS:m[C.FIELDS[field]]=0
    m[C.FIELDS[name]]=value
    m[C.FIELDS['PauseSoundQueue']]=(0,1,2,255)[number&3]
    # Stable valid pause state; all active source paths still execute old code.
    m[0x158]=0
    seed_flat(cpu,0xa000 if side==0 else C.GUARD,status,number)
    execute(cpu,(0x5b00,224),bound=4000)
   delta=flat_equal(pair,('SFX slow controls',status,name,value))
   hist[delta]+=1;slow+=1
   assert delta==-40,(status,name,value,delta)
 title=0
 for status in range(256):
  for side,cpu in enumerate(pair):
   cpu.memory[0x771]=0
   for name in C.EMPTY_FIELDS:cpu.memory[C.FIELDS[name]]=(status*17)&255
   cpu.memory[C.FIELDS['PauseSoundQueue']]=(0,1,2,255)[status&3]
   seed_flat(cpu,0xa000 if side==0 else C.GUARD,status,status)
   execute(cpu,(0x5b00,224),bound=4000)
  delta=flat_equal(pair,('title/mode0 helper',status))
  assert delta==-11,(status,delta)
  hist[delta]+=1;title+=1
 return dict(passed=True,fast_cases=fast,slow_cases=slow,all256P=True,
  all256pause_queue_bytes=True,all_seven_controls_independently_nonzero=True,
  complete_native_RAM_AXYP_live_stack_and_ordered_hardware_exact=True,
  only_primitive_dead_stack_cells='The two old internal-handler JSR return cells below actual SP; all0140..017A checked.',
  cycle_saving_histogram=dict(sorted(hist.items())),worst_extra_cycles=48,
  mode0_allP_cases=title,mode0_guard_retained=True,
  contract='Existing call at9D:A532 only; public9D:A000 unchanged. Explicit mode0 fallback preserves arbitrary title/callback input as well.')


class AuditBus(J.ObservedBus):
 def __init__(self,*args,**kwargs):
  self.audit_fetch=None;self.code_data_reads=[]
  super().__init__(*args,**kwargs)
 def __getitem__(self,address):
  value=super().__getitem__(address)
  if isinstance(address,int)and 0x8000<=address<=0xffff and self.audit_fetch and self.rawtags[(address-0x8000)//8192]==C.TAG and (C.START&8191)<=(address&8191)<(C.END&8191):
   lo,hi,where=self.audit_fetch
   if not lo<=address<hi:
    self.code_data_reads.append((where,address,value))
    raise AssertionError(('data reader in changed native mixer',where,hex(address),value))
  return value


def finish_primitives(raw,image):
 pair=flat_pair(raw,image);bundle=W.Symbols.bundle();hist=Counter();cases=0
 fields={name:W.address(bundle,name)for name in('GuestWorldQueues','GuestMixPreviousMask',
  'GuestNativeEnable','GuestCombinedEnable','SelectedCharacter','GamePauseStatus')}
 queues=((0,0,0),(1,0,0),(0,1,0),(0,0,1),(128,0,0),(0,32,0),(0,0,2),(1,32,2))
 for previous in range(16):
  for queue in queues:
   for dirty in(0,1):
    for scenario in range(6):
     for status in(0x30,0x71):
      for cpu in pair:
       m=cpu.memory;m[:0x8000]=bytes(0x8000)
       values=dict(SelectedCharacter=19,GuestMixPreviousMask=previous,GuestNativeEnable=15,GuestCombinedEnable=15,
        GamePauseStatus=1 if scenario==2 else 0)
       for name,value in values.items():m[fields[name]]=value
       m[0x771]=0 if scenario in(3,5)else 1
       m[0x100]=1 if scenario==4 else 0
       m[fields['GuestWorldQueues']:fields['GuestWorldQueues']+3]=bytes(queue)
       for i in range(16):
        m[C.FIELDS['GuestNativeApu']+i]=(17*i+19)&255
        m[C.FIELDS['GuestFxApu']+i]=(31*i+7)&255
        m[C.FIELDS['GuestApuLast']+i]=(17*i+19)&255 if scenario==0 else 0
        m[C.FIELDS['GuestNativeDirty']+i]=m[C.FIELDS['GuestFxDirty']+i]=dirty
       seed_flat(cpu,0xa520 if scenario==5 else 0xa4ec,status,cases)
       execute(cpu,(0x5b00,224),bound=12000)
      delta=flat_equal(pair,('Complete Finish',previous,queue,dirty,scenario,status),(0x1db,0x1dc))
      hist[delta]+=1;cases+=1
 return dict(passed=True,cases=cases,all16_previous_masks=True,eight_valid_queue_patterns=True,
  clean_dirty_unchanged_changed_title_pause_pausecue_and_direct_mode0_Tick=True,
  exact_complete_native_RAM_AXYP_live_stack_and_ordered_hardware=True,
  only_omitted_stack_cells='Old internal SFX-handler JSR cells01DB/DC, dead at actual224 return; all0140..017A exact.',
  cycle_saving_histogram=dict(sorted(hist.items())),measured_maximum_extra_cycles=-min(hist))


class AuditCPU(Strict.Strict):
 def step(self):
  m=self.memory
  if not isinstance(m,AuditBus):return super().step()
  if point(self)[0]==C.TAG and C.GUARD+43<=self.pc<C.END:
   raw=m.bundle['raw']
   assert raw[C.off(C.SITE):C.off(C.SITE)+3]==bytes.fromhex('2000a0'),('Candidate padding entered',point(self),self.sp)
  op=m[self.pc]
  assert op!=0,('BRK before source execution',point(self),self.sp)
  mode=self.disassemble[op][1]
  old=m.audit_fetch
  m.audit_fetch=(self.pc,self.pc+SIZES.get(mode,1),point(self))
  try:return super().step()
  finally:m.audit_fetch=old


@contextmanager
def context():
 with J.strict_context(),patch.object(N,'NesMPU',AuditCPU),\
  patch.object(Q.P.O.UI.F,'NesMPU',AuditCPU),patch.object(W,'ControllerBus',AuditBus):
  yield


class Trace:
 def __init__(self):
  self.end=None;self.count=Counter();self.minimum=255
 def run(self,cpu,stop):
  def watch(c):
   self.minimum=min(self.minimum,c.sp)
   p=point(c)
   for name,q in (('guard',(C.TAG,C.GUARD)),('SFX',(C.TAG,0xa000)),
    ('mixed',(C.TAG,C.START)),('NativeFlush',(C.TAG,C.END)),
    ('WWFtick',(1,0xa2e1)),('WWFauth',(0xe0,0xa97e))):
    if p==q:self.count[name]+=1
  execute(cpu,stop,watch)
  self.end=regs(cpu)
  cpu.memory.joint_last_Main=self.end


def clear(m):
 J.clear(m)
 m.code_data_reads.clear()


def equal(a,z,label,endpoints):
 assert J.state(a)==J.state(z),(label,'full state/WRAM/peripherals',
  [(hex(i),list.__getitem__(a,i),list.__getitem__(z,i))for i in range(0x8000)
   if not 0x17b<=i<0x200 and list.__getitem__(a,i)!=list.__getitem__(z,i)][:12])
 assert peek(a,0x100,0x140)==peek(z,0x100,0x140),(label,'native page1 queues/globals')
 assert endpoints[0]==endpoints[1],(label,'AXYP/SP/PC',endpoints)
 sp=endpoints[0][4]
 assert peek(a,0x101+sp,0x200)==peek(z,0x101+sp,0x200),(label,'live stack')
 assert a.joint_reads==z.joint_reads,(label,'ordered I/O reads')
 assert a.joint_io_writes==z.joint_io_writes,(label,'all ordered hardware writes')
 assert a.joint_oam_dma==z.joint_oam_dma and a.ppu_log==z.ppu_log,(label,'OAM DMA/PPU')
 assert a.ram_writes==z.ram_writes,(label,'ordered private WRAM writes')
 assert not a.blocked and not z.blocked and not a.code_data_reads and not z.code_data_reads,label


def ingress(raw,image):
 C.guard(raw);C.guard(image,True);assert C.inverse(image)==raw
 bundle=W.Symbols.bundle()
 assert H(Path(Admission.__file__).read_bytes())=='d01a2ff06d825759dac75c1a36148cc4796ed544c438d5b7d9242b42128a5bba'
 admission=Admission.ingress(raw)
 assert {name:W.address(bundle,name)for name in C.FIELDS}==C.FIELDS
 bank=raw[16+29*8192:16+30*8192]
 near=[]
 for tag in (C.TAG,0xfe,0xff):
  data=raw[16+(tag&127)*8192:16+((tag&127)+1)*8192]
  origin=0xa000 if tag==C.TAG else 0x8000 if tag==0xfe else 0xe000
  for i in range(8190):
   target=int.from_bytes(data[i+1:i+3],'little')
   if data[i]in(0x20,0x4c,0x6c)and C.START<=target<C.END and not C.START<=origin+i<C.END:
    near.append((tag,origin+i,data[i],target))
 relative=[]
 for i in range(8191):
  if bank[i]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
   target=0xa000+i+2+int.from_bytes(bank[i+1:i+2],'little',signed=True)
   if C.START<=target<C.END and not C.START<=0xa000+i<C.END:relative.append((0xa000+i,target))
 far=[];finish_near=[];tick_far=[]
 for tag in range(128):
  data=raw[16+tag*8192:16+(tag+1)*8192]
  for i in range(8190):
   if data[i]in(0x20,0x4c)and int.from_bytes(data[i+1:i+3],'little')in(0xa4ec,0xa520):
    finish_near.append((tag,i,data[i],int.from_bytes(data[i+1:i+3],'little')))
  for i in range(8174):
   if data[i]==data[i+5]==data[i+10]==0xa9 and data[i+2:i+5]==bytes.fromhex('8d6c01')and data[i+7:i+10]==bytes.fromhex('8d6d01')and data[i+11]==C.TAG:
    target=data[i+1]|data[i+6]<<8
    if C.START<=target<C.END:far.append((tag,0xa000+i,target))
    if target==0xa520:tick_far.append((tag,0xa000+i))
 rda=[]
 for kind,n,bo,ho in Residency.RDA_TABLES:
  for i in range(n):
   if raw[bo+i]&127==29 and C.START>>8<=raw[ho+i]<=((C.END-1)>>8):rda.append((kind,i,raw[ho+i]))
 public=raw[16+79*8192:16+80*8192];hu=[]
 for row in range(144):
  index=public[0x1975+row];tag=public[0x1a33+index];pc=public[0x18e5+row]|public[0x1a05+index]<<8
  if tag==C.TAG and C.START<=pc<C.END:hu.append((row,pc))
 operand_aliases=[]
 for tag,pc,op,target in near:
  at=16+(tag&127)*8192+(pc&8191)
  if op==0x6c:
   assert target==0xa901 and raw[at-1:at+3]==bytes.fromhex('8d6c01a9')
   operand_aliases.append((tag,pc))
  else:
   assert(tag,pc,op,target)==(0xfe,0x94cd,0x20,0xa5a8)
   assert raw[at-1:at+4]==bytes.fromhex('e920a8a575')
 assert relative==[(0xa589,C.START)] and far==[(74,0xbfed,C.START)]
 assert finish_near==[(84,0x1e2,0x20,0xa4ec),(119,0x10cb,0x20,0xa4ec),
  (120,0x10cb,0x20,0xa4ec),(125,0x10cb,0x20,0xa4ec),(127,0x1069,0x20,0xa4ec)]
 assert tick_far==[(62,0xbf6f)]
 assert raw[16+127*8192+(0xf069&8191):16+127*8192+(0xf069&8191)+6]==bytes.fromhex('20eca44ccef0')
 assert not rda and not hu
 assert raw[1048592:]==image[1048592:],'All private packets/headers unchanged'
 assert raw[C.off(0xa000):C.off(0xa425)]==image[C.off(0xa000):C.off(0xa425)]
 assert raw[C.off(0xa589):C.off(0xa58e)]==bytes.fromhex('d0034c2da9')
 # This separate scheduler continuation deliberately enters MixedChannels;
 # it never enters the new SFX helper and accepts the full primitive domain.
 at=16+74*8192+(0xbfed&8191)
 assert raw[at:at+15]==bytes.fromhex('a98e8d6c01a9a58d6d01a99d4c5a01')
 # Decode the immutable shared SFX functions. Their indexed ROM reads are
 # absolute tables before A425; even unrestricted 8-bit indexes cannot
 # reach the funded envelope. No indirect data load is admitted here.
 cpu=Strict.Strict(memory=FlatBus(raw));pending=[0xa000];visited=set();readers=[]
 while pending:
  pc=pending.pop()
  if pc in visited:continue
  assert 0xa000<=pc<0xa425,('Shared SFX code span',hex(pc))
  visited.add(pc)
  op=cpu.memory[pc];mn,mode=cpu.disassemble[op]
  assert mn!='???' and op not in Strict.KIL,('SFX source decode',hex(pc),op)
  size=SIZES[mode]
  if mn in('LDA','LDX','LDY','CMP','CPX','CPY','AND','ORA','EOR','ADC','SBC','BIT'):
   assert mode not in('inx','iny','ind'),('Shared SFX indirect reader',hex(pc),mn,mode)
   if size==3:
    target=cpu.memory[pc+1]|cpu.memory[pc+2]<<8
    high=target+(255 if mode in('abx','aby')else 0)
    assert high<C.START or target>=C.END,('SFX data alias',hex(pc),hex(target),hex(high))
    if target>=0x8000:readers.append((pc,target,high))
  target=cpu.memory[pc+1]|cpu.memory[pc+2]<<8 if size==3 else None
  if mode=='rel':
   target=pc+2+int.from_bytes(bytes([cpu.memory[pc+1]]),'little',signed=True)
   pending.append(target)
   if pc==0xa38d:
    assert mn=='BNE' and target==0xa345
    assert all(cpu.memory[0xa38f:0xa3af]),'All32 genuine Bowser-flame envelope values are nonzero'
    continue
   if cpu.memory[pc-2]in(0xa9,0xa2,0xa0):
    value=cpu.memory[pc-1]
    if (mn=='BNE'and value!=0)or(mn=='BEQ'and value==0)or(mn=='BMI'and value&128)or(mn=='BPL'and not value&128):
     continue
  if mn=='JMP':
   assert mode=='abs',('SFX indirect jump',hex(pc))
   if 0xa000<=target<0xa425:pending.append(target)
  elif mn!='RTS':
   pending.append(pc+size)
   if mn=='JSR' and 0xa000<=target<0xa425:pending.append(target)
 return dict(passed=True,frozen_outer_AudioUpdate_ingress=admission,
  Finish_near_call_bytes=finish_near,FinishTick_far_emitter=tick_far,
  guard_admission='A532 is inside existing non-nested outer AudioUpdate: native normal/lagNMI aliases and synchronous SoundTestAudioTick only. FinishA4EC via fixedF069/F0CB or WWF C-window finish; RogueBE:BF6F alone enters TickA520. CA calls originalA000 and then retainedA58E directly, bypassing guard. Native IRQ68B touches no SFX queue/buffer.',
  concurrency_scope='Original non-nested AudioUpdate contract, also required by existing global WWF/Rogue SMC backups. No arbitrary second-NMI/overrun reentry into a running AudioUpdate is qualified; no genuine foreground guard entry is admitted by the frozen source graph.',
  retained_relative_entry=relative,retained_far_entry=far,
  SFC_operand_aliases=len(operand_aliases),fixed_SBC_operand_alias=[0xfe,0x94cd],
  RDA_224_descriptor_exclusions=True,public144_exclusions=True,
  SFX_reachable_decoded_instructions=len(visited),SFX_indexed_ROM_readers=sorted(readers),public_SFX_and_all_private_bytes_unchanged=True,
  mode0_guard='Actual A532 call is retargeted; helper explicitly tests OperMode and JMPs original A000 for zero, independent of cold/header/pause/menu/public caller ancestry.',
  admitted_entries='Existing A589 branch and CA:BFED far emitter retain A58E and exact arbitrary-array ABI; new A8F5 is reached only by replaced A532 JSR.',
  scope='Admitted compiled source and real mapper paths, not arbitrary synthesized/corrupted indirect pointers; runtime probes trap changed-code data reads and candidate padding execution.')


def normal_nmi(m):
 N.put(m,NmiDisable=0)
 cpu=N.NesMPU(memory=m,pc=0x5b00)
 cpu.a,cpu.x,cpu.y,cpu.sp,cpu.p=0xad,23,61,224,0x31
 smc=peek(m,0x15a,0x17b);cpu.nmi();trace=Trace()
 trace.run(cpu,(0x5b00,224))
 assert regs(cpu)==(0xad,23,61,0x31,224,0x5b00),('NMI exact return',regs(cpu))
 assert peek(m,0x15a,0x17b)==smc,'All33 software SMC bytes restored'
 m.empty_nmi=dict(end=regs(cpu),minimum=trace.minimum,calls=dict(trace.count),cycles=cpu.processorCycles)
 return cpu.processorCycles


def invoke_pair(models,name,label,**kw):
 ends=[];cost=[]
 for m in models:
  clear(m);result=N.invoke(m,name,**kw)
  ends.append(tuple(result[k]for k in('A','X','Y','P'))+(224,0x5b00))
  cost.append(result['CPU'])
 equal(*models,label,ends)
 return cost


def profiles(raw,image,names=COHORTS,with_sound=False):
 rows=[];sound=[];minimum=255
 roster=Q.P.Current.Cadence.Previous.roster(raw)
 with context(),patch.object(J.Scan,'CompleteMain',Trace),patch.object(B.Profile,'normal_nmi',normal_nmi):
  for name in names:
   models=[];contracts=[];constructors=[]
   for code in(raw,image):
    m,contract,ctor=J.Scan.start(code,roster[name],dict(phase='empty SFX cold'))
    models.append(m);contracts.append(contract);constructors.append(ctor)
   assert constructors[0]==constructors[1] and contracts[0]==contracts[1]
   equal(*models,(name,'separate actual cold/menu/Start'),[m.joint_last_Main for m in models])
   samples=[]
   for phase,pad,updates,fields in PHASES:
    for age in range(updates):
     traces=[Trace(),Trace()];cost=[]
     for m,contract,trace in zip(models,contracts,traces):
      if age==0:N.put(m,**fields)
      clear(m);cost.append(B.main_step(m,pad,trace));J.Scan.identity(m,contract)
     ends=[t.end for t in traces]
     equal(*models,(name,phase,age),ends)
     assert cost[0][0]==cost[1][0],(name,phase,'unchanged Main cycles',cost)
     assert models[0].empty_nmi['end']==models[1].empty_nmi['end']
     minimum=min(minimum,*(t.minimum for t in traces),*(m.empty_nmi['minimum']for m in models))
     samples.append(dict(phase=phase,age=age,Main=cost[0][0],NMI=[c[1]for c in cost],saved=cost[0][1]-cost[1][1],calls=models[1].empty_nmi['calls']))
   row=dict(name=name,updates=len(samples),samples=samples)
   rows.append(row);print('EMPTY_SFX_MAIN '+json.dumps(row,separators=(',',':')),flush=True)
  if not with_sound:
   return dict(passed=True,rows=rows,paired_Main=sum(r['updates']for r in rows),
    separate_cold_menu_Start_images=2*len(rows),minimum_reached_SP=minimum,
    all0140_017A_and_true_live_stack_exact=True,complete_private_RAM_no_footer_masks=True,
    AXYP_PC_SP_maps_ordered_IO_PPU_OAM_and_private_writes_exact=True)
  # Actual menu reset/input, every source table SFX cue for all37 heroes,
  # plus music cue0, two ticks and stop. No audio queues fabricated here.
  models=[]
  for code in(raw,image):
   m,contract,ctor=J.Scan.start(code,roster['SONIC'],dict(phase='sound menu cold'))
   N.put(m,OperMode=0,CrossoverMenuState=8,Mirror_PPUMASK=0,DisableScreenFlag=1)
   models.append(m)
  invoke_pair(models,'SoundTestEnter',('Sound Test','enter'))
  for m in models:N.put(m,CrossoverMenuState=8)
  bundle=models[0].bundle;counts=W.location(bundle,'SoundTestSfxCounts')
  for hero in range(37):
   cues=raw[counts+hero]
   saved=Counter()
   for kind in(0,1):
    for cue in range(cues if kind else 1):
     for m in models:N.put(m,SoundTestHero=hero,SoundTestKind=kind,SoundTestIndex=cue,CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0)
     invoke_pair(models,'SoundTestInput',('Sound Test play',hero,kind,cue))
     for tick in range(2):
      costs=[]
      for m in models:clear(m);costs.append(normal_nmi(m))
      equal(*models,('Sound Test tick',hero,kind,cue,tick),[m.empty_nmi['end']for m in models])
      saved[costs[0]-costs[1]]+=1
      minimum=min(minimum,*(m.empty_nmi['minimum']for m in models))
     for m in models:N.put(m,CrossoverMenuPressed=16,VRAM_Buffer1_Offset=0)
     invoke_pair(models,'SoundTestInput',('Sound Test stop',hero,kind,cue))
     for m in models:clear(m);normal_nmi(m)
     equal(*models,('Sound Test stopped NMI',hero,kind,cue),[m.empty_nmi['end']for m in models])
   sound.append(dict(hero=hero,SFX_cues=cues,music_cues=1,ticks=2,cycle_saving_histogram=dict(saved)))
   print('EMPTY_SFX_SOUND '+json.dumps(sound[-1],separators=(',',':')),flush=True)
  invoke_pair(models,'SoundTestReset',('Sound Test','final reset'))
 return dict(passed=True,rows=rows,paired_Main=sum(r['updates']for r in rows),
  separate_cold_menu_Start_images=2*len(rows),sound=sound,minimum_reached_SP=minimum,
  all0140_017A_and_true_live_stack_exact=True,complete_private_RAM_no_footer_masks=True,
  AXYP_PC_SP_maps_ordered_IO_PPU_OAM_and_private_writes_exact=True,
  SoundTest_scope='Every source-table SFX cue for37 heroes; music cue0 only; two ticks then stop/reset. Not every music track, sustained SFX lifetime or native audio output.')


def mixed_callback_nmi(raw,image):
 """Preserve volatile Owner reads under a public mixed callback's NMI."""
 def instructions(fold,code):
  tokens=[line.strip()for line in C.mixed(fold).splitlines()if line.strip()and not line.endswith(':')]
  cpu=Strict.Strict(memory=FlatBus(raw));pc=C.START;pcs=[]
  for token in tokens:
   pcs.append(pc);pc+=SIZES[cpu.disassemble[code[pc-C.START]][1]]
  assert pc==C.START+len(code)
  return tokens,pcs
 program=C.program()
 ot,op=instructions(False,program['old']);nt,np=instructions(True,program['new'])
 retained=[];deleted=[];i=0
 while i<len(ot):
  if ot[i:i+2]==['lda $72e0','and #$00']and ot[i+2]in['bne Write%d'%j for j in range(8)]:
   deleted.append(op[i]);i+=3
  else:retained.append((ot[i],op[i]));i+=1
 assert[t for t,p in retained]==nt,'Only the eight exact constant triples may differ'
 mapping={np[i]:p for i,(t,p)in enumerate(retained)}
 assert len(deleted)==8 and len(mapping)==len(np)
 assert ot.count('lda $72e4')==nt.count('lda $72e4')==28,'Retain every volatile Owner load'
 vectors=Counter();minimum=255;cut_count=0
 with context():
  seed=Q.P.start(raw,'BASS')
  N.put(seed,CurrentBank=C.TAG,GuestMixMask=8,NoiseSoundBuffer=1,Noise_SfxLenCounter=16,GamePauseStatus=0,PauseModeFlag=0,PauseSoundQueue=0)
  seed.raw_page(1,C.TAG)
  for i in range(16):
   seed[C.FIELDS['GuestNativeApu']+i]=seed[C.FIELDS['GuestApuLast']+i]=(17*i+19)&255
   seed[C.FIELDS['GuestFxApu']+i]=(91+13*i)&255
   seed[C.FIELDS['GuestNativeDirty']+i]=seed[C.FIELDS['GuestFxDirty']+i]=0
  seed[0x16a]=55;seed[0x16c:0x16e]=C.START.to_bytes(2,'little')
  initial=N.NesMPU(memory=seed,pc=0x15a)
  initial.a,initial.x,initial.y,initial.p,initial.sp=C.TAG,71,109,0x31,224
  initial.stPushWord(0x5aff)
  reached=[]
  for code in(raw,image):
   cpu=Q.Shared.clone(initial,code);states={}
   limit=C.END if code==raw else C.GUARD
   for _ in range(3000):
    if(cpu.pc,cpu.sp)==(0x5b00,224):break
    if point(cpu)[0]==C.TAG and C.START<=cpu.pc<limit:
     states[cpu.pc]=Q.Shared.clone(cpu)
    cpu.step()
   else:raise AssertionError('Public mixer bound')
   reached.append(states)
  assert 0xa593 in reached[0]and 0xa593 in reached[1]
  for new_pc,snapshot in reached[1].items():
   old_pc=mapping[new_pc]
   assert old_pc in reached[0],('Unreached equivalent retained instruction',hex(new_pc),hex(old_pc))
   for flag in(0,255):
    pair=[Q.Shared.clone(reached[0][old_pc]),Q.Shared.clone(snapshot)]
    for cpu in pair:
     m=cpu.memory;N.put(m,NmiDisable=flag);clear(m)
     before=(cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp,cpu.pc)
     live=peek(m,0x101+cpu.sp,0x200);smc=peek(m,0x15a,0x17b)
     stop=cpu.pc,cpu.sp;cpu.nmi();depth=[255]
     execute(cpu,stop,lambda q:depth.__setitem__(0,min(depth[0],q.sp)))
     minimum=min(minimum,depth[0])
     assert regs(cpu)==before and peek(m,0x101+cpu.sp,0x200)==live and peek(m,0x15a,0x17b)==smc
     if new_pc==0xa593:assert m[C.FIELDS['GuestMixOwner']]==8,'Explicit volatile Owner8 counterexample exercised'
     execute(cpu,(0x5b00,224))
    equal(pair[0].memory,pair[1].memory,('Public mixer normal/lag NMI',hex(new_pc),flag),[regs(c)for c in pair])
    vectors['normal'if flag==0 else'lag']+=1
   cut_count+=1
 return dict(passed=True,retained_instruction_cuts=cut_count,vectors=dict(vectors),
  minimum_ISR_SP=minimum,all28_volatile_Owner_loads_retained=True,
  deleted_only_eight_LDAChanged_AND0_BNE_triplets=True,
  semantic_cut_map_SHA256=H(json.dumps(sorted(mapping.items())).encode()),
  explicit_A593_NMI_returns_Owner8=True,all_native_RAM_0100_017A_private_RAM_live_stack_and_ordered_IO_exact=True,
  scope='Public9D:A58E far callback on genuine Bass audio state with directed valid shared noise; normal+lag NMI at every reached retained mixer instruction, then exact public return. No nonreentrancy exclusion.')


def interrupts(raw,image):
 irq=raw[16+126*8192:16+126*8192+68]
 assert H(irq)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
 # Exact straight-line native IRQ: reads0138,0137,R0/5204; writes only
 #0137 (restored), PPU2005/2006 and CHR5128. No A/C map/audio reader.
 decoder=Strict.Strict(memory=FlatBus(raw));pc=0x8000;data=[];stores=[]
 while pc<0x8044:
  op=decoder.memory[pc];mn,mode=decoder.disassemble[op];size=SIZES[mode]
  assert mn not in('JSR','JMP','BRK','???')and mode!='rel'
  if mode in('abs','zpg'):
   address=decoder.memory[pc+1]|(decoder.memory[pc+2]<<8 if size==3 else 0)
   (stores if mn in('STA','STX','STY')else data).append(address)
  pc+=size
 assert pc==0x8044 and set(data)=={0x5204,0x138,0x137,3}
 assert set(stores)=={0x137,0x2005,0x2006,0x5128}
 counts=Counter();rows=[];minimum=255
 def phase(m):
  return(tuple(m.joint_reads),tuple(m.joint_io_writes),tuple(m.rawtags),
   tuple(peek(m,0x137,0x139)),m.ppu_addr,m.toggle,m.buffer)
 def start(m):
  clear(m);N.put(m,NmiDisable=0)
  c=N.NesMPU(memory=m,pc=0x5b00)
  c.a,c.x,c.y,c.p,c.sp=0xad,23,61,0x31,224;c.nmi();return c
 def irq_at(c):
  m=c.memory;old=(c.a,c.x,c.y,c.p&0xef,c.sp,c.pc)
  live=peek(m,0x101+c.sp,0x200);smc=peek(m,0x140,0x17b)
  io_start=len(m.joint_io_writes);read_start=len(m.joint_reads)
  # NMI's real audio path executes CLI, so these are reached IRQ-admissible cuts.
  assert not c.p&4,('IRQ masked at owned source cut',point(c),c.sp)
  stop=c.pc,c.sp;c.irq();execute(c,stop,bound=1000)
  assert (c.a,c.x,c.y,c.p&0xef,c.sp,c.pc)==old
  assert peek(m,0x101+c.sp,0x200)==live and peek(m,0x140,0x17b)==smc
  return(m.joint_reads[read_start:],m.joint_io_writes[io_start:])
 with context():
  for name,control in(('HULK HOGAN','quiet'),('HULK HOGAN','noise'),
   ('HULK HOGAN','pause1'),('SAMUS ARAN','noise'),('ROGUE DAWN','noise')):
   seed=Q.P.start(raw,name)
   if control=='noise':N.put(seed,NoiseSoundQueue=1)
   if control=='pause1':N.put(seed,PauseSoundQueue=1)
   old=start(seed);candidate=Q.Shared.clone(old,image)
   oldstates={};a=Q.Shared.clone(old)
   for _ in range(200000):
    if(a.pc,a.sp)==(0x5b00,224):break
    if point(a)[0]==C.TAG:
     key=phase(a.memory)
     if key not in oldstates:oldstates[key]=Q.Shared.clone(a)
    a.step()
   else:raise AssertionError('Original NMI path bound')
   cuts=[];z=Q.Shared.clone(candidate)
   for _ in range(200000):
    if(z.pc,z.sp)==(0x5b00,224):break
    p=point(z)
    if p[0]==C.TAG and (p[1]==C.SITE or C.START<=p[1]<C.GUARD+43):
     assert not z.p&4,('Owned audio IRQ must be enabled',p)
     cuts.append(Q.Shared.clone(z))
    minimum=min(minimum,z.sp);z.step()
   else:raise AssertionError('Candidate NMI path bound')
   equal(a.memory,z.memory,('NMI before ISR',name,control),[regs(a),regs(z)])
   for cut in cuts:
    key=phase(cut.memory)
    assert key in oldstates,('No reached old hardware phase',name,control,point(cut))
    a,z=Q.Shared.clone(oldstates[key]),Q.Shared.clone(cut)
    assert irq_at(a)==irq_at(z),('Exact IRQ I/O',name,control,point(cut))
    execute(a,(0x5b00,224));execute(z,(0x5b00,224))
    equal(a.memory,z.memory,('Whole NMI after IRQ',name,control,point(cut)),[regs(a),regs(z)])
    counts['IRQ']+=1
   row=dict(name=name,control=control,cuts=len(cuts),old_hardware_phases=len(oldstates))
   rows.append(row);print('EMPTY_SFX_IRQ '+json.dumps(row,separators=(',',':')),flush=True)
   del cuts,oldstates,seed,old,candidate
  # Interrupt genuine foreground positions, including the deepest stack and
  # pending software/hardware mapper stores. No manufactured shallow stack.
  class Capture(Trace):
   def __init__(self):super().__init__();self.cuts={};self.low=256;self.stop=None
   def run(self,c,stop):
    self.stop=stop
    def watch(q):
     m=q.memory;get=lambda at:list.__getitem__(m,at)
     if q.sp<self.low:
      self.low=q.sp;self.cuts['deepest']=Q.Shared.clone(q)
     if get(0x145)!=m.rawtags[1]:
      key=('pendingA',get(q.pc))
      if key not in self.cuts or q.sp<self.cuts[key].sp:self.cuts[key]=Q.Shared.clone(q)
     if get(0x7da1)!=m.rawtags[2]:
      key=('pendingC',get(q.pc),bool(get(0x7da1)&128),bool(m.rawtags[2]&128))
      if key not in self.cuts or q.sp<self.cuts[key].sp:self.cuts[key]=Q.Shared.clone(q)
     if get(0x139)==0 and ('public0'not in self.cuts or q.sp<self.cuts['public0'].sp):
      self.cuts['public0']=Q.Shared.clone(q)
    execute(c,stop,watch);self.end=regs(c)
  foreground=[]
  for name in('HULK HOGAN','BASS','SAMUS ARAN','SONIC','FF FIGHTER'):
   seed=Q.P.start(raw,name);trace=Capture();B.main_step(seed,0,trace)
   assert len(trace.cuts)<70,('Bounded foreground captures',name,len(trace.cuts))
   for label,snapshot in trace.cuts.items():
    for kind in('nmi','irq'):
     if kind=='irq'and snapshot.p&4:continue
     pair=[Q.Shared.clone(snapshot),Q.Shared.clone(snapshot,image)]
     for c in pair:
      m=c.memory;clear(m);before=(c.a,c.x,c.y,c.p&0xef,c.sp,c.pc)
      live=peek(m,0x101+c.sp,0x200);smc=peek(m,0x15a,0x17b)
      stop=c.pc,c.sp;getattr(c,kind)();depth=[255]
      execute(c,stop,lambda q:depth.__setitem__(0,min(depth[0],q.sp)))
      minimum=min(minimum,depth[0])
      assert(c.a,c.x,c.y,c.p&0xef,c.sp,c.pc)==before,(name,label,kind,'foreground registers')
      assert peek(m,0x101+c.sp,0x200)==live,(name,label,kind,'foreground live stack')
      assert peek(m,0x15a,0x17b)==smc,(name,label,kind,'all33 SMC')
     equal(pair[0].memory,pair[1].memory,('Foreground ISR',name,label,kind),[regs(c)for c in pair])
     for c in pair:execute(c,trace.stop)
     equal(pair[0].memory,pair[1].memory,('Full Main after ISR',name,label,kind),[regs(c)for c in pair])
     counts['foreground_'+kind]+=1
    foreground.append(dict(name=name,cut=str(label),PC=list(point(snapshot)),SP=snapshot.sp,NmiDisable=list.__getitem__(snapshot.memory,0x139)))
   print('EMPTY_SFX_FOREGROUND '+json.dumps(dict(name=name,cuts=len(trace.cuts),deepest=trace.low),separators=(',',':')),flush=True)
 callback=mixed_callback_nmi(raw,image)
 assert H(Path(Interleave.__file__).read_bytes())=='b593b6da694a30eb7029082fef50424cd04122cb9240dbdd06a50a6ac976e62e'
 independent=Interleave.qualify(raw,image)
 return dict(passed=True,independent_Owner8_NMI=independent,public_mixed_callback_NMI=callback,IRQ_source_SHA256=H(irq),IRQ_reads=sorted(set(data)),
  IRQ_writes=sorted(set(stores)),audio_rows=rows,foreground=foreground,vectors=dict(counts),
  minimum_observed_source_SP=minimum,all0140_017A_and_true_live_stack_exact=True,
  all33_SMC_exact=True,all_private_RAM_and_ordered_IO_exact=True,footer_masks=0,
  scope='IRQ at every reached changed-code instruction in five genuine audio contexts; old cuts match exact ordered hardware prefix/maps/PPU phase. Normal/lag NMI and IRQ at genuine deepest/pending-map/normal-admission foreground cuts, with whole NMI or Main return. No arbitrary NMI reentry into a running NMI.')


def bindings(raw,image):
 paths=[Path(__file__),Path(C.__file__),Path(J.__file__),Path(Strict.__file__),
  Path(Q.P.__file__),Path(N.__file__),Path(W.__file__),Path(B.__file__),
  Path(Q.Shared.__file__),Path(Residency.__file__),Path(Interleave.__file__),Path(Admission.__file__),
  Path(Admission.C.__file__),Path(Admission.C.Funding.__file__),
  Path(J.Scan.__file__),Path(Q.P.O.UI.__file__),Path(Q.P.O.UI.F.__file__),N.model,
  ROOT/'tools/audit/verify_native_relocation.py',ROOT/'tools/audit/check_tmnt_render_oa.py',
  ROOT/'src/guest_audio.s',ROOT/'src/mmc5_sfx.s',ROOT/'src/music_drivers/vanilla_sfx.s',
  ROOT/'src/music_drivers/audio.s',ROOT/'src/sound_test.s',ROOT/'src/sound_test_tables.inc',
  ROOT/'src/rogue_dawn_audio_scheduler_hooks_v5.s',ROOT/'src/smb2_roster_common_audio_v9.s',
  ROOT/'tools/reference/guest_audio_quiet_tick_1110.s',
  ROOT/'build/generated/guest-audio/shared-sfx.inc',ROOT/'src/reset.s',
  ROOT/'tools/reference/wwf_roster_native_support_v1.s']
 return dict(parent_SHA256=H(raw),candidate_SHA256=H(image),
  sources={p.resolve().relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths},
  symbols_SHA256=H(json.dumps(W.Symbols.bundle()['syms'],sort_keys=True).encode()),
  segments_SHA256=H(json.dumps(W.Symbols.bundle()['segs'],sort_keys=True).encode()),
  bank9D_parent_SHA256=C.BANK_SHA,source_fields=C.FIELDS)


def qualify(raw,stage='all'):
 assert H(raw)==C.PARENT
 image=C.compose(raw);before=bindings(raw,image)
 stages={}
 names=('primitives','ingress','mains','sound','interrupts')if stage=='all'else(stage,)
 for name in names:
  if name=='primitives':
   stages[name]=dict(mixed=mixed_primitives(raw,image),SFX=sfx_primitives(raw,image),complete_Finish=finish_primitives(raw,image))
  elif name=='ingress':stages[name]=ingress(raw,image)
  elif name=='mains':stages[name]=profiles(raw,image)
  elif name=='sound':stages[name]=profiles(raw,image,names=(),with_sound=True)
  elif name=='interrupts':stages[name]=interrupts(raw,image)
  else:raise AssertionError(name)
  assert bindings(raw,image)==before,'Qualification inputs changed'
  print('EMPTY_SFX_STAGE '+json.dumps(dict(stage=name,result=stages[name]),separators=(',',':')),flush=True)
 return dict(passed=stage=='all'and all(s.get('passed',True)for s in stages.values()),
  source_CPU_only=True,native_qualified=False,Mesen=False,ROM_copies=0,captures=0,
  parent_SHA256=H(raw),candidate_SHA256=H(image),bindings=before,stages=stages,
  footer_masks_used=0,strict_unsupported_and_KIL_trap=True,
  active_effect_maximum_helper_extra_cycles=48,
  conservative_complete_callback_extra_cycles=50,
  conservative_bound='Maximum helper48 plus observed arbitrary-mixer page-crossing extra2; complete Finish matrix measured maximum48.',
  typed_guard='Existing GuestAudioFinish call only; public SFX entry unchanged; explicit mode0 slow path retained.')


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--stage',choices=('all','primitives','ingress','mains','sound','interrupts'),default='all')
 parser.add_argument('--output',type=Path)
 args=parser.parse_args()
 result=qualify(ROM.read_bytes(),args.stage)
 if args.output is not None:
  out=args.output.resolve();assert out.is_relative_to((ROOT/'build').resolve())and out!=(ROOT/'build').resolve()
  out.mkdir(parents=True,exist_ok=True);target=out/'receipt.json'
  if target.exists():
   previous=json.loads(target.read_text())
   assert previous['bindings']==result['bindings'],'Frozen staged receipt dependency changed'
   assert not set(previous['stages'])&set(result['stages']),'Completed stage must not be silently overwritten'
   result['stages']={**previous['stages'],**result['stages']}
  result['passed']=set(result['stages'])=={'primitives','ingress','mains','sound','interrupts'}and all(s.get('passed',True)for s in result['stages'].values())
  result['staged_receipt']='Single aggregate accumulated only with exact parent/candidate/checker/composer/dependency bytes; every stage independently bounded; no AST-only reuse.'
  target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 print('EMPTY_SFX_PROOF '+json.dumps(dict(passed=result['passed'],stage=args.stage,
  parent=result['parent_SHA256'],candidate=result['candidate_SHA256'],
  checker_SHA256=H(Path(__file__).read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':
 main()

