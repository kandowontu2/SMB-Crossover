"""UNQUALIFIED FF-side transport study; candidates/fixtures remain in memory.

This is not a delivery recipe. The three legacy emitter suffixes are exact;
the new branch is scoped to the unchanged D9 side prefix's selected22 value.
It retains BE:B42A, including full active/cookie/backend/native-fallback work.
The mapper witness below must pass before any equivalent-result claim.
"""
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import check_shared_empty_sfx_mix_1202 as T
import check_shared_tail_residency_1130 as Residency
import prince_cold_header_compact_1130 as Header
import check_shared_header_pair_1130 as Clone

ROOT=Path(__file__).resolve().parents[2]
PARENT='0cfac45ac9036a29206896dfd84d770e9d086dfd7d1d6edfe04bc1795986b003'
PROTOTYPE_V1='e5d779cf6ea8a12cca7ea2673ccba466ba405ae72f52e00693ca73b9967f8ec3'
H=lambda data:sha256(data).hexdigest()
off=lambda bank,pc:16+(bank&127)*8192+(pc&8191)
SUFFIX=bytes.fromhex('8d6c01a9a88d6d01a9cf4c5a01')
TAILS=((0xaa6a,0x5e),(0xaa93,0x82),(0xaacd,0xb1))
ROWS_V1=((0xbc6c,'4c12a9','4c6faa'),
 (0xaa6a,'a95e8d6c01a9a88d6d01a9cf4c5a01','a95e4c91a9c916f0254c12a9eaeaea'),
 (0xaa93,'a9828d6c01a9a88d6d01a9cf4c5a01','a9824c91a9a92a8d6c01a9b44cd2aa'),
 (0xaacd,'a9b18d6c01a9a88d6d01a9cf4c5a01','a9b14c91a98d6d01a9be4c78bceaea'))
ROWS=((0xa968,'a9d98d6c01a9aa4c23aa','c916f04ba9d94c6faaea'),
 (0xa9b7,'eaeaea','4c98aa'),
 (0xaa6a,'a95e8d6c01a9a88d6d01a9cf4c5a01','a95e4c91a98d6c01a9aa4c23aaeaea'),
 *ROWS_V1[2:])


def prototype(raw,version=2):
 raw=bytes(raw);assert H(raw)==PARENT,'Study pinned to exact installed0cfac'
 result=bytearray(raw)
 for pc,a,b in(ROWS if version==2 else ROWS_V1):
  a,b=bytes.fromhex(a),bytes.fromhex(b)
  assert len(a)==len(b)and raw[off(89,pc):off(89,pc)+len(a)]==a
  result[off(89,pc):off(89,pc)+len(b)]=b
 result=bytes(result)
 if version==1:assert H(result)==PROTOTYPE_V1
 assert raw[off(89,0xa991):off(89,0xa991)+13]==SUFFIX
 assert raw[off(62,0xb42a):off(62,0xb42a)+3]==bytes.fromhex('4cd6b4')
 assert raw[off(124,0xa000):off(124,0xa000)+8192]==result[off(124,0xa000):off(124,0xa000)+8192]
 return result


def funding_abi(raw,image=None):
 """All input P and varied A/X/Y; stop before unchanged public SFC entry."""
 image=prototype(raw)if image is None else image
 pairs=0;cost=Counter()
 for pc,low in TAILS:
  models=[]
  for code in(raw,image):
   bus=T.FlatBus(code);bus.rawtags[1]=0xd9
   list.__setitem__(bus,slice(0xa000,0xc000),code[off(89,0xa000):off(89,0xa000)+8192])
   models.append(T.Strict.Strict(memory=bus,pc=pc))
  for status in range(256):
   for c in models:
    T.seed_flat(c,pc,status,index=status)
    T.execute(c,(0x15a,c.sp))
   cost[T.flat_equal(models,('Legacy emitter',pc,status))]+=1;pairs+=1
 assert cost==Counter({-3:768}),cost
 return dict(passed=True,pairs=pairs,all256P_per_tail=True,
  tails=[dict(pc=f'{p:04X}',low=lo)for p,lo in TAILS],cycle_saving_histogram=dict(cost),
  AXYP_PC_SP_all_native_RAM_0140_017A_live_stack_hardware_writes_exact=True,
  every_reached_funder_extra_cycles=3,interior_ingress_and_readers_not_qualified_here=True)


