"""Deliver the qualified three-byte legacy BGM interpretation reset."""
from pathlib import Path
from hashlib import sha256
from datetime import datetime,timezone
import argparse,base64,json
import study_bgm_legacy_wide_reset_1225 as Component
import probe_bgm_legacy_all13_1225 as All
import capture_bgm_legacy_after_expanded_1225 as History
import profile_boot_native_1214 as Boot
import capture_budget as Budget
import nightly_patch_guard_v1 as Guard

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
J=lambda x:H(json.dumps(x,separators=(',',':')).encode())
KEY='BGM_legacy_Wide_all75_routes_1225'


def main(a):
    path=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';before=path.read_bytes();assert H(before)==History.B.PIN
    image=Component.compose(before);assert Component.inverse(image)==before
    receipt=a.output/'receipt.json';outer=json.loads(receipt.read_bytes())
    native=outer['legacy_all13_candidate'];pixels=outer['legacy_reset_candidate']
    assert native['passed']and pixels['passed']and native['candidate_SHA256']==pixels['candidate_SHA256']==H(image)
    assert native['source_SHA256']==H(Path(All.__file__).read_bytes())
    source=json.loads((ROOT/'build/music-page-wait-1215/receipt.json').read_bytes())[KEY]
    assert source['passed']and source['source_SHA256']==H((ROOT/'tools/audit/qualify_bgm_legacy_wide_routes_1225.py').read_bytes())
    assert H(Path(Component.__file__).read_bytes())=='7d26a3fd4725b776cd8e4b784df2fddd0423792388916f4ba618d1d5b594d42f'
    proof=dict(qualified=True,installed=False,full_goal_complete=False,parent_SHA256=H(before),candidate_SHA256=H(image),
        source_key=KEY,source_subtree_SHA256=J(source),source_SHA256=source['source_SHA256'],
        component_source_SHA256=H(Path(Component.__file__).read_bytes()),native_all13_SHA256=J(native),native_canonical_RGB_SHA256=J(pixels),
        records=[dict(offset=r['offset'],before_hex=r['before'].hex(),after_hex=r['after'].hex())for r in Component.records(before)],
        scope='All75 source route arguments andcanonicalindexedusedart; all13selectablereportedlegacyrowsafterMini before/afterA; Mario/MegafullRGBframesexactfreshrefs.',
        limits=['ColdBGMloadingblackoutsremain.','Characterconstructorstallsremain.','Celestehardwareaudioretestpending.'])
    proof_path=ROOT/'docs/qa/bgm-legacy-reset-qualification-1225.json';proof_path.write_text(json.dumps(proof,indent=2)+'\n')
    C=History.B.B.T.B;target=C.SHARED/'candidate.nes';script=C.SHARED/'controller.lua';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==before
    previous=outer.get('legacy_delivery')
    if previous:assert not previous['passed']and previous['rolled_back']
    q=dict(passed=False,installed=False,full_goal_complete=False,parent_SHA256=H(before),candidate_SHA256=H(image),path=str(path),
        source_SHA256=H(Path(__file__).read_bytes()),qualification_SHA256=H(proof_path.read_bytes()),
        backups_created=0,patches_or_releases_created=False,tester_updated=False,tester_upload_deferred_by_user=True,
        patch_guard_before=Guard.check(path),runs={})
    if previous:q['previous_attempt']=previous
    def save():
        outer['legacy_delivery']=q;t=receipt.with_suffix('.tmp');t.write_text(json.dumps(outer,separators=(',',':'))+'\n');t.replace(receipt)
        (ROOT/'docs/qa/bgm-legacy-reset-delivery-1225.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    changed=False;save()
    try:
        with Budget.capture_lease():
            C.Native.require_free_workspace(ROOT,path,allow_interactive=True)
            assert path.read_bytes()==target.read_bytes()==before and script.read_bytes()==idle
            changed=True;path.write_bytes(image);target.write_bytes(image);q['patch_guard_after']=Guard.check(path);save()
        for name,text in (('boot',Boot.controller(image)),('reported_legacy26',All.controller(image))):
            assert 'emu.write'not in text
            script.write_text(text,encoding='utf-8');r=C.Native.run(script,path,a.output/'capture',H(image),180 if name=='boot' else 360,long_no_capture=name!='boot')
            observed=dict(receipt=r['receipt'],image_SHA256=[H(base64.b64decode(x['base64']))for x in r['images']],
                execution={k:r[k]for k in('passed','ROM_SHA256','script_SHA256','emulator_SHA256','seconds','other_processes_untouched')},verified=False)
            q['runs'][name]=observed;save();assert r['passed'],(name,r['receipt'].get('reason'))
            if name=='boot':assert r['receipt']['boot']['first_visible']==5 and r['receipt']['boot']['title_ready']==427
            else:
                assert r['receipt']==native['receipt']
                assert observed['image_SHA256']==[H(base64.b64decode(x['base64']))for x in native['images']]
            observed['verified']=True;save();print('DOWNLOADS_LEGACY_VERIFIED',name,flush=True)
        assert path.read_bytes()==target.read_bytes()==image
        q.update(passed=True,installed=True,installed_SHA256=H(path.read_bytes()),final_patch_guard=Guard.check(path),
            verification_scope='ExactDownloadsfilename coldboot andall13reportedselectablelegacyrowsafterexpandedpreview, before/afterA. Nativeobservations/imagesexacttestedcandidate; same-namepatchguardspass.')
        save()
    except BaseException as error:
        q['failure']=repr(error)
        if changed:path.write_bytes(before);target.write_bytes(before)
        q['rolled_back']=path.read_bytes()==target.read_bytes()==before;save();raise
    finally:script.write_bytes(idle);q['shared_controller_restored']=script.read_bytes()==idle;save()
    note_path=ROOT/'docs/qa/continuation-current.json';note=json.loads(note_path.read_bytes());assert note['CURRENT_NIGHTLY']['sha256']==History.B.PIN
    note['CURRENT_NIGHTLY'].update(sha256=H(image),parent_sha256=History.B.PIN,path=str(path),
        receipt_path='docs/qa/bgm-legacy-reset-delivery-1225.json',composer='tools/audit/study_bgm_legacy_wide_reset_1225.py',
        verification=q['verification_scope'],public_tester_matches=False)
    note['current_revision_1225_legacy_BGM']=dict(installed_SHA256=H(image),complete_goal=False,
        delivery='docs/qa/bgm-legacy-reset-delivery-1225.json',fixed='LegacyBGMportraitsno longerinheritdirectCHRinterpretationfromexpandedportraits.',
        remaining=proof['limits'],stop_new_work_remaining_percent=22,stop_before_remaining_percent=20)
    note_path.write_text(json.dumps(note,indent=2)+'\n')
    shared_path=ROOT/'docs/qa/shared-nightly-current.json';shared=json.loads(shared_path.read_bytes())
    shared['local_delivery_pending_user_upload']=dict(installed_SHA256=H(image),bytes=len(image),path=str(path),UTC=datetime.now(timezone.utc).isoformat(),reason='User will update existing tester file later; no Drive action attempted.')
    shared_path.write_text(json.dumps(shared,indent=2)+'\n');print('BGM_LEGACY_NIGHTLY_INSTALLED',H(image),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
