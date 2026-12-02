"""Source-only qualification of the native collision metadata prefix.

No ROM, capture, fixture or receipt is written. Finite cases stop before the
unchanged owning service. Whole-callback/Main/ISR checks are separate stages.
"""
import argparse
from collections import Counter
import ctypes
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import compose_shared_collision_metadata_1202 as C
import check_shared_side_prefix_1130 as Prefix
import check_shared_callback_joint_1130 as J
import profile_current_cpu_pages_1130 as P

N,W=Prefix.Q.N,Prefix.Q.W
H=lambda data:sha256(data).hexdigest()
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
IGNORED={(0xC2,0xB20C),(0xC2,0xB2E7),(0xFC,0xA62E),(0xFC,0xA691)}


def peek(m,lo,hi):
 return bytes(list.__getitem__(m,slice(lo,hi)))


def point(cpu):
 m=cpu.memory
 return (m.rawtags[(cpu.pc-0x8000)//8192]if cpu.pc>=0x8000 else-1,cpu.pc)


def entry(m,which,owner,arg,status,x,y,variant=0,family=0):
 N.put(m,SelectedCharacter=owner,CurrentBank=129,CurrentBankC=156,CrossoverBehaviorVersion=1)
 m.raw_page(1,129);m.raw_page(2,156);m.raw_page(3,255)
 m[0x5FEB]=variant;m[0x5FE5]=family
 m[0x16A]=arg;m[0x16C:0x16E]=(C.START if not which else C.BOX).to_bytes(2,'little')
 m.writes.clear();m.ram_writes.clear();m.ppu_log.clear()
 c=N.NesMPU(memory=m,pc=0x15A)
 c.a,c.x,c.y,c.p,c.sp=0xC2,x,y,status,224
 c.stPushWord(0x5AFF)
 for _ in range(2500):
  if(c.pc,c.sp)==(0x5B00,224):return c
  if c.pc==0x16B:
   target=m[0x16C]|m[0x16D]<<8
   tag=m.rawtags[(target-0x8000)//8192]if target>=0x8000 else-1
   if(tag,target)not in IGNORED:
    c.step()
    assert c.pc==target
    return c
  c.step()
 raise AssertionError(('Metadata owning-entry bound',which,owner,arg,point(c),c.sp))


def equal_boundary(a,z,label):
 assert Prefix._state(a)==Prefix._state(z),(label,'Full existing CF-entry state')
 # Page1 is not treated as an undifferentiated stack: the native00..3F
 # allocation and all transport40..7A bytes are compared independently.
 assert peek(a.memory,0x100,0x17B)==peek(z.memory,0x100,0x17B),(label,'Native0100..013F and all transport0140..017A')
 assert(a.a,a.x,a.y,a.p,a.sp,a.pc)==(z.a,z.x,z.y,z.p,z.sp,z.pc),(label,'AXYP/SP/PC')
 assert peek(a.memory,0x101+a.sp,0x200)==peek(z.memory,0x101+z.sp,0x200),(label,'Every live page1 byte')
 # Dropped FC temporary frames leave dead stack history. Record it; no
 # application/footer/native-state byte is omitted by the equality above.
 return [i for i in range(0x17B,0x101+a.sp)
         if list.__getitem__(a.memory,i)!=list.__getitem__(z.memory,i)]


def finite(raw,image=None,stage='flags',owners=range(256)):
 raw=bytes(raw);image=C.compose(raw)if image is None else bytes(image)
 assert C.inverse(image,raw)==raw
 owners=tuple(owners);hist=Counter();dead=Counter();cases=0;targets=Counter()
 with J.strict_context(),patch.object(N,'Bus',J.ObservedBus):
  bundle=W.Symbols.bundle();models=[Prefix.Q.seed(code,bundle)for code in(raw,image)]
  for m in models:
   for i in range(0x100,0x140):m[i]=(37*i+19)&255
   m.controller_pad,m.serial_index=0xA5,[2,4]
   m.ppu_addr,m.toggle,m.buffer,m.ppuctrl=0x2345,1,0xA7,0x84
  for owner in owners:
   for item in range(256):
    arg,status=(owner,item)if stage=='flags'else(item,(item*37+owner*13)&255)
    x,y=(item*17+owner)&255,(item*43+owner*7)&255
    variant=(item>>7)&1;family=item&32
    for which in(0,1):
     a,z=[entry(m,which,owner,arg,status,x,y,variant,family)for m in models]
     changed=equal_boundary(a,z,(stage,owner,item,which))
     dead.update(changed);hist[which,owner,a.processorCycles-z.processorCycles]+=1
     targets[point(a)]+=1;cases+=1
   if owner%32==31:print('METADATA_FINITE_PROGRESS '+json.dumps(dict(stage=stage,through_owner=owner,cases=cases)),flush=True)
 compact=Counter();runs=[]
 for(q,o,s),n in hist.items():compact[q,s]+=n
 for q in(0,1):
  for o in owners:
   values=tuple(sorted(s for(q2,o2,s)in hist if(q2,o2)==(q,o)))
   if runs and runs[-1]['query']==q and runs[-1]['owner_end']==o and runs[-1]['saved']==values:runs[-1]['owner_end']=o+1
   else:runs.append(dict(query=q,owner_start=o,owner_end=o+1,saved=values))
 return dict(passed=True,stage=stage,parent_SHA256=H(raw),candidate_SHA256=H(image),cases=cases,
  owner_range=[min(owners),max(owners)+1],cycle_saving_histogram=[dict(query=q,saved=s,cases=n)for(q,s),n in sorted(compact.items())],
  owner_saving_runs=runs,
  targets=[dict(tag=t,pc=f'{pc:04X}',calls=n)for(t,pc),n in sorted(targets.items())],
  AXYP_PC_SP_all_native_0100_013F_all_transport_0140_017A_live_page1_native_scratch_WRAM_maps_peripherals_exact=True,
  dead_stack_history_difference_addresses=[f'{i:04X}'for i in sorted(dead)],
  dead_stack_history_liveness_not_qualified_by_this_prefix_stage=True,
  owning_service_not_executed=True,output_files=0,Mesen=False)


class MainTrace:
 def __init__(self,capture=False):
  self.counts=Counter();self.minimum=255;self.capture=capture;self.seeds={}
 def run(self,c,stop):
  for _ in range(3000000):
   if(c.pc,c.sp)==stop:
    c.memory.joint_last_Main=(c.a,c.x,c.y,c.p,c.sp,c.pc)
    return
   self.minimum=min(self.minimum,c.sp)
   if point(c)in((0xC2,C.START),(0xC2,C.BOX),(0xCF,0xB6C0),(0xCF,0xB6D0)):
    self.counts[point(c)]+=1
   if self.capture and point(c)in((0xC2,C.START),(0xC2,C.BOX))and c.pc not in self.seeds:
    import check_shared_header_pair_1130 as Shared
    seed=Shared.clone(c);seed.memory.metadata_full_main_stop=stop
    self.seeds[c.pc]=seed
   c.step()
  raise AssertionError(('Actual Main bound',point(c),c.sp))


def mains(raw,image=None,names=('SONIC','SUPER SONIC','FF FIGHTER','HULK HOGAN',
    'PRINCE PERSIA','DONKEY KONG JR','SHINOBI','GETSU FUMA','EXCITEBIKE','BUB',
    'MARIO','SAMUS ARAN','BASS','ROGUE DAWN','MINI MARIO','KIRBY','CHIP',
    'LITTLE MAC','MIKE JONES','SMB3 MARIO','VIC VIPER','LEONARDO','ROLL',
    'FF WHITE MAGE','FF BLACK MAGE','FF THIEF'),frames=2):
 raw=bytes(raw);image=C.compose(raw)if image is None else bytes(image)
 rows=[];minimum=255
 with J.strict_context(),patch.object(P.W,'ControllerBus',J.ObservedBus),patch.object(P.E,'Cold',MainTrace):
  for name in names:
   models=[P.start(code,name)for code in(raw,image)]
   J.equal(*models,(name,'separate actual cold/menu/Start'))
   assert peek(models[0],0x100,0x17B)==peek(models[1],0x100,0x17B),(name,'Cold native page1/transport')
   costs=Counter();hist=Counter();counts=Counter();dead=set();updates=0
   for phase,pad in(('idle',0),('right',1),('release',0)):
    for age in range(frames):
     traces=[MainTrace(),MainTrace()];values=[]
     for m,t in zip(models,traces):
      J.clear(m);values.append(P.B.main_step(m,pad,t))
     J.equal(*models,(name,phase,age))
     assert peek(models[0],0x100,0x17B)==peek(models[1],0x100,0x17B),(name,phase,age,'native0100..013F and all transport0140..017A')
     sp=models[0].joint_last_Main[4]
     assert peek(models[0],0x101+sp,0x200)==peek(models[1],0x101+sp,0x200),(name,'Main live page1')
     assert values[0][1]==values[1][1],(name,'NMI cost',values)
     assert traces[0].counts==traces[1].counts,(name,'Original owning query entries')
     dead.update(i for i in range(0x17B,0x101+sp)if list.__getitem__(models[0],i)!=list.__getitem__(models[1],i))
     for i,v in enumerate(values):costs[i]+=v[0]
     hist[values[0][0]-values[1][0]]+=1;counts.update(traces[0].counts)
     minimum=min(minimum,*(t.minimum for t in traces));updates+=1
   row=dict(name=name,raw=N.get(models[0],'SelectedCharacter'),updates=updates,
    Main_cycles=[costs[0],costs[1]],saved_cycle_histogram=dict(hist),
    original_query_entries=[dict(tag=t,pc=f'{pc:04X}',calls=n)for(t,pc),n in counts.items()],
    dead_stack_history_difference_addresses=[f'{i:04X}'for i in sorted(dead)])
   rows.append(row);print('METADATA_MAIN '+json.dumps(row,separators=(',',':')),flush=True)
 return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),rows=rows,
  paired_Main=sum(r['updates']for r in rows),minimum_SP=minimum,
  exact_AXYP_PC_SP_native_0100_013F_transport_0140_017A_live_stack_all_private_RAM_ordered_IO_PPU_OAM=True,
  separate_real_cold_menu_Start_images=2*len(rows),Mesen=False,output_files=0)


def run(c,stop,bound=3000000):
 for _ in range(bound):
  if(c.pc,c.sp)==stop:return
  c.memory.metadata_running_pc=point(c)
  c.step()
 raise AssertionError(('Metadata continuation bound',point(c),c.sp,stop))


def owning_boundary(c,stop):
 for _ in range(2500):
  if(c.pc,c.sp)==stop:return
  if c.pc==0x16B:
   m=c.memory;target=m[0x16C]|m[0x16D]<<8
   tag=m.rawtags[(target-0x8000)//8192]if target>=0x8000 else-1
   if(tag,target)not in IGNORED:
    c.step();return
  c.step()
 raise AssertionError(('Owning boundary',point(c)))


def callback_stop(seed):
 m=seed.memory;s=seed.sp
 assert peek(m,0x101+s,0x103+s)==bytes.fromhex('6d01'),'Canonical live SFC word'
 target=list.__getitem__(m,0x104+s)|list.__getitem__(m,0x105+s)<<8
 return((target+1)&65535,(s+5)&255)


def endpoint(a,z,label):
 regs=lambda c:(c.a,c.x,c.y,c.p,c.sp,c.pc)
 J.equal(a.memory,z.memory,label,registers=(regs(a),regs(z)))
 assert peek(a.memory,0x100,0x17B)==peek(z.memory,0x100,0x17B),(label,'Native0100..013F/alltransport')


def callback_pair(seed,raw,image,label,poison=None,continue_main=False,detached=False):
 import check_shared_header_pair_1130 as Shared
 a,z=Shared.clone(seed),Shared.clone(seed,image)
 stop=callback_stop(a)
 assert callback_stop(z)==stop
 for c in(a,z):
  J.clear(c.memory)
  if poison is not None:c.memory.ram[poison[0]][0x1FE0+poison[1]]^=1
 for c in(a,z):owning_boundary(c,stop)
 equal_boundary(a,z,(label,'before unchanged owner'))
 old_maps=[w for w in a.memory.joint_io_writes if 0x5114<=w[0]<=0x5117]
 new_maps=[w for w in z.memory.joint_io_writes if 0x5114<=w[0]<=0x5117]
 owner=N.get(seed.memory,'SelectedCharacter')
 fast=(owner==22 or owner>=27 and owner!=41)and seed.a==owner
 assert old_maps==([(0x5115,0xFC)]+new_maps if fast else new_maps),(label,'Exact removed FC map',old_maps,new_maps)
 sp=a.sp
 tracked={i for i in range(0x17B,0x101+sp)if list.__getitem__(a.memory,i)!=list.__getitem__(z.memory,i)}
 models=(a.memory,z.memory);kind=type(a.memory);get=kind.__getitem__;put=kind.__setitem__
 for m in models:m.metadata_dead_written=set();m.metadata_dead_events=[]
 def physical(m,key):
  if any(m is q for q in models)and isinstance(key,int)and 0<=key<0x2000:
   address=key&0x7FF
   if address in tracked:return address
  return None
 def read(m,key):
  address=physical(m,key)
  if address is not None:
   assert address in m.metadata_dead_written,(label,'Dead history read before overwrite',hex(key),hex(address),getattr(m,'metadata_running_pc',None))
   m.metadata_dead_events.append(('read',address))
  return get(m,key)
 def write(m,key,value):
  address=physical(m,key)
  if address is not None:m.metadata_dead_written.add(address);m.metadata_dead_events.append(('write',address))
  return put(m,key,value)
 with patch.object(kind,'__getitem__',read),patch.object(kind,'__setitem__',write):
  for c in(a,z):run(c,stop)
  endpoint(a,z,(label,'real native caller return'))
  if continue_main:
   if not detached:
    for c in(a,z):
     run(c,c.memory.metadata_full_main_stop)
     c.memory.joint_last_Main=(c.a,c.x,c.y,c.p,c.sp,c.pc)
    endpoint(a,z,(label,'rest of actual Main'))
   for c in(a,z):
    J.clear(c.memory);P.B.main_step(c.memory,0,MainTrace())
   J.equal(a.memory,z.memory,(label,'next normal NMI and Main'))
   assert peek(a.memory,0x100,0x17B)==peek(z.memory,0x100,0x17B)
 return dict(tracked=[f'{i:04X}'for i in sorted(tracked)],
  written=[f'{i:04X}'for i in sorted(set.intersection(*(m.metadata_dead_written for m in models)))],
  remaining_dead_unread=[f'{i:04X}'for i in sorted(tracked-set.intersection(*(m.metadata_dead_written for m in models)))],
  continue_main=continue_main,poison=poison,detached=detached)


def detached_seed(memory,pc):
 """Use a real post-Main world; construct only the public SFC call frame."""
 import check_shared_header_pair_1130 as Shared
 m=N.fork(memory);J.clear(m)
 owner=N.get(m,'SelectedCharacter')
 m[0x16A]=owner;m[0x16C:0x16E]=pc.to_bytes(2,'little')
 c=N.NesMPU(memory=m,pc=0x15A)
 c.a,c.x,c.y,c.p,c.sp=0xC2,0,0,0x31,224;c.stPushWord(0x5AFF)
 for _ in range(1000):
  if point(c)==(0xC2,pc):return Shared.clone(c)
  c.step()
 raise AssertionError(('Detached public SFC frame',hex(pc)))


def callbacks(raw,image=None,names=('SONIC','SUPER SONIC','FF FIGHTER','FF WHITE MAGE',
    'FF BLACK MAGE','FF THIEF','HULK HOGAN','PRINCE PERSIA','DONKEY KONG JR',
    'SHINOBI','GETSU FUMA','EXCITEBIKE','BUB','BASS','ROLL','MINI MARIO',
    'KIRBY','CHIP','LITTLE MAC','MIKE JONES','SMB3 MARIO','VIC VIPER','LEONARDO')):
 raw=bytes(raw);image=C.compose(raw)if image is None else bytes(image)
 cases=0;rows=[];tracked=set();pending=set();continuations=0;detached_continuations=0
 with J.strict_context(),patch.object(P.W,'ControllerBus',J.ObservedBus),patch.object(P.E,'Cold',MainTrace):
  for name in names:
   m=P.start(raw,name);J.clear(m);trace=MainTrace(capture=True)
   P.B.main_step(m,0,trace)
   genuine=set(trace.seeds)
   for pc in(C.START,C.BOX):
    if pc not in trace.seeds:trace.seeds[pc]=detached_seed(m,pc)
   assert len(trace.seeds)==2,(name,'Both metadata queries')
   count=0
   for pc,seed in trace.seeds.items():
    detached=pc not in genuine
    for poison in[None]+[(bank,i)for bank in(2,3)for i in range(16)]:
     row=callback_pair(seed,raw,image,(name,hex(pc),poison),poison,continue_main=poison is None,detached=detached)
     tracked.update(row['tracked']);pending.update(row['remaining_dead_unread'])
     count+=1;cases+=1;continuations+=poison is None and not detached
     detached_continuations+=poison is None and detached
   rows.append(dict(name=name,raw=N.get(m,'SelectedCharacter'),pairs=count,
    genuine_Main_queries=[f'{pc:04X}'for pc in sorted(genuine)],
    detached_public_queries=[f'{pc:04X}'for pc in(C.START,C.BOX)if pc not in genuine]))
   print('METADATA_CALLBACK_PROGRESS '+json.dumps(rows[-1]),flush=True)
 return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),cases=cases,rows=rows,
  genuine_and_detached_public_caller_returns=True,complete_Main_next_NMI_Main_continuations=continuations,
  detached_public_next_NMI_Main_continuations=detached_continuations,
  native0100_013F_alltransport_live_page1_all_privateRAM_retained_IO_exact=True,
  differing_dead_stack_bytes=sorted(tracked),dead_history_read_before_overwrite=0,
  some_cases_leave_unread_dead_history=sorted(pending),
  exact_mapper_difference='Only one prefix5115=FC map removed for admitted exact arguments; every other mapper event unchanged',
  footer_masks=0,page1_masks=0,output_files=0,Mesen=False)


