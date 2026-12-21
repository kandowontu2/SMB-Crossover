"""Bind the separate512B paired-Copy child to its sealed source and native gates.

Root executes this only after all independent gates finish. No Mesen, ROM
installation, backup, release, patch asset or external publication occurs here.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import component_music_pair_copy_funded_1221 as C
import study_music_pair_copy_funded_1221 as Source
import music_source_pin_1221 as Pin

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
STAGES=('finite_Copy','recipe','runtime','admission','start-BURNS','start-MINI','start-JAY','start-STEVE')
NAMES=('MARIO','SUNNY','BURNS','MINI MARIO','GRANT','SYPHA','ALUCARD',
       'CELESTE MARIO','ARTHUR','GETSU FUMA','SHINOBI','JAY MCCRAY',
       'STEVE HERMANN','MR GIMMICK','SONIC','SUPER SONIC','GB PIT')
BGM_KEYS=('chrome_changed_frames','render_disabled_endframes','visible_render_disable_writes',
          'visible_render_enable_writes','visible_PPU_writes','visible_PPU_reads')
BASELINE_SHA256='48cc5df48d61aba61c8b7fbd3d207c1b7eeaefd21f04ec9239f532dd917dd831'
MODEL_PARENT='eb201b4054cd091ac5a72ebd9c299730454b1b9c4dc263d6b89bb27a9f3287b5'
MODEL_CHILD='3da9e942c710ce4268df429e65a0fddab2021bca2cd5db22db06f399c231d7f5'
SOURCE_SEAL_SHA256='0e93cf8501b367c26598df9ff9aba607c978e1e2a456d01aee6f3d96f097b822'
BASELINE='music-literal-batch-native-1221.json'
QUALIFICATION='music-pair-copy-nightly-qualification-1221.json'


def run(out,native_path,bgm_path):
    installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    raw=installed.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert H(image)==C.CHILD and C.inverse(image,raw)==raw
    at,old,new=C.record(raw)
    assert len(raw)==len(image)==2097168 and at==1048592+493*1024+512
    assert len(old)==len(new)==512 and raw[at:at+512]==old and image[at:at+512]==new
    assert raw[:at]==image[:at]and raw[at+512:]==image[at+512:]
    record=dict(offset=at,before_hex=old.hex(),after_hex=new.hex())
    assert Source.program()['record']==(at,old,new)
    proofs={};sources={};pending=[]
    def read(name,generated=None):
        path=ROOT/'docs/qa'/name
        source=(generated if generated.is_absolute()else ROOT/generated)if generated else path
        blob=source.read_bytes();proofs[path.relative_to(ROOT).as_posix()]=H(blob)
        if generated:pending.append((path,blob))
        return json.loads(blob),blob
    proof,proof_blob=read('music-pair-copy-qualification-1221.json')
    assert H(proof_blob)==SOURCE_SEAL_SHA256 and proof['qualified']is True and proof['source_qualified']is True
    assert proof['source_only']is True and proof['gate_schema_version']==1
    assert(proof['parent_SHA256'],proof['candidate_SHA256'])==(MODEL_PARENT,MODEL_CHILD)
    assert set(proof['required_stages'])==set(proof['stages'])==set(STAGES)
    assert all(proof['stages'][k]['passed']is True for k in STAGES)
    seal=proof['source_seal'];assert seal['source_record']==record and len(seal['sources'])==34
    assert 'tools/audit/music_source_pin_1221.py'not in seal['sources']
    assert 'tools/audit/component_music_pair_copy_funded_1221.py'not in seal['sources']
    for name,digest in seal['sources'].items():
        path=(ROOT/name).resolve();assert path.is_relative_to(ROOT)and path.suffix=='.py'and H(path.read_bytes())==digest,name
        sources[name]=digest
    for role,reference in proof['proof_inputs'].items():
        row,blob=read(Path(reference['path']).name)
        assert H(blob)==reference['SHA256']and row['passed']is True,role
        assert(row['parent_SHA256'],row['candidate_SHA256'])==(MODEL_PARENT,MODEL_CHILD)and row['source_record']==record
    stages=proof['stages'];finite=stages['finite_Copy']
    assert finite['cases']==122880 and finite['groups']==dict(all_counts_rawP=65536,overlap_page_factors=46080,allY_factors=5120,allA_factors=4096,allSP_factors=2048)
    for key in('count_byte0_means256','raw_AXYP_SP_at_Advance_and_Next_exact','all_output_and_pointer_writes_ordered_exact','ordered_source_reads_exact','all_live_stack_bytes_exact','initialY_and_pointer_low_crossing'):
        assert finite[key]is True,key
    selector=proof['selector_contract'];assert selector['passed']is True and len(selector['actual_selector_stack_and_local_dead_X_traces'])==10
    recipe=stages['recipe'];runtime=stages['runtime']
    assert recipe['source_record']==record and recipe['foreign_packet_rejections']==1024 and recipe['E55_in_memory_child_SHA256']==C.CHILD
    for key in('exact_inverse','idempotent_both_directions','outside512_literal','E55_outside512_literal','HOOK660_literal','AUX25_literal','EXT466_exact','original_bootstrap_readbacks_literal'):
        assert recipe[key]is True,key
    assert runtime['cases']==32 and len(runtime['rows'])==32 and runtime['private_head_contexts']==3281 and len(runtime['selector_retirements'])==10
    for key in('all_private_heads_hardware_NMI_off_I1','public_raw_AXYP_SP_exact','all8RAM_maps_PPU_CHR_orderedIO_readcount_exact','every_emitted_EXT_byte_verified','logical_Index_Meta_Lower_callback_exact'):
        assert runtime[key]is True,key
    assert len(stages['admission']['rows'])==12 and all(r['refusal_noPPUreads']and r['complete_retry_exact']for r in stages['admission']['rows'])
    for key in STAGES[4:]:
        row=stages[key];assert row['counts']['masked_IRQ']==row['counts']['hardware_NMI_masked']==row['reached_private_heads']
        assert row['selector_seen']==row['selector_retired']and row['extra_selector_stack_exact']and row['selector_retired_before_every_reenable']and row['enabled_normal_NMIs']>0
    rebase=proof['local_rebase'];assert(rebase['parent_SHA256'],rebase['candidate_SHA256'])==(C.PARENT,C.CHILD)
    assert rebase['outside512_literal']and rebase['exact_inverse']
    baseline,baseline_blob=read(BASELINE)
    assert H(baseline_blob)==BASELINE_SHA256
    native,_=read('music-pair-copy-native-1221.json',native_path)
    bgm,_=read('music-pair-copy-bgm-1221.json',bgm_path)
    controls_hash=H((ROOT/'tools/audit/probe_lives_shared_controls_1221.py').read_bytes())
    selector_hash=H((ROOT/'tools/audit/probe_selected_lives_1221.py').read_bytes())
    assert baseline['candidate_SHA256']==MODEL_PARENT
    # Preserve the retained receipt's actual4e79->EB provenance; never relabel it E55.
    assert baseline['parent_SHA256']=='4e79253b3d3657802ebf28557367d51d177be6270c4dae2c5e7a1e5ee125d3d7'
    assert(native['parent_SHA256'],native['candidate_SHA256'])==(C.PARENT,C.CHILD)
    assert baseline['selector_source_SHA256']==selector_hash
    for row in(baseline,native):
        assert row['passed']is True and row['source_SHA256']==controls_hash
        assert row['PNG_files_retained']==0 and row['script_RAM_writes']is False
        assert set(row['controls'])==set(NAMES)
        for name,control in row['controls'].items():
            assert control['passed']is True and control['display']['passed']is True and control['script_RAM_writes']==0,name
            assert len(control['image_hashes'])==2 and len(control['stage_Main_costs'])>=16,name
    assert native['baseline_SHA256']==MODEL_PARENT
    wrapper=ROOT/'tools/audit/probe_music_pair_copy_native_1221.py'
    assert native['observer_wrapper_SHA256']==H(wrapper.read_bytes())
    assert native['expected_control_names']==list(NAMES)and native['baseline_receipt_SHA256']==BASELINE_SHA256
    assert len(native['prior_attempts'])==1
    attempt=native['prior_attempts'][0]
    assert attempt['stage']=='wrong_default_roster_before_baseline_compare'and attempt['unified_session_id']==43696
    assert attempt['exit_code']==1 and attempt['completed_launches']==7 and attempt['comparison_completed']is False and attempt['retained_native_result']is False
    display_fields=('image_hashes','menu_name_tiles','stage_top_name_row','lives_to_stage_frames')
    for name,control in native['controls'].items():
        assert control['baseline_display_exact']is True
        assert all(control[key]==baseline['controls'][name][key]for key in display_fields),name
    assert bgm['passed']is True and(bgm['parent_SHA256'],bgm['candidate_SHA256'])==(C.PARENT,C.CHILD)
    assert bgm['samples']==576 and set(bgm['counters'])==set(BGM_KEYS)and not any(bgm['counters'].values())
    assert bgm['source_SHA256']==H((ROOT/'tools/audit/probe_shared_chr_bgm_1221.py').read_bytes())
    assert bgm['component_SHA256']==H(Path(C.__file__).read_bytes())and bgm['installed_unchanged']is True
    assert bgm['PNG_files_retained']==0 and len(bgm['receipt']['results'])==576
    parent,parent_blob=read('karnov-header-hint-nightly-qualification-1221.json')
    assert H(parent_blob)==rebase['inverse_input']['SHA256']and parent['parent_SHA256']==MODEL_PARENT
    model=Pin.reverse(raw,parent);assert H(model)==MODEL_PARENT and H(model[:at]+new+model[at+512:])==MODEL_CHILD
    assert parent['qualified']is True and parent['image_SHA256']==C.PARENT
    operational=(Path(__file__),ROOT/'tools/audit/install_music_pair_copy_nightly_1221.py',Path(C.__file__),
        Path(Pin.__file__),ROOT/'tools/audit/probe_selected_lives_1221.py',
        ROOT/'tools/audit/probe_lives_shared_controls_1221.py',ROOT/'tools/audit/probe_shared_chr_bgm_1221.py',
        ROOT/'tools/audit/probe_music_pair_copy_native_1221.py',
        ROOT/'tools/audit/audit_bgm_navigation_native_1214.py',ROOT/'tools/audit/run_sound_menu_current_1130.py',
        ROOT/'tools/audit/music_test_regression_native_v1.lua',ROOT/'tools/audit/trace_gb_audio_1214.py',
        ROOT/'tools/audit/capture_lives_native_1214.py',ROOT/'tools/audit/probe_jay_stage_control_1215.py',
        ROOT/'tools/audit/profile_boot_native_1214.py',ROOT/'tools/audit/nightly_patch_guard_v1.py',
        ROOT/'tools/audit/capture_budget.py',ROOT/'tools/audit/run_stdout_mesen_1110.py',
        ROOT/'tools/audit/mesen_session_guard_v1.py',ROOT/'tools/audit/run_bounded_build_v1.py',
        ROOT/'tools/audit/build_storage_guard_v1.py',ROOT/'tools/audit/census_roster_lives_costs_1221.py')
    for path in operational:sources[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    result=dict(qualified=True,installed=False,full_goal_complete=False,
        parent_SHA256=C.PARENT,image_SHA256=C.CHILD,
        sources=[dict(path=name,SHA256=digest)for name,digest in sorted(sources.items())],proofs=proofs,
        operational_helpers=[path.relative_to(ROOT).as_posix()for path in operational],
        compiled_NES_dependencies='Only source_seal.sources; Pin, native probes and delivery helpers are operational dependencies.',
        restore_spans=[dict(file_start=at,before_hex=old.hex(),after_hex=new.hex())],
        exact_inverse=True,source_packet_bytes=512,changed_bytes=sum(a!=b for a,b in zip(old,new)),
        all_other_bytes_literal=True,PRG_header_full_bootstrap_readbacks_and_music_archive_literal=True,
        retained_baseline=dict(path='docs/qa/'+BASELINE,SHA256=BASELINE_SHA256,original_parent_SHA256=baseline['parent_SHA256'],
            original_candidate_SHA256=baseline['candidate_SHA256'],new_baseline_runs=0,
            scope='Retained actual EB baseline, never relabelled E55.'),
        source_model=dict(parent_SHA256=MODEL_PARENT,candidate_SHA256=MODEL_CHILD,source_seal_SHA256=SOURCE_SEAL_SHA256),
        source_failure_histories=proof['failure_histories'],source_observed_Pin_identities=proof['observed_Pin_identities'],
        native_prior_attempts=native['prior_attempts'],
        verification=dict(source_required_stages=list(STAGES),finite_Copy_cases=122880,actual_selector_routes=10,
            full_raw_public_AXYP_SP_no_projection=True,constructor_pairs=32,admission_retries=12,actual_Start_boundaries=4,private_head_contexts=3281,
            fresh_native_controls=list(NAMES),BGM_navigation_samples=576,
            native_card_frames={name:dict(before=baseline['controls'][name]['qm']['confirm_to_lives_frames'],
                after=native['controls'][name]['qm']['confirm_to_lives_frames'])for name in NAMES}),
        inherited_scope='Retained actual EB native and EB source-model proofs preserve their image identities. Fresh17 and576-BGM are exactE55->AEC2, not a new101-roster/full-tune claim. E55 Karnov bytes outside512 stay literal.',
        delivery_pending='Actual same-name Downloads cold boot and Mini/Burns/Grant/Celeste/Jay/Steve/GBPit repetitions against the exact private AEC2 child.',
        limitations='Generic OldDecode has no payload-readback failure API; failure scope is existing header/version refusal and clean retry. Full eager bootstrap/readback remains literal. Cooperative/DMA/staging experiments excluded; overall loading/exit/stage lag and full1-1 completion remain open.')
    assert Pin.reverse(image,result)==raw and Pin.JOURNALS[0]==QUALIFICATION
    normalized_parent=Pin.normalize(raw);assert H(normalized_parent)==Pin.PIN
    assert installed.read_bytes()==raw and H((ROOT/'docs/qa'/BASELINE).read_bytes())==BASELINE_SHA256
    # Publish only after all gates validate. The baseline is never rewritten.
    for path,blob in pending:path.write_bytes(blob)
    path=out/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_pair_copy_nightly_qualification_1221']=result
    temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(outer,separators=(',',':'))+'\n');temporary.replace(path)
    (ROOT/'docs/qa'/QUALIFICATION).write_text(json.dumps(result,indent=2)+'\n')
    assert Pin.normalize(image)==normalized_parent and installed.read_bytes()==raw
    assert H((ROOT/'docs/qa'/BASELINE).read_bytes())==BASELINE_SHA256
    print('MUSIC_PAIR_COPY_NIGHTLY_QUALIFIED',C.CHILD,result['changed_bytes'],len(sources),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--native',type=Path,default=Path('build/music-pair-copy-native-1221/receipt.json'))
    parser.add_argument('--bgm',type=Path,default=Path('build/music-pair-copy-bgm-1221/receipt.json'))
    args=parser.parse_args();run(args.output,args.native,args.bgm)
