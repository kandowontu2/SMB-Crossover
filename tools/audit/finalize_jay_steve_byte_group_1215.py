"""Compact frozen Jay/Steve source + separately observed native binder."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_jay_steve_byte_group_1215 as C

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
E=lambda q:H(json.dumps(q,sort_keys=True,separators=(',',':')).encode())
BASE='0a43ee36a366b47ce9e2b7e0da851873ce557224488c59397b00e8b3ed297301'
REFERENCE='3d5796f80d027f1e2ef69a693059a78ad654088f2659118f5ffedb6e3a4b25c0'
PARENT='b27a46ed9d378f2d48e7b42f559d6546bda590f59937874c21f1082287147b61'
CANDIDATE='573defa0729fc3310e198203d9b18737c3f7aee06b3404a68382bfdf8fc94ca7'
GATES={
    'Jay_Steve_byte_group_whole_1215':'study_jay_steve_byte_group_1215.py',
    'Jay_Steve_byte_group_component_1215':'compose_jay_steve_byte_group_1215.py',
    'Jay_Steve_byte_group_static_1215':'qualify_jay_steve_byte_group_1215.py',
    'Jay_Steve_byte_group_warm_1215':'qualify_jay_steve_byte_group_1215.py',
    'Jay_Steve_byte_group_ISR_1215':'qualify_jay_steve_byte_group_1215.py',
    'Jay_Steve_byte_group_faults_1215':'qualify_jay_steve_byte_group_faults_1215.py',
}

def review(output):
    C.bindings();path=output/'receipt.json';outer=json.loads(path.read_bytes());gates={};sources={}
    for key,name in GATES.items():
        q=outer[key];assert q['passed'],key
        source='tools/audit/'+name;digest=H((ROOT/source).read_bytes())
        assert q['source_SHA256']==digest,(key,'Exact qualifier source')
        expected=(BASE,REFERENCE)if key=='Jay_Steve_byte_group_whole_1215'else(PARENT,CANDIDATE)
        assert(q['parent_SHA256'],q['candidate_SHA256'])==expected,(key,'Observed image binding')
        gates[key]=dict(source=source,source_SHA256=digest,receipt_SHA256=E(q),
            parent_SHA256=expected[0],candidate_SHA256=expected[1]);sources[source]=digest
    whole=outer['Jay_Steve_byte_group_whole_1215'];component=outer['Jay_Steve_byte_group_component_1215']
    warm=outer['Jay_Steve_byte_group_warm_1215'];isr=outer['Jay_Steve_byte_group_ISR_1215'];fault=outer['Jay_Steve_byte_group_faults_1215']
    assert {r['name']for r in whole['rows']}=={r['name']for r in warm['rows']}=={'JAY MCCRAY','STEVE HERMANN'}
    assert all(r['passed']and r['cycles_saved']==3795662 and r['public_AXYP_SP_exact']for r in whole['rows'])
    assert component['local_forward_and_exact_inverse']and component['idempotent']
    assert component['reference_0a43_candidate_SHA256']==REFERENCE and component['header_bytes']==1024 and component['packet_used']==9787
    assert isr['cuts']==564 and isr['actual_busy_NMI']==isr['hardware_masked_IRQ_checks']==1128 and isr['minimum_SP']==172
    assert len(fault['rows'])==7 and all(r['clean_retry_native_actor_music_maps_PPU_exact']for r in fault['rows'])
    assert all(r['four_actual_Main_updates']and r['warm_kernel_alias_reads']==0 and r['real_cold_scene_retry_exact']for r in warm['rows'])
    for name in('study_cold_byte_codecs_1215.py','compose_jay_steve_cold_bit_reader_1215.py','study_jay_steve_cold_bit_reader_1215.py',
        'measure_prince_lzdict_1102_v9.py','study_prince_byte_group_1215.py','qualify_prince_cold_bit_reader_1215.py',
        'study_cf_main_hot_lag_1214.py','qualify_lives_portrait_isr_1214.py','inspect_shared_header_pair_1130.py',
        'check_shared_tail_residency_1130.py','compose_cold_speed_bundle_1215.py',Path(__file__).name):
        sources['tools/audit/'+name]=H(Path(__file__).with_name(name).read_bytes())
    dispatch=json.loads((ROOT/'build/global-lag-1214/dispatch.json').read_bytes())
    bridge=dispatch['Jay_byte_private_native_binding_1215'][CANDIDATE]
    assert bridge['passed']and bridge['parent_SHA256']==PARENT and bridge['candidate_SHA256']==CANDIDATE
    assert bridge['prototype_source_SHA256']==C.SOURCE and bridge['controller_only']and not bridge['installed']
    runner='tools/audit/run_jay_byte_native_1215.py';assert H((ROOT/runner).read_bytes())==bridge['runner_source_SHA256'];sources[runner]=bridge['runner_source_SHA256']
    native={}
    for name,oldframes,newframes in(('JAY MCCRAY',342,208),('STEVE HERMANN',341,207)):
        rows={}
        for digest in(PARENT,CANDIDATE):
            r=dispatch['lives_native_foot'][digest][name]['receipt'];m=r['qm']
            assert r['passed']and r['ROM_SHA256']==digest and r['controller_only']and not r['script_RAM_writes']
            assert m['name_matches_canonical_menu']and m['stage_display_contract']['passed']and len(m['stage_Main_costs'])>=4
            rows[digest]=dict(receipt_SHA256=E(r),confirm_to_lives_frames=m['confirm_to_lives_frames'],
                lives_to_stage_frames=m['lives_to_stage_frames'],stage_Main_costs=m['stage_Main_costs'])
        assert rows[PARENT]['confirm_to_lives_frames']==oldframes and rows[CANDIDATE]['confirm_to_lives_frames']==newframes
        assert rows[PARENT]['lives_to_stage_frames']==rows[CANDIDATE]['lives_to_stage_frames']
        assert rows[PARENT]['stage_Main_costs']==rows[CANDIDATE]['stage_Main_costs']
        native[name]=rows
    q=dict(passed=True,source_qualified=True,private_native_qualified=True,native_qualified=True,installed=False,
        status='SOURCE_AND_PRIVATE_NATIVE_QUALIFIED_ROOT_DELIVERY_SEPARATE',source_only_finalizer=True,Mesen_invoked_here=False,ROM_files=0,
        parent_SHA256=BASE,candidate_SHA256=REFERENCE,
        native_bridge=dict(parent_SHA256=PARENT,candidate_SHA256=CANDIDATE,receipt_SHA256=E(bridge),
            aggregate='build/global-lag-1214/dispatch.json',namespace='Jay_byte_private_native_binding_1215',
            scope='Distinct observed native image pair; source0a43/3d rows are retained at their original hashes. Local component/inverse and actual current b27 source gates bind the unchanged Jay packet across disjoint Prince/CF children.'),
        composer='tools/audit/compose_jay_steve_byte_group_1215.py',composer_SHA256=H(Path(C.__file__).read_bytes()),
        prototype_SHA256=C.SOURCE,encoder_SHA256=C.ENCODER,sources=dict(sorted(sources.items())),gates=gates,
        gate_receipt_SHA256={k:v['receipt_SHA256']for k,v in gates.items()},
        source_CPU={r['name']:dict(parent=r['parent']['total_CPU'],candidate=r['candidate']['total_CPU'],saved=r['cycles_saved'])for r in whole['rows']},
        bytes=dict(header=1024,used=9787,capacity=10048,spare=261,new_ROM_pages=0,new_WRAM_banks=0),
        cookie=C.NEW_COOKIE.hex(),cookie_scope='AA/raw16/shared20/explicitformat10 +12-byte digest. All3 original views update together; actual4-byte warm key rejects old0F. Original full16 header-last commits and readback/failure tails retained.',
        retired_kernel_scope='All new execution is inside original mounted RAM1B800..<BC00. Reclaimed dispatch/read-bit spans have explicit internal CFG callers and no public144/RDA224 direct ingress. Warm4Main/A696scene reads no retired kernel aliases. AE0A preserves AA10 pairs as before; actual Jay→Prince→Jay overwrites/reloads are tested.',
        faults=dict(cases=7,clean_retries=7,scope=fault['scope']),
        interrupts=dict(cuts=564,busy_NMI=1128,hardware_masked_IRQ_checks=1128,minimum_SP=172,scope=isr['scope']),
        native=dict(rows=native,frames_saved_each=134,original_visible_hold_unchanged=True,
            stage_observations='All actually observed arrays retained and equal: Jay4,Steve5; no relabeling/truncation.'),
        coverage_limit='Normal initialized source-backed immutable packets/current typed producers only. No arbitrary malformed stream, corrupted tuple, old savestate, unmasked IRQ or zero-loading/whole1-1 claim. Existing secondary1KiB mount and all original independent source/body verification protocols are unchanged; no stronger mount-fault guarantee is invented.')
    outer['Jay_Steve_byte_group_final_1215']=q
    return outer,q

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    outer,q=review(a.output);(a.output/'receipt.json').write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('JAY_BYTE_FINAL',q['source_qualified'],q['native_bridge']['candidate_SHA256'],'gates',len(q['gates']),'sources',len(q['sources']),flush=True)

if __name__=='__main__':main()