def stage_protocols():
 """Retain executed-stage identities across this receipt-only append."""
 import ast
 tree=ast.parse(Path(__file__).read_text())
 groups={
  'finite':{'peek','point','entry','equal_boundary','finite'},
  'mains':{'peek','point','MainTrace','mains'},
  'callbacks':{'peek','point','equal_boundary','MainTrace','run','owning_boundary',
   'callback_stop','endpoint','callback_pair','detached_seed','callbacks'}}
 expected={
  'finite':'9064e7f43f910f36771b1522969cde6166ad72e742ce6e6ec684449e29135f11',
  'mains':'d274426d9688c05977aa89bfab6cff28f6391a6fa9719afd3cc9c236031cb2a2',
  'callbacks':'74d0fedc2e51100c510be95162dd8049467115d269eaaa2693ed7edaaccf1116'}
 imports=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))]
 digest=lambda nodes:H(ast.dump(ast.Module(body=nodes,type_ignores=[]),include_attributes=False).encode())
 for kind,names in groups.items():
  nodes=imports+[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name in names]
  assert digest(nodes)==expected[kind],('Executed stage protocol changed',kind)
 constants=[n for n in tree.body if isinstance(n,ast.Assign)and any(
  isinstance(v,ast.Name)and v.id in{'N','W','H','ROM','IGNORED'}
  for target in n.targets for v in ast.walk(target))]
 constant_hash=digest(constants)
 assert constant_hash=='071eee4a3cf2c3e820c89fc17a04bb5b79efb3482b67b87f4cd8740a985b4a2a'
 return dict(passed=True,used_function_import_AST=expected,original_constants_AST=constant_hash,
  executed_finite_checker_SHA256='1daee6f80366199b65f4f5368e980b0a27c3051357906c2d5a6e6106015d1f4d',
  executed_Main_part1_checker_SHA256='fbc2f160d5f92760ea7dc294e2291f49c0ed96b1c1f6bd75d999b83a565f17d2',
  executed_Main_part2_checker_SHA256='d1cd31a6c29efc75eb03689e5ada4adecb464c931a8352dca0f0a5000ae70a96',
  executed_callback_checker_SHA256='0142350df1572a9a29e0f8cf65497856a74a92973f95e45162096d2f2aa1a70c',
  current_checker_SHA256=H(Path(__file__).read_bytes()),model_cases_rerun=0)