def ingress_census(raw):
 """Narrow raw aliases for the five proposed extents, never a code oracle."""
 ranges=[(p,p+len(bytes.fromhex(a)))for p,a,b in ROWS]
 inside=lambda p:any(a<=p<b for a,b in ranges)
 targets={pc for lo,hi in ranges for pc in range(lo,hi)}
 near=[];rel=[];readers=[];far=[];triples=[];aliases={w:[]for w in(0xc000,0xe000)}
 read_ops={0xad,0xae,0xac,0xbd,0xb9,0xbe,0xbc,0x2c,0x6d,0x2d,0x0d,0x4d,0xed,0xcd,0xec,0xcc}
 for bank in range(128):
  q=raw[16+bank*8192:16+(bank+1)*8192]
  for i in range(8190):
   d=q[i+1]|q[i+2]<<8
   if bank in(89,119,120,125,126,127)and inside(d):
    if q[i]in(0x20,0x4c,0x6c):near.append((bank,i,q[i],d))
    if q[i]in read_ops:readers.append((bank,i,q[i],d))
   if bank==89 and q[i]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
    d2=0xa000+i+2+(q[i+1]-256 if q[i+1]&128 else q[i+1])
    if inside(d2):rel.append((0xa000+i,q[i],d2))
   if(q[i+2]==0xd9 and inside(q[i]|q[i+1]<<8))or(q[i]==0xd9 and inside(d)):
    triples.append((bank,i,q[i:i+3].hex()))
   for w in aliases:
    if q[i]in(0x20,0x4c,0x6c)and 0xa000+(d&8191)in targets and w<=d<w+8192:
     aliases[w].append((bank,i,q[i],d))
  for i in range(8180):
   if(q[i]==q[i+5]==q[i+10]==0xa9 and q[i+2:i+5]==bytes.fromhex('8d6c01')
    and q[i+7:i+10]==bytes.fromhex('8d6d01')and q[i+11]==0xd9):
    d=q[i+1]|q[i+6]<<8
    if inside(d):far.append((bank,i,d))
 public=raw[off(79,0xa000):off(79,0xa000)+8192];public_targets=[]
 for row in range(144):
  ix=public[0x1975+row];d=public[0x18e5+row]|public[0x1a05+ix]<<8
  if public[0x1a33+ix]==0xd9 and inside(d):public_targets.append((row,d))
 private=Header.extract(raw)[0];private_near=[];private_tagged=[]
 for part,q in enumerate(private):
  for i in range(len(q)-2):
   d=q[i+1]|q[i+2]<<8
   if q[i]in(0x20,0x4c,0x6c)and inside(d):private_near.append((part,i,q[i:i+3].hex()))
   if(q[i+2]==0xd9 and inside(q[i]|q[i+1]<<8))or(q[i]==0xd9 and inside(d)):
    private_tagged.append((part,i,q[i:i+3].hex()))
 rda=[(kind,i,raw[bo+i]&127,raw[ho+i])for kind,n,bo,ho in Residency.RDA_TABLES
  for i in range(n)if(raw[bo+i]&127)==89]
 return dict(ranges=ranges,near_patterns=near,relative_patterns=rel,read_patterns=readers,
  tagged_patterns=triples,native_SFC_patterns=far,public144_targets=public_targets,
  private_near_patterns=private_near,private_tagged_patterns=private_tagged,
  C_E_aliases=aliases,RDA224_whole_D9_descriptors=rda,
  qualified=False,scope='Byte census only. Opcode-looking operands/data require actual source/mapper ownership classification.')


def peek(m,lo,hi):return T.peek(m,lo,hi)


