"""Install the exact qualified publisher and verify actual Downloads launches."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import component_shared_chr_deadline_1221 as Component
import capture_lives_native_1214 as Lives
import probe_jay_stage_control_1215 as Extended
import profile_boot_native_1214 as Boot
import nightly_patch_guard_v1 as Guard
import capture_budget as Budget

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()


def run(out):
    proof_path=ROOT/'docs/qa/shared-chr-deadline-qualification-1221.json'
    proof=json.loads(proof_path.read_bytes());assert proof['qualified']and not proof['installed']
    for q in proof['sources']:assert H((ROOT/q['path']).read_bytes())==q['SHA256'],q['path']
    for name,digest in proof['proofs'].items():assert H((ROOT/name).read_bytes())==digest,name
    T=Lives.T;path=T.B.ROM;before=path.read_bytes();assert H(before)==proof['parent_SHA256']
    image=Component.compose(before)
    assert H(image)==proof['image_SHA256'] and Component.inverse(image,before)==before
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==before
    private=json.loads((ROOT/'docs/qa/shared-chr-lives-1221.json').read_bytes())
    result=dict(passed=False,installed=False,parent_SHA256=H(before),candidate_SHA256=H(image),
        path=str(path),proof_SHA256=H(proof_path.read_bytes()),source_SHA256=H(Path(__file__).read_bytes()),
        backup_files_created=0,release_or_patch_created=False,PNG_files_retained=0,
        public_tester_updated=False,patch_guard_before=Guard.check(path),native_controls={})
    changed=False
    try:
        with Budget.capture_lease():
            T.B.Native.require_free_workspace(ROOT,path,allow_interactive=True)
            assert path.read_bytes()==before and target.read_bytes()==before and script.read_bytes()==idle
            changed=True;path.write_bytes(image);target.write_bytes(image)
            assert path.read_bytes()==image;result['patch_guard_after']=Guard.check(path)
        script.write_text(Boot.controller(image),encoding='utf8')
        response=T.B.Native.run(script,path,T.B.SHARED/'capture',H(image),180)
        assert response['passed']and not response['images'];boot=response['receipt']
        assert boot['ROM_SHA256']==H(image) and boot['boot']['first_visible']<=5 and boot['boot']['title_ready']<=427
        result['Downloads_boot']=boot
        rows=T.Q.R.PREV.roster(image)
        for name in('MINI MARIO','PRINCE PERSIA','BURNS'):
            script.write_text(Extended.controller(image,rows[name],transition=True,settled=True,foot=True),encoding='utf8')
            response=T.B.Native.run(script,path,T.B.SHARED/'capture',H(image),180)
            receipt=response['receipt'];qm=receipt.get('qm',{})
            expected=private['controls'][name]
            observed=dict(image_hashes=[i['SHA256']for i in response['images']],
                menu_name_tiles=qm.get('menu_name_tiles'),stage_top_name_row=qm.get('stage_top_name_row'),
                lives_to_stage_frames=qm.get('lives_to_stage_frames'))
            assert response['passed']and receipt.get('script_RAM_writes')==0
            assert all(observed[k]==expected[k]for k in observed),(name,'Downloads differs from tested candidate')
            assert Lives.stage_display_contract(name,rows[name],observed['menu_name_tiles'],
                observed['stage_top_name_row'],qm.get('stage_hud_values',{}))['passed']
            result['native_controls'][name]=dict(observed,receipt=receipt,launch_path=str(path),ROM_SHA256=H(image))
            print('DOWNLOADS_VERIFIED',name,flush=True)
        assert path.read_bytes()==target.read_bytes()==image
        result.update(passed=True,installed=True,installed_SHA256=H(path.read_bytes()),
            final_patch_guard=Guard.check(path),verification_scope='Actual Downloads cold boot and three lives-to-stage controls; private505 character and576 BGM inputs. Loading research excluded; full goal remains open.')
    except BaseException as error:
        result['failure']=repr(error)[:600]
        if changed:path.write_bytes(before);target.write_bytes(before)
        result['rolled_back']=path.read_bytes()==before
        raise
    finally:
        script.write_bytes(idle)
        out.mkdir(parents=True,exist_ok=True);data=(json.dumps(result,indent=2)+'\n').encode()
        (out/'receipt.json').write_bytes(data);(ROOT/'docs/qa/shared-chr-nightly-delivery-1221.json').write_bytes(data)
    print('SHARED_CHR_NIGHTLY_INSTALLED',H(path.read_bytes()),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
