"""Seal completed FF-side stages and flat dependencies; no matrix reruns."""
import ast
import json
from pathlib import Path

import inspect_shared_ff_side_protocols_1202 as Protocol
import check_shared_ff_side_funding_isr_1202 as Funding
import check_shared_ff_side_transport_current_1202 as Q


def funding_protocol():
 current=Path(Q.F.__file__).read_text()
 old=Protocol.cut(current,'def ingress_census(raw):','def peek(')
 old=Protocol.cut(old,'def prefix_returns(raw):','def main():')
 for option in('census','interrupt-state-probe','prefix-returns'):
  old=old.replace(" p.add_argument('--"+option+"',action='store_true')\n",'')
 line=next(x for x in old.splitlines()if x.startswith(' result=prefix_returns('))
 old=old.replace(line," result=funding_abi(raw)if a.funding_only else callbacks(raw)if a.callbacks else main_pairs(raw,a.names,a.version)")
 old=old.replace("passed=result.get('passed',False)","passed=result['passed']")
 assert Q.H(old.encode())=='9d999aafd35a1d9e217ff0a8e590b53329b631346fda2c54e6d3ed4d03e2d930'
 old=Protocol.cut(old,'class Capture(T.Trace):','def main():')
 old=old.replace('import check_shared_header_pair_1130 as Clone\n','')
 old=old.replace(" p.add_argument('--callbacks',action='store_true')\n",'')
 old=old.replace(" a=p.parse_args();raw=T.ROM.read_bytes()\n result=funding_abi(raw)if a.funding_only else callbacks(raw)if a.callbacks else main_pairs(raw,a.names,a.version)",
  " a=p.parse_args();raw=T.ROM.read_bytes();result=funding_abi(raw)if a.funding_only else main_pairs(raw,a.names,a.version)")
 assert Q.H(old.encode())=='118fbc501de297d59ad439658e7d2971ce52664f0682cf28e46f29b1b53a7e3d',Q.H(old.encode())
 a,atop=Protocol.declarations(old);b,btop=Protocol.declarations(current)
 added=ast.dump(ast.parse('import check_shared_header_pair_1130 as Clone').body[0],include_attributes=False)
 assert atop==[node for node in btop if node!=added]
 for name in('funding_abi','prototype','peek','reset','at_step','equal','observation','main_pairs'):
  assert a[name]==b[name],('Earlier funding/Main protocol AST',name)
 return dict(passed=True,exact_reconstructed_source_SHA256=Q.H(old.encode()),
  existing_top_level_imports_constants_initialization_AST_unchanged=True,
  sole_added_import='Already used shared-header clone module; unused by funding ABI primitive',
  all_reused_function_ASTs_exact=True,no_earlier_Main_summary_reused_as_current_Main=True)