def reset(m):
 m.ff_pending=[];m.ff_scopes=[];m.ff_removed=set()


def at_step(cpu):
 """Bind removals to completed real SFC side frames, not all mapper writes."""
 m=cpu.memory
 if not hasattr(m,'joint_io_writes'):return
 if not hasattr(m,'ff_pending'):reset(m)
 here=T.point(cpu)
 for item in list(m.ff_pending):
  if(cpu.pc,cpu.sp)!=item['stop']:continue
  end=len(m.joint_io_writes)
  indexed=[(i,v)for i,(a,v)in enumerate(m.joint_io_writes[item['begin']:end],item['begin'])if a==0x5115]
  values=[v for i,v in indexed]
  assert m.rawtags[1]==item['saved_A_bank']and list.__getitem__(m,0x145)==item['saved_A_bank'],('Side mapper return',item,values)
  old=m.bundle['raw'][off(89,0xaa93):off(89,0xaa93)+5]==bytes.fromhex('a9828d6c01')
  if old:
   assert values[:3]==[0xfc,0xcf,0xbe]and values[-2:]==[0xcf,item['saved_A_bank']],('Exact retired side transport',item,values)
   retired=(indexed[0][0],indexed[1][0],indexed[-2][0])
   assert len(set(retired))==3
   m.ff_removed.update(retired)
  else:
   assert values[0]==0xbe and values[-1]==item['saved_A_bank'],('Direct retained side transport',item,values)
   retired=()
  m.ff_scopes.append(dict(entry_SP=item['entry_SP'],return_PC=cpu.pc,return_SP=cpu.sp,
   mapper_values=values,removed_writes=[m.joint_io_writes[i]for i in retired],
   source_cycles=cpu.processorCycles-item['cycle']))
  m.ff_pending.remove(item)
 if here!=(0xd9,0xbc58)or list.__getitem__(m,0x6002)!=22:return
 sp=cpu.sp
 assert peek(m,0x101+sp,0x103+sp)==bytes.fromhex('6d01'),('Existing D9 naked SFC contract',here,sp)
 saved=list.__getitem__(m,0x103+sp)
 ret=(list.__getitem__(m,0x104+sp)|list.__getitem__(m,0x105+sp)<<8)+1
 m.ff_pending.append(dict(begin=len(m.joint_io_writes),entry_SP=sp,
  saved_A_bank=saved,stop=(ret,sp+5),cycle=cpu.processorCycles))


def equal(a,b,label,endpoints):
 assert not a.ff_pending and not b.ff_pending,(label,'Incomplete side scope')
 assert len(a.ff_scopes)==len(b.ff_scopes),(label,'Retained side callback count')
 for old,new in zip(a.ff_scopes,b.ff_scopes):
  assert old['return_PC']==new['return_PC']and old['return_SP']==new['return_SP']
  retained=list(old['mapper_values']);assert retained[:2]==[0xfc,0xcf]
  retained=retained[2:];assert retained[-2]==0xcf;del retained[-2]
  assert retained==new['mapper_values'],(label,'Every retained A mapping',old,new)
 left=[v for i,v in enumerate(a.joint_io_writes)if i not in a.ff_removed]
 assert left==b.joint_io_writes,(label,'Ordered I/O with only witnessed3-map removals',
  len(a.joint_io_writes),len(b.joint_io_writes),len(a.ff_removed))
 # Delegate every existing CPU/RAM/SMC/WRAM/PPU/OAM/read assertion unchanged.
 original=a.joint_io_writes
 try:
  a.joint_io_writes=left
  ORIGINAL_EQUAL(a,b,label,endpoints)
 finally:a.joint_io_writes=original


ORIGINAL_EQUAL=T.equal


@contextmanager
def observation():
 old_step=T.AuditCPU.step;old_clear=T.clear
 def step(c):at_step(c);return old_step(c)
 def clear(m):old_clear(m);reset(m)
 with patch.object(T.AuditCPU,'step',step),patch.object(T,'clear',clear),patch.object(T,'equal',equal):yield


