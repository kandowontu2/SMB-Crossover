"""Consolidate retained scan proofs and current-parent rebind; no CPU replay.

The component checkpoint preserves original executed source, including its
unaccepted first fit. Only the corrected fit and named complete gates count.
One current source receipt is emitted after every dependency still matches.
"""
from hashlib import sha256
from pathlib import Path
import ast
import json
import os

import compose_shared_wwf_scan_current_1203 as C
import check_shared_wwf_scan_used_1203 as Q
import check_shared_wwf_scan_isr_1203 as ISR
import check_shared_wwf_scan_producers_1203 as Producers
import check_shared_wwf_scan_ingress_1203 as Ingress
import check_shared_wwf_scan_stack_1203 as Stack
import study_shared_wwf_scan_budget_1203 as Visibility

ROOT=Q.ROOT
COMPONENT=ROOT/'docs/qa/shared-wwf-scan-component-checkpoint-1203.json'
SUBSET=ROOT/'docs/qa/shared-wwf-scan-isr-subset-1203.json'
CURRENT=ROOT/'docs/qa/shared-wwf-scan-current-supplement-1203.json'
PARENT_QA=ROOT/'docs/qa/shared-ff-window-current-native-1203.json'
OUT=ROOT/'build/shared-wwf-current-source-1203/receipt.json'
H=lambda b:sha256(b).hexdigest()
PRIMARY=Path(Q.__file__).resolve()
PRIMARY_SHA='27cceb55342a72c2ffbd1811abfd81b6785e870e80a271b119a32ed789ac9bb3'
ISR_SHA='c625486ef9c933cd60045b5bfdfc6044a5a1e701cee12c23d016b28ea4ca197a'
GAINS=dict(zip(Q.WF,(1002,948,894,921,948,1002)))


def closure(source,entry):
 nodes={}
 for node in ast.parse(source).body:
  if isinstance(node,(ast.FunctionDef,ast.ClassDef)):names=[node.name]
  elif isinstance(node,(ast.Import,ast.ImportFrom)):names=[n.asname or n.name.split('.')[0]for n in node.names]
  elif isinstance(node,(ast.Assign,ast.AnnAssign)):
   targets=node.targets if isinstance(node,ast.Assign)else[node.target]
   names=[n.id for target in targets for n in ast.walk(target)if isinstance(n,ast.Name)]
  else:continue
  for name in names:
   assert name not in nodes,('Ambiguous source binding',name)
   nodes[name]=node
 found={};pending=[entry]
 while pending:
  name=pending.pop()
  if name in found or name in('save','bindings','protocol'):continue
  node=nodes[name];found[name]=ast.dump(node,include_attributes=False)
  pending.extend(n.id for n in ast.walk(node)if isinstance(n,ast.Name)and isinstance(n.ctx,ast.Load)and n.id in nodes)
 return found


def canonical(filename):
 p=Path(filename);p=(p if p.is_absolute()else ROOT/p).resolve()
 return p,p.relative_to(ROOT).as_posix()if p.is_relative_to(ROOT)else p.as_posix()


def pin(out,filename,digest,old_primary=None):
 p,name=canonical(filename)
 assert isinstance(digest,str)and len(digest)==64
 if p==PRIMARY and old_primary is not None and digest==old_primary:digest=PRIMARY_SHA
 assert p.is_file()and H(p.read_bytes())==digest,('Changed exact dependency',filename)
 assert name not in out or out[name]==digest,('Conflicting dependency',name)
 out[name]=digest


def merge(value,out,old_primary=None):
 if isinstance(value,list):
  for child in value:merge(child,out,old_primary)
 elif isinstance(value,dict):
  for key,child in value.items():
   if key in('bindings','source_SHA256','sources','current_bindings')and isinstance(child,dict):
    for filename,digest in child.items():pin(out,filename,digest,old_primary)
   else:merge(child,out,old_primary)


