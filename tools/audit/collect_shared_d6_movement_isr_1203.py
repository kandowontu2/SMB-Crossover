"""Single-file D6 ISR supplement collector; no ROM/fixture outputs."""
import argparse
import json
from pathlib import Path

import check_shared_d6_movement_public_isr_1203 as Public
import check_shared_d6_movement_stack_1203 as Stack
import check_shared_d6_movement_mapper_1203 as Mapper

Core=Public.Core
Q,C,H=Core.Q,Core.C,Core.H
BUSY_FUNDERS=('RYU HAYABUSA','THOMAS','CHIP','LEONARDO','MINI MARIO')


def save_stage(data,key,result,section='public_API_stages',module=Public):
 result=dict(result,executed_helper_source_SHA256=H(Path(module.__file__).read_bytes()),
  executed_helper_source=Path(module.__file__).read_text())
 data.setdefault(section,{})[key]=result
 data['passed']=data['qualification_complete']=False
 data['bindings']=Q.bindings();Core.save(data)


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--public-names',nargs='*');ap.add_argument('--busy-names',nargs='*');ap.add_argument('--stack',action='store_true');ap.add_argument('--finalize',action='store_true');args=ap.parse_args()
 Core.ctypes.windll.kernel32.GetCurrentProcess.restype=Core.ctypes.c_void_p
 Core.ctypes.windll.kernel32.SetPriorityClass.argtypes=(Core.ctypes.c_void_p,Core.ctypes.c_ulong)
 assert Core.ctypes.windll.kernel32.SetPriorityClass(Core.ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
 raw=Q.parent();data=json.loads(Core.OUT.read_text())
 assert data['ISR_source_SHA256']==Public.CORE_PIN and data['parent_SHA256']==C.PARENT
 for name in args.public_names or():
  if name in data.get('public_API_stages',{}):continue
  value=Public.qualify(raw,name)
  save_stage(data,name,value)
 for name in args.busy_names or():
  if name in data.get('funder_Main_stages',{}):continue
  value=Core.stage(raw,name)
  save_stage(data,name,value,section='funder_Main_stages',module=Core)
 if args.stack or args.finalize:
  value=Stack.qualify(raw)
  observed=set()
  for section in('stages','public_API_stages','funder_Main_stages'):
   for row in data.get(section,{}).values():observed.update(row['retired_cells'])
  assert observed<=set(value['covered_retired_cells']),('Exact new retirement cells need closure',sorted(observed-set(value['covered_retired_cells'])))
  data['future_stack_contract']=value
  data['bindings']=Q.bindings();Core.save(data)
 if args.finalize:
  assert set(data['stages'])==set(Core.NAMES)
  assert set(data['funder_Main_stages'])==set(BUSY_FUNDERS)
  assert set(data['public_API_stages'])=={'SONIC'}
  image=C.compose(raw);data['mapper_source_contract']=Mapper.qualify(raw,image)
  rows=[]
  for section in('stages','funder_Main_stages','public_API_stages'):
   for name,row in data[section].items():
    assert row['passed']and row['qualification_complete']
    assert row['tested_cuts']==row['available_cuts']and row['parent_SHA256']==C.PARENT and row['candidate_SHA256']==H(image)
    assert row['actual_NmiDisable']==(0 if section=='public_API_stages'else 255)
    assert row['retired_cells']==sorted(set(row['retired_cells']))
    assert set(row['remaining_unread'])<=set(data['future_stack_contract']['covered_retired_cells'])
    rows.append(dict(section=section,name=name,cuts=row['tested_cuts'],vectors=row['vectors'],remaining_unread=row['remaining_unread']))
  assert sum(r['cuts']for r in rows)==756
  assert sum(sum(r['vectors'].get(k,0)for k in('irq','nmi'))for r in rows)==1512
  bindings={}
  def add(found):
   for path,digest in found.items():
    absolute=Path(path)if Path(path).is_absolute()else Q.ROOT/path
    assert absolute.is_file()and H(absolute.read_bytes())==digest,('Final bound source changed',path)
    key=absolute.resolve().as_posix()
    assert key not in bindings or bindings[key]==digest
    bindings[key]=digest
  add(Q.bindings());add(data['future_stack_contract']['bindings']);add(data['mapper_source_contract']['bindings'])
  for section in('stages','funder_Main_stages','public_API_stages'):
   for row in data[section].values():add(row.get('source_bindings',row.get('bindings',{})))
  data.update(passed=True,qualification_complete=True,source_CPU_only=True,Mesen=False,
   component_runtime_qualified_by_this_receipt_alone=False,
   source_scope='Changed-cut IRQ/busyNMI on12 genuine Main cohorts, plus one retained A73D canonical normal-ready source-API cohort. Every defined cut is tested; this is not an all-queue/all-stage/native test or a natural A73D ingress claim. The independent source-ingress, finite, header-fault callback and Main component proofs remain separate finalizer gates.',
   coverage=dict(genuine_busy_Main_cohorts=12,normal_ready_canonical_API_cohorts=1,cuts=756,IRQ=756,NMI=756,rows=rows),
   exact_callback_current_nextMain_native0100_017A_33SMC_live_frames_private_RAM_and_retained_ordered_IO=True,
   retired_history=dict(observed_min=0x1a5,observed_max=0x1e7,source_covered=[0x1a5,0x1e9],
    unoverwritten_values_retained_literally=True,read_before_overwrite=0,
    source_lemma_not_bounded_nonread_alone=True),
   no_endpoint_P_footer_or_mapper_port_masks=True,
   individual_RTI_B_is_hardware_bookkeeping_only=True,
   executed_core_source_SHA256=Public.CORE_PIN,
   executed_public_protocol_SHA256=H(Path(Public.__file__).read_bytes()),
   executed_stack_source_SHA256=H(Path(Stack.__file__).read_bytes()),
   executed_mapper_source_SHA256=H(Path(Mapper.__file__).read_bytes()),
   executed_collector_SHA256=H(Path(__file__).read_bytes()),
   executed_collector_source=Path(__file__).read_text(),bindings=dict(sorted(bindings.items())))
  Core.save(data)
