import sys,json
from pathlib import Path
sys.path.insert(0,'tools/audit')
import check_shared_a1_admission_1130 as Q
import compose_shared_d9_side_admission_1130 as D9
A1=Q.C
paths=[Path(p)for p in(A1.__file__,Q.__file__,D9.__file__)]
bindings={str(p):A1.H(p.read_bytes())for p in paths}
assert bindings[str(Path(A1.__file__))]=='f82398bd962241837ea8597f0f5dc130e77a8162023edbd07405596ab7f7a01a'
assert bindings[str(Path(Q.__file__))]=='bc3c4983bf9094c5c14ad1a669cf925314147d24e454aa90990eb8799dcf8dc3'
assert bindings[str(Path(D9.__file__))]=='882bc52e8d89b6972dd37e453348e6082630d287b642e05c7bffc87eb473460e'
raw=Path(r'C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
assert A1.H(raw)==A1.PARENT
a1=A1.transform(raw);joint=D9.transform(a1)
assert joint==A1.transform(D9.transform(raw))
assert A1.H(joint).startswith('b96c8832')
assert D9.inverse(joint,expected_parent=a1)==a1
assert A1.inverse(D9.inverse(joint))==raw
assert D9.inverse(A1.inverse(joint,expected_parent=D9.H(D9.transform(raw))),expected_parent=raw)==raw
print('JOINT_INPUT '+json.dumps(dict(parent=A1.H(raw),A1=A1.H(a1),joint=A1.H(joint),both_orders_and_inverse=True,source=bindings)),flush=True)
profiles,snapshots=Q.profiles(raw,joint,names=('HULK HOGAN','FF FIGHTER','PRINCE PERSIA','DONKEY KONG JR'),frames=3)
backup=Q.audio_backup_proof(snapshots['HULK HOGAN'])
queries,_,_=Q.query_pairs(raw,joint,snapshots,full=True)
print('JOINT_QUERY '+json.dumps(queries),flush=True)
capture,cuts,sources=Q.query_pairs(raw,a1,snapshots,full=False)
remapped={}
for key,(cut,stop)in cuts.items():
    rebound=Q.Shared.clone(cut,joint)
    assert Q.state(cut.memory)==Q.state(rebound.memory),('code-only clone state',key)
    assert (cut.a,cut.x,cut.y,cut.p,cut.sp,cut.pc,cut.processorCycles)==(rebound.a,rebound.x,rebound.y,rebound.p,rebound.sp,rebound.pc,rebound.processorCycles),('clone CPU frame',key)
    assert cut.memory.a1_full_main_stop==rebound.memory.a1_full_main_stop
    assert rebound.memory.bundle['raw']==joint
    remapped[key]=(rebound,stop)
assert all(sources[k][0].memory.bundle['raw']==raw for k in remapped)
print('JOINT_A1_CUTS '+json.dumps(dict(cuts=len(remapped),A1_only_capture_cases=capture['cases'],frame_state_and_raw_query_Main_stop_targets_unchanged=True)),flush=True)
isr=Q.interrupts(raw,joint,remapped,sources,backup)
assert bindings=={str(p):A1.H(p.read_bytes())for p in paths},'Frozen runtime/checker sources changed during proof'
result=dict(passed=True,parent_SHA256=A1.H(raw),A1_SHA256=A1.H(a1),joint_SHA256=A1.H(joint),
 source_SHA256=bindings,profiles=profiles,query_header_fault_matrix=queries,cut_capture=capture,
 interrupts=isr,WWF_backup_lifetime=backup,source_only=True,
 code_only_rebound_clones_keep_AXYP_PC_SP_cycles_state_and_raw_stops=True,
 both_orders_and_canonical_inverse=True,new_sources=0,ROM_copies=0,files_written=0,
 scope='Combined A1 interrupt boundaries only; remaining owns D9 boundary proof. No Mesen/native/cadence claim.')
blob=json.dumps(result,sort_keys=True,separators=(',',':'))
print('JOINT_A1_ISR_AGGREGATE '+blob,flush=True)
print('JOINT_A1_ISR_AGGREGATE_SHA256 '+A1.H(blob.encode()),flush=True)

