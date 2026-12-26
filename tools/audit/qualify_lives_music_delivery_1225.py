"""Root seal of the exact five-span child after source and native gates."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_lives_music_candidate_1225 as J

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
CHILD='eb8c67e81a75412708f2d881d117e370692ee0efd7f50ed32e1e84769e233aa0'
MUSIC='build/music-page-wait-1215/receipt.json'
MENU='build/menu-nmi-copy-publish-1215/receipt.json'
SPLIT='build/split-isr-1215/receipt.json'
SOURCES=(
 (MUSIC,'Music_C108_paired_speed_public32_1225','qualify_music_c108_pair_speed_1225.py'),
 (MUSIC,'Music_C108_paired_speed_reader_exclusion_1225','audit_c108_pair_speed_readers_1225.py'),
 (MUSIC,'Music_C108_paired_speed_periodic_start10','observe_music_c108_pair_speed_periodic_1225.py'),
 (MUSIC,'Music_C108_paired_speed_periodic_start11','observe_music_c108_pair_speed_periodic_1225.py'),
 (MUSIC,'Music_C108_paired_speed_caller_continuation_1225_start10','qualify_music_c108_pair_speed_continuation_1225.py'),
 (MUSIC,'Music_C108_paired_speed_caller_continuation_1225_start11','qualify_music_c108_pair_speed_continuation_1225.py'),
 (MUSIC,'Music_C108_paired_speed_foreign_callers_1225','qualify_music_c108_pair_speed_foreign_1225.py'),
 (MUSIC,'Music_C108_typed_admission_practical_histories_1225','summarize_music_c108_admission_histories_1225.py'),
 (MENU,'Music_3172_within_Load_input_1225_start10','qualify_music_3172_input_changes_1225.py'),
 (MENU,'Music_3172_within_Load_input_1225_start11','qualify_music_3172_input_changes_1225.py'),
 (MENU,'Music_3172_header_read_refusal_retry_1225','qualify_music_3172_header_read_retry_1225.py'),
 (SPLIT,'AEC2_card_music_BPL_plan_1225','study_card_music_bpl_1225.py'),
 (SPLIT,'AEC2_card_music_dispatch_transport_1225','audit_card_music_dispatch_transport_1225.py'),
 (SPLIT,'AEC2_card_music_BPL_expanded_routes_1225','check_card_music_bpl_expanded_routes_1225.py'),
 (SPLIT,'AEC2_card_music_busy_catchup_transport_1225','audit_card_music_busy_transport_1225.py'),
 (SPLIT,'AEC2_card_music_title_route_1225','audit_card_music_title_route_1225.py'),
 (SPLIT,'AEC2_card_music_carry_contract_1225','audit_card_music_carry_contract_1225.py'),
 (SPLIT,'EB8C_joined_Start_lives_routes_1225','qualify_joined_lives_music_routes_1225.py'),
 (MUSIC,'Music_Hogan_current_identity_and_latch_1225','audit_hogan_music_identity_1225.py'))


def main(a):
    a.output.mkdir(parents=True,exist_ok=True)
    installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    raw=installed.read_bytes();assert H(raw)==J.PIN
    image,p,journal,grant=J.plan(raw);assert H(image)==CHILD and J.inverse(image)==raw
    frozen_layout=json.loads((ROOT/'docs/qa/music-c108-paired-layout-1225.json').read_bytes())
    assert p['sizes']==frozen_layout['sizes']==dict(BROWSER=95,GAME=153,LOAD=250,ARTHUR=23,SUNNY=80,ORIGINAL=22,GB=33,EXT=464,AUX=24,SPLIT=19,HELPER=119),p['sizes']
    evidence={};sources={};aggregates={}
    for file,key,name in SOURCES:
        if file not in aggregates:aggregates[file]=json.loads((ROOT/file).read_bytes())
        row=aggregates[file][key];source=ROOT/'tools/audit'/name
        assert row['passed']is True and not row.get('Mesen',False)and row.get('ROM_files',0)==0,key
        assert row['source_SHA256']==H(source.read_bytes()),key
        evidence[key]=dict(aggregate=file,subtree_SHA256=H(json.dumps(row,separators=(',',':')).encode()),
            source=source.relative_to(ROOT).as_posix(),source_SHA256=row['source_SHA256'])
        sources[source.relative_to(ROOT).as_posix()]=row['source_SHA256']
    joined=aggregates[SPLIT]['EB8C_joined_Start_lives_routes_1225']
    assert set(joined['rows'])=={'JAY MCCRAY','STEVE HERMANN'}and joined['candidate_SHA256']==CHILD
    for row in joined['rows'].values():
        assert row['passed']and row['original_pending_Main_same_CPU']and row['Load_and_pending_Main_release_exact']
        assert row['native_fields_repaired_after_Load']is False and row['registers_repaired']is False
        assert all(r['all8WRAM']and r['final_state']['OperMode_Task']==3 for r in row['runners'])
    assert aggregates[MUSIC]['Music_C108_paired_speed_public32_1225']['cases']==32
    assert aggregates[SPLIT]['AEC2_card_music_BPL_plan_1225']['public_return_domain']['cases']==49152
    native_path=ROOT/'build/lives-music-joined-native-1225/receipt.json';native=json.loads(native_path.read_bytes())
    follow_path=ROOT/'build/lives-music-native-followup-1225/receipt.json';follow=json.loads(follow_path.read_bytes())
    assert native['candidate_SHA256']==follow['candidate_SHA256']==CHILD
    assert len(native['rows'])==40 and len(native['completed'])==20 and not native.get('failure')
    assert native['source_SHA256']==H((ROOT/'tools/audit/probe_lives_music_joined_1225.py').read_bytes())
    assert follow['passed']and len(follow['rows'])==8 and not follow.get('failure')
    assert follow['source_SHA256']==H((ROOT/'tools/audit/qualify_lives_music_native_followup_1225.py').read_bytes())
    assert {r['group']for r in follow['rows']}=={'boot','three_lives','WWF','sound_menu'}
    for r in follow['rows']:
        assert r['execution']['passed']
        if r['group']=='sound_menu':assert len(r['receipt']['results'])==576 and not any(r['flicker_counters'].values())
    for name in('JAY MCCRAY','STEVE HERMANN'):
        rows=[r for r in native['rows']if r['name']==name and r['kind']=='joined']
        assert {r['delay']for r in rows}=={0,1,2,7,15}
        assert all(r['qm']['music_probe']['input_free_full_frames']==0 and r['qm']['music_probe']['rendered_reads']==0 for r in rows)
    for name,digest in follow['dependencies'].items():assert H((ROOT/'tools/audit'/name).read_bytes())==digest,name
    for module in(J,J.F,J.B):sources[Path(module.__file__).relative_to(ROOT).as_posix()]=H(Path(module.__file__).read_bytes())
    sources[Path(__file__).relative_to(ROOT).as_posix()]=H(Path(__file__).read_bytes())
    for name in('probe_lives_music_joined_1225.py','qualify_lives_music_native_followup_1225.py','probe_card_music_bpl_wwf_native_1225.py',
            'capture_lives_native_1214.py','audit_bgm_navigation_native_1214.py','run_stdout_mesen_1110.py',
            'nightly_patch_guard_v1.py','capture_budget.py','mesen_session_guard_v1.py','install_lives_music_nightly_1225.py'):
        path=ROOT/'tools/audit'/name;sources[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    root108=16+108*8192;lo=root108+0xf32;hi=root108+0x1000
    assert image[root108:lo]==raw[root108:lo]and image[hi:root108+8192]==raw[hi:root108+8192]
    assert image[:16]==raw[:16]and raw[lo:hi]==bytes([255])*206
    source_at=p['parent']['record'][0];assert image[source_at+510:source_at+512]==raw[source_at+510:source_at+512]
    q=dict(qualified=True,installed=False,full_goal_complete=False,parent_SHA256=J.PIN,candidate_SHA256=CHILD,
        setup_history=['Initial qualification assertion used incorrect internal GAME/SUNNY/ORIGINAL size constants. Stopped before sealing/install; corrected to the exact independently frozen layout and actual emitted sizes.'],
        sources=sources,source_gates=evidence,source_SHA256=H(Path(__file__).read_bytes()),
        native_proofs={str(x.relative_to(ROOT)):H(x.read_bytes())for x in(native_path,follow_path)},
        record_spans=[dict(offset=r['offset'],before_hex=r['before'].hex(),after_hex=r['after'].hex(),owner=r['owner'])for r in journal],
        exact_inverse=True,no_new_allocation=True,full_joint_composer_replayed=False,
        allocation_review=dict(C108_file_half_open=[lo,hi],envelope=206,helper_used=119,unused87_reserved=True,
            core_below_CF32_and_raw_D000_up_literal=True,EXT_used=464,EXT_capacity=466,AUX_used=24,AUX_capacity=25,
            SPLIT_used=19,SPLIT_capacity=22,source_packet_bytes=512,last_two_source_bytes_literal=True,original_header_literal=True,
            original_A62_bootstrap_and_D800_literal=True,scope='Existing child and cold-extension envelopes only. No extra ROM/RAM space inferred.'),
        qualification_scope='Root accepts the listed lives-loading/cue changes for this exact child in normal initialized producers after the source/native gates. Source-only grants alone do not authorize installation. No arbitrary corrupt tuples, old savestates, universal phase/DMC/IRQ proof or all-character zero-lag claim. BGM transition portraits and real-hardware Celeste audio remain open user reports.',
        native_scope=dict(paired_cases=20,actors=12,Start_delays=[0,1,2,7,15],actual_runs=48,
            zero_music_input_free_fullframes_Jay_Steve=True,menu_lives_images_exact=True,aligned_initial_audio_packets_exact=True,
            splash_first_visible_frame=5,title_first_ready_frame=427,Mario_natural_lives=3,BGM_samples_per_image=576,
            BGM_scope='Fixed header/footer pixels and visible access during navigation AFTER playback loader settles; avatar-center atomicity and actual cold-start blackout interval are not covered.'),
        known_open_reports=['BGM avatars/blackouts during scrolling or song start; inherited cold loader intentionally disables rendering.',
            'Celeste MMC5 audio noise on NES/EverDriveN8Pro; originalZap&Dash works on same hardware. No music data/host repair in this child.'],
        expected_tradeoff='Jay confirmation-to-lives156→158frames andSteve156→157 atdelay0; pre-card input-freeframes138→121 each. Musicwindow input-free17→0. Character constructors still account for121 pre-card input-freeframes.',
        remaining='Full goal incomplete: remaining constructor stalls, sustained per-character stage drawing costs and broader lives-exit lag still need work.',
        delivery_requirements=['Run before/after same-name patch guards.','Verify exact candidate and actual Downloads-context launches.','No backup, release or patch asset. Tester upload remains deferred by user.'])
    data=(json.dumps(q,indent=2)+'\n').encode();(ROOT/'docs/qa/lives-music-nightly-qualification-1225.json').write_bytes(data)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())if path.exists()else{}
    outer['qualification']=q;temp=path.with_suffix('.tmp');temp.write_text(json.dumps(outer,separators=(',',':'))+'\n');temp.replace(path)
    assert installed.read_bytes()==raw
    print('LIVES_MUSIC_QUALIFIED',CHILD,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
