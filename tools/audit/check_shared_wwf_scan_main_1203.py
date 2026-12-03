"""Genuine separate-cold Main pairs with exact declared CHR readback deltas.

Supplement to frozen27cc primary; no change to its ISR-used functions.
Only165 declared CHR-code bytes may differ at2007 during cold loading. All
read addresses, ordered hardware publications and final application state
remain exact. Ordinary Main uses the primary strict endpoint unchanged.
"""
import argparse
from collections import Counter
import json
import contextlib
import io
from pathlib import Path
from unittest.mock import patch

import check_shared_wwf_scan_used_1203 as Q

PIN='27cceb55342a72c2ffbd1811abfd81b6785e870e80a271b119a32ed789ac9bb3'


def cold(a,z,raw,image,name):
 assert a.joint_last_Main==z.joint_last_Main,(name,'cold AXYP/SP/PC')
 assert Q.normal_state(a,raw,image)==Q.normal_state(z,raw,image),(name,'cold application state')
 assert Q.T.peek(a,0x100,0x17b)==Q.T.peek(z,0x100,0x17b),(name,'cold0100..017A')
 sp=a.joint_last_Main[4]
 assert Q.T.peek(a,0x101+sp,0x200)==Q.T.peek(z,0x101+sp,0x200),(name,'cold live stack')
 for field in('joint_io_writes','joint_oam_dma','ppu_log'):
  assert getattr(a,field)==getattr(z,field),(name,'cold ordered hardware',field)
 code_old=Q.C.Prior.program()[0];code_new=Q.C.program()['code']
 allowed=Counter((x,y)for x,y in zip(code_old,code_new)if x!=y)
 assert len(a.joint_reads)==len(z.joint_reads),(name,'cold read count')
 differences=Counter();indices=[]
 for index,((at,x),(bt,y))in enumerate(zip(a.joint_reads,z.joint_reads)):
  assert at==bt,(name,'cold read address/order',index,at,bt)
  if x!=y:
   assert at==0x2007 and (x,y)in allowed,(name,'undeclared cold read delta',index,at,x,y)
   differences[x,y]+=1;indices.append(index)
 if differences:
  assert set(differences)==set(allowed),(name,'all declared code delta kinds loaded')
  factors={differences[pair]//count for pair,count in allowed.items()if differences[pair]%count==0}
  assert len(factors)==1 and all(differences[pair]%count==0 for pair,count in allowed.items()),(name,'cold code read multiplicities',differences,allowed)
  copies=factors.pop();assert copies in(1,2),(name,'cold copy/readback multiplicity',copies)
 else:
  assert name not in Q.WF,(name,'owning cold must copy the changed Core')
  copies=0
 return dict(passed=True,read_count=len(a.joint_reads),changed_2007_reads=sum(differences.values()),
  declared_changed_CHR_code_bytes=sum(allowed.values()),read_multiplicity=copies,
  declared_code_old_SHA256=Q.H(code_old),declared_code_new_SHA256=Q.H(code_new),
  changed_read_indices=indices,
  all_read_addresses_order_and_other_values_exact=True,
  all_hardware_writes_PPU_DMA_registers_live_stack_native0100_017A_and_appstate_exact=True)


def qualify(raw,image,name,updates=18):
 assert Q.H(Path(Q.__file__).read_bytes())==PIN
 rows=[];T=Q.T
 with T.context():
  original=T.B.main_step
  def startup(memory,pad,trace=None):return original(memory,pad,T.Trace())
  with patch.object(T.B,'main_step',startup):models=[T.Q.P.start(blob,name)for blob in(raw,image)]
  constructor=cold(*models,raw,image,name)
  hist=Counter();normal_NMI=Counter();calls=0
  for index in range(updates):
   for memory in models:T.clear(memory)
   traces=[Q.Capture(),Q.Capture()];pad=0 if index<16 else 1
   costs=[T.B.main_step(m,pad,traces[i])for i,m in enumerate(models)]
   Q.endpoint_memory(*models,raw,image,(name,'actual Main',index,pad))
   assert costs[0][1]==costs[1][1],(name,index,'leading normal NMI')
   hist[costs[0][0]-costs[1][0]]+=1;normal_NMI[costs[0][1]]+=1
   if traces[0].seed is not None:
    assert traces[1].seed is not None
    for trial,m in enumerate(models):
     seen=[v for bank,at,v in m.ram_writes if bank==2 and at==0x1eb7]
     assert seen==Q.visible_oracle(traces[trial].seed,bool(trial)),(name,index,'Visible oracle')
    calls+=1
  rows.append(dict(name=name,paired_Main=updates,source_Main_savings=dict(hist),
   normal_NMI_costs=dict(normal_NMI),LateDispatch_calls=calls,constructor=constructor,
   full_native0100_017A_live_stack_AXYP_SMC_app_private_literal_hardware_exact=True))
 assert Q.H(Path(Q.__file__).read_bytes())==PIN
 return dict(passed=True,source_CPU_only=True,Mesen=False,parent_SHA256=Q.H(raw),candidate_SHA256=Q.H(image),
  rows=rows,paired_Main=updates,
  executed_Main_helper_SHA256=Q.H(Path(__file__).read_bytes()),executed_Main_helper_source=Path(__file__).read_text(),
  primary_used_SHA256=PIN,
  scope='Separate genuine cold/menu/Start and serial normalMain16idle+2Right. Declared CHRcopy/readback deltas only; native/catchup/IRQ and futuredead-history remain separate gates.')


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--names',nargs='+',default=list(Q.WF))
 ap.add_argument('--output',type=Path,required=True)
 args=ap.parse_args();raw=Q.parent();image=Q.C.compose(raw)
 for name in args.names:
  result=qualify(raw,image,name)
  with contextlib.redirect_stdout(io.StringIO()):Q.save(args.output,'mains:'+name,result,raw,image)
  print('WWF_SCAN_MAIN '+json.dumps(dict(name=name,passed=result['passed'],
   receipt_SHA256=Q.H(args.output.read_bytes()),paired_Main=result['paired_Main'],
   rows=[{k:v for k,v in row.items()if k!='constructor'}for row in result['rows']],
   cold_read_deltas=[row['constructor']['changed_2007_reads']for row in result['rows']]),separators=(',',':')),flush=True)