def main_pairs(raw,names=('FF FIGHTER',),version=2):
 image=prototype(raw,version);roster=T.Q.P.Current.Cadence.Previous.roster(raw);rows=[]
 with observation(),T.context(),patch.object(T.J.Scan,'CompleteMain',T.Trace),\
  patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
  for name in names:
   models=[];contracts=[];constructors=[]
   for code in(raw,image):
    m,contract,ctor=T.J.Scan.start(code,roster[name],dict(phase='FF side study cold'))
    models.append(m);contracts.append(contract);constructors.append(ctor)
   assert constructors[0]==constructors[1]and contracts[0]==contracts[1]
   equal(*models,(name,'separate actual cold/menu/Start'),[m.joint_last_Main for m in models])
   samples=[]
   for phase,pad,updates,fields in T.PHASES:
    for age in range(updates):
     traces=[T.Trace(),T.Trace()];cost=[]
     for m,contract,trace in zip(models,contracts,traces):
      if age==0:T.N.put(m,**fields)
      T.clear(m);cost.append(T.B.main_step(m,pad,trace));T.J.Scan.identity(m,contract)
     equal(*models,(name,phase,age),[t.end for t in traces])
     assert cost[0][1]==cost[1][1],(name,phase,'NMI cycles',cost)
     samples.append(dict(phase=phase,age=age,Main=[c[0]for c in cost],NMI=cost[0][1],
      saved=cost[0][0]-cost[1][0],side_calls=len(models[0].ff_scopes),
      precisely_removed_mapper_writes=len(models[0].ff_removed),
      scope_cycles=[[q['source_cycles']for q in m.ff_scopes]for m in models]))
   row=dict(name=name,updates=len(samples),samples=samples)
   rows.append(row);print('FF_SIDE_MAIN '+json.dumps(row,separators=(',',':')),flush=True)
 return dict(passed=True,rows=rows,paired_Main=sum(r['updates']for r in rows),
  separate_cold_menu_Start_images=2*len(rows),all_native_0100_017A_and_live_stack_exact=True,
  AXYP_PC_SP_all_private_RAM_PPU_OAM_IO_reads_and_retained_ordered_writes_exact=True,
  only_removed_hardware_writes='Three witnessed5115 maps FC,CF,CF per completed genuine selected22 side SFC; every retained mapping and every other I/O write stays ordered/exact.',
  native_qualified=False)


class Capture(T.Trace):
 def __init__(self):super().__init__();self.seeds=[];self.stop=None
 def run(self,c,stop):
  self.stop=stop
  def watch(q):
   if T.point(q)==(0xd9,0xbc58)and list.__getitem__(q.memory,0x6002)==22:
    self.seeds.append(Clone.clone(q))
  T.execute(c,stop,watch);self.end=T.regs(c);c.memory.joint_last_Main=self.end


def callbacks(raw,names=('FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF')):
 image=prototype(raw);rows=[];count=0;hist=Counter()
 with observation(),T.context():
  for name in names:
   memory=T.Q.P.start(raw,name);cap=Capture();T.B.main_step(memory,0,cap)
   assert len(cap.seeds)==4,(name,'Four genuine side callbacks',len(cap.seeds))
   cases=[(seed,None,None)for seed in cap.seeds]
   cases.extend((cap.seeds[0],p,None)for p in range(256))
   cases.extend((cap.seeds[0],0xe1,(bank,ix))for bank in(2,3)for ix in range(16))
   local=Counter()
   for seed,status,poison in cases:
    pair=[Clone.clone(seed,code)for code in(raw,image)];s=seed.sp;m=seed.memory
    assert peek(m,0x101+s,0x103+s)==bytes.fromhex('6d01')
    stop=((list.__getitem__(m,0x104+s)|list.__getitem__(m,0x105+s)<<8)+1,s+5)
    for c in pair:
     T.clear(c.memory)
     if status is not None:c.p=status
     if poison is not None:c.memory.ram[poison[0]][0x1fe0+poison[1]]^=1
     T.execute(c,stop)
     at_step(c) # Observe the reached return boundary without executing it.
    equal(*(c.memory for c in pair),(name,'Actual complete side return',status,poison),[T.regs(c)for c in pair])
    saving=pair[0].processorCycles-pair[1].processorCycles
    local[saving]+=1;hist[saving]+=1;count+=1
   row=dict(name=name,genuine_calls=4,callback_pairs=len(cases),all256P=True,
    both_16B_private_header_poisons=32,cycle_savings=dict(local))
   rows.append(row);print('FF_SIDE_CALLBACK '+json.dumps(row,separators=(',',':')),flush=True)
 return dict(passed=True,callback_pairs=count,rows=rows,cycle_savings=dict(hist),
  AXYP_PC_SP_0100_017A_live_stack_all_private_RAM_ordered_reads_retained_IO_exact=True,
  owning_cookie_failure_path_closure_not_claimed_by_arbitrary_header_poisons=True,
  native_qualified=False)


