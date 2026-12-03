"""Receipt-only D6 consolidation; never replay a completed CPU matrix."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import compose_shared_d6_movement_current_1203 as C

ROOT=Path(__file__).resolve().parents[2]
CHECKPOINT=ROOT/'docs/qa/shared-d6-movement-component-checkpoint-1203.json'
CHECKPOINT_SHA='c9420129f3632f6dcd9e3e3517c4adc516ad58f1f957b038081ec6fba36950a6'
ISR=ROOT/'docs/qa/shared-d6-movement-isr-checkpoint-1203.json'
ISR_SHA='af93ac52955efa9c0ffd47447ce39af32cee91ea978bbb0d8658af8739f6c479'
H=lambda q:sha256(q).hexdigest()
HIGH=('SONIC','SUPER SONIC','PRINCE PERSIA','DONKEY KONG JR','BUB','EXCITEBIKE','GETSU FUMA')
OWNERS=('SONIC','PRINCE PERSIA','DONKEY KONG JR','BUB','EXCITEBIKE','GETSU FUMA')
COSTS={**dict.fromkeys(HIGH,477),'MINI MARIO':-32,'CHIP':-23,'LEONARDO':-23,
 'MARIO':0,'BASS':0,'SAMUS ARAN':0,'FF FIGHTER':-19,'RYU HAYABUSA':-2,'THOMAS':-26,'LITTLE MAC':-19}


def flatten(value,result):
 if isinstance(value,dict):
  for key,child in value.items():
   if key in('source_SHA256','bindings','source_bindings')and isinstance(child,dict):
    for name,digest in child.items():
     if isinstance(digest,str)and len(digest)==64:
      path=Path(name);path=path if path.is_absolute()else ROOT/path
      path=path.resolve();assert path.is_file(),('Missing bound input',name)
      canonical=path.as_posix()
      assert canonical not in result or result[canonical]==digest,('Conflicting executed source binding',name)
      assert H(path.read_bytes())==digest,('Changed executed source/input',name,digest,H(path.read_bytes()))
      result[canonical]=digest
   else:flatten(child,result)
 elif isinstance(value,list):
  for child in value:flatten(child,result)


def make_receipt(checkpoint=CHECKPOINT,isr=ISR):
 assert H(checkpoint.read_bytes())==CHECKPOINT_SHA
 assert H(isr.read_bytes())==ISR_SHA
 q=json.loads(checkpoint.read_text());vectors=json.loads(isr.read_text())
 assert(q['parent_SHA256'],q['candidate_SHA256'])==(C.Prototype.PARENT,C.BASE_CHILD)
 assert(q['current_parent_SHA256'],q['current_candidate_SHA256'])==(C.PARENT,C.CANDIDATE)
 stages=q['stages']
 for name in HIGH:
  r=stages['callback:'+name];assert r['passed']and r['captured_queries']==1
  assert all(row['passed']and row['callback_saving']==477 for row in r['rows'])
 finite=stages['finite-prefix'];assert finite['passed']and finite['cases']==11264
 for name,delta in COSTS.items():
  r=stages['Main:'+name]
  assert r['passed']and r['paired_Main']==18 and r['source_Main_savings']=={str(delta):18},(name,r['source_Main_savings'])
 assert sum(stages['Main:'+name]['paired_Main']for name in COSTS)==306
 callback_cases=0;observed=set()
 for name in OWNERS:
  r=stages['callback-domain:'+name]
  assert r['passed']and r['cases']==545 and r['case_counts']==dict(natural=1,P=256,A=256,header=32)
  assert r['cycle_saving_histogram']=={'477':545}
  observed.update(int(at,0)for at in r['retired_stack_cells_observed_different'])
  callback_cases+=r['cases']
 unsupported=stages['unsupported-high-callbacks']
 assert unsupported['passed']and unsupported['cases']==724 and unsupported['case_counts']==dict(all_unsupported=212,all_P=512)
 observed.update(unsupported['retired_stack_cells_observed_different'])
 bridge=stages['skipped-prefix-read-key-bridge'];assert bridge['passed']and bridge['cases']==730
 assert bridge['fixed_old_key_witness']==[[0xa0e8,0x89]]
 assert bridge['no_mutable_header_cache_ready_retirement_or_argument_reject_read_before_same_C1_entry']
 ingress=stages['ingress-source-ownership'];assert ingress['passed']and ingress['owned_bytes']==122 and ingress['used_bytes']==120
 commute=stages['current696:commutation'];assert commute['passed']and commute['disjoint_both_orders_and_all_inverse_paths']
 current={'SONIC':477,'HULK HOGAN':-19,'FF FIGHTER':-19,'MINI MARIO':-32}
 for name,delta in current.items():
  r=stages['current696:Main:'+name]
  assert r['passed']and r['paired_Main']==18 and r['source_Main_savings']=={str(delta):18}
  assert(r['parent_SHA256'],r['candidate_SHA256'])==(C.PARENT,C.CANDIDATE)

 # Complete ISR coverage and the separate future-reader theorem are both
 # required. An observed remaining-unread cell is never labelled overwritten.
 assert vectors['passed']and vectors['qualification_complete']
 assert(vectors['parent_SHA256'],vectors['candidate_SHA256'])==(C.Prototype.PARENT,C.BASE_CHILD)
 assert set(vectors['stages'])==set(HIGH)
 assert set(vectors['funder_Main_stages'])=={'RYU HAYABUSA','THOMAS','CHIP','LEONARDO','MINI MARIO'}
 assert set(vectors['public_API_stages'])=={'SONIC'}
 cover=vectors['coverage'];assert cover['cuts']==756 and cover['IRQ']==cover['NMI']==756
 assert vectors['no_endpoint_P_footer_or_mapper_port_masks']
 stack=vectors['future_stack_contract'];mapper=vectors['mapper_source_contract']
 assert stack['passed']and mapper['passed']
 covered=set(stack['covered_retired_cells']);assert covered==set(range(0x1a5,0x1ea))
 assert observed<=covered,(observed-covered,'Callback-history source lifetime coverage')
 for row in cover['rows']:assert set(row['remaining_unread'])<=covered
 assert vectors['retired_history']['read_before_overwrite']==0
 for section in('stages','funder_Main_stages','public_API_stages'):
  for name,row in vectors[section].items():
   assert row['passed']and row['qualification_complete']and row['tested_cuts']==row['available_cuts']
   assert row['vectors']==dict(irq=row['tested_cuts'],nmi=row['tested_cuts'])
 assert vectors['public_API_stages']['SONIC']['actual_NmiDisable']==0
 assert not vectors['public_API_stages']['SONIC']['genuine_natural_incoming_call_claim']

 flat={}
 flatten(q,flat);flatten(vectors,flat)
 for path in(checkpoint,isr,Path(__file__).resolve(),Path(C.__file__).resolve(),Path(C.Prototype.__file__).resolve()):
  digest=H(path.read_bytes());key=path.resolve().as_posix()
  assert key not in flat or flat[key]==digest;flat[key]=digest
 # Reader adaptation/current composition are cheap byte proofs, not reruns.
 raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
 assert H(raw)==C.PARENT
 image=C.compose(raw);assert C.inverse(image,C.PARENT)==raw
 assert H(checkpoint.read_bytes())==CHECKPOINT_SHA and H(isr.read_bytes())==ISR_SHA
 return dict(passed=True,source_qualified=True,source_CPU_only=True,Mesen=False,native_qualified=False,
  parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,composer='tools/audit/compose_shared_d6_movement_current_1203.py',
  source_SHA256=dict(sorted(flat.items())),binding_count=len(flat),
  component_checkpoint=dict(path=checkpoint.relative_to(ROOT).as_posix(),SHA256=CHECKPOINT_SHA,
   parent_SHA256=C.Prototype.PARENT,candidate_SHA256=C.BASE_CHILD),
  ISR_checkpoint=dict(path=isr.relative_to(ROOT).as_posix(),SHA256=ISR_SHA),
  counts=dict(finite_prefix=11264,genuine_original_callbacks=7,supported_callback_domains=callback_cases,
   unsupported_high_callbacks=724,skipped_prefix_read_key_bridge=730,
   component_Main=306,current_Main=72,ISR_cuts=756,IRQ=756,NMI=756),
  source_Main_savings=COSTS,current_Main_savings=current,
  owning_auth_and_every_original_low_special_41_and_public_route_preserved=True,
  native122B_only_no_RAM_CHR_cookie_or_private_packet_change=True,
  literal_AXYP_native0100_017A_all33SMC_live_frames_private_and_retained_IO=True,
  exact_four_removed_foreground_mapper_transactions_only=True,
  component_stages=stages,ISR_qualification=vectors,
  future_stack_contract=stack,mapper_source_contract=mapper,
  observed_retired_callback_cells=sorted(observed),
  retired_history_scope='Remaining unread histories stay literal in each stage; source valid-frame/typed-pointer theorem rules out a first read before a new write. No endpoint/page1/footer/P/mapper-port mask.',
  ROM_copies=0,emulator_launches=0,output_files=1,
  limits=['Source CPU/finite/byte/ISR proof only; root owns exact native trials and installation.',
   'Normal-ready A73D is a canonical source-API fixture with naturalND0, not an observed incoming public gameplay call.',
   'Unsupported44..255 callback fixtures are corruption/fallback coverage, not playable roster identities.',
   'Valid initialized pointers and nonwrapped source frames; no corrupt arbitrary pointer, directFind call, invalid returnword or nested hardware-NMI overrun theorem.',
   '477 applies to the seven tested high-owner Main identities; explicit low-owner costs remain. No1966graphics/draw or universal lag-free claim.'])


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--checkpoint',type=Path,default=CHECKPOINT)
 ap.add_argument('--isr',type=Path,default=ISR);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
 result=make_receipt(args.checkpoint.resolve(),args.isr.resolve())
 args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(dict(passed=True,parent=result['parent_SHA256'],candidate=result['candidate_SHA256'],
  SHA256=H(args.out.read_bytes()),binding_count=result['binding_count'],counts=result['counts']),separators=(',',':')),flush=True)
