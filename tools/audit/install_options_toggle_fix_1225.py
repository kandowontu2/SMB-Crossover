"""Qualified29-byte Options redraw, delivered without backups or patches."""
from pathlib import Path
from hashlib import sha256
from datetime import datetime,timezone
import argparse,json
import compose_options_changed_row_cursor_1225 as Component
import probe_options_toggle_native_1225 as Probe
import compose_bgm_avatar_fix_1225 as BGM
import probe_bgm_avatar_lifecycle_1225 as Avatar
import profile_boot_native_1214 as Boot
import capture_budget as Budget
import nightly_patch_guard_v1 as Guard

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
J=lambda x:H(json.dumps(x,separators=(',',':')).encode())
KEY='Options_changed_row_cursor_actual_qualification_1225'


def main(a):
    path=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';before=path.read_bytes();assert H(before)==Probe.PARENT
    assert H(Path(Component.__file__).read_bytes())=='c53ddf64816cfef15f953429a56dcf9684a8a62c8e8e0579f41624d243547668'
    image=Component.compose(before);assert Component.inverse(image)==before
    assert H(image)=='d8c642cfda285525b9064b3169c8c9e83001781167de67aa84c60cdd27504e09'
    receipt=a.output/'receipt.json';outer=json.loads(receipt.read_bytes());assert outer['passed']and outer['candidate_SHA256']==H(image)
    assert outer['source_SHA256']==H(Path(Probe.__file__).read_bytes())and 'delivery'not in outer
    source=json.loads((ROOT/'build/split-isr-1215/receipt.json').read_bytes())[KEY]
    assert source['passed']and source['source_SHA256']==H((ROOT/'tools/audit/qualify_options_changed_row_cursor_1225.py').read_bytes())
    proof=dict(qualified=True,installed=False,full_goal_complete=False,parent_SHA256=H(before),candidate_SHA256=H(image),
        composer_source_SHA256=H(Path(Component.__file__).read_bytes()),source_key=KEY,source_subtree_SHA256=J(source),
        source_SHA256=source['source_SHA256'],native_subtree_SHA256=J(outer),
        scope='29Bchangedrow+cursor toggles and20Bnavigation. Source16384inputhandoffs,actualMain/NMI/IRQ; native12toggles+8moves, allrender-enablewithinvblank.',
        rejected_25B_proposal_not_composed=True,limits=['BGMcoldblackoutsremain.','Characterconstructorstallsremain.','CelesteN8Prolisteningretestpending.'])
    proof_path=ROOT/'docs/qa/options-toggle-fix-qualification-1225.json';proof_path.write_text(json.dumps(proof,indent=2)+'\n')
    C=Probe.B.C;target=C.T.B.SHARED/'candidate.nes';script=C.T.B.SHARED/'controller.lua';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==before
    old=BGM.Previous.inverse(BGM.inverse(before));avatar_text,_=Avatar.controller(image,old,(61,66))
    q=dict(passed=False,installed=False,parent_SHA256=H(before),candidate_SHA256=H(image),path=str(path),
        source_SHA256=H(Path(__file__).read_bytes()),qualification_SHA256=H(proof_path.read_bytes()),
        backups_created=0,patches_or_releases_created=False,tester_updated=False,tester_upload_deferred_by_user=True,
        patch_guard_before=Guard.check(path),runs={},full_goal_complete=False)
    def save():
        outer['delivery']=q;t=receipt.with_suffix('.tmp');t.write_text(json.dumps(outer,separators=(',',':'))+'\n');t.replace(receipt)
        (ROOT/'docs/qa/options-toggle-fix-delivery-1225.json').write_text(json.dumps(q,indent=2)+'\n')
    changed=False;save()
    try:
        with Budget.capture_lease():
            C.T.B.Native.require_free_workspace(ROOT,path,allow_interactive=True)
            assert path.read_bytes()==target.read_bytes()==before and script.read_bytes()==idle
            changed=True;path.write_bytes(image);target.write_bytes(image);q['patch_guard_after']=Guard.check(path);save()
        for name,text in (('boot',Boot.controller(image)),('Options20',Probe.controller(image)),('BGM14',avatar_text)):
            assert 'emu.write'not in text
            script.write_text(text,encoding='utf-8');r=C.T.B.Native.run(script,path,a.output/'capture',H(image),180)
            q['runs'][name]=dict(receipt=r['receipt'],execution={k:r[k]for k in('passed','ROM_SHA256','script_SHA256','emulator_SHA256','seconds','other_processes_untouched')},verified=False)
            save();assert r['passed']and not r['images'],(name,r['receipt'].get('reason'))
            if name=='boot':assert r['receipt']['boot']['first_visible']==5 and r['receipt']['boot']['title_ready']==427
            elif name=='Options20':assert r['receipt']==outer['receipt']
            else:
                d=r['receipt']['portrait_diagnostic'];assert len(r['receipt']['results'])==14
                assert d['incomplete_visible_states']==d['revisit_failures']==d['continuity_failures']==0
            q['runs'][name]['verified']=True;save();print('DOWNLOADS_OPTIONS_VERIFIED',name,flush=True)
        assert path.read_bytes()==target.read_bytes()==image
        q.update(passed=True,installed=True,installed_SHA256=H(path.read_bytes()),final_patch_guard=Guard.check(path),
            verification_scope='Same-name Downloads boot,12toggles+8Dpadmoves exacttoqualifiednativecandidate, and14CF/CelesteBGMtransitioncontrols. All29Btoggle/20Bnavigation redraws finishinsidevblank.')
        save()
    except BaseException as error:
        q['failure']=repr(error)
        if changed:path.write_bytes(before);target.write_bytes(before)
        q['rolled_back']=path.read_bytes()==target.read_bytes()==before;save();raise
    finally:script.write_bytes(idle);q['shared_controller_restored']=script.read_bytes()==idle;save()
    note_path=ROOT/'docs/qa/continuation-current.json';note=json.loads(note_path.read_bytes());assert note['CURRENT_NIGHTLY']['sha256']==Probe.PARENT
    note['CURRENT_NIGHTLY'].update(sha256=H(image),parent_sha256=Probe.PARENT,path=str(path),
        receipt_path='docs/qa/options-toggle-fix-delivery-1225.json',composer='tools/audit/compose_options_changed_row_cursor_1225.py',
        verification=q['verification_scope'],public_tester_matches=False)
    note['current_revision_1225_options_toggle']=dict(installed_SHA256=H(image),complete_goal=False,
        delivery='docs/qa/options-toggle-fix-delivery-1225.json',fixed='Options29Bchangedrowandcursor;20Bnavigation;allactualtogglesinsidevblank',
        remaining=proof['limits'],stop_new_work_remaining_percent=22,stop_before_remaining_percent=20)
    note_path.write_text(json.dumps(note,indent=2)+'\n')
    shared_path=ROOT/'docs/qa/shared-nightly-current.json';shared=json.loads(shared_path.read_bytes())
    shared['local_delivery_pending_user_upload']=dict(installed_SHA256=H(image),bytes=len(image),path=str(path),UTC=datetime.now(timezone.utc).isoformat(),reason='User will update existing tester file later; no Drive action attempted.')
    shared_path.write_text(json.dumps(shared,indent=2)+'\n');print('OPTIONS_TOGGLE_NIGHTLY_INSTALLED',H(image),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
