"""Install the qualified UI nightly, verify its actual Downloads launch.

The old bytes are held only in memory for failure recovery. No backup file,
patch or release is created. Public tester upload is a separate final step.
"""
import argparse
import json
from pathlib import Path
from hashlib import sha256
import compose_final_ui_checkpoint_1215 as Build
import nightly_patch_guard_v1 as Guard
import trace_gb_audio_1214 as T
import profile_boot_native_1214 as Boot
import capture_lives_native_1214 as Lives
import capture_budget as Budget

ROOT=Path(__file__).resolve().parents[2]
PROOF=ROOT/'docs/qa/ui-nightly-qualification-1215.json'
H=lambda b:sha256(b).hexdigest()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);args=ap.parse_args()
    assert args.output.resolve()==(ROOT/'build/global-lag-1214').resolve()
    proof=json.loads(PROOF.read_bytes());assert proof['qualified']and not proof['installed']
    for source in proof['sources']:
        path=(ROOT/source['path']).resolve()
        assert path.is_relative_to(ROOT)and H(path.read_bytes())==source['SHA256'],source
    path=T.B.ROM;before=path.read_bytes();assert H(before)==proof['parent_SHA256']
    image=Build.compose(before)
    assert H(image)==proof['image_SHA256']and Build.inverse(image)==before
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes();assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==before
    receipt=dict(passed=False,installed=False,path=str(path),parent_SHA256=H(before),image_SHA256=H(image),
        proof_SHA256=H(PROOF.read_bytes()),backup_files_created=0,patch_or_release_created=False,public_tester_updated=False)
    receipt['patch_guard_before']=Guard.check(path)
    changed=False
    try:
        with Budget.capture_lease():
            T.B.Native.require_free_workspace(ROOT,path,allow_interactive=True)
            assert path.read_bytes()==before,'Installed nightly changed during qualification'
            assert target.read_bytes()==before and script.read_bytes()==idle,'Shared queue changed before install'
            changed=True
            path.write_bytes(image)
            assert path.read_bytes()==image
            target.write_bytes(image)
            receipt['patch_guard_after']=Guard.check(path)
        Boot.main(installed=True)
        Lives.main(['--downloads','--canonical','--transition','--settled','--foot','FF BLACK MAGE','HULK HOGAN'])
        records=json.loads((args.output/'dispatch.json').read_bytes())
        boot=records['native_boot_Downloads_verified'];assert boot['image']==H(image)
        rows=records['lives_native_foot'][H(image)]
        for name in('FF BLACK MAGE','HULK HOGAN'):
            observed=rows[name]['receipt']
            assert observed['passed']and observed['launch_context']=='Downloads'
            assert observed['native_execution']['ROM_SHA256']==H(image)
            assert observed['menu_foot_pixels']['bounds'][3]==199
        assert path.read_bytes()==target.read_bytes()==image and script.read_bytes()==idle
        receipt.update(passed=True,installed=True,installed_SHA256=H(path.read_bytes()),
            verified_launch='Actual Downloads path: fresh boot and Black Mage/Hulk lives screens through four stage Main updates',
            boot=boot,actual_Downloads_characters=['FF BLACK MAGE','HULK HOGAN'],
            final_patch_guard=Guard.check(path))
    except BaseException as exc:
        receipt['failure']=repr(exc)[:500]
        if changed:
            path.write_bytes(before)
            target.write_bytes(before);script.write_bytes(idle)
        receipt['rolled_back']=path.read_bytes()==before
        raise
    finally:
        (args.output/'ui-nightly-delivery-1215.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({k:receipt[k]for k in('passed','installed','installed_SHA256','path')}),flush=True)


if __name__=='__main__':main()
