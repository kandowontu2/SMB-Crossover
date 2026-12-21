"""Root-only exact512B install with actual same-name Downloads verification.

Parent bytes stay in memory for rollback. No backup, patch asset, release,
Drive upload, Git operation or other public action is performed.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import component_music_pair_copy_funded_1221 as Component
import music_source_pin_1221 as Pin
import capture_lives_native_1214 as Lives
import probe_jay_stage_control_1215 as Extended
import profile_boot_native_1214 as Boot
import nightly_patch_guard_v1 as Guard
import capture_budget as Budget

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
NAMES=('MINI MARIO','BURNS','GRANT','CELESTE MARIO','JAY MCCRAY','STEVE HERMANN','GB PIT')
PROOF='music-pair-copy-nightly-qualification-1221.json'
DELIVERY='music-pair-copy-nightly-delivery-1221.json'


def execution(response):
    return {key:response[key]for key in('passed','ROM_SHA256','script_SHA256','emulator_SHA256',
        'returncode','seconds','receipt_SHA256','capture_watchdog','shared_Mesen_queue')}


def run(out):
    proof_path=ROOT/'docs/qa'/PROOF;proof=json.loads(proof_path.read_bytes())
    assert proof['qualified']is True and proof['installed']is False
    assert(proof['parent_SHA256'],proof['image_SHA256'])==(Component.PARENT,Component.CHILD)
    for item in proof['sources']:assert H((ROOT/item['path']).read_bytes())==item['SHA256'],item['path']
    for name,digest in proof['proofs'].items():assert H((ROOT/name).read_bytes())==digest,name
    T=Lives.T;path=T.B.ROM;assert path.resolve()==(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').resolve()
    before=path.read_bytes();assert H(before)==Component.PARENT
    image=Component.compose(before);assert H(image)==Component.CHILD and Component.inverse(image,before)==before
    at,old,new=Component.record(before)
    assert len(old)==len(new)==512 and image[:at]==before[:at]and image[at+512:]==before[at+512:]
    assert proof['restore_spans']==[dict(file_start=at,before_hex=old.hex(),after_hex=new.hex())]
    assert Pin.reverse(image,proof)==before and Pin.normalize(image)==Pin.normalize(before)
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==before
    private_path=ROOT/'docs/qa/music-pair-copy-native-1221.json'
    private=json.loads(private_path.read_bytes())
    assert private['passed']is True and(private['parent_SHA256'],private['candidate_SHA256'])==(Component.PARENT,Component.CHILD)
    result=dict(passed=False,installed=False,full_goal_complete=False,parent_SHA256=H(before),candidate_SHA256=H(image),
        path=str(path),proof_SHA256=H(proof_path.read_bytes()),private_native_SHA256=H(private_path.read_bytes()),
        source_SHA256=H(Path(__file__).read_bytes()),source_packet_bytes=512,
        backup_files_created=0,release_or_patch_created=False,PNG_files_retained=0,
        public_tester_updated=False,patch_guard_before=Guard.check(path),native_controls={})
    changed=False
    def save():
        p=out/'receipt.json';outer=json.loads(p.read_bytes());outer['Music_pair_copy_nightly_delivery_1221']=result
        temporary=p.with_suffix('.tmp');temporary.write_text(json.dumps(outer,separators=(',',':'))+'\n');temporary.replace(p)
        (ROOT/'docs/qa'/DELIVERY).write_text(json.dumps(result,indent=2)+'\n')
    try:
        with Budget.capture_lease():
            T.B.Native.require_free_workspace(ROOT,path,allow_interactive=True)
            assert path.read_bytes()==before and target.read_bytes()==before and script.read_bytes()==idle
            changed=True;path.write_bytes(image);target.write_bytes(image)
            assert path.read_bytes()==target.read_bytes()==image
            result['patch_guard_after']=Guard.check(path)
        script.write_text(Boot.controller(image),encoding='utf8')
        response=T.B.Native.run(script,path,T.B.SHARED/'capture',H(image),180)
        boot=response['receipt'];result['Downloads_boot']=boot;result['Downloads_boot_execution']=execution(response);save()
        assert response['passed']and not response['images'],boot.get('reason')
        assert boot['ROM_SHA256']==H(image)and boot['script_RAM_writes']is False
        assert 0<=boot['boot']['first_visible']<=5 and 0<=boot['boot']['title_ready']<=427
        rows=T.Q.R.PREV.roster(image)
        for name in NAMES:
            script.write_text(Extended.controller(image,rows[name],transition=True,settled=True,foot=True),encoding='utf8')
            response=T.B.Native.run(script,path,T.B.SHARED/'capture',H(image),180)
            receipt=response['receipt'];qm=receipt.get('qm',{});expected=private['controls'][name]
            observed=dict(image_hashes=[item['SHA256']for item in response['images']],
                menu_name_tiles=qm.get('menu_name_tiles'),stage_top_name_row=qm.get('stage_top_name_row'),
                lives_to_stage_frames=qm.get('lives_to_stage_frames'))
            result['native_controls'][name]=dict(observed,receipt=receipt,execution=execution(response),
                launch_path=str(path),ROM_SHA256=H(image),verified=False);save()
            assert response['passed']and receipt.get('script_RAM_writes')==0,(name,receipt.get('reason'))
            assert len(response['images'])==2 and len(qm.get('stage_Main_costs',[]))>=16,name
            assert all(observed[key]==expected[key]for key in observed),(name,'Downloads differs from exact tested child')
            assert Lives.stage_display_contract(name,rows[name],observed['menu_name_tiles'],
                observed['stage_top_name_row'],qm.get('stage_hud_values',{}))['passed']
            result['native_controls'][name]['verified']=True;save()
            print('DOWNLOADS_VERIFIED',name,flush=True)
        assert path.read_bytes()==target.read_bytes()==image
        assert set(result['native_controls'])==set(NAMES)and all(row['verified']for row in result['native_controls'].values())
        result.update(passed=True,installed=True,installed_SHA256=H(path.read_bytes()),
            final_patch_guard=Guard.check(path),
            verification_scope='Actual same-name Downloads cold boot and seven lives-to-stage repetitions exactly match privateAEC2; fresh17-character and576-BGM evidence. Retained EB native and earlier menu proofs keep original scope; fresh private parent is E55. Only512B source packet changed; no cooperative/DMA/staging experiment or full loading/exit/stage-lag claim.')
    except BaseException as error:
        result['failure']=repr(error)[:2000]
        if changed:
            try:
                path.write_bytes(before);target.write_bytes(before)
            except BaseException as rollback_error:result['rollback_error']=repr(rollback_error)[:2000]
        result['rolled_back']=path.read_bytes()==before and target.read_bytes()==before
        raise
    finally:
        script.write_bytes(idle);result['controller_restored']=script.read_bytes()==idle
        save()
    print('MUSIC_PAIR_COPY_NIGHTLY_INSTALLED',H(path.read_bytes()),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path);run(parser.parse_args().output)
