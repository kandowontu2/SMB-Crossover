"""Seal the tested local repairs and verify their actual Downloads launch."""
from pathlib import Path
from hashlib import sha256
from datetime import datetime,timezone
import argparse,base64,json
import compose_menu_audio_repairs_1225 as Component
import qualify_menu_audio_native_1225 as Test
import capture_budget as Budget
import nightly_patch_guard_v1 as Guard

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
J=lambda x:H(json.dumps(x,separators=(',',':')).encode())
SOURCES=(
 ('build/music-page-wait-1215/receipt.json','Options_BGM_1332_mixed_C_first_use_1225','tools/audit/audit_options_bgm_carry_first_use_1225.py'),
 ('build/menu-nmi-copy-publish-1215/receipt.json','DK_roster_spacing_CPU_v3_1225','tools/audit/qualify_dk_roster_spacing_1225.py'),
 ('build/split-isr-1215/receipt.json','EB8C_Celeste_DMC_entry_CPU_1225','tools/audit/qualify_celeste_dmc_entry_1225.py'),
 ('build/split-isr-1215/receipt.json','EB8C_Celeste_conditional_4015_race_1225','tools/audit/audit_celeste_conditional_4015_1225.py'),
 ('build/split-isr-1215/receipt.json','EB8C_Celeste_observed_native_phase_1225','tools/audit/qualify_celeste_native_phase_1225.py'),
)


