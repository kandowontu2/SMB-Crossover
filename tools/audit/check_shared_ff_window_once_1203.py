"""Staged exact-current FF window-hoist proof; one aggregate, no ROM file.

Frozen prior finite/cold/Main/header primitives are explicitly adapted to the
new parent and rewrite. This does not relabel their earlier results. New ISR
cuts and expanded reader closure cover temporary FfTemp and removed tile
stores in addition to the old descriptor domain.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import argparse
import ast
import copy
import json
import os

import compose_shared_ff_window_once_1203 as C
import check_shared_ff_body_decode_1203 as Q
import check_shared_ff_body_readers_1203 as Readers

T=Q.T
ROOT=Path(__file__).resolve().parents[2]
OUTPUT=ROOT/'build/shared-ff-window-once-1203/receipt.json'
H=lambda b:sha256(b).hexdigest()
EXECUTED_SOURCE=Path(__file__).read_text()


def flush(name,result):
 data=json.loads(OUTPUT.read_text())if OUTPUT.exists()else{}
 assert data.get('parent_SHA256',C.PARENT)==C.PARENT
 assert data.get('candidate_SHA256',C.CANDIDATE)==C.CANDIDATE
 assert Path(__file__).read_text()==EXECUTED_SOURCE
 data.update(passed=False,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
  source_CPU_only=True,Mesen=False,ROM_files=0,output_files=1)
 data.setdefault('stages',{})[name]=dict(result=result,executed_checker_SHA256=H(EXECUTED_SOURCE.encode()),
  bindings=Q.bindings())
 data['executed_checker_source']=EXECUTED_SOURCE
 OUTPUT.parent.mkdir(parents=True,exist_ok=True)
 with OUTPUT.open('w',encoding='utf-8',newline='\n')as f:
  json.dump(data,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print('FF_WINDOW_STAGE '+json.dumps(dict(stage=name,passed=result.get('passed',False),
  receipt=OUTPUT.as_posix(),SHA256=H(OUTPUT.read_bytes())),separators=(',',':')),flush=True)
 return result


def prepare(raw):
 image=C.compose(raw);assert C.inverse(image,C.PARENT)==raw
 p=C.program();assert p['used']==347
 return dict(passed=True,composition=C.describe(raw),complete_owned_body_bytes=348,
  later_reject_leaf_branches_shortened_earlier_JSR_address_preserved=True,
  FfTemp_original_Find_result_zero_restored_before_every_success=True,
  native_code_unchanged_except_complete16byte_build_cookie=True)


def expanded_census(heads,video=False):
 # Execute the existing census definition with just its affected address
 # domain expanded. Preserve every real reached head and all pointer proofs.
 tree=ast.parse(Path(Readers.__file__).read_text())
 node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='reader_census')
 hits=0
 class Domain(ast.NodeTransformer):
  def visit_Compare(self,n):
   nonlocal hits
   n=self.generic_visit(n)
   if isinstance(n.left,ast.Constant)and n.left.value==0x5c40 and len(n.comparators)==2:
    hits+=1
    temp=ast.Compare(left=n.comparators[0],ops=[ast.Eq()],comparators=[ast.Constant(0x5c0d)])
    return ast.BoolOp(op=ast.Or(),values=[n,temp])
   return n
 node=Domain().visit(node);assert hits==1
 module=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]))
 ns=dict(Readers.__dict__);exec(compile(module,str(Path(__file__).resolve())+'::expanded_census','exec'),ns)
 return ns['reader_census'](heads,video)


def reader_stage(raw):
 # The prior source proof's source allocation and pointer domains are reused
 # as code, freshly executed on the new exact parent, not copied as results.
 proxy=SimpleNamespace(**dict(vars(C),Study=C.Previous.Study))
 with patch.object(Readers,'C',proxy),patch.object(Readers,'reader_census',expanded_census):
  result=Readers.qualify(raw,C.compose(raw),Q)
 result['owning_source_entry']['new_used_bytes']=C.program()['used']
 result['removed_store_observability']='New census includes FfTemp5C0D and descriptor5C40..<5C7D; all reached IRQ/NMI reads and typed indirect domains exclude them. Tile prefix stores removed; temporary FfTemp window is restored to original zero at return.'
 result['expanded_direct_domain']=['5C0D','5C40..<5C7D']
 return result


def inject(c,kind,pending=0):
 m=c.memory;before=T.regs(c);stop=c.pc,c.sp
 live=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x15a,0x17b)
 assert T.N.get(m,'NmiDisable')==255,'Genuine busy Main admission only'
 if kind=='irq':
  list.__setitem__(m,0x5204,pending)
  if c.p&4:return False
 typ=type(m);read=typ.__getitem__;write=typ.__setitem__
 def affected(at):return at==0x5c0d or 0x5c40<=at<0x5c7d
 def rd(q,at):
  assert not(q is m and isinstance(at,int)and affected(at)),('ISR affected read',kind,hex(at),T.point(c))
  return read(q,at)
 def wr(q,at,value):
  assert not(q is m and isinstance(at,int)and affected(at)),('ISR affected write',kind,hex(at),T.point(c))
  return write(q,at,value)
 with patch.object(typ,'__getitem__',rd),patch.object(typ,'__setitem__',wr):
  getattr(c,kind)();T.execute(c,stop)
 assert T.regs(c)==before,('Full individual RTI',kind,before,T.regs(c))
 assert T.peek(m,0x101+c.sp,0x200)==live and T.peek(m,0x15a,0x17b)==smc
 return True


def isr_stage(raw,name='FF FIGHTER',pad=0):
 image=C.compose(raw);paths=[];seeds=[];models=[];traces=[]
 with Q.context():
  for code in(raw,image):
   m=T.Q.P.start(code,name)
   for _ in range(16):Q.clear(m);T.B.main_step(m,0,T.Trace())
   Q.clear(m);trace=Q.MainTrace(True);T.B.main_step(m,pad,trace)
   assert len(trace.seeds)==4
   models.append(m);traces.append(trace);seeds.append(trace.seeds)
  Q.equal(*models,(name,pad,'All four actual source inputs'),[t.end for t in traces])
  def clone_logged(c):
   q=Q.Clone.clone(c)
   for field in('writes','ram_writes','ppu_log','blocked'):
    setattr(q.memory,field,copy.deepcopy(getattr(c.memory,field)))
   return q
  def key(c):
   m=c.memory
   return(c.sp,c.p&4,tuple(m.rawtags),T.N.get(m,'CurrentBankC'),
    tuple(m.joint_reads),tuple(m.joint_io_writes),tuple(m.ram_writes),tuple(m.ppu_log))
  total=Counter();counts=[]
  for call in range(4):
   pair=[s[call][0]for s in seeds];main_stop=seeds[0][call][1]
   assert main_stop==seeds[1][call][1]
   counts_by_side=[];canonical=[]
   for seed in pair:
    walker=clone_logged(seed);Q.clear(walker.memory);stop=Q.body_stop(seed)
    count=0;by_domain={}
    for _ in range(20000):
     if(walker.pc,walker.sp)==stop:break
     if T.point(walker)[0]==3 and C.START<=walker.pc<C.END:
      count+=1;domain=key(walker)
      if domain not in by_domain:by_domain[domain]=clone_logged(walker)
     walker.step()
    else:raise AssertionError('Body cut bound')
    counts_by_side.append(count);canonical.append(by_domain)
   # Pair every reached instruction cut with an opposite-body cut having
   # exactly the same interrupt admission, stack depth, mapper state, and
   # complete ordered hardware/private prefix. The already expanded reader
   # proof prevents ISR observation of differing partial descriptor/FfTemp.
   # Full callback state AND complete ordered logs must then agree.
   for kind,pending in(('nmi',0),('irq',0),('irq',128)):
    for side,seed in enumerate(pair):
     cut=clone_logged(seed);Q.clear(cut.memory);stop=Q.body_stop(seed);index=0
     for _ in range(20000):
      if(cut.pc,cut.sp)==stop:break
      if not(T.point(cut)[0]==3 and C.START<=cut.pc<C.END):cut.step();continue
      domain=key(cut);assert domain in canonical[1-side],('No opposite interrupt domain',side,cut.pc)
      cpus=[None,None];cpus[side]=clone_logged(cut);cpus[1-side]=clone_logged(canonical[1-side][domain])
      taken=[inject(c,kind,pending)for c in cpus];assert taken[0]==taken[1]
      if taken[0]:
       for c,input_seed in zip(cpus,pair):
        T.execute(c,Q.body_stop(input_seed));c.memory.joint_last_Main=T.regs(c)
       Q.equal(*(c.memory for c in cpus),(name,pad,call,side,kind,pending,index,cut.pc),[T.regs(c)for c in cpus])
       total[f'{kind}_{pending}_side{side}']+=1
      index+=1;cut.step()
     else:raise AssertionError('Interrupted body cut bound')
     assert index==counts_by_side[side]
     counts.append(dict(call=call,side=side,kind=kind,pending=pending,cuts=index))
   print('FF_WINDOW_ISR '+json.dumps(dict(name=name,pad=pad,call=call,counts=dict(total))),flush=True)
 return dict(passed=True,name=name,pad=pad,actual_calls=4,all_reached_instruction_cuts=True,
  actual_busy_Main_only=True,synthetic_ready_NMI_not_claimed=True,counts=counts,vectors=dict(total),
  opposite_cut_exact_interrupt_mapper_stack_and_ordered_prefix_domains=True,
  full_AXYP_PC_SP_0100_017A_live_stack_native_private_maps_ordered_IO=True,
  no_ISR_read_or_write_of_either_affected_domain=True)


def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--stage',required=True,choices=('prepare','finite','cold','main','headers','cold_faults','readers','isr'))
 ap.add_argument('--names',nargs='+');ap.add_argument('--pad',type=int,default=0)
 args=ap.parse_args();raw=T.ROM.read_bytes();assert H(raw)==C.PARENT
 with patch.object(Q,'C',C),patch.object(Q,'flush',flush):
  value=prepare(raw)if args.stage=='prepare'else Q.finite_stage(raw)if args.stage=='finite'else Q.cold_stage(raw,args.names or Q.FF)if args.stage=='cold'else Q.main_stage(raw,args.names or(*Q.FF,*Q.CONTROLS))if args.stage=='main'else Q.header_fault_stage(raw,args.names or Q.FF)if args.stage=='headers'else Q.cold_fault_stage(raw,args.names or('FF FIGHTER',))if args.stage=='cold_faults'else reader_stage(raw)if args.stage=='readers'else isr_stage(raw,(args.names or Q.FF)[0],args.pad)
  flush(args.stage+('_'+(args.names or Q.FF)[0].replace(' ','_')+'_'+str(args.pad)if args.stage=='isr'else''),value)


if __name__=='__main__':main()
