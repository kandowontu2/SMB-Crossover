"""Bind the final512B music child to sealed source and fresh native evidence.

This qualifier creates a reversible journal and receipts only. It never runs
Mesen, installs a ROM, publishes an asset or promotes a partial source gate.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import component_music_shared_fetch_1221 as C
import compose_music_shared_fetch_1221 as Source
import music_source_pin_1221 as Pin

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
STAGES=('finite','recipe','runtime','token','admission',
        'start-BURNS','start-MINI','start-JAY','start-STEVE')
NAMES=('MARIO','SUNNY','BURNS','MINI MARIO','GRANT','SYPHA','ALUCARD',
       'CELESTE MARIO','ARTHUR','GETSU FUMA','SHINOBI','JAY MCCRAY',
       'STEVE HERMANN','MR GIMMICK','SONIC','SUPER SONIC','GB PIT')
BGM_KEYS=('chrome_changed_frames','render_disabled_endframes','visible_render_disable_writes',
          'visible_render_enable_writes','visible_PPU_writes','visible_PPU_reads')
QUALIFICATION='music-shared-fetch-nightly-qualification-1221.json'


def run(out,baseline_path,native_path,bgm_path):
    installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    raw=installed.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert H(image)==C.CHILD and C.inverse(image,raw)==raw
    at,old,new=C.record(raw)
    assert len(raw)==len(image)==2097168 and at==1048592+493*1024+512
    assert len(old)==len(new)==512 and raw[at:at+512]==old and image[at:at+512]==new
    assert raw[:at]==image[:at] and raw[at+512:]==image[at+512:]
    record=dict(offset=at,before_hex=old.hex(),after_hex=new.hex())
    proofs={};sources={}
    def read(name,generated=None):
        path=ROOT/'docs/qa'/name
        blob=(generated if generated.is_absolute() else ROOT/generated).read_bytes() if generated else path.read_bytes()
        result=json.loads(blob)
        proofs[path.relative_to(ROOT).as_posix()]=H(blob)
        return result,blob,path
    proof,proof_blob,_=read('music-shared-fetch-qualification-1221.json')
    assert proof['qualified'] is True and proof['gate_schema_version']==1
    assert set(proof['required_stages'])==set(STAGES) and set(proof['stages'])==set(STAGES)
    assert all(proof['stages'][key]['passed'] is True for key in STAGES)
    assert (proof['parent_SHA256'],proof['candidate_SHA256'])==(C.PARENT,C.CHILD)
    assert proof['composer_SHA256']==H(Path(Source.__file__).read_bytes())
    assert proof['qualifier_SHA256']==H((ROOT/'tools/audit/qualify_music_shared_fetch_1221.py').read_bytes())
    seal=proof['source_seal'];assert seal['source_record']==record
    assert proof['stages']['recipe']['source_record']==record
    assert seal['sources'] and 'tools/audit/music_source_pin_1221.py' not in seal['sources']
    for name,digest in seal['sources'].items():
        path=(ROOT/name).resolve();assert path.is_relative_to(ROOT) and path.suffix=='.py'
        assert H(path.read_bytes())==digest,name
        sources[name]=digest
    context_hash=H((ROOT/'tools/audit/qualify_music_shared_fetch_context_1221.py').read_bytes())
    admission_hash=H((ROOT/'tools/audit/qualify_music_shared_fetch_admission_1221.py').read_bytes())
    for key in STAGES[3:]:
        assert proof['stages'][key]['observed_qualifier_SHA256']==(admission_hash if key=='admission' else context_hash),key
    stages=proof['stages']
    assert stages['finite']['cases']==589824 and stages['token']['cases']==18432
    assert stages['recipe']['foreign_packet_rejections']==1024
    assert stages['recipe']['source_packet512_exact_inverse'] and stages['recipe']['all_outside_packet_literal']
    assert len(stages['runtime']['rows'])==32
    assert {(q['target'],q['warm'])for q in stages['runtime']['rows']}=={(t,w)for t in range(16)for w in(False,True)}
    assert stages['runtime']['full_AXYP_SP_native_all8RAM_logicalSMC_PPU_CHR_IO_exact']
    assert len(stages['admission']['rows'])==12
    assert all(q['refusal_noPPUreads'] and q['complete_retry_exact']for q in stages['admission']['rows'])
    for key in STAGES[5:]:
        q=stages[key];assert q['reached_private_heads']>0 and q['enabled_normal_NMIs']>0 and q['minimum_SP']>0x7a
        assert q['counts']['masked_IRQ']==q['counts']['hardware_NMI_masked']==q['reached_private_heads']
    baseline,b0,p0=read('music-shared-fetch-baseline-1221.json',baseline_path)
    native,b1,p1=read('music-shared-fetch-native-1221.json',native_path)
    bgm,b2,p2=read('music-shared-fetch-bgm-1221.json',bgm_path)
    controls_hash=H((ROOT/'tools/audit/probe_lives_shared_controls_1221.py').read_bytes())
    selector_hash=H((ROOT/'tools/audit/probe_selected_lives_1221.py').read_bytes())
    for q,parent,child in((baseline,C.PARENT,C.PARENT),(native,C.PARENT,C.CHILD)):
        assert q['passed'] is True and q['parent_SHA256']==parent and q['candidate_SHA256']==child
        assert q['source_SHA256']==controls_hash and q['selector_source_SHA256']==selector_hash
        assert q['PNG_files_retained']==0 and q['script_RAM_writes'] is False
        assert set(q['controls'])==set(NAMES)
        for name,c in q['controls'].items():
            assert c['passed'] is True and c['display']['passed'] is True and c['script_RAM_writes']==0,name
            assert len(c['image_hashes'])==2 and len(c['stage_Main_costs'])>=16,name
    assert native['baseline_SHA256']==C.PARENT
    display_fields=('image_hashes','menu_name_tiles','stage_top_name_row','lives_to_stage_frames')
    for name,c in native['controls'].items():
        assert c['baseline_display_exact'] is True
        assert all(c[k]==baseline['controls'][name][k]for k in display_fields),name
    assert bgm['passed'] is True and (bgm['parent_SHA256'],bgm['candidate_SHA256'])==(C.PARENT,C.CHILD)
    assert bgm['samples']==576 and set(bgm['counters'])==set(BGM_KEYS) and not any(bgm['counters'].values())
    assert bgm['source_SHA256']==H((ROOT/'tools/audit/probe_shared_chr_bgm_1221.py').read_bytes())
    assert bgm['component_SHA256']==H(Path(C.__file__).read_bytes()) and bgm['installed_unchanged'] is True
    assert bgm['PNG_files_retained']==0 and len(bgm['receipt']['results'])==576
    parent,_,_=read('cf-elias-nightly-qualification-1221.json')
    assert parent['qualified'] is True and parent['image_SHA256']==C.PARENT
    operational=(Path(__file__),ROOT/'tools/audit/install_music_shared_fetch_nightly_1221.py',Path(C.__file__),
        Path(Pin.__file__),ROOT/'tools/audit/probe_selected_lives_1221.py',
        ROOT/'tools/audit/probe_lives_shared_controls_1221.py',ROOT/'tools/audit/probe_shared_chr_bgm_1221.py',
        ROOT/'tools/audit/audit_bgm_navigation_native_1214.py',ROOT/'tools/audit/run_sound_menu_current_1130.py',
        ROOT/'tools/audit/music_test_regression_native_v1.lua',ROOT/'tools/audit/trace_gb_audio_1214.py',
        ROOT/'tools/audit/install_shared_chr_nightly_1221.py',ROOT/'tools/audit/capture_lives_native_1214.py',
        ROOT/'tools/audit/probe_jay_stage_control_1215.py',ROOT/'tools/audit/profile_boot_native_1214.py',
        ROOT/'tools/audit/nightly_patch_guard_v1.py',ROOT/'tools/audit/capture_budget.py',
        ROOT/'tools/audit/qualify_cf_history_cursor_1215.py')
    for path in operational:sources[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    result=dict(qualified=True,installed=False,full_goal_complete=False,
        parent_SHA256=C.PARENT,image_SHA256=C.CHILD,
        sources=[dict(path=name,SHA256=digest)for name,digest in sorted(sources.items())],proofs=proofs,
        operational_helpers=[path.relative_to(ROOT).as_posix()for path in operational],
        compiled_NES_dependencies='Only the broad source_seal.sources; Pin and delivery/probe tools are operational dependencies.',
        restore_spans=[dict(file_start=at,before_hex=old.hex(),after_hex=new.hex())],
        exact_inverse=True,source_packet_bytes=512,changed_bytes=sum(a!=b for a,b in zip(old,new)),
        all_other_bytes_literal=True,PRG_header_full_bootstrap_readbacks_and_music_archive_literal=True,
        verification=dict(source_required_stages=list(STAGES),finite_cases=589824,token_cases=18432,
            constructor_pairs=32,admission_retries=12,actual_Start_boundaries=4,
            fresh_native_controls=list(NAMES),BGM_navigation_samples=576,
            native_card_frames={name:dict(before=baseline['controls'][name]['qm']['confirm_to_lives_frames'],
                                        after=native['controls'][name]['qm']['confirm_to_lives_frames'])for name in NAMES}),
        inherited_scope='Parent8474 UI, prior505-menu checks, boot code and all other bytes retain their original proof hashes. Fresh17-character and576-BGM evidence is bound to this child; no new505/101-roster or full-tune claim.',
        delivery_pending='Actual same-name Downloads cold boot and Mini/Burns/Grant/Celeste/Jay/Steve/GBPit controls against the tested child.',
        limitations='Generic OldDecode has no payload-readback failure API: source failure scope is existing header/version refusal and clean retry. Full eager bootstrap/readback remains literal. Cooperative/DMA/staging experiments excluded; overall loading/exit/stage lag and full1-1 completion remain open.')
    assert Pin.reverse(image,result)==raw
    # Publish evidence only after every predicate succeeds.
    for blob,path in((b0,p0),(b1,p1),(b2,p2)):path.write_bytes(blob)
    out.mkdir(parents=True,exist_ok=True);blob=(json.dumps(result,indent=2)+'\n').encode()
    (out/'receipt.json').write_bytes(blob);(ROOT/'docs/qa'/QUALIFICATION).write_bytes(blob)
    assert Pin.normalize(image)==Pin.normalize(raw) and installed.read_bytes()==raw
    print('MUSIC_SHARED_FETCH_NIGHTLY_QUALIFIED',C.CHILD,result['changed_bytes'],len(sources),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--baseline',type=Path,default=Path('build/music-shared-fetch-baseline-1221/receipt.json'))
    p.add_argument('--native',type=Path,default=Path('build/music-shared-fetch-native-1221/receipt.json'))
    p.add_argument('--bgm',type=Path,default=Path('build/music-shared-fetch-bgm-1221/receipt.json'))
    a=p.parse_args();run(a.output,a.baseline,a.native,a.bgm)
