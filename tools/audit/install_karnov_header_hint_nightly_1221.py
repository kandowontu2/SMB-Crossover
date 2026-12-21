"""Root-only Karnov hint install with actual Downloads boot/header checks.

Parent bytes remain in memory for rollback. No backup, patch, release, Drive
upload or Git action is performed. Qualified EB and Karnov journals required.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import prepare_karnov_header_hint_1221 as Source
import probe_karnov_header_hint_native_1221 as Probe
import music_source_pin_1221 as Pin
import capture_lives_native_1214 as Lives
import profile_boot_native_1214 as Boot
import nightly_patch_guard_v1 as Guard
import capture_budget as Budget

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PROOF='karnov-header-hint-nightly-qualification-1221.json'
DELIVERY='karnov-header-hint-nightly-delivery-1221.json'


def execution(response):
    return {key:response.get(key)for key in('passed','ROM_SHA256','script_SHA256','emulator_SHA256',
        'returncode','seconds','receipt_SHA256','capture_watchdog','shared_Mesen_queue','outputs_written')}


def run(out):
    proof_path=ROOT/'docs/qa'/PROOF;proof=json.loads(proof_path.read_bytes())
    assert proof['qualified']is True and proof['installed']is False
    assert(proof['parent_SHA256'],proof['image_SHA256'])==(Probe.PARENT,Probe.CHILD)
    for item in proof['sources']:assert H((ROOT/item['path']).read_bytes())==item['SHA256'],item['path']
    for name,digest in proof['proofs'].items():assert H((ROOT/name).read_bytes())==digest,name
    T=Lives.T;path=T.B.ROM;before=path.read_bytes();assert H(before)==Probe.PARENT
    image,spans=Source.plan(before);assert H(image)==Probe.CHILD and Source.inverse(image,before)==before
    assert proof['restore_spans']==[dict(file_start=at,before_hex=a.hex(),after_hex=b.hex())for at,a,b in spans]
    assert Pin.reverse(image,proof)==before and Pin.normalize(image)==Pin.normalize(before)
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==before
    private_path=ROOT/'docs/qa/karnov-header-hint-native-1221.json';private=json.loads(private_path.read_bytes())
    assert private['passed']is True
    attempt=private['attempts'][private['successful_attempt']]
    assert attempt['passed']is True and attempt['candidate_SHA256']==Probe.CHILD
    expected=attempt['controls']['after']
    result=dict(passed=False,installed=False,full_goal_complete=False,parent_SHA256=Probe.PARENT,candidate_SHA256=Probe.CHILD,
        path=str(path),proof_SHA256=H(proof_path.read_bytes()),private_native_SHA256=H(private_path.read_bytes()),
        source_SHA256=H(Path(__file__).read_bytes()),changed_bytes=25,backup_files_created=0,
        release_or_patch_created=False,public_tester_updated=False,PNG_files_retained=0,
        patch_guard_before=Guard.check(path))
    changed=False
    def save():
        out.mkdir(parents=True,exist_ok=True);data=(json.dumps(result,indent=2)+'\n').encode()
        (out/'receipt.json').write_bytes(data);(ROOT/'docs/qa'/DELIVERY).write_bytes(data)
    try:
        with Budget.capture_lease():
            T.B.Native.require_free_workspace(ROOT,path,allow_interactive=True)
            assert path.read_bytes()==before and target.read_bytes()==before and script.read_bytes()==idle
            changed=True;path.write_bytes(image);target.write_bytes(image)
            assert path.read_bytes()==target.read_bytes()==image
            result['patch_guard_after']=Guard.check(path)
        script.write_text(Boot.controller(image),encoding='utf8')
        response=T.B.Native.run(script,path,T.B.SHARED/'capture',Probe.CHILD,180)
        boot=response.get('receipt')or {};result['Downloads_boot']=boot;result['Downloads_boot_execution']=execution(response);save()
        assert response['passed']and not response['images'],boot.get('reason')
        assert boot['ROM_SHA256']==Probe.CHILD and boot['script_RAM_writes']is False
        assert 0<=boot['boot']['first_visible']<=5 and 0<=boot['boot']['title_ready']<=427
        lua=Probe.controller(image,T.Q.R.PREV.roster(image)['KARNOV']).encode('utf8')
        assert H(lua)==expected['expected_Lua_SHA256']
        script.write_bytes(lua)
        response=T.B.Native.run(script,path,T.B.SHARED/'capture',Probe.CHILD,180)
        observed=Probe.observe(response,image,'KARNOV');result['Downloads_KARNOV']=observed;save()
        assert observed['passed'],observed['errors']
        assert response['script_SHA256']==expected['actual_Lua_SHA256']==H(lua)
        assert observed['image_hashes']==expected['image_hashes'],'Actual Downloads differs from the exact private child menu/lives/stage pictures'
        current,prior=(row['receipt']['qm']for row in(observed,expected))
        for field in('menu_name_tiles','stage_top_name_row','lives_to_stage_frames','confirm_to_lives_frames'):
            assert current[field]==prior[field],field
        assert current['lives']['top_name_row']==prior['lives']['top_name_row']
        for field in('cookie_RAM2','cookie_RAM3','packet_RAM2','hint_2030','old_hint_204A'):
            assert current['karnov_hint'][field]==prior['karnov_hint'][field],field
        result['Downloads_KARNOV']['exact_private_child_match']=True;save()
        assert path.read_bytes()==target.read_bytes()==image
        assert Probe.historical_case()==proof['verification']['historical_failed_census']
        result.update(passed=True,installed=True,installed_SHA256=H(path.read_bytes()),final_patch_guard=Guard.check(path),
            verification_scope='Actual same-name Downloads cold boot and Karnov menu/lives/stage repetition match all three exact private-child pictures, canonical name, relocated seven-glyph hint and both physical cache cookies. Only one packet address and two existing data cookies changed; no full-roster/campaign or lag claim.')
    except BaseException as error:
        result['failure']=repr(error)[:2000]
        if changed:
            try:path.write_bytes(before);target.write_bytes(before)
            except BaseException as rollback_error:result['rollback_error']=repr(rollback_error)[:2000]
        result['rolled_back']=path.read_bytes()==before and target.read_bytes()==before
        raise
    finally:
        script.write_bytes(idle);result['controller_restored']=script.read_bytes()==idle;save()
    print('KARNOV_HINT_NIGHTLY_INSTALLED',H(path.read_bytes()),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