def main(a):
    path=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    before=path.read_bytes();image,layout=Component.plan(before)
    assert Component.inverse(image)==before
    receipt=a.output/'receipt.json';outer=json.loads(receipt.read_bytes());native=outer['native_joined']
    assert native['passed']and native['candidate_SHA256']==H(image)and native['parent_SHA256']==H(before)
    assert native['source_SHA256']==H(Path(Test.__file__).read_bytes())
    assert set(native['runs'])=={'boot','Options_Down8','DK_visit_leave_revisit','Celeste_BGM512','lives_MARIO','lives_DONKEY KONG','lives_CELESTE MARIO'}
    for r in native['runs'].values():assert r['execution']['passed']and r['script_write_API_absent']
    proof=dict(qualified=True,installed=False,full_goal_complete=False,parent_SHA256=H(before),candidate_SHA256=H(image),
        layout_SHA256=H(Component.LAYOUT.read_bytes()),component_source_SHA256=H(Path(Component.__file__).read_bytes()),
        native_subtree_SHA256=J(native),native_scope=native['scope'],source_proofs=[],record_spans=layout['records'],
        limits=['NES/N8Pro listening test remains required.','BGM cold-load blackouts and avatar/OAM/palette repair remain separate work.',
            'Character constructor stalls remain; this does not complete the lives-screen lag goal.'])
    for file,key,source in SOURCES:
        value=json.loads((ROOT/file).read_bytes())[key]
        assert value['passed']and value['source_SHA256']==H((ROOT/source).read_bytes())
        proof['source_proofs'].append(dict(path=file,key=key,subtree_SHA256=J(value),source=source,source_SHA256=value['source_SHA256']))
    proof_path=ROOT/'docs/qa/menu-audio-repairs-qualification-1225.json'
    proof_path.write_text(json.dumps(proof,indent=2)+'\n')
    C=Test.C;target=C.T.B.SHARED/'candidate.nes';script=C.T.B.SHARED/'controller.lua';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==before
    q=dict(passed=False,installed=False,full_goal_complete=False,parent_SHA256=H(before),candidate_SHA256=H(image),
        path=str(path),qualification_SHA256=H(proof_path.read_bytes()),source_SHA256=H(Path(__file__).read_bytes()),
        backups_created=0,patches_or_releases_created=False,tester_updated=False,tester_upload_deferred_by_user=True,
        patch_guard_before=Guard.check(path),runs={},script_RAM_writes=False)
    assert 'delivery'not in outer
    def save():
        outer['delivery']=q;t=receipt.with_suffix('.tmp')
        t.write_text(json.dumps(outer,separators=(',',':'))+'\n');t.replace(receipt)
        (ROOT/'docs/qa/menu-audio-repairs-delivery-1225.json').write_text(json.dumps(q,indent=2)+'\n')
    changed=False;save()
    try:
        with Budget.capture_lease():
            C.T.B.Native.require_free_workspace(ROOT,path,allow_interactive=True)
            assert path.read_bytes()==target.read_bytes()==before and script.read_bytes()==idle
            changed=True;path.write_bytes(image);target.write_bytes(image)
            assert path.read_bytes()==target.read_bytes()==image
            q['patch_guard_after']=Guard.check(path);save()
        roster=C.T.Q.R.PREV.roster(image)
        cases=(('boot',Test.Boot.controller(image)),('Options_Down8',Test.Options.controller(image)),
            ('DK_visit_leave_revisit',Test.DK.controller(image,roster['DONKEY KONG'])),
            ('lives_CELESTE MARIO',C.controller(image,roster['CELESTE MARIO'],transition=True,settled=True)))
        for name,text in cases:
            assert 'emu.write'not in text
            script.write_text(text,encoding='utf-8')
            r=C.T.B.Native.run(script,path,a.output/'capture',H(image),180)
            old=native['runs'][name]
            observed=dict(receipt=r['receipt'],execution={k:r[k]for k in('passed','ROM_SHA256','script_SHA256','emulator_SHA256','seconds','other_processes_untouched')},
                image_SHA256=[H(base64.b64decode(x['base64']))for x in r['images']],launch_path=str(path),verified=False)
            q['runs'][name]=observed;save()
            assert r['passed']and observed['image_SHA256']==old['image_SHA256'],name
            # Launch filename changes only ROM metadata. All native game and
            # observer fields must remain identical to the tested candidate.
            assert r['receipt']==old['receipt'],name
            observed['verified']=True;save();print('DOWNLOADS_MENU_AUDIO_VERIFIED',name,flush=True)
        assert path.read_bytes()==target.read_bytes()==image
        q.update(passed=True,installed=True,installed_SHA256=H(path.read_bytes()),final_patch_guard=Guard.check(path),
            verification_scope='Same-name Downloads cold boot, Options Down8, DK visit/leave/revisit and Celeste lives-to-stage exactly match the tested composed image. Celeste512-frame playback is qualified on the identical candidate bytes; hardware listening remains pending.')
        save()
    except BaseException as error:
        q['failure']=repr(error)
        if changed:path.write_bytes(before);target.write_bytes(before)
        q['rolled_back']=path.read_bytes()==target.read_bytes()==before;save();raise
    finally:
        script.write_bytes(idle);q['shared_controller_restored']=script.read_bytes()==idle;save()
    note_path=ROOT/'docs/qa/continuation-current.json';note=json.loads(note_path.read_bytes())
    assert note['CURRENT_NIGHTLY']['sha256']==Component.PIN
    note['CURRENT_NIGHTLY'].update(sha256=H(image),parent_sha256=Component.PIN,path=str(path),
        receipt_path='docs/qa/menu-audio-repairs-delivery-1225.json',composer='tools/audit/compose_menu_audio_repairs_1225.py',
        verification=q['verification_scope'],public_tester_matches=False)
    note['current_revision_1225_menu_audio']=dict(installed_SHA256=H(image),complete_goal=False,
        delivery='docs/qa/menu-audio-repairs-delivery-1225.json',
        fixes=['DK bottom-row arrows no longer erase portraits.','Options Dpad movement queues only20bytes and stays insidevblank.',
            'MixedA+Dpad BGM inputs no longer cold-load the wrong prior identity.','Celeste wholeaudioentry avoids vanilla postPlay DAC reset and duplicateclock.'],
        remaining=proof['limits'],stop_new_work_remaining_percent=22,stop_before_remaining_percent=20)
    note_path.write_text(json.dumps(note,indent=2)+'\n')
    shared_path=ROOT/'docs/qa/shared-nightly-current.json';shared=json.loads(shared_path.read_bytes())
    shared['local_delivery_pending_user_upload']=dict(installed_SHA256=H(image),bytes=len(image),path=str(path),
        UTC=datetime.now(timezone.utc).isoformat(),reason='User will update existing tester file later; no Drive action attempted.')
    shared_path.write_text(json.dumps(shared,indent=2)+'\n')
    print('MENU_AUDIO_NIGHTLY_INSTALLED',H(image),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