def make_receipt(raw,stages,ISR,review):
 """Merge durable completed stages; never rerun the CPU matrices here.

 stages is the full durable primary checkpoint. ISR is the union of the two
 owners' original completed stage lists; review is the frozen independent
 ingress result. Original execution bindings stay inside every stage.
 """
 import check_shared_collision_metadata_isr_protocol_1202 as Protocol
 import check_shared_collision_metadata_ingress_1202 as Review
 import compose_shared_empty_sfx_mix_current_1202 as Audio
 root=Path(__file__).resolve().parents[2]
 raw=bytes(raw);image=C.compose(raw)
 assert H(raw)==C.CURRENT_PARENT and H(image)==C.CURRENT_CANDIDATE
 assert H(Path(C.__file__).read_bytes())==Review.COMPOSER
 assert C.inverse(image,raw)==raw
 protocol=stage_protocols();original=stages['stages']
 assert stages['parent_SHA256']==H(raw)and stages['candidate_SHA256']==H(image)
 old_protocol=stages['stage_protocols']
 assert old_protocol['verified_current_used_function_import_AST']==protocol['used_function_import_AST']
 assert old_protocol['original_module_constants_AST']==protocol['original_constants_AST']
 assert old_protocol['executed_composer_SHA256']==Review.COMPOSER
 for kind in('flags','arguments'):
  r=original[kind]
  assert r['passed']and r['stage']==kind and r['cases']==131072 and r['owner_range']==[0,256]
  assert(r['parent_SHA256'],r['candidate_SHA256'])==(H(raw),H(image))
  assert r['AXYP_PC_SP_all_native_0100_013F_all_transport_0140_017A_live_page1_native_scratch_WRAM_maps_peripherals_exact']
  assert sum(q['cases']for q in r['cycle_saving_histogram'])==131072
  assert sum(q['calls']for q in r['targets'])==131072
 main_parts=original['Main_parts'];main_rows=[r for part in main_parts for r in part['rows']]
 callback_parts=original['callback_parts'];callback_rows=[r for part in callback_parts for r in part['rows']]
 assert len(main_rows)==len({r['name']for r in main_rows})==26
 assert sum(r['updates']for r in main_rows)==156
 assert sum(part['paired_Main']for part in main_parts)==156
 for part in main_parts:
  assert part['passed']and(part['parent_SHA256'],part['candidate_SHA256'])==(H(raw),H(image))
  assert part['exact_AXYP_PC_SP_native_0100_013F_transport_0140_017A_live_stack_all_private_RAM_ordered_IO_PPU_OAM']
 for r in main_rows:
  assert r['updates']==6 and sum(r['saved_cycle_histogram'].values())==6
  assert r['Main_cycles'][0]-r['Main_cycles'][1]==sum(int(k)*n for k,n in r['saved_cycle_histogram'].items())
  assert not r['dead_stack_history_difference_addresses']
 assert len(callback_rows)==len({r['name']for r in callback_rows})==23
 assert sum(r['pairs']for r in callback_rows)==sum(p['cases']for p in callback_parts)==1518
 for part in callback_parts:
  assert part['passed']and(part['parent_SHA256'],part['candidate_SHA256'])==(H(raw),H(image))
  assert part['native0100_013F_alltransport_live_page1_all_privateRAM_retained_IO_exact']
  assert part['dead_history_read_before_overwrite']==part['footer_masks']==part['page1_masks']==0
 assert sum(p['complete_Main_next_NMI_Main_continuations']for p in callback_parts)==43
 assert sum(p['detached_public_next_NMI_Main_continuations']for p in callback_parts)==3
 expected_ISR={r['name']for r in callback_rows}-{'MINI MARIO','VIC VIPER'}
 isr_rows=[r for stage in ISR for r in stage['rows']]
 assert len(isr_rows)==len({r['name']for r in isr_rows})==21
 assert{r['name']for r in isr_rows}==expected_ISR
 assert sum(r['cases']for r in isr_rows)==1524
 rebindings=[Protocol.rebind_stage(stage)for stage in ISR]
 for stage in ISR:
  assert(stage['parent_SHA256'],stage['candidate_SHA256'])==(H(raw),H(image))
  assert stage['real_Main_frames_only']and stage['no_NmiDisable_or_Main_marker_mutation']
  assert stage['exact_ISR_foreground_AXYP_live_stack_all_transport_maps']
  assert stage['every_byte_exact_after_next_normal_NMI_complete_Main']
  assert stage['native_0100_013F_and_0140_017A_always_paired_exact']
  assert stage['mirror_normalized_dead_history_read_before_overwrite']==stage['blanket_footer_masks']==0
  assert sum(stage['vectors'].values())==sum(r['cases']for r in stage['rows'])
 vectors={k:sum(stage['vectors'].get(k,0)for stage in ISR)for k in('irq','nmi')}
 assert vectors==dict(irq=762,nmi=762)
 assert review['passed']and review['source_CPU_only']and not review['Mesen']
 assert(review['parent_SHA256'],review['candidate_SHA256'])==(H(raw),H(image))
 assert review['full_skipped_FC_guard']and review['seven_suffixes_same_STA_low_hi_bank_and_tail']
 assert review['native_external_interiors']==review['public144_private4_RDA224_interiors']==[]
 assert H(Path(Review.__file__).read_bytes())=='0ce54e21e7e2948691741c0eac147f7a33e9573e1140974bcccd99d0ee46608c'
 bindings={}
 primary=Path(__file__).resolve().relative_to(root).as_posix()
 for group in[stages['source_SHA256'],review['bindings']]+[r['bindings']for r in ISR]:
  for filename,digest in group.items():
   actual=H((root/filename).read_bytes())
   if filename==primary:
    assert digest in(protocol['executed_callback_checker_SHA256'],protocol['current_checker_SHA256'])
   else:assert actual==digest,('Completed dependency changed',filename)
   assert filename not in bindings or bindings[filename]==actual
   bindings[filename]=actual
 for module in(Protocol,Prefix,Prefix.Q,Prefix.Q.Shared,Audio,Audio.Component,Audio.Epoch):
  path=Path(module.__file__).resolve();filename=path.relative_to(root).as_posix()
  bindings[filename]=H(path.read_bytes())
 # Exact two-order composition over source1621 and current audio0cfac.
 base=Audio.inverse(raw);alone=C.compose(base)
 assert H(base)==C.PARENT and H(alone)==C.CANDIDATE
 assert image==Audio.Component.transform(alone)==C.transform(Audio.compose(base))
 assert Audio.Component.inverse(image,expected_parent=C.CANDIDATE)==alone
 assert C.inverse(Audio.Component.inverse(image),base)==base
 assert C.inverse(image,raw)==raw
 own={i for at,before,after in C.static_extents()for i in range(at,at+len(before))}
 audio={i for at,before,after in Audio.Component.static_extents()for i in range(at,at+len(before))}
 assert not own&audio and len(own)==222
 assert all(a==b or i in own for i,(a,b)in enumerate(zip(raw,image)))
 assert raw[1048592:]==image[1048592:],'All CHR/packed character bytes exact'
 return dict(passed=True,source_CPU_only=True,native_qualified=False,Mesen=False,ROM_copies=0,
  parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=bindings,bindings=bindings,
  stages=original,stage_protocols=protocol,ISR_stages=ISR,ISR_primary_rebindings=rebindings,
  independent_review=review,completed_counts=dict(finite=262144,Main=156,Main_cohorts=26,
   callbacks=1518,callback_cohorts=23,ISR_vectors=1524,ISR_cohorts=21,ISR_vectors_by_kind=vectors),
  composition=dict(source_parent_SHA256=H(base),source_candidate_SHA256=H(alone),
   both_audio_orders_and_both_inverses_exact=True,owned_native_bytes=222,overlap_bytes=0,
   complete_CHR_and_private_character_packets_unchanged=True),
  retained_stage_recovery=stages.get('recovery',{}),
  named_WWF_transients=dict(observed_only_HULK_HOGAN=True,physical_RAM1_offsets=['1FFA','1FFB'],
   source_bound_restore_only_consumers=True,next_normal_NMI_overwrites_before_only_read=True,
   all_private_RAM_exact_after_next_normal_NMI_complete_Main=True,no_P_waiver=True),
  blanket_footer_masks=0,page1_masks=0,
  scope='Native collision metadata transport only. Original owning/auth/retirement services, actors, physics, renderer, loaders and packets remain. IRQ/busy-NMI proof uses genuine Main frames and the existing non-nested audio contract. Header-fault returns may retain unread dead CPU-stack history; no application/footer/native-global mask. No native cadence, every-powerup or full-stage claim.')


if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--stage',choices=('flags','arguments','mains','callbacks'),required=True)
 p.add_argument('--owner-start',type=int,default=0)
 p.add_argument('--owner-end',type=int,default=256)
 p.add_argument('--names',nargs='+')
 a=p.parse_args()
 ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
 if a.stage in('mains','callbacks'):
  result=(mains if a.stage=='mains'else callbacks)(ROM.read_bytes(),**(dict(names=a.names)if a.names else{}))
  print('METADATA_'+a.stage.upper()+' '+json.dumps(result,separators=(',',':')),flush=True)
 else:
  result=finite(ROM.read_bytes(),stage=a.stage,owners=range(a.owner_start,a.owner_end))
  print('METADATA_FINITE '+json.dumps(result,separators=(',',':')),flush=True)
