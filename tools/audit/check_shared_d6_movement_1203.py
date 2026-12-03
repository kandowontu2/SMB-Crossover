"""Unqualified strict738 D6 complete-return investigation; one checkpoint.

No ROM writer or emulator. The first stage deliberately checks complete real
callbacks before broader finite/ISR work, so an ancestor-sensitive difference
is retained as a counterexample rather than normalized away.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import compose_shared_d6_movement_1203 as C
import check_shared_empty_sfx_mix_1202 as T
import check_shared_header_pair_1130 as Clone

ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
NAMES=('SONIC','SUPER SONIC','PRINCE PERSIA','DONKEY KONG JR','BUB','EXCITEBIKE','GETSU FUMA')
H=lambda q:sha256(q).hexdigest()


def parent():
 raw=ROM.read_bytes()
 if H(raw)!=C.PARENT:
  import compose_shared_wwf_scan_current_1203 as Scan
  assert H(raw)==Scan.CANDIDATE,(H(raw),'Unknown installed parent')
  raw=Scan.inverse(raw)
 assert H(raw)==C.PARENT
 return raw


def bindings():
 found={}
 for module in tuple(sys.modules.values()):
  source=getattr(module,'__file__',None)
  if source and Path(source).suffix=='.py':
   path=Path(source).resolve()
   if path.is_relative_to(ROOT) or 'py65' in path.parts:
    found[path.as_posix()]=H(path.read_bytes())
 return dict(sorted(found.items()))


class Capture(T.Trace):
 def __init__(self):super().__init__();self.seeds=[];self.stop=None
 def run(self,c,stop):
  self.stop=stop
  def watch(q):
   if T.point(q)==(0xd6,0xa614):self.seeds.append(Clone.clone(q))
  T.execute(c,stop,watch);self.end=T.regs(c);c.memory.joint_last_Main=self.end


def callback_stop(c):
 p=lambda at:list.__getitem__(c.memory,at)
 assert c.sp<=0xfd,('Nonwrapped genuine near frame required',c.sp)
 return ((p(0x101+c.sp)|(p(0x102+c.sp)<<8))+1,c.sp+2)


def differences(a,z):
 left,right=a.memory,z.memory
 sections=[i for i,(x,y)in enumerate(zip(T.J.state(left),T.J.state(right)))if x!=y]
 native=[(hex(i),list.__getitem__(left,i),list.__getitem__(right,i))for i in range(0x8000)
  if not 0x17b<=i<0x200 and list.__getitem__(left,i)!=list.__getitem__(right,i)]
 private=[(bank,hex(i),x,y)for bank in range(4)
  for i,(x,y)in enumerate(zip(left.ram[bank],right.ram[bank]))if x!=y]
 sp=a.sp
 return dict(state_sections=sections,native_differences=native[:40],
  private_differences=private[:40],private_difference_count=len(private),
  AXYP_SP_PC=(T.regs(a),T.regs(z)),
  live_stack_equal=T.peek(left,0x101+sp,0x200)==T.peek(right,0x101+sp,0x200),
  native0100_017A_equal=T.peek(left,0x100,0x17b)==T.peek(right,0x100,0x17b),
  ordered_reads_equal=left.joint_reads==right.joint_reads,
  ordered_private_writes_equal=left.ram_writes==right.ram_writes,
  ordered_nonmapper_writes_equal=[e for e in left.joint_io_writes if not 0x5114<=e[0]<=0x5117]==[e for e in right.joint_io_writes if not 0x5114<=e[0]<=0x5117],
  old_mapper=[e for e in left.joint_io_writes if 0x5114<=e[0]<=0x5117],
  new_mapper=[e for e in right.joint_io_writes if 0x5114<=e[0]<=0x5117],
  PPU_equal=left.ppu_log==right.ppu_log,OAM_equal=left.joint_oam_dma==right.joint_oam_dma,
  blocked=(left.blocked,right.blocked))


def exact(diff):
 return not diff['state_sections'] and diff['AXYP_SP_PC'][0]==diff['AXYP_SP_PC'][1] and all(diff[k]for k in
  ('live_stack_equal','native0100_017A_equal','ordered_reads_equal','ordered_private_writes_equal',
   'ordered_nonmapper_writes_equal','PPU_equal','OAM_equal'))and not any(diff['blocked'])


def callback(raw,image,name,warm=16):
 with T.context():
  m=T.Q.P.start(raw,name)
  for _ in range(warm):T.B.main_step(m,0,T.Trace())
  capture=Capture();T.B.main_step(m,0,capture)
  assert capture.seeds,(name,'No genuine D6 movement call')
  rows=[]
  for index,seed in enumerate(capture.seeds):
   pair=[Clone.clone(seed,code)for code in(raw,image)]
   stop=callback_stop(seed);cost=[]
   for c in pair:
    T.clear(c.memory);before=c.processorCycles;T.execute(c,stop)
    cost.append(c.processorCycles-before)
   diff=differences(*pair)
   row=dict(query=index,input_AXYP_SP_PC=T.regs(seed),source_owner=list.__getitem__(seed.memory,0x6002),
    callback_stop=stop,callback_cycles=cost,callback_saving=cost[0]-cost[1],callback=diff,
    passed=exact(diff))
   rows.append(row)
   if not row['passed']:break
   # Real caller continuation, not an invented return trampoline.
   for c in pair:T.execute(c,capture.stop)
   row['Main_continuation']=differences(*pair)
   row['passed']=exact(row['Main_continuation'])
   if not row['passed']:break
 return dict(passed=all(q['passed']for q in rows),name=name,warm_Main=warm,
  captured_queries=len(capture.seeds),rows=rows,parent_SHA256=H(raw),candidate_SHA256=H(image),
  source_CPU_only=True,Mesen=False,scope='Genuine near A51B-to-A614 callback and actual enclosing Main return; no finite, ISR or future dead-stack qualification yet.')


def save(path,key,result,raw,image):
 old=json.loads(path.read_text())if path.exists()else dict(passed=False,source_qualified=False,
  parent_SHA256=H(raw),candidate_SHA256=H(image),stages={})
 assert old['parent_SHA256']==H(raw)and old['candidate_SHA256']==H(image)
 result=dict(result,executed_source_SHA256=H(Path(__file__).read_bytes()),
  executed_source=Path(__file__).read_text(),source_SHA256=bindings())
 old['stages'][key]=result
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(old,indent=2)+'\n')
 print('D6_STAGE '+json.dumps(dict(stage=key,passed=result['passed'],receipt_SHA256=H(path.read_bytes()),
  parent_SHA256=H(raw),candidate_SHA256=H(image),rows=result.get('rows')),separators=(',',':')),flush=True)


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--names',nargs='+',default=list(NAMES))
 ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
 if sys.platform=='win32':
  import ctypes
  ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
  ctypes.windll.kernel32.SetPriorityClass.argtypes=(ctypes.c_void_p,ctypes.c_ulong)
  assert ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
 raw=parent();image=C.compose(raw);assert C.inverse(image,C.PARENT)==raw
 for name in args.names:
  result=callback(raw,image,name);save(args.output,'callback:'+name,result,raw,image)
  if not result['passed']:raise SystemExit(1)
