"""Deliver only the source/native qualified BGM avatar child."""
from pathlib import Path
from hashlib import sha256
from datetime import datetime,timezone
import argparse,base64,json
import compose_bgm_avatar_fix_1225 as Component
import probe_bgm_avatar_current_1225 as Probe
import qualify_bgm_avatar_controls_1225 as Controls
import profile_boot_native_1214 as Boot
import capture_budget as Budget
import nightly_patch_guard_v1 as Guard

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
J=lambda x:H(json.dumps(x,separators=(',',':')).encode())
PROOFS=(
 ('build/music-page-wait-1215/receipt.json','BGM_Mode0_OAM_and_scoped_colors_source_1225','tools/audit/qualify_bgm_cold_oam_and_colors_1225.py'),
 ('build/menu-nmi-copy-publish-1215/receipt.json','BGM_restore_Colors_independent_static_1225','tools/audit/audit_bgm_restore_colors_review_1225.py'),
 ('build/menu-nmi-copy-publish-1215/receipt.json','BGM_restore_return_latch_classification_1225','tools/audit/audit_bgm_return_latch_classification_1225.py'),
 ('build/music-page-wait-1215/receipt.json','BGM_restore_actual_SMC_first_use_1225','tools/audit/qualify_bgm_restore_smc_first_use_1225.py'),
 ('build/music-page-wait-1215/receipt.json','BGM_restore_preenable_to_return_ISR_1225','tools/audit/qualify_bgm_restore_smc_isr_window_1225.py'),
)