def primary_stage(name,stage,bindings,entry=None):
 assert stage['passed'],name
 text=stage['executed_checker_text'];old=stage['executed_checker_SHA256']
 assert H(text.encode())==old
 provenance=dict(executed_checker_SHA256=old,current_primary_SHA256=PRIMARY_SHA)
 if old!=PRIMARY_SHA:
  assert entry is not None,('Unexpected historical primary stage',name)
  a=closure(text,entry);b=closure(PRIMARY.read_text(),entry)
  assert a==b,('Changed executed proof closure',name,sorted(k for k in a.keys()|b.keys()if a.get(k)!=b.get(k)))
  provenance.update(reachable_AST_identical=True,reachable_AST_SHA256=H(json.dumps(a,sort_keys=True).encode()))
 merge(stage,bindings,old)
 return provenance


def finalize():
 assert H(PRIMARY.read_bytes())==PRIMARY_SHA
 # Keep the ISR source pin checked against each retained row as well.
 isr_digest=H(Path(ISR.__file__).read_bytes())
 assert isr_digest==ISR_SHA
 raw=Q.T.ROM.read_bytes();assert H(raw)==C.PARENT
 base=C.FF.inverse(raw);old_child=C.Prototype.compose(base);image=C.compose(raw)
 assert H(base)==C.DAAC and H(old_child)==C.DAAC_CHILD and H(image)==C.CANDIDATE
 assert C.inverse(image)==raw
 comp=json.loads(COMPONENT.read_text());subset=json.loads(SUBSET.read_text());current=json.loads(CURRENT.read_text())
 assert comp['parent_SHA256']==subset['parent_SHA256']==C.DAAC
 assert comp['candidate_SHA256']==subset['candidate_SHA256']==C.DAAC_CHILD
 assert current['parent_SHA256']==C.PARENT and current['candidate_SHA256']==C.CANDIDATE
 parent=json.loads(PARENT_QA.read_text());assert parent['passed']and parent['actual_Downloads_verified']and parent['candidate_SHA256']==C.PARENT
 bindings={};merge(parent,bindings)
 required={'fit_guard','metadata','cold_origins'}
 required|={'callback:'+n for n in Q.WF}|{'mains:'+n for n in(*Q.WF,*Q.CONTROLS)}
 required|={'ISR:'+n for n in('TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN')}
 stages=comp['stages'];assert required<=stages.keys(),sorted(required-stages.keys())
 assert set(stages)-required=={'fit'},('Unexpected unqualified/extra stage',set(stages)-required)
 provenance={}
 for name in sorted(required):
  entry='fit'if name=='fit_guard'else'callback'if name.startswith('callback:')else'metadata'if name=='metadata'else None
  provenance[name]=primary_stage(name,stages[name],bindings,entry)
 fit=stages['fit_guard'];assert fit['owned']==165 and fit['code_used']==164 and fit['paint_slots']==64
 meta=stages['metadata'];assert meta['cases']==3120 and meta['source_pose_records']==195
 assert len(meta['rows'])==6 and meta['stress'][-1]['slots']==63 and meta['stress'][-1]['saved']==-433
 origin=stages['cold_origins'];assert origin['passed']and origin['changed_physical_bytes']==140 and origin['changed_return_count']==280
 assert origin['buffered_read_same_physical_origin_and_exact_each_ROM_value']
 for name in Q.WF:
  row=stages['callback:'+name]['rows'][0]
  assert row['name']==name and row['pairs']==289 and row['all256P']and row['cookie_faults']==32
  assert row['savings']=={str(GAINS[name]):257}
  assert row['fault_savings']=={'0':16,str(GAINS[name]):16}
 for name in(*Q.WF,*Q.CONTROLS):
  stage=stages['mains:'+name];row=stage['rows'][0]
  assert row['name']==name and row['paired_Main']==18 and stage['paired_Main']==18
  assert row['source_Main_savings']=={str(GAINS.get(name,0)):18}
  helper=ROOT/'tools/audit/check_shared_wwf_scan_main_1203.py'
  assert H(helper.read_bytes())==stage['executed_Main_helper_SHA256']==H(stage['executed_Main_helper_source'].encode())
 isr_rows={name:row for name,row in subset['stages'].items()}
 isr_rows.update({name:stages['ISR:'+name]for name in('TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN')})
 assert set(isr_rows)==set(Q.WF)|{'HULK HOGAN:occupied'}
 cuts=vectors=0;retired=set()
 for name,row in isr_rows.items():
  expected=105 if name.endswith(':occupied')else 95
  assert row['passed']and row['qualification_complete']and row['actual_NmiDisable']==255
  assert row['available_cut_classes']==row['tested_cut_classes']==expected
  assert row['vectors']=={'irq':expected,'nmi':expected}
  assert not row['remaining_unread']and not row['endpoint_P_masks']and not row['private_footer_masks']and not row['mapper_masks']
  assert row['full_current_and_next_Main']and row['no_vector_epoch_Visible_read_or_write_or_shadowOAM_store']
  assert row['primary_used_protocol_SHA256']==ISR.primary_protocol()
  assert row.get('executed_ISR_SHA256',isr_digest)==isr_digest
  retired.update(row['retired_stack_cells']);cuts+=expected;vectors+=2*expected
 merge(subset,bindings)
 assert cuts==675 and vectors==1350
 assert set(current['stages'])=={'HULK HOGAN','FF FIGHTER','MARIO'}
 for name,stage in current['stages'].items():
  assert stage['result']['passed']and stage['executed_checker_SHA256']==H(current['executed_checker_source'].encode())
  row=stage['result']['rows'][0];assert row['paired_Main']==18 and row['source_Main_savings']=={str(GAINS.get(name,0)):18}
  assert stage['result']['source_composition']['FF_and_WWF_complete_disjoint_extents_commute']
 merge(current,bindings)
 producer=Producers.qualify(base,old_child);ingress=Ingress.qualify(base,old_child);stack=Stack.qualify(base,old_child)
 visibility=Visibility.visibility_consumers(base)
 assert producer['passed']and ingress['passed']and stack['passed']
 assert visibility['passed_graph_supplement']
 assert retired<=set(stack['covered_retired_cells']),('Uncovered retired cells',retired,stack['covered_retired_cells'])
 merge(producer,bindings);merge(ingress,bindings);merge(stack,bindings)
 merge(visibility,bindings)
 for filename in(__file__,C.__file__,Q.__file__,ISR.__file__,Producers.__file__,Ingress.__file__,Stack.__file__,Visibility.__file__,COMPONENT,SUBSET,CURRENT,PARENT_QA):
  p=Path(filename).resolve();pin(bindings,p.as_posix(),H(p.read_bytes()))
 data=dict(passed=True,source_qualified=True,source_CPU_only=True,Mesen=False,native_qualified=False,
  parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,bindings=bindings,
  component_parent_SHA256=C.DAAC,component_candidate_SHA256=C.DAAC_CHILD,
  component_checkpoint=COMPONENT.relative_to(ROOT).as_posix(),component_checkpoint_SHA256=H(COMPONENT.read_bytes()),
  accepted_component_stages=sorted(required),unaccepted_diagnostic_stages=['fit'],executed_stage_provenance=provenance,
  source_summary=dict(component_Main_pairs=216,current_composition_Main_pairs=54,callback_pairs=1734,
   authored_pose_shape_units=3120,changed_instruction_classes=cuts,IRQ_busyNMI_vectors=vectors,
   retired_observed_cells=sorted(retired),remaining_unread_after_following_Main=[],
   source_Main_cycles_saved_by_wrestler=GAINS,dense63own_tag_counterfactual_extra_cycles=433,
   captures=0,ROM_files=0,new_RAM_bytes=0),
  independent_producers=producer,independent_ingress=ingress,independent_future_stack=stack,independent_visibility_consumers=visibility,
  scope='Exact delivered738 plus frozen165B WWFCore and sixcomplete source cookies. All64Paint slots retained. Component proof uses genuine postDrawAll ancestry/initialized music-pointer/valid nonwrapped frame domains; currentFFcomposition is separately source-rebound and byte-commutative. No arbitrary detachedCore/corrupt-pointer admission, universal speedup, native cadence, full-stage/all-roster or lag-free claim.',
  pending=['Root private native and actualDownloads validation before delivery.'])
 OUT.parent.mkdir(exist_ok=True)
 with OUT.open('w',encoding='utf-8',newline='\n')as f:
  json.dump(data,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 return dict(passed=True,SHA256=H(OUT.read_bytes()),bindings=len(bindings),summary=data['source_summary'])


if __name__=='__main__':print(json.dumps(finalize(),separators=(',',':')),flush=True)
