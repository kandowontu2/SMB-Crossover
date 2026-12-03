"""Independent actual701c WWF side-call continuations; stdout-only API.

Capture starts at the native E497 caller, before any far transport. A future
candidate must match full callback/Main state; mapper removals require their
own exact transaction witness and are never hidden by this comparator.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import study_shared_main_calls_1203 as Profile
import check_shared_header_pair_1130 as Clone

T=Profile.T
ROOT=Path(__file__).resolve().parents[2]
PARENT='701c113fd0238b54e9607d5da9fa7aae7a9f29cb8b9f8aafc82115cd8e58b94f'
NAMES=('HULK HOGAN','TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN','RANDY SAVAGE','ANDRE THE GIANT')
FIXED=(0xf7,0xf8,0xfd,0xff)
POINTS={(161,0xbea2),(217,0xbc58),(207,0xb6e0),(215,0xb04a),
 (215,0xb08e),(1,0xdfa9),(224,0xb797),(254,0x958b)}
H=lambda b:sha256(b).hexdigest()


def scalar(c):
 m=c.memory
 return dict(point=[T.point(c)[0],f'{c.pc:04X}'],AXYP_SP_PC=T.regs(c),
  A_shadow=list.__getitem__(m,0x145),C_shadow=list.__getitem__(m,0x7da1),
  marker01FA=list.__getitem__(m,0x1fa),owner=list.__getitem__(m,0x6002),
  low3=list.__getitem__(m,0x5fe8)&7,NmiDisable=list.__getitem__(m,0x139),
  live_stack_prefix=T.peek(m,0x101+c.sp,min(0x200,0x10c+c.sp)).hex(),
  all33_SMC=T.peek(m,0x15a,0x17b).hex())


class Capture(T.Trace):
 def __init__(self):
  super().__init__();self.seeds=[];self.rows=[];self.stop=None
 def run(self,c,stop):
  self.stop=stop
  def watch(q):
   point=T.point(q)
   outer=q.pc==0xe497 and point[0]in FIXED
   if outer or point in POINTS:
    self.rows.append(scalar(q))
    if outer:self.seeds.append(Clone.clone(q))
  T.execute(c,stop,watch)
  self.end=T.regs(c);c.memory.joint_last_Main=self.end


def capture(raw,name,warm_updates=16,buttons=0):
 assert H(raw)==PARENT
 m=T.Q.P.start(raw,name)
 for _ in range(warm_updates):T.B.main_step(m,0,T.Trace())
 trace=Capture();main,nmi=T.B.main_step(m,buttons,trace)
 assert len(trace.seeds)==4,(name,'Expected four actual ordinary side callers',len(trace.seeds))
 return m,trace,dict(name=name,warm_updates=warm_updates,buttons=buttons,Main_cycles=main,NMI_cycles=nmi)


def callback_stop(c):
 # The real E497 entry is reached by native JSR. It tail-jumps through the
 # router; its genuine final RTS returns to this caller-owned word.
 assert c.pc==0xe497 and T.point(c)[0]in FIXED
 return int.from_bytes(T.peek(c.memory,0x101+c.sp,0x103+c.sp),'little')+1,c.sp+2


def exact_state(a,b,label,endpoints):
 assert endpoints[0]==endpoints[1],(label,'Full AXYP/PC/SP',endpoints)
 assert T.J.state(a)==T.J.state(b),(label,'Every native/private state section')
 assert T.peek(a,0x100,0x140)==T.peek(b,0x100,0x140),(label,'Native0100..013F')
 sp=endpoints[0][4]
 assert T.peek(a,0x101+sp,0x200)==T.peek(b,0x101+sp,0x200),(label,'True live stack')
 assert a.joint_reads==b.joint_reads and a.ppu_log==b.ppu_log,(label,'Ordered input/PPU reads and PPU transactions')
 assert a.joint_oam_dma==b.joint_oam_dma,(label,'Complete OAM DMA')
 assert a.ram_writes==b.ram_writes,(label,'Ordered private RAM writes')
 assert not a.blocked and not b.blocked,(label,'Blocked private write')
 # Deliberately return all I/O, including every mapper write, for a precise
 # owning protocol to compare. There is no blanket mapper filter here.
 return tuple(a.joint_io_writes),tuple(b.joint_io_writes)


def baseline(raw,names=NAMES,warm_updates=16):
 rows=[]
 with T.context():
  for name in names:
   completed,trace,row=capture(raw,name,warm_updates)
   callbacks=[]
   for index,seed in enumerate(trace.seeds):
    c=Clone.clone(seed);before=c.processorCycles;entry=scalar(c);stop=callback_stop(c)
    T.execute(c,stop)
    callbacks.append(dict(index=index,entry=entry,return_AXYP_SP_PC=T.regs(c),
     callback_cycles=c.processorCycles-before,callback_stop=stop))
    T.execute(c,trace.stop)
    # Both executions are original, so this is a source capture/continuation
    # sanity check, not an old/new optimization equivalence claim.
    assert T.regs(c)==trace.end
    assert T.J.state(c.memory)==T.J.state(completed)
    assert T.peek(c.memory,0x100,0x140)==T.peek(completed,0x100,0x140)
    assert T.peek(c.memory,0x101+c.sp,0x200)==T.peek(completed,0x101+c.sp,0x200)
   row.update(callbacks=callbacks,reached_route=trace.rows,
    baseline_actual_continuations_exact=True,
    marker01FA_counts=dict(Counter(q['marker01FA']for q in trace.rows if q['point']==[217,'BC58'])))
   rows.append(row)
 return dict(passed=True,scope='Original701c actual native-E497 callback/Main capture only; no candidate equivalence.',
  parent_SHA256=H(raw),rows=rows,actual_callback_count=sum(len(q['callbacks'])for q in rows),
  full_endpoints_native0100_013F_0140_017A_live_stack_all_private_RAM=True,
  marker84_C1_DFA9_exception_not_inferred_from_other_markers=True,
  source_CPU_only=True,Mesen=False,output_files=0,ROM_copies=0,
  source_SHA256={Path(p).resolve().relative_to(ROOT).as_posix():H(Path(p).read_bytes())for p in(__file__,Profile.__file__,Clone.__file__)})


def run_scoped(c,stop):
 """Record exact real E497 I/O scopes, including the final return boundary."""
 scopes=[];active=None
 def watch(q):
  nonlocal active
  if active is not None and(q.pc,q.sp)==active['stop']:
   active['end']=len(q.memory.joint_io_writes);scopes.append(active);active=None
  if q.pc==0xe497 and T.point(q)[0]in FIXED:
   assert active is None,'No recursive side callback in the admitted trace'
   m=q.memory
   active=dict(stop=callback_stop(q),begin=len(m.joint_io_writes),Y=q.y,
    saved_A=m.rawtags[1],fast=m[0x6002]==29 and m[0x5fe8]&7<6 and m[0x1fa]!=0x84)
 T.execute(c,stop,watch);watch(c)
 assert active is None
 return scopes


def exact_io(old,new,old_scopes,new_scopes,label):
 assert len(old_scopes)==len(new_scopes),(label,'Actual completed E497 scope count')
 removed=set();fast=0
 for left,right in zip(old_scopes,new_scopes):
  assert tuple(left[k]for k in('stop','Y','saved_A','fast'))==tuple(right[k]for k in('stop','Y','saved_A','fast'))
  if not left['fast']:continue
  a=old.joint_io_writes;b=new.joint_io_writes
  old_maps=[(i,v)for i,(at,v)in enumerate(a[left['begin']:left['end']],left['begin'])if at==0x5115]
  new_maps=[v for at,v in b[right['begin']:right['end']]if at==0x5115]
  assert[v for i,v in old_maps]==[0xa1,0xd9,0xcf,0xd7,0xe0,0xd7,0xfe,0xcf,left['saved_A']],(label,'Exact retired ladder',old_maps)
  assert new_maps==[0xa1,0xd9,0xfe,right['saved_A']],(label,'Exact retained naked SFC transport',new_maps)
  removed.update(old_maps[i][0]for i in(2,3,4,5,7));fast+=1
 retained=[row for i,row in enumerate(old.joint_io_writes)if i not in removed]
 assert retained==new.joint_io_writes,(label,'Every retained I/O write including all A/C/E mapper writes remains ordered')
 return dict(fast_callbacks=fast,exact_removed5115=len(removed))


def callbacks(raw,candidate,names=NAMES,all_status=True):
 """Actual caller seed; all-P complete callbacks and genuine Main endings."""
 import compose_shared_wwf_side_forward_1203 as C
 assert H(raw)==PARENT
 assert bytes(candidate)==C.compose(raw)
 executed={Path(p).resolve():H(Path(p).read_bytes())for p in(__file__,C.__file__,Profile.__file__,Clone.__file__)}
 rows=[];pairs=0;main_pairs=0;cost=Counter();ports=0
 with T.context():
  for name in names:
   completed,trace,row=capture(raw,name)
   assert all(q.memory[0x6002]==29 and q.memory[0x5fe8]&7==NAMES.index(name)for q in trace.seeds)
   cases=[(seed,None,index)for index,seed in enumerate(trace.seeds)]
   if all_status:cases.extend((trace.seeds[0],p,0)for p in range(256))
   local=Counter()
   for seed,status,index in cases:
    cpus=[Clone.clone(seed,image)for image in(raw,candidate)]
    stop=callback_stop(seed);scopes=[];starts=[]
    for c in cpus:
     if status is not None:c.p=status
     T.clear(c.memory);starts.append(c.processorCycles);scopes.append(run_scoped(c,stop))
    label=(name,index,status,'Complete native E497 callback')
    exact_state(*(c.memory for c in cpus),label,[T.regs(c)for c in cpus])
    protocol=exact_io(*(c.memory for c in cpus),*scopes,label)
    ports+=protocol['exact_removed5115'];saved=(cpus[0].processorCycles-starts[0])-(cpus[1].processorCycles-starts[1])
    cost[saved]+=1;local[saved]+=1;pairs+=1
    if status is None:
     following=[]
     for c in cpus:T.clear(c.memory);following.append(run_scoped(c,trace.stop))
     label=(name,index,'Actual full Main continuation')
     exact_state(*(c.memory for c in cpus),label,[T.regs(c)for c in cpus])
     protocol=exact_io(*(c.memory for c in cpus),*following,label)
     ports+=protocol['exact_removed5115'];main_pairs+=1
   row=dict(name=name,callback_pairs=len(cases),genuine_Main_continuations=4,all256_incoming_P=all_status,
    callback_cycle_saving_histogram=dict(local))
   rows.append(row)
   print('WWF_SIDE_RETURN_ROW '+json.dumps(row,separators=(',',':')),flush=True)
 assert all(H(p.read_bytes())==digest for p,digest in executed.items()),'Executed source changed during independent proof'
 paths=set(executed)
 for name,module in tuple(sys.modules.items()):
  filename=getattr(module,'__file__',None)
  if filename:
   p=Path(filename).resolve()
   if p.suffix=='.py'and(p.is_relative_to(ROOT)or name.startswith('py65')):paths.add(p)
 bindings={p.relative_to(ROOT).as_posix()if p.is_relative_to(ROOT)else p.as_posix():H(p.read_bytes())for p in sorted(paths)}
 return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(candidate),rows=rows,
  complete_outer_callback_pairs=pairs,genuine_full_Main_continuations=main_pairs,
  callback_cycle_saving_histogram=dict(cost),witnessed_removed5115_writes=ports,
  all_native0100_013F_0140_017A_live_stack_all_private_RAM_exact=True,
  exact_full_AXYP_PC_SP_no_P_mask=True,full33_SMC_exact=True,
  ordered_all_nonretired_IO_PPU_OAM_and_private_writes_exact=True,
  removed_transactions='Only actual fast E497 scopes: oldA1,D9,CF,D7,E0,D7,FE,CF,savedA → newA1,D9,FE,savedA; exactlyCF,D7,E0,D7,CF removed.',
  scope='Genuine initialized701c E497 caller seeds. All-P cases are public-ABI fixtures; full Main continuations use actual incoming statuses. Synthetic C1/marker/variant failures and ISR are separate.',
  source_CPU_only=True,Mesen=False,output_files=0,ROM_copies=0,
  source_SHA256=bindings)


if __name__=='__main__':
 print('WWF_SIDE_RETURN_CAPTURE '+json.dumps(baseline(T.ROM.read_bytes()),separators=(',',':')),flush=True)
