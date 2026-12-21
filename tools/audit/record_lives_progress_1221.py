"""Preserve current bounded lives work without publishing a private ROM."""
from pathlib import Path
from hashlib import sha256
import argparse,json

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PIN='a1464b5bae60663f3bf586fcfa0691d82fd3ecd8f875912a82cfcf556789e8f1'
CURRENT='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
DELIVERY='music-pair-copy-nightly-delivery-1221.json'
NAMES=('jay-bg11-fifo-1215','jay-kernel-space-1215','jay-mount-marker4-1215',
    'jay-repaired-isr-1215','jay-repaired-faults-1215','jay-quota-native-1215',
    'steve-quota-native-1215','steve-bg11-native-1215','steve-stage-installed-1215',
    'jay-full-menu-1215','jay-menu-fast-alex-1215','jay-alex-menu-installed-1215',
    'menu-header-pixels-1215','jay-stage-calls-1215',
    'jay-deadline-alex-1215','jay-deadline-full-menu-1215',
    'jay-deadline-lives-1215','steve-deadline-lives-1215',
    'lives-shared-installed-1221','shared-chr-menu-1221')


def run(out):
    installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    assert H(installed.read_bytes())==CURRENT
    docs=ROOT/'docs/qa';proofs={}
    for name in NAMES:
        generated=ROOT/'build'/name/'receipt.json';retained=docs/(name+'.json')
        if not generated.exists()and not retained.exists():continue
        data=(generated if generated.exists()else retained).read_bytes();q=json.loads(data)
        if q.get('parent_SHA256')and name!='jay-kernel-space-1215':assert q['parent_SHA256']==PIN
        retained.write_bytes(data)
        proofs[name]=dict(path=retained.relative_to(ROOT).as_posix(),SHA256=H(data),
            observed_passed=q.get('passed'),observed_candidate_SHA256=q.get('candidate_SHA256'),
            observed_parent_SHA256=q.get('parent_SHA256'),
            scope='Exact retained receipt; false or missing passed is not promoted to success.')
    mount=json.loads((docs/'jay-mount-marker4-1215.json').read_bytes())['mount_marker4_qualification']
    assert mount['complete']and mount['all_four_constructors']and mount['all_six_mount_fault_retries']
    assert mount['source_SHA256']==H((ROOT/'tools/audit/qualify_jay_mount_marker4_1215.py').read_bytes())
    repaired=json.loads((docs/'jay-repaired-faults-1215.json').read_bytes())
    isr=json.loads((docs/'jay-repaired-isr-1215.json').read_bytes())
    assert repaired['passed']and len(repaired['rows'])==16 and isr['passed']
    assert repaired['candidate_SHA256']==isr['candidate_SHA256']==mount['candidate_SHA256']
    delivery=json.loads((docs/DELIVERY).read_bytes())
    assert delivery['passed']and delivery['installed_SHA256']==CURRENT
    public_data=(ROOT/'build/shared-nightly-download-1212/receipt.json').read_bytes()
    public=json.loads(public_data);assert public['installed_SHA256']==CURRENT
    (docs/'shared-nightly-current.json').write_bytes(public_data)
    result=dict(goal_complete=False,installable=False,private_research=True,ROM_files=0,usage_stop_remaining_percent=20,usage_stop_new_work_remaining_percent=22,
        research_parent_SHA256=PIN,installed_current_SHA256=CURRENT,
        public_tester_SHA256=public['response_SHA256'],public_tester_matches_installed=public['passed'],
        public_upload_blocker='Google Drive connector403 insufficientFilePermissions; browser access unavailable. User will update tester file later.'if not public['passed']else None,
        latest_delivery='docs/qa/'+DELIVERY,
        source_SHA256=H(Path(__file__).read_bytes()),proofs=proofs,
        marker4_source=dict(candidate_SHA256=mount['candidate_SHA256'],complete_constructors=4,
            safe_mount_fault_retries=6,decoded_output_fault_retries=16,
            ISR_reached_cuts=sum(r['reached_heads']for r in isr['rows']),
            public_failure_ABI_passed=isr['public_failure_ABI']['passed'],
            extended_failure_terminal=repaired.get('extended_failure_terminal',{}).get('passed',False),
            full_interrupt_closure=False),
        remaining=[
            'Downloads AEC2 delivered after fresh 17 controls, 576 zero-flicker BGM inputs and actual Downloads boot plus seven repetitions. Grant37 to36, Sypha35 to34, Getsu38 to37 and SuperSonic54 to53 versus retained EB native baseline. Other13 retain timing. E55 Karnov data fix stays literal. Other inherited checks retain their original SHAs and scope. Public tester update remains manual.',
            'Private quota92 Jay/Steve comparison on47af passes377 input-responsive loading frames, exact ready portraits/stable text. Stage10/23 and11/23 misses remain.',
            'Private cooperative loading still adds 262 total frames for both actors versus 47af; keep private. C16 saves 193024 CPU cycles per actor but not 377 Pump calls. Quota 95/96 controls retain 549 Main updates without wall-time gain. The 8-byte C116 guard compaction is source-qualified as space funding only; tail/DMA/native timing remain unfinished, and the compaction itself costs up to 7 cycles.',
            'Initial music and actor-mount pauses remain27/26 missed input frames in private controls; per-bank in-place music staging/prefetch data passes but its controller is not mounted.',
            'Stage idle misses10/23 Jay and11/23 Steve also occur in installedA146; no zero-lag or completed goal claim.',
            'Other roster constructors/exit spikes need continued work after shared paths qualify.'
        ])
    private_path=docs/'lives-next-native-1221.json'
    if private_path.exists():
        private_blob=private_path.read_bytes();private=json.loads(private_blob)
        assert private['passed']and len(private['controls'])==12
        ancestor_delivery=json.loads((docs/'lives-next-delivery-1221.json').read_bytes())
        delivered=ancestor_delivery['passed']and ancestor_delivery['installed_SHA256']==private['candidate_SHA256']
        bundle=dict(candidate_SHA256=private['candidate_SHA256'],delivered_to_Downloads=delivered,
            exact_current_bytes=private['candidate_SHA256']==CURRENT,
            native_controls=12,native_receipt_SHA256=H(private_blob),
            remaining='Overall constructor/exit and stage-idle lag remains open.'if delivered else'Root final qualification and actual Downloads verification.')
        for name in('lives-next-bgm-1221','lives-next-menu-1221'):
            generated=ROOT/'build'/name/'receipt.json';retained=docs/(name+'.json')
            if generated.exists():retained.write_bytes(generated.read_bytes())
            if retained.exists():
                data=retained.read_bytes();q=json.loads(data)
                assert q['passed']and q['candidate_SHA256']==private['candidate_SHA256']
                bundle[name]=dict(passed=True,SHA256=H(data),samples=q.get('samples',q.get('expected_samples')))
        result['latest_bundle_validation']=bundle
    quota_path=docs/'jay-quota92-current-native-1221.json'
    if quota_path.exists():
        data=quota_path.read_bytes();quota=json.loads(data)
        assert quota['passed']
        result['private_quota92_native']=dict(path=str(quota_path.relative_to(ROOT)),SHA256=H(data),
            loading_frames=377,extra_wait_frames=262,loading_and_card_input_misses=0,
            correct_ready_portraits_and_stable_text=True,delivered=False,
            scope='Two fresh current47af starts; stage misses10/23 and11/23 unchanged. Generic early-photo observer superseded by real ready-state capture.')
    for name in('music-wait-retirement-1215','music-eager-boot-funding-1215','music-wait-gate-1215','music-wait-audio-1215','jay-typed-nmi-bridge-v4-1215'):
        p=docs/(name+'.json');result['proofs'][name]=dict(path=p.relative_to(ROOT).as_posix(),SHA256=H(p.read_bytes()),scope='Component source proof; no final composition/native claim.')
    for name,scope in(
        ('music-shared-fetch-qualification-1221','Sealed source-only gates; actual delivery is separately recorded.'),
        ('music-shared-fetch-nightly-qualification-1221','Final exact512B source/native qualification and inverse journal.'),
        ('music-shared-fetch-nightly-delivery-1221','Actual Downloads boot and seven launch comparisons.'),
        ('music-shared-fetch-native-1221','Seventeen fresh child controls compared with8474 baseline.'),
        ('music-shared-fetch-bgm-1221','576 stopped/playing navigation inputs; six zero flicker counters.'),
        ('music-literal-inline-qualification-1221','Eight sealed source gates; all21 compiled source dependencies frozen.'),
        ('music-literal-inline-context-1221','Twelve physical-RAM refusals/retries and four new actual Start contexts.'),
        ('music-literal-inline-nightly-qualification-1221','Final exact512B source/native qualification and inverse journal.'),
        ('music-literal-inline-nightly-delivery-1221','Actual Downloads boot and seven exact tested-child launch comparisons.'),
        ('music-literal-inline-native-1221','Seventeen fresh4e79 controls against retained0fbd baseline.'),
        ('music-literal-inline-bgm-1221','576 stopped/playing4e79 inputs; six zero flicker counters.'),
        ('music-literal-batch-qualification-1221','Eight sealed source gates including112064 literal and589824 raw-fetch cases.'),
        ('music-literal-batch-nightly-qualification-1221','Final EB source/native qualification and exact512B inverse.'),
        ('music-literal-batch-nightly-delivery-1221','Actual Downloads EB boot and seven controls.'),
        ('music-literal-batch-native-1221','Seventeen fresh EB controls against retained4e79 baseline.'),
        ('music-literal-batch-bgm-1221','576 stopped/playing EB inputs; six zero flicker counters.'),
        ('music-pair-copy-funded-positive-1221','Private EB child 3da9e942: 32 positive cold/warm comparisons and ten selector/dead-X traces. Saves 1546..5145 cycles on affected cold loads; no source seal, native frame reduction or delivery claim.'),
        ('music-pair-copy-context-1221','Private EB child: 12 physical-RAM refusal/retries and four genuine Starts. Extra selector byte retired before NMI reenable; no native/delivery claim.'),
        ('music-pair-copy-runtime-1221','Private EB child: runtime32, 3281 masked private-head contexts and exact512 recipe with1024 foreign-preimage rejections. Exact E55 rebase inverse is in memory only; no native/delivery claim.'),
        ('music-pair-copy-leaf-1221','122880 explicitly factored Copy comparisons; genuine Advance/Next joins, ordered semantic source reads/output writes, live stack. Flat source model, no DMC timing claim. Ten selector routes remain scoped to actual witnesses.'),
        ('music-pair-copy-qualification-1221','Eight sealed source gates and34 frozen dependencies; EB model3da9 and exact local E55-to-AEC2 rebase retain distinct provenance.'),
        ('music-pair-copy-native-1221','Seventeen fresh E55-to-AEC2 launches compare exactly to retained EB displays. Four one-frame gains. Prior wrong-default-roster observer failure is retained, not promoted.'),
        ('music-pair-copy-bgm-1221','576 fresh AEC2 stopped/playing inputs, all six flicker counters zero.'),
        ('music-pair-copy-nightly-qualification-1221','Final exact512B source/native qualification and E55-to-AEC2 inverse journal.'),
        ('music-pair-copy-nightly-delivery-1221','Actual same-name Downloads boot and seven launch repetitions exactly match tested AEC2; all patch guards pass.'),
        ('karnov-header-hint-source-1221','Data-only address move and two existing cache-cookie updates.'),
        ('karnov-header-hint-native-1221','Before/after exact pixels outsidetwo hint rectangles; canonicalname andphysicalRAM2/3 checks.'),
        ('karnov-header-hint-nightly-qualification-1221','Final three-data-span qualification and exactinverse.'),
        ('karnov-header-hint-nightly-delivery-1221','Actual Downloads boot and exact three-picture Karnov repetition.'),
        ('roster-lives-costs-1221','All 101 native executions on 4e79; 100 original name checks passed. Karnov follow-up is separately bound to E55A. Inclusive Main/NMI costs overlap; no later-build performance or full 1-1 claim.'),
        ('jay-c116-shared-pointer-positive-1221','Private initial8B space-funding comparison only; no DMA or standalone lag win.'),
        ('jay-c116-shared-pointer-source-1221','Private 8-byte space funding: 527360 finite cases, five whole normal NMIs, 282 callbacks and 14018 state/head source interrupt cuts. Both observed wrappers retained; no native/DMC, DMA/tail or lag-win claim.'),
        ('jay-c16-dma-status-1221','Private source research and proved-space blocker; no new native C16 claim.'),
        ('stage-exclusive-native-1221','Passive four-character attribution on8474; retained at original SHA.')):
        p=docs/(name+'.json')
        if p.exists():result['proofs'][name]=dict(path=p.relative_to(ROOT).as_posix(),SHA256=H(p.read_bytes()),scope=scope)
    out.mkdir(parents=True,exist_ok=True);data=(json.dumps(result,indent=2)+'\n').encode()
    (out/'current.json').write_bytes(data)
    (docs/'lives-progress-1221.json').write_bytes(data)
    note=docs/'continuation-current.json';history=json.loads(note.read_bytes())
    history['current_revision_1215']['current_lives_work_1221']=dict(path='docs/qa/lives-progress-1221.json',SHA256=H(data),
        installed_current=CURRENT,research_parent=PIN,public_tester_SHA256=public['response_SHA256'],
        public_matches_installed=public['passed'],goal_complete=False,
        next='Reduce cooperative walltime and initial music/mount pauses, then remaining constructors/exits. Update same tester file when Drive edit access is restored.')
    history['CURRENT_NIGHTLY']=dict(sha256=CURRENT,parent_sha256=delivery['parent_SHA256'],research_parent_sha256=PIN,path=str(installed),
        receipt_path='docs/qa/'+DELIVERY,
        composer='tools/audit/component_music_pair_copy_funded_1221.py',
        verification=delivery['verification_scope'],public_tester_matches=public['passed'])
    history['current_revision_1215']['delivery']='Downloads AEC2 verified with actual boot+7 repetitions after fresh17 controls and576 zero-flicker BGM inputs. Exact512B paired-copy change saves1546..5145 cycles; Grant/Sypha/Getsu/SuperSonic each reach card one frame earlier. E55 Karnov fix retained. Source modelEB-to3da9 and retained EB baseline keep original identities. PublicDrive stillA146; manualupdate. No backup/release/patch.'
    history['current_revision_1215']['priority']='Continue lives loading/exit lag work; sprite/name and splash fixes remain delivered. Stop newwork at22% remaining, save/push and fullystop before20% remaining.'
    history['current_revision_1215']['remaining']=result['remaining']
    history['current_revision_1215']['active_helpers_current']={
        'mount_fault_fix':'Full101 constructor census completed; exports compact summary with separate Karnov followup. Private C16/DMA held.',
        'failure_lifecycle':'C116 source funding and122880 paired-copy component comparisons completed/frozen. No active process. Private C16/DMA remains held.',
        'music_wait':'Paired-copy source gates, seal and delivery helpers completed/frozen. Root delivered AEC2; no active process.'}
    note.write_text(json.dumps(history,indent=2)+'\n')
    assert H(installed.read_bytes())==CURRENT
    print('LIVES_PROGRESS_SAVED',CURRENT,len(proofs),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