def prefix_returns(raw):
 """Transport-only finite proof with an explicit unchanged-owner RTS fixture."""
 image=prototype(raw);hist=Counter();cases=0
 with observation(),T.context():
  memory=T.Q.P.start(raw,'FF FIGHTER');cap=Capture();T.B.main_step(memory,0,cap)
  seed=cap.seeds[0];s=seed.sp;m=seed.memory
  stop=((list.__getitem__(m,0x104+s)|list.__getitem__(m,0x105+s)<<8)+1,s+5)
  for status in range(256):
   for arg in(0,1,0x16,0x55,0x7f,0x80,0xa7,0xff):
    for family in(0,32,255):
     pair=[Clone.clone(seed,code)for code in(raw,image)]
     for c in pair:
      T.clear(c.memory);c.a=arg;c.x=(arg*17+status)&255;c.y=(arg*43+status)&255;c.p=status
      c.memory[0x16a]=arg;c.memory[0x5fe5]=family
      for _ in range(2000):
       if T.point(c)==(0xbe,0xb42a):break
       c.step()
      else:raise AssertionError(('FF owning boundary',status,arg,family,T.point(c)))
     old,new=pair
     assert old.sp+3==new.sp
     assert peek(old.memory,0x101+old.sp,0x104+old.sp)==bytes.fromhex('6d01cf')
     assert peek(old.memory,0x104+old.sp,0x200)==peek(new.memory,0x101+new.sp,0x200)
     assert(old.a,old.x,old.y,old.p)==(new.a,new.x,new.y,new.p)
     for c in pair:
      # Explicit fixture: unchanged owning target may return arbitrary AXYP.
      c.a,c.x,c.y,c.p=(arg^0xa7),(arg*29)&255,(arg*37)&255,(status^0xc5)|0x30
      c.pc=(c.stPopWord()+1)&65535;c.processorCycles+=6
      T.execute(c,stop);at_step(c)
     equal(*(c.memory for c in pair),('FF transport fixture return',status,arg,family),[T.regs(c)for c in pair])
     hist[pair[0].processorCycles-pair[1].processorCycles]+=1;cases+=1
 return dict(passed=True,cases=cases,all256P=True,arguments=8,family_flag_values=3,
  genuine_selected22_SFC_ancestry=True,only_completed3B_CF_far_frame_removed=True,
  all_native_0100_017A_live_stack_AXYP_PC_SP_private_RAM_retained_IO_exact=True,
  explicit_owning_RTS_fixture=True,owning_auth_or_backend_not_executed=True,cycle_savings=dict(hist))