def main():
 protocols=Protocol.qualify();funding_versions=funding_protocol()
 data=Q.load(Q.DEFAULT);stages=data['formal_stages'];observed=data['completed_exploratory_stages']
 assert stages['current_Main']['passed']and stages['current_Main']['paired_Main']==182
 assert stages['funding_ISR']['passed']and sum(stages['funding_ISR']['vectors'].values())==252
 assert stages['commutation']['passed']and observed['ISR_ordered']['passed']
 assert observed['prefix_returns']['pairs']==6144 and observed['callbacks']['pairs']==1168
 raw=Q.F.T.ROM.read_bytes();assert Q.H(raw)==Q.C.PARENT
 image=Q.C.compose(raw);base=Q.C2.inverse(raw,expected_parent=Q.C.BASE_PARENT)
 assert Q.C2.transform(Q.C.transform(base))==image
 independent=Q.Ingress.qualify(base,Q.C.transform(base))
 before=Q.bindings()
 for path,digest in data['flat_bindings'].items():
  assert Q.H(Path(path).read_bytes())==digest,('Retained flat source binding',path)
 for path,digest in independent['bindings'].items():
  assert Q.H(Path(path).read_bytes())==digest
  before[path]=digest
 stages['ingress']=independent;stages['reused_protocols']=protocols;stages['earlier_funding_protocol']=funding_versions
 stages['funding_ABI']=dict(passed=True,pairs=768,all256P_per_tail=True,
  tails=[dict(pc=f'{p:04X}',low=lo)for p,lo in Q.F.TAILS],cycle_saving_histogram={'-3':768},
  AXYP_PC_SP_all_native_RAM_0140_017A_live_stack_hardware_writes_exact=True,
  every_reached_funder_extra_cycles=3,interior_ingress_and_readers_qualified_by_independent_review=True,
  observed_source_SHA256=observed['funding']['source_SHA256'],source_base_parent=Q.C.BASE_PARENT)
 stages['prefix_returns']=dict(passed=True,cases=6144,all256P=True,arguments=8,family_flag_values=3,
  genuine_selected22_SFC_ancestry=True,only_completed3B_CF_far_frame_removed=True,
  all_native_0100_017A_live_stack_AXYP_PC_SP_private_RAM_retained_IO_exact=True,
  explicit_owning_RTS_fixture=True,owning_auth_or_backend_not_executed=True,cycle_savings={'327':6144},
  source_SHA256=observed['prefix_returns']['source_SHA256'],source_base_parent=Q.C.BASE_PARENT)
 names=('FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF')
 stages['complete_callbacks']=dict(passed=True,callback_pairs=1168,
  rows=[dict(name=name,genuine_calls=4,callback_pairs=292,all256P=True,both_16B_private_header_poisons=32,cycle_savings={'327':292})for name in names],
  cycle_savings={'327':1168},AXYP_PC_SP_0100_017A_live_stack_all_private_RAM_ordered_reads_retained_IO_exact=True,
  owning_cookie_failure_path_closure_not_claimed_by_arbitrary_header_poisons=True,native_qualified=False,
  source_SHA256=observed['callbacks']['source_SHA256'],source_base_parent=Q.C.BASE_PARENT,
  header_domain='RAM3DFE0..DFEF is the unchanged full16B FwCheck cookie; RAM2 poisons are negative controls. Full BE owner/active gate/native fallback is retained byte-exact.')
 stages['side_ISR']=observed['ISR_ordered']
 data.update(passed=True,qualified=True,source_CPU_only=True,Mesen=False,native_qualified=False,
  parent_SHA256=Q.C.PARENT,candidate_SHA256=Q.C.CANDIDATE,
  scope='Source CPU: selected22 FF-side D9 low-route transport, full owning BE entry retained. Actual current-fa6 Main, base-component finite/callback/ISR proofs, exact current/base byte ownership and commuting transforms.',
  pending=['Root private native and actual Downloads verification'],
  provenance_limits='Earlier0cfac Main summaries remain exploratory. Reused finite/callback/side-ISR objects are the completed bounded outputs, with exact checker-text/AST protocol and frozen source/dependency bindings. Actualfa6 Main182/fundingISR252 are fresh. Only local transform orders commute; public composer parent admission stays exactfa6.',
  concurrency_scope=dict(actual_captured_FF_Main_ingress_NmiDisable='255 only, all4FF classes; current_Main ingress records retained',
   side_busy_NMI=168,side_IRQ=168,side_normal_NMI0_synthetic=168,
   funding_busy_NMI_ABI_fixtures=84,funding_IRQ_ABI_fixtures=84,funding_normal_NMI0_synthetic=84,
   normal_ready_Main_reachability_not_claimed=True,nested_NMI_not_claimed=True,
   individual_ISR_py65_model_B_normalized=True,complete_old_new_P_compared_without_mask=True,
   individual_SFC015A_017A_preserved=True,all_native_0100_017A_compared_at_every_paired_boundary=True,
   legitimate_original_native_effect='Normal NMI may clear ReloadCHRBank0146; both images must match exactly.'),
  explicit_costs=dict(FF_active_Main_saved=1308,FF_side_saved=327,FF_side_calls_per_active_Main=4,
   active_Main_added28=['POPO','ALEX','SUNNY','MR GIMMICK'],
   unchanged_Main=['GOKU','SMB2 MARIO','MINI MARIO','HULK HOGAN','SONIC'],
   every_pause_Main_cycle_delta=0,every_sampled_NMI_cycle_delta=0,every_reached_funder_added=3,
   no_universal_speedup_or_FPS_claim=True),
  ownership_contract=dict(no_new_RAM=True,no_packet_or_cookie_change=True,
   D9_ingress='Unchanged BC58 foreign route already requires its coherent SFC frame; actualtop6D01. Unrelated arbitrary shallow/near frames are outside that existing contract.',
   old_FC_key='AADF JSR A1CC pushesAAE1, C1 yields8C; deterministic callsite discriminator. All public FC classifiers/key-failure entries stay byte-exact.',
   owner='Unchanged BE:B42A veneer to full FwSvcSide/active16B-cookie/backend/native fallback',
   mapper='Only three witnessed5115 side transactions FC,CF,CF retire. Four exact native own-A restore sites retain interrupted logical selector; no ISR code/data reads from that view before temporary mapping or after restore. Every other hardware event stays ordered/exact.'),
  limits=['Declared source-owned call/table/mapper domains; no arbitrary corrupted pointers or forged private entry tuples.',
   'ISR source experiment uses the captured FF opening state and explicitly separated syntheticnormal0 cases; no all-track/all-SFX catalog extrapolation.',
   'Native gameplay/lag qualification is a separate root-only stage.'],ROM_copies=0,output_files=1)
 bundle=Q.F.T.W.Symbols.bundle()
 data['symbol_tables_SHA256']=Q.H(json.dumps(dict(syms=bundle['syms'],segs=bundle['segs']),sort_keys=True,separators=(',',':')).encode())
 for p in tuple(vars(Q.F.T.W.Symbols).values()):
  if isinstance(p,Path)and p.is_file()and p.suffix.lower()in('.dbg','.lbl','.map'):
   before[p.resolve().as_posix()]=Q.H(p.read_bytes())
 after=Q.bindings();assert all(after[k]==v for k,v in before.items()if k in after)
 data['bindings']={**data.pop('flat_bindings'),**before,**after}
 Q.save(Q.DEFAULT,data)
 print('FF_SIDE_SOURCE_QUALIFIED '+json.dumps(dict(passed=True,path=Q.DEFAULT.as_posix(),
  SHA256=Q.H(Q.DEFAULT.read_bytes()),bytes=Q.DEFAULT.stat().st_size,parent=Q.C.PARENT,candidate=Q.C.CANDIDATE,
  bindings=len(data['bindings']),Main_pairs=182,side_ISR_vectors=504,funding_ISR_vectors=252,Mesen=False),separators=(',',':')),flush=True)


if __name__=='__main__':main()
