"""Current WWF LateCore work and genuine one-catchup source trace.

Read-only CPU observation. One real busy NMI is injected at an owning late
entry, letting the unchanged IdleLoop decide whether to run its catchup.
No candidate, memory edit, ROM/capture, output file or invariant proof.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

import check_shared_empty_sfx_mix_1202 as T
import compose_shared_wwf_oam_tag_skip_1202 as Late
import check_shared_header_pair_1130 as Clone

H=lambda q:sha256(q).hexdigest()
PARENT='daac7f71a55ccaa8d63235e0ea5698adeff9a6339e62b2040f06cc7c2212d925'


def scalar(m,name):
 return list.__getitem__(m,T.W.address(m.bundle,name))


def oam(m):
 fields={name:scalar(m,name)for name in('CurrentOAMOffset','RgOamUsed',
  'GuestOamRotationActive','RgOamRotation','RgOamPlayerStart','RgOamFirst')}
 used=fields['RgOamUsed'];rotation=fields['RgOamRotation']if fields['GuestOamRotationActive']else 0
 slots=[]
 for logical in range(0,256,4):
  physical=(logical+rotation)&255
  y=list.__getitem__(m,0x200+physical);attr=list.__getitem__(m,0x202+physical)
  slots.append(dict(logical=logical,physical=physical,Y=y,attribute=attr,
                    visible=y<240,tag=attr&0x18,outside_used=logical>=used))
 return dict(fields=fields,visible=sum(q['visible']for q in slots),
  tagged=sum(bool(q['tag'])for q in slots),
  visible_outside_used=[q for q in slots if q['outside_used']and q['visible']],
  tagged_outside_used=[q for q in slots if q['outside_used']and q['tag']],slots=slots)


def qualify(raw,name='HULK HOGAN',warm=16,warm_buttons=0):
 raw=bytes(raw);assert H(raw)==PARENT
 with T.context():
  m=T.Q.P.start(raw,name)
  for _ in range(warm):T.B.main_step(m,warm_buttons,T.Trace())
  m.controller_pad=0;T.W.clear_logs(m)
  initial_nmi=T.B.Profile.normal_nmi(m)
  c,_=T.B.cpu_main(m)
  rows=[];row=None;late=None;injected=False;irq_cycles=0;irq_stop=None;seed=None
  for _ in range(600000):
   here=T.point(c)
   if irq_stop is not None and (c.pc,c.sp)==irq_stop:
    irq_cycles=c.processorCycles-irq_cycles;row['busy_NMI_cycles']=irq_cycles
    irq_stop=None
   if irq_stop is None:
    if here==(0xfe,0x82d9):
     assert row is None
     row=dict(entry_cycles=c.processorCycles,entry_SP=c.sp,
      ShouldSkipDrawSprites=scalar(m,'ShouldSkipDrawSprites'),
      FrameCounter=scalar(m,'FrameCounter'),NmiSkipped=scalar(m,'NmiSkipped'),
      late_calls=[],busy_NMI_cycles=0)
    if row is not None and here in((0xfe,0x82be),(0xfe,0x82d0)):
     row.update(return_PC=f'{c.pc:04X}',cycles_including_NMI=c.processorCycles-row['entry_cycles'],
      cycles_without_injected_NMI=c.processorCycles-row['entry_cycles']-row['busy_NMI_cycles'])
     rows.append(row);row=None
     if c.pc==0x82d0:break
    if row is not None and here==(2,Late.START)and late is None:
     assert bytes(m.ram[2][0x1f20:0x1fc5])==Late.program()[0]
     late=dict(start=c.processorCycles,return_PC=m[0x101+c.sp]+256*m[0x102+c.sp]+1,
      return_SP=(c.sp+2)&255,epoch=m.ram[2][0x1eb4],oam_before=oam(m),
      enemies=[T.N.get(m,'Enemy_Flag',i)for i in range(6)],
      scan_slots=[],paint_slots=[],cycles_by_PC=Counter())
     if not injected:
      seed=Clone.clone(c)
      injected=True;irq_stop=c.pc,c.sp;irq_cycles=c.processorCycles
      c.nmi();continue
    if late is not None:
     if (c.pc,c.sp)==(late['return_PC'],late['return_SP']):
      late.update(cycles=c.processorCycles-late['start']-row['busy_NMI_cycles'],
        oam_after=oam(m));late['cycles_by_PC']=dict(late['cycles_by_PC'])
      row['late_calls'].append(late);late=None
     elif here[0]==2:
      if c.pc==Late.program()[1]['Scan']:late['scan_slots'].append(c.x)
      if c.pc==Late.program()[1]['Paint']:late['paint_slots'].append(c.x)
   before=c.processorCycles;point=here;c.step()
   if late is not None and irq_stop is None and point[0]==2:
    late['cycles_by_PC'][f'{point[1]:04X}']+=c.processorCycles-before
  else:raise AssertionError(('late/catchup source bound',T.point(c),c.sp))
  assert injected and len(rows)==2 and rows[0]['ShouldSkipDrawSprites']==0
  assert rows[1]['ShouldSkipDrawSprites']==1
  import study_shared_wwf_scan_budget_1203 as Budget
  counterfactual=Budget.measure_core(seed)
  return dict(passed_source_trace=True,invariant_proved=False,parent_SHA256=H(raw),name=name,warm=warm,warm_buttons=warm_buttons,
   initial_normal_NMI_cycles=initial_nmi,actual_busy_NMI_injected_at='WRAM2:DF20 before first instruction',
   unchanged_IdleLoop_performs_one_catchup=True,rows=rows,counterfactual_Core_view=counterfactual,
   no_RAM_fields_or_flags_fabricated=True,candidate_constructed=False,output_files=0,
   source_SHA256={str(Path(p).resolve()):H(Path(p).read_bytes())for p in(__file__,T.__file__,Late.__file__)})


def compact(result):
 """Scalar stdout view; full per-slot observations remain available via API."""
 result=dict(result);rows=[]
 for row in result['rows']:
  row=dict(row);calls=[]
  for call in row['late_calls']:
   call=dict(call)
   for key in('oam_before','oam_after'):
    call[key]={k:v for k,v in call[key].items()if k!='slots'}
   call['Scan_visits']=len(call.pop('scan_slots'))
   call['Paint_visits']=len(call.pop('paint_slots'))
   calls.append(call)
  row['late_calls']=calls;rows.append(row)
 result['rows']=rows;return result


if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--names',nargs='+',default=['HULK HOGAN'])
 ap.add_argument('--warm',type=int,default=16)
 ap.add_argument('--warm-buttons',type=int,default=0)
 args=ap.parse_args();raw=T.ROM.read_bytes()
 for name in args.names:
  print('WWF_LATE_WORK '+json.dumps(compact(qualify(raw,name,args.warm,args.warm_buttons)),separators=(',',':')),flush=True)