def interrupt_state_probe(raw):
 """Exploratory state-only gate; I/O correspondence is a separate obligation."""
 image=prototype(raw);cuts=[];seen=set();counts=Counter()
 with T.context():
  memory=T.Q.P.start(raw,'FF FIGHTER');cap=Capture();T.B.main_step(memory,0,cap)
  seed=cap.seeds[0];s=seed.sp;m=seed.memory
  stop=((list.__getitem__(m,0x104+s)|list.__getitem__(m,0x105+s)<<8)+1,s+5)
  z=Clone.clone(seed,image)
  def collect(c):
   tag,pc=T.point(c)
   owned=tag==0xd9 and any(p<=pc<p+len(bytes.fromhex(a))for p,a,b in ROWS)
   pending=0x15a<=pc<0x17b or tag==0xfe and 0xfe2c<=pc<=0xfe3c
   if owned or pending:
    key=(tag,pc,c.sp)
    if key not in seen:seen.add(key);cuts.append(Clone.clone(c))
  T.execute(z,stop,collect)
  assert len(cuts)<80,len(cuts)
  for cut in cuts:
   for kind in('nmi','irq'):
    if kind=='irq'and cut.p&4:continue
    pair=[Clone.clone(seed),Clone.clone(cut,image)]
    for c in pair:
     before=T.regs(c);live=peek(c.memory,0x101+c.sp,0x200);smc=peek(c.memory,0x140,0x17b)
     resume=c.pc,c.sp;getattr(c,kind)();T.execute(c,resume)
     after=T.regs(c)
     assert tuple(v&0xef if i==3 else v for i,v in enumerate(before))==tuple(v&0xef if i==3 else v for i,v in enumerate(after))
     assert peek(c.memory,0x101+c.sp,0x200)==live and peek(c.memory,0x140,0x17b)==smc
     T.execute(c,stop)
    a,b=[c.memory for c in pair]
    native=[(i,list.__getitem__(a,i),list.__getitem__(b,i))for i in range(0x8000)
     if not 0x17b<=i<0x200 and list.__getitem__(a,i)!=list.__getitem__(b,i)]
    private=[(bank,i,x,y)for bank in range(4)for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))if x!=y]
    same=T.J.state(a)==T.J.state(b)and peek(a,0x100,0x140)==peek(b,0x100,0x140)and T.regs(pair[0])==T.regs(pair[1])and peek(a,0x101+pair[0].sp,0x200)==peek(b,0x101+pair[1].sp,0x200)
    if not same:return dict(passed=False,counterexample=dict(cut=T.point(cut),SP=cut.sp,
     NmiDisable=list.__getitem__(cut.memory,0x139),vector=kind,native=native[:20],private=private[:20],
     endpoints=[T.regs(c)for c in pair]),I_O_not_qualified=True)
    counts[kind]+=1
 return dict(passed=True,candidate_cuts=len(cuts),vectors=dict(counts),
  exact_return_state_no_private_or_page1_masks=True,I_O_not_qualified=True,
  scope='Genuine FF callback. Candidate owned/pending-map cuts versus original pre-prefix entry, actual NmiDisable retained. No claim of ordered ISR I/O equivalence yet.')


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--names',nargs='+',default=['FF FIGHTER'])
 p.add_argument('--version',type=int,choices=(1,2),default=2);p.add_argument('--funding-only',action='store_true')
 p.add_argument('--callbacks',action='store_true')
 p.add_argument('--census',action='store_true')
 p.add_argument('--interrupt-state-probe',action='store_true')
 p.add_argument('--prefix-returns',action='store_true')
 a=p.parse_args();raw=T.ROM.read_bytes()
 result=prefix_returns(raw)if a.prefix_returns else interrupt_state_probe(raw)if a.interrupt_state_probe else ingress_census(raw)if a.census else funding_abi(raw)if a.funding_only else callbacks(raw)if a.callbacks else main_pairs(raw,a.names,a.version)
 print('FF_SIDE_STUDY '+json.dumps(dict(passed=result.get('passed',False),source_only=True,
  parent=H(raw),in_memory_prototype=H(prototype(raw,a.version)),version=a.version,native_qualified=False,
  result=result,source_SHA256=H(Path(__file__).read_bytes()),ROM_copies=0,output_files=0),separators=(',',':')),flush=True)


if __name__=='__main__':main()
