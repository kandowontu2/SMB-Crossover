"""Bind the separate512B literal-batch child to its sealed source and native gates.

Root executes this only after all independent gates finish. No Mesen, ROM
installation, backup, release, patch asset or external publication occurs here.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import component_music_literal_batch_1221 as C
import compose_music_literal_batch_1221 as Source
import music_source_pin_1221 as Pin

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
STAGES=('finite_literal','recipe','runtime','admission','start-BURNS','start-MINI','start-JAY','start-STEVE')
NAMES=('MARIO','SUNNY','BURNS','MINI MARIO','GRANT','SYPHA','ALUCARD',
       'CELESTE MARIO','ARTHUR','GETSU FUMA','SHINOBI','JAY MCCRAY',
       'STEVE HERMANN','MR GIMMICK','SONIC','SUPER SONIC','GB PIT')
BGM_KEYS=('chrome_changed_frames','render_disabled_endframes','visible_render_disable_writes',
          'visible_render_enable_writes','visible_PPU_writes','visible_PPU_reads')
BASELINE_SHA256='e7a0cff6fe6275f782303a98819b362d8ea601072cc60685922f5ebe89f53448'
BASELINE='music-literal-inline-native-1221.json'
QUALIFICATION='music-literal-batch-nightly-qualification-1221.json'


def run(out,native_path,bgm_path):
    installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    raw=installed.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert H(image)==C.CHILD and C.inverse(image,raw)==raw
    at,old,new=C.record(raw)
    assert len(raw)==len(image)==2097168 and at==1048592+493*1024+512
    assert len(old)==len(new)==512 and raw[at:at+512]==old and image[at:at+512]==new
    assert raw[:at]==image[:at]and raw[at+512:]==image[at+512:]
    record=dict(offset=at,before_hex=old.hex(),after_hex=new.hex())
    assert Source.record(raw)==record and Source.compose(raw)==image and Source.inverse(image)==raw
    proofs={};sources={};pending=[]
    def read(name,generated=None):
        path=ROOT/'docs/qa'/name
        source=(generated if generated.is_absolute()else ROOT/generated)if generated else path
        blob=source.read_bytes();proofs[path.relative_to(ROOT).as_posix()]=H(blob)
        if generated:pending.append((path,blob))
        return json.loads(blob),blob
    proof,_=read('music-literal-batch-qualification-1221.json')
    assert proof['qualified']is True and proof['gate_schema_version']==1
    assert set(proof['required_stages'])==set(STAGES)and set(proof['stages'])==set(STAGES)
    assert all(proof['stages'][key]['passed']is True for key in STAGES)
    assert(proof['parent_SHA256'],proof['candidate_SHA256'])==(C.PARENT,C.CHILD)
    assert proof['composer_SHA256']==H(Path(Source.__file__).read_bytes())
    assert proof['qualifier_SHA256']==H((ROOT/'tools/audit/qualify_music_literal_batch_1221.py').read_bytes())
    seal=proof['source_seal'];assert seal['source_record']==record
    assert proof['stages']['recipe']['source_record']==record
    assert seal['sources']and 'tools/audit/music_source_pin_1221.py'not in seal['sources']
    for name,digest in seal['sources'].items():
        path=(ROOT/name).resolve();assert path.is_relative_to(ROOT)and path.suffix=='.py'
        assert H(path.read_bytes())==digest,name
        sources[name]=digest
    stages=proof['stages']
    context,context_blob=read('music-literal-batch-context-1221.json')
    assert context['schema']=='music-literal-batch-context-1221/v1'and context['passed']is True and context['complete']is True
    assert(context['parent_SHA256'],context['candidate_SHA256'])==(C.PARENT,C.CHILD)
    assert set(context['stages'])==set(STAGES[3:])
    assert proof['source_contexts']==dict(path='docs/qa/music-literal-batch-context-1221.json',
        SHA256=H(context_blob),schema=context['schema'])
    assert all(seal['sources'][path]==digest for path,digest in context['sources'].items())
    for key in STAGES[3:]:
        assert stages[key]==context['stages'][key],key
        observed=stages[key]['observed_qualifier_SHA256']
        adapter=('qualify_music_literal_batch_admission_1221.py'if key=='admission'else
                 'qualify_music_literal_batch_context_1221.py')
        adapter_path='tools/audit/'+adapter
        assert observed==seal['sources'][adapter_path]==H((ROOT/adapter_path).read_bytes()),key
    finite=stages['finite_literal'];assert finite['cases']==112064
    assert finite['groups']==dict(all_counts_rawP=32768,count_counter_Y_dest=69120,repeated_linked_cold_page=960,allcount_threshold=9216)
    for field in('all128literal_counts','all256rawP','per_byte_X_Y_live','live_frame_exact',
                  'counter_hot_zero_highborrow','Y_destination_boundaries','cold_callback_page_scope','source_IO_readcount_exact',
                  'private_ready_dead_C_V_only','full_raw_join_AXYP_SP','counter_exact_at_join','NES_ADC_ignores_D',
                  'tail_callback_raw_ABI','tail_callback_live_frame'):
        assert finite[field]is True,field
    assert finite['raw_fetch']['passed']is True and finite['raw_fetch']['cases']==589824
    assert finite['raw_fetch']['groups']==dict(hot=522240,borrow=1536,XY_P_boundary=30720,A_boundary=1536,extended_page_header=33792)
    assert finite['minimum_SP']==finite['raw_fetch']['minimum_SP']==209
    first_use=finite['first_use_closure']
    for field in('passed','fast_no_counter_reader','fast_no_callback','C_V_first_read_killed',
                  'full_raw_flags_after_Advance','public_ABI_no_relaxation','HOOK_Browser_Game_Load_mask_path_literal'):
        assert first_use[field]is True,field
    assert stages['recipe']['foreign_packet_rejections']==1024
    for field in('exact_inverse','outside512_literal','HOOK660_literal','AUX25_literal','EXT465_padded466','full_bootstrap_readbacks_literal'):
        assert stages['recipe'][field]is True,field
    assert stages['runtime']['cases']==32
    assert len(stages['runtime']['rows'])==32
    assert {(q['target'],q['warm'])for q in stages['runtime']['rows']}=={(t,w)for t in range(16)for w in(False,True)}
    assert all(row['saved_cycles']>=0 for row in stages['runtime']['rows'])
    for field in('public_AXYP_SP_exact','all8RAM_maps_PPU_CHR_IO_readcount_exact','every_emitted_EXT_byte_verified',
                  'logical_Index_Meta_Lower_callback_exact','all_private_heads_hardware_NMI_off_I1','all_fast_heads_hardware_NMI_off_I1'):
        assert stages['runtime'][field]is True,field
    assert stages['runtime']['private_head_contexts']>0 and stages['runtime']['fast_head_contexts']>0
    assert stages['recipe']['first_use_closure']==first_use==stages['runtime']['first_use_closure']
    assert len(stages['admission']['rows'])==12
    assert all(q['refusal_noPPUreads']and q['complete_retry_exact']for q in stages['admission']['rows'])
    for key in STAGES[4:]:
        row=stages[key];assert row['reached_private_heads']>0 and row['enabled_normal_NMIs']>0 and row['minimum_SP']>0x7a
        assert row['counts']['masked_IRQ']==row['counts']['hardware_NMI_masked']==row['reached_private_heads']
        labels=Source.program()['after']['symbols']
        assert row['current_labels']=={name:labels[name]for name in('Restore','ReadSite1','LiteralFast','LiteralSlow','Advance','RefillCall')},key
        assert row['RefillCall_opcode']=='JMP'and row['full_raw_public_flags']is True,key
    baseline,baseline_blob=read(BASELINE)
    assert H(baseline_blob)==BASELINE_SHA256
    native,_=read('music-literal-batch-native-1221.json',native_path)
    bgm,_=read('music-literal-batch-bgm-1221.json',bgm_path)
    controls_hash=H((ROOT/'tools/audit/probe_lives_shared_controls_1221.py').read_bytes())
    selector_hash=H((ROOT/'tools/audit/probe_selected_lives_1221.py').read_bytes())
    assert baseline['candidate_SHA256']==C.PARENT
    # Preserve this retained receipt's original0fbd->4e79 provenance.
    assert baseline['parent_SHA256']=='0fbd938694a792fd728b280aeba91ffe893fe992731a014f2de26b3e2bc6d36d'
    assert(native['parent_SHA256'],native['candidate_SHA256'])==(C.PARENT,C.CHILD)
    for row in(baseline,native):
        assert row['passed']is True and row['source_SHA256']==controls_hash and row['selector_source_SHA256']==selector_hash
        assert row['PNG_files_retained']==0 and row['script_RAM_writes']is False
        assert set(row['controls'])==set(NAMES)
        for name,control in row['controls'].items():
            assert control['passed']is True and control['display']['passed']is True and control['script_RAM_writes']==0,name
            assert len(control['image_hashes'])==2 and len(control['stage_Main_costs'])>=16,name
    assert native['baseline_SHA256']==C.PARENT
    display_fields=('image_hashes','menu_name_tiles','stage_top_name_row','lives_to_stage_frames')
    for name,control in native['controls'].items():
        assert control['baseline_display_exact']is True
        assert all(control[key]==baseline['controls'][name][key]for key in display_fields),name
    assert bgm['passed']is True and(bgm['parent_SHA256'],bgm['candidate_SHA256'])==(C.PARENT,C.CHILD)
    assert bgm['samples']==576 and set(bgm['counters'])==set(BGM_KEYS)and not any(bgm['counters'].values())
    assert bgm['source_SHA256']==H((ROOT/'tools/audit/probe_shared_chr_bgm_1221.py').read_bytes())
    assert bgm['component_SHA256']==H(Path(C.__file__).read_bytes())and bgm['installed_unchanged']is True
    assert bgm['PNG_files_retained']==0 and len(bgm['receipt']['results'])==576
    parent,_=read('music-literal-inline-nightly-qualification-1221.json')
    assert parent['qualified']is True and parent['image_SHA256']==C.PARENT
    operational=(Path(__file__),ROOT/'tools/audit/install_music_literal_batch_nightly_1221.py',Path(C.__file__),
        Path(Pin.__file__),ROOT/'tools/audit/probe_selected_lives_1221.py',
        ROOT/'tools/audit/probe_lives_shared_controls_1221.py',ROOT/'tools/audit/probe_shared_chr_bgm_1221.py',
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
            original_candidate_SHA256=baseline['candidate_SHA256'],new_baseline_runs=0),
        verification=dict(source_required_stages=list(STAGES),finite_literal_cases=112064,raw_Fetch_tail_cases=589824,
            full_raw_public_AXYP_SP_no_projection=True,private_C_V_counter_first_use_closure=first_use,
            constructor_pairs=32,admission_retries=12,actual_Start_boundaries=4,
            fresh_native_controls=list(NAMES),BGM_navigation_samples=576,
            native_card_frames={name:dict(before=baseline['controls'][name]['qm']['confirm_to_lives_frames'],
                after=native['controls'][name]['qm']['confirm_to_lives_frames'])for name in NAMES}),
        inherited_scope='Parent4e79 and earlier8474 UI/menu/boot proofs retain their original hashes and image scope. This child has fresh17-character and576-BGM gates, not a new505-menu/101-roster/full-tune claim.',
        delivery_pending='Actual same-name Downloads cold boot and Mini/Burns/Grant/Celeste/Jay/Steve/GBPit repetitions against the exact private child.',
        limitations='Generic OldDecode has no payload-readback failure API; failure scope is existing header/version refusal and clean retry. Full eager bootstrap/readback remains literal. Cooperative/DMA/staging experiments excluded; overall loading/exit/stage lag and full1-1 completion remain open.')
    assert Pin.reverse(image,result)==raw and Pin.JOURNALS[0]==QUALIFICATION
    normalized_parent=Pin.normalize(raw);assert H(normalized_parent)==Pin.PIN
    assert installed.read_bytes()==raw and H((ROOT/'docs/qa'/BASELINE).read_bytes())==BASELINE_SHA256
    # Publish only after all gates validate. The baseline is never rewritten.
    for path,blob in pending:path.write_bytes(blob)
    out.mkdir(parents=True,exist_ok=True);blob=(json.dumps(result,indent=2)+'\n').encode()
    (out/'receipt.json').write_bytes(blob);(ROOT/'docs/qa'/QUALIFICATION).write_bytes(blob)
    assert Pin.normalize(image)==normalized_parent and installed.read_bytes()==raw
    assert H((ROOT/'docs/qa'/BASELINE).read_bytes())==BASELINE_SHA256
    print('MUSIC_LITERAL_BATCH_NIGHTLY_QUALIFIED',C.CHILD,result['changed_bytes'],len(sources),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--native',type=Path,default=Path('build/music-literal-batch-native-1221/receipt.json'))
    parser.add_argument('--bgm',type=Path,default=Path('build/music-literal-batch-bgm-1221/receipt.json'))
    args=parser.parse_args();run(args.output,args.native,args.bgm)