def main(a):
    path=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';before=path.read_bytes()
    image,layout=Component.plan(before);assert Component.inverse(image)==before
    receipt=a.output/'receipt.json';outer=json.loads(receipt.read_bytes())
    assert outer['passed']and outer['normal_controls']['passed']and outer['candidate_SHA256']==H(image)
    assert outer['source_SHA256']==H(Path(Probe.__file__).read_bytes())
    assert outer['normal_controls']['source_SHA256']==H(Path(Controls.__file__).read_bytes())
    assert 'delivery'not in outer
    proof=dict(qualified=True,installed=False,full_goal_complete=False,parent_SHA256=H(before),candidate_SHA256=H(image),
        component_source_SHA256=H(Path(Component.__file__).read_bytes()),layout_SHA256=H(Component.LAYOUT.read_bytes()),
        avatar_native_SHA256=J({k:v for k,v in outer.items()if k!='normal_controls'}),
        normal_controls_SHA256=J(outer['normal_controls']),source_proofs=[],record_spans=layout['records'],
        limits=['Cold song loading still blanks the screen; 203 black frames across eight targeted cold starts, including106Sunny.',
            'Celeste hardware audio listening retest remains pending.','Character-constructor loading stalls remain.'])
    for file,key,source in PROOFS:
        value=json.loads((ROOT/file).read_bytes())[key]
        assert value['passed']and value['source_SHA256']==H((ROOT/source).read_bytes()),key
        if 'ISR_window_closed'in value:assert value['ISR_window_closed']
        proof['source_proofs'].append(dict(path=file,key=key,subtree_SHA256=J(value),source=source,source_SHA256=value['source_SHA256']))
    proof_path=ROOT/'docs/qa/bgm-avatar-fix-qualification-1225.json';proof_path.write_text(json.dumps(proof,indent=2)+'\n')
    C=Controls.C;target=C.T.B.SHARED/'candidate.nes';script=C.T.B.SHARED/'controller.lua';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==before
    source_parent=Probe.Previous.inverse(before);text,_=Probe.Observe.controller(image,source_parent,Probe.Observe.HEROES)
    roster=C.T.Q.R.PREV.roster(image)
    q=dict(passed=False,installed=False,parent_SHA256=H(before),candidate_SHA256=H(image),path=str(path),
        source_SHA256=H(Path(__file__).read_bytes()),qualification_SHA256=H(proof_path.read_bytes()),
        backups_created=0,patches_or_releases_created=False,tester_updated=False,tester_upload_deferred_by_user=True,
        patch_guard_before=Guard.check(path),runs={},full_goal_complete=False)
    def save():
        outer['delivery']=q;t=receipt.with_suffix('.tmp');t.write_text(json.dumps(outer,separators=(',',':'))+'\n');t.replace(receipt)
        (ROOT/'docs/qa/bgm-avatar-fix-delivery-1225.json').write_text(json.dumps(q,indent=2)+'\n')
    changed=False;save()
    try:
        with Budget.capture_lease():
            C.T.B.Native.require_free_workspace(ROOT,path,allow_interactive=True)
            assert path.read_bytes()==target.read_bytes()==before and script.read_bytes()==idle
            changed=True;path.write_bytes(image);target.write_bytes(image)
            assert path.read_bytes()==target.read_bytes()==image
            q['patch_guard_after']=Guard.check(path);save()
        cases=(('boot',Boot.controller(image),None),('BGM56',text,outer),
            ('lives_JAY MCCRAY',C.controller(image,roster['JAY MCCRAY'],transition=True,settled=True),outer['normal_controls']['runs']['lives_JAY MCCRAY']),
            ('lives_CELESTE MARIO',C.controller(image,roster['CELESTE MARIO'],transition=True,settled=True),outer['normal_controls']['runs']['lives_CELESTE MARIO']))
        for name,controller,expected in cases:
            assert 'emu.write'not in controller
            script.write_text(controller,encoding='utf-8')
            r=C.T.B.Native.run(script,path,a.output/'capture',H(image),360 if name=='BGM56' else 180,long_no_capture=name=='BGM56')
            observed=dict(receipt=r['receipt'],execution={k:r[k]for k in('passed','ROM_SHA256','script_SHA256','emulator_SHA256','seconds','other_processes_untouched')},
                image_SHA256=[H(base64.b64decode(x['base64']))for x in r['images']],launch_path=str(path),verified=False)
            q['runs'][name]=observed;save();assert r['passed'],(name,r['receipt'].get('reason'))
            if name=='boot':
                assert r['receipt']['boot']['first_visible']==5 and r['receipt']['boot']['title_ready']==427
            else:
                assert r['receipt']==expected['receipt'],name
                if name!='BGM56':assert observed['image_SHA256']==expected['image_SHA256']
            observed['verified']=True;save();print('DOWNLOADS_BGM_AVATAR_VERIFIED',name,flush=True)
        assert path.read_bytes()==target.read_bytes()==image
        q.update(passed=True,installed=True,installed_SHA256=H(path.read_bytes()),final_patch_guard=Guard.check(path),
            verification_scope='Same-name Downloads cold boot,56 full BGM transitions and Jay/Celeste lives-to-stage controls. Native observations match the qualified private image exactly. Cold-song blackouts remain open.')
        save()
    except BaseException as error:
        q['failure']=repr(error)
        if changed:path.write_bytes(before);target.write_bytes(before)
        q['rolled_back']=path.read_bytes()==target.read_bytes()==before;save();raise
    finally:script.write_bytes(idle);q['shared_controller_restored']=script.read_bytes()==idle;save()
    note_path=ROOT/'docs/qa/continuation-current.json';note=json.loads(note_path.read_bytes());assert note['CURRENT_NIGHTLY']['sha256']==Component.PARENT
    note['CURRENT_NIGHTLY'].update(sha256=H(image),parent_sha256=Component.PARENT,path=str(path),
        receipt_path='docs/qa/bgm-avatar-fix-delivery-1225.json',composer='tools/audit/compose_bgm_avatar_fix_1225.py',
        verification=q['verification_scope'],public_tester_matches=False)
    note['current_revision_1225_BGM_avatar']=dict(installed_SHA256=H(image),complete_goal=False,
        delivery='docs/qa/bgm-avatar-fix-delivery-1225.json',
        fixed=['MissinghardwareOAMspritesaftercoldload','CelestewrongportraitcolorafterCF'],remaining=proof['limits'],
        inverse_chain='F149 -> compose_bgm_avatar_fix_1225.inverse ->4D9 -> compose_menu_audio_repairs_1225.inverse ->EB8C',
        stop_new_work_remaining_percent=22,stop_before_remaining_percent=20)
    note_path.write_text(json.dumps(note,indent=2)+'\n')
    shared_path=ROOT/'docs/qa/shared-nightly-current.json';shared=json.loads(shared_path.read_bytes())
    shared['local_delivery_pending_user_upload']=dict(installed_SHA256=H(image),bytes=len(image),path=str(path),
        UTC=datetime.now(timezone.utc).isoformat(),reason='User will update existing tester file later; no Drive action attempted.')
    shared_path.write_text(json.dumps(shared,indent=2)+'\n');print('BGM_AVATAR_NIGHTLY_INSTALLED',H(image),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
