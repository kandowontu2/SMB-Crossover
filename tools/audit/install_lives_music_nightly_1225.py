"""Install only the sealed child, then verify the actual Downloads context.

The old file stays in memory solely for rollback. No backups, patches, releases
or tester uploads are created. Existing unrelated emulator sessions stay alone.
"""
from pathlib import Path
from hashlib import sha256
from datetime import datetime,timezone
import argparse,base64,json
import compose_lives_music_candidate_1225 as J
import probe_lives_music_joined_1225 as Probe
import profile_boot_native_1214 as Boot
import nightly_patch_guard_v1 as Guard
import capture_budget as Budget

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
CHILD=Probe.CHILD
NAMES=('JAY MCCRAY','STEVE HERMANN','SCROOGE MCDUCK','OCTOPUS','MARIO','MINI MARIO','SUNNY')


def main(a):
    proof_path=ROOT/'docs/qa/lives-music-nightly-qualification-1225.json';proof=json.loads(proof_path.read_bytes())
    assert proof['qualified']and not proof['installed']and not proof['full_goal_complete']
    assert(proof['parent_SHA256'],proof['candidate_SHA256'])==(J.PIN,CHILD)
    for source,digest in proof['sources'].items():assert H((ROOT/source).read_bytes())==digest,source
    for file,digest in proof['native_proofs'].items():assert H((ROOT/file).read_bytes())==digest,file
    path=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    before=path.read_bytes();assert H(before)==J.PIN
    image,p,journal,grant=J.plan(before);assert H(image)==CHILD and J.inverse(image)==before
    assert proof['record_spans']==[dict(offset=r['offset'],before_hex=r['before'].hex(),after_hex=r['after'].hex(),owner=r['owner'])for r in journal]
    private=json.loads((ROOT/'build/lives-music-joined-native-1225/receipt.json').read_bytes())
    assert private['candidate_SHA256']==CHILD
    C=Probe.B.C;target=C.T.B.SHARED/'candidate.nes';controller=C.T.B.SHARED/'controller.lua';idle=controller.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==before
    result=dict(passed=False,installed=False,full_goal_complete=False,parent_SHA256=J.PIN,candidate_SHA256=CHILD,
        path=str(path),qualification_SHA256=H(proof_path.read_bytes()),source_SHA256=H(Path(__file__).read_bytes()),
        backups_created=0,patches_or_releases_created=False,tester_updated=False,tester_upload_deferred_by_user=True,
        patch_guard_before=Guard.check(path),native_controls={},PNG_files_retained=0)
    receipt=a.output/'receipt.json';changed=False
    def execution(r):return {k:r[k]for k in('passed','ROM_SHA256','script_SHA256','emulator_SHA256','seconds','other_processes_untouched')}
    def save():
        outer=json.loads(receipt.read_bytes());outer['delivery']=result
        temp=receipt.with_suffix('.tmp');temp.write_text(json.dumps(outer,separators=(',',':'))+'\n');temp.replace(receipt)
        (ROOT/'docs/qa/lives-music-nightly-delivery-1225.json').write_text(json.dumps(result,indent=2)+'\n')
    save()
    try:
        with Budget.capture_lease():
            C.T.B.Native.require_free_workspace(ROOT,path,allow_interactive=True)
            assert path.read_bytes()==before and target.read_bytes()==before and controller.read_bytes()==idle
            changed=True;path.write_bytes(image);target.write_bytes(image)
            assert path.read_bytes()==target.read_bytes()==image
            result['patch_guard_after']=Guard.check(path);save()
        controller.write_text(Boot.controller(image),encoding='utf-8')
        r=C.T.B.Native.run(controller,path,a.output/'capture',CHILD,180)
        result['Downloads_boot']=dict(receipt=r['receipt'],execution=execution(r),launch_path=str(path));save()
        assert r['passed']and not r['images']and r['receipt']['script_RAM_writes']is False
        assert r['receipt']['boot']['first_visible']==5 and r['receipt']['boot']['title_ready']==427
        roster=C.T.Q.R.PREV.roster(image)
        for name in NAMES:
            score={'JAY MCCRAY':10,'STEVE HERMANN':11}.get(name)
            controller.write_text(Probe.script(image,roster[name],True,p['obj'],score,0),encoding='utf-8')
            r=C.T.B.Native.run(controller,path,a.output/'capture',CHILD,180)
            q=r['receipt']['qm'];expected,=[x for x in private['rows']if(x['name'],x['kind'],x['delay'])==(name,'joined',0)]
            observed=dict(image_SHA256=[H(base64.b64decode(x['base64']))for x in r['images']],
                menu_name_tiles=q['menu_name_tiles'],stage_top_name_row=q['stage_top_name_row'],
                confirm_to_lives_frames=q['confirm_to_lives_frames'],lives_to_stage_frames=q['lives_to_stage_frames'],
                first_stage_frame=q['first_stage_frame'],controller_frame_phases=q['controller_frame_phases'],
                cue_packets=[[x['NMI'],x['address'],x['value']]for x in q['bpl_probe']['raw_packets']
                    if x['in_NMI']and x['address']not in(0x4014,0x4016)])
            row=dict(observed=observed,receipt=r['receipt'],execution=execution(r),launch_path=str(path),verified=False)
            result['native_controls'][name]=row;save();assert r['passed']and len(r['images'])==2
            assert observed['image_SHA256']==expected['image_SHA256']and observed['cue_packets']==expected['cue_packets'],name
            for field in('menu_name_tiles','stage_top_name_row','confirm_to_lives_frames','lives_to_stage_frames','first_stage_frame','controller_frame_phases'):
                assert observed[field]==expected['qm'][field],(name,field)
            assert C.stage_display_contract(name,roster[name],q['menu_name_tiles'],q['stage_top_name_row'],q['stage_hud_values'])['passed']
            if score:assert q['music_probe']==expected['qm']['music_probe'],name
            row['verified']=True;save();print('DOWNLOADS_LIVES_MUSIC_VERIFIED',name,flush=True)
        assert path.read_bytes()==target.read_bytes()==image
        result.update(passed=True,installed=True,installed_SHA256=H(path.read_bytes()),final_patch_guard=Guard.check(path),
            verification_scope='Same-name Downloads cold boot and seven actual lives-to-stage controls exactly match the qualified private child. Includes music polls, actual initial audio packets, images, names and measured timings. Full loading/exit-lag goal remains open.')
        save()
    except BaseException as error:
        result['failure']=repr(error)
        if changed:path.write_bytes(before);target.write_bytes(before)
        result['rolled_back']=path.read_bytes()==target.read_bytes()==before;save();raise
    finally:
        controller.write_bytes(idle);result['shared_controller_restored']=controller.read_bytes()==idle;save()
    assert result['passed']and result['installed']
    note_path=ROOT/'docs/qa/continuation-current.json';note=json.loads(note_path.read_bytes())
    assert note['CURRENT_NIGHTLY']['sha256']==J.PIN
    note['CURRENT_NIGHTLY'].update(sha256=CHILD,parent_sha256=J.PIN,path=str(path),
        receipt_path='docs/qa/lives-music-nightly-delivery-1225.json',composer='tools/audit/compose_lives_music_candidate_1225.py',
        verification=result['verification_scope'],public_tester_matches=False)
    note['current_revision_1225_delivery']=dict(complete_goal=False,installed_SHA256=CHILD,
        qualified='docs/qa/lives-music-nightly-qualification-1225.json',delivery='docs/qa/lives-music-nightly-delivery-1225.json',
        source_private_6aa_held=True,next='Prioritize newBGMtransitionavatar/blackout report andCelesteMMC5noiseonNES/N8Pro(originalZap&Dashperfect). Then remainingactorconstructorstalls. No fakecontrollerpolls/countrepairs.',
        open_reports=['BGM portraitcenter/cold-songtransition notcoveredby576settlednavigationchecks.',
            'CelesteMM5hardwareaudio unchangedbythislivesupdate; source/drivercomparisonactive.'],
        stop_new_work_remaining_percent=22,stop_before_remaining_percent=20)
    note_path.write_text(json.dumps(note,indent=2)+'\n')
    shared_path=ROOT/'docs/qa/shared-nightly-current.json';shared=json.loads(shared_path.read_bytes())
    shared['local_delivery_pending_user_upload']=dict(installed_SHA256=CHILD,bytes=len(image),path=str(path),
        UTC=datetime.now(timezone.utc).isoformat(),reason='User will update existing tester file later; no Drive action attempted.')
    shared_path.write_text(json.dumps(shared,indent=2)+'\n')
    print('LIVES_MUSIC_NIGHTLY_INSTALLED',CHILD,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
