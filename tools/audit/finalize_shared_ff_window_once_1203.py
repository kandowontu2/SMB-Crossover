"""Consolidate freshly executed FF window-hoist stages and exact bindings."""
from hashlib import sha256
from pathlib import Path
import json

import check_shared_ff_window_once_1203 as W

ROOT=W.ROOT
H=lambda b:sha256(b).hexdigest()


def finalize():
 data=json.loads(W.OUTPUT.read_text());assert not data['passed']and not data['Mesen']
 assert data['parent_SHA256']==W.C.PARENT and data['candidate_SHA256']==W.C.CANDIDATE
 current=Path(W.__file__).read_bytes();digest=H(current)
 assert data['executed_checker_source'].encode()==current
 names=(*W.Q.FF,*W.Q.CONTROLS)
 required={'prepare','finite','cold','headers','cold_faults','readers','writers','isr_FF_FIGHTER_0'}
 required|={'main_'+n.replace(' ','_')for n in names}
 stages=data['stages'];assert required<=stages.keys(),sorted(required-stages.keys())
 bindings={}
 for name in sorted(required):
  stage=stages[name];assert stage['result']['passed'],name
  assert stage['executed_checker_SHA256']==digest,('Changed checker',name)
  assert stage['bindings']['tools/audit/check_shared_ff_window_once_1203.py']==digest
  for path,value in stage['bindings'].items():
   assert H((ROOT/path).read_bytes())==value,('Changed dependency',name,path)
   assert path not in bindings or bindings[path]==value,('Inconsistent dependency',name,path)
   bindings[path]=value
 assert stages['finite']['result']['pairs']==37920
 assert stages['cold']['result']['classes']==4
 assert stages['headers']['result']['pairs']==4337
 assert stages['cold_faults']['result']['pairs']==8
 mains=[stages['main_'+n.replace(' ','_')]['result']for n in names]
 assert all(m['paired_Main']==28 for m in mains)and sum(m['paired_Main']for m in mains)==252
 assert [m['name']for m in mains]==list(names)
 irq=stages['isr_FF_FIGHTER_0']['result']
 assert irq['actual_calls']==4 and irq['all_reached_instruction_cuts']
 assert irq['vectors']=={'nmi_0_side0':979,'nmi_0_side1':963,
  'irq_0_side0':979,'irq_0_side1':963,'irq_128_side0':979,'irq_128_side1':963}
 assert irq['no_ISR_read_or_write_of_either_affected_domain']
 reader=stages['readers']['result'];assert reader['expanded_direct_domain']==['5C0D','5C40..<5C7D']
 writer=stages['writers']['result'];assert writer['passed']
 bindings['tools/audit/finalize_shared_ff_window_once_1203.py']=H(Path(__file__).read_bytes())
 data.update(passed=True,bindings=bindings,required_stages=sorted(required),native_qualified=False,
  source_summary=dict(full_function_pairs=37920,independent_cold_classes=4,paired_Main=252,
   header_auth_pairs=4337,cold_fault_pairs=8,IRQ=3884,busy_NMI=1942,
   new_RAM_or_tables=0,captures=0,ROM_files=0,output_files=1),
  scope='Source CPU qualification of exactDAAC FF348-byte body/window-hoist and source-derived16-byte cookie. FourFF classes and five controls; genuine busyMain interrupts. No native/FPS/full-stage/all-roster/lag-free claim.')
 W.OUTPUT.write_text(json.dumps(data,sort_keys=True,indent=2)+'\n',encoding='utf-8')
 return dict(passed=True,SHA256=H(W.OUTPUT.read_bytes()),bindings=len(bindings),
  parent_SHA256=W.C.PARENT,candidate_SHA256=W.C.CANDIDATE,summary=data['source_summary'])


if __name__=='__main__':print(json.dumps(finalize(),separators=(',',':')),flush=True)
