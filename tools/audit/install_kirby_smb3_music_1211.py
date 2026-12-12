"""Direct nightly replacement with exact actual-Downloads replay checks."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import compose_kirby_smb3_host_1211 as C
import run_kirby_smb3_music_native_1211 as N

ROOT=C.ROOT
SOURCE=ROOT/'docs/qa/kirby-smb3-qualified-1211.json'
PRIVATE=ROOT/'docs/qa/kirby-smb3-final-host-native-1211.json'
MENU=ROOT/'docs/qa/kirby-smb3-menu-native-1211.json'
OUT=ROOT/'build/kirby-smb3-delivery-1211/receipt.json'


def install(source_sha):
    assert C.H(SOURCE.read_bytes())==source_sha
    proof=json.loads(SOURCE.read_bytes())
    assert proof['passed'] and proof['source_qualified'] and proof['qualification_complete']
    pin=proof['candidate_SHA256']
    for name,digest in proof['bindings'].items():
        assert C.H(Path(name).read_bytes())==digest,('Changed qualification input',name)
    private=json.loads(PRIVATE.read_bytes());menu=json.loads(MENU.read_bytes())
    assert private['passed'] and menu['passed'] and private['candidate_SHA256']==menu['candidate_SHA256']==pin
    raw=C.ROM.read_bytes();assert C.H(raw)==proof['parent_SHA256']==C.PARENT
    image=C.compose(raw);assert C.H(image)==pin and C.inverse(image)==raw
    target,script=N.Base.SHARED/'candidate.nes',N.Base.SHARED/'controller.lua'
    assert set(N.Base.SHARED.iterdir())=={target,script} and target.read_bytes()==raw
    guard=N.Base.check(C.ROM);assert not guard['matching_patch_files']
    q=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=pin,
        source_proof=dict(path=SOURCE.relative_to(ROOT).as_posix(),SHA256=source_sha),
        private_SHA256=C.H(PRIVATE.read_bytes()),private_menu_SHA256=C.H(MENU.read_bytes()),
        pre_patch_guard=guard,no_backups=True,no_releases=True,captures=0,
        installer_SHA256=C.H(Path(__file__).read_bytes()),
        scope='Actual Downloads cold launches for all7 original-music targets and37-hero sustained Music Test. Both executed script and observation hashes must equal the tested private image. No all-stage/all-powerup or lag-free claim.')
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    def compare(actual,reference):
        assert actual['passed'] and actual['mode']=='downloads'
        assert [r['name'] for r in actual['cases']]==[r['name'] for r in reference['cases']]
        for a,b in zip(actual['cases'],reference['cases']):
            assert a['result']['receipt_SHA256']==b['result']['receipt_SHA256'],('Actual observation hash',a['name'])
            assert a['result']['script_SHA256']==b['result']['script_SHA256'],('Actual controller hash',a['name'])
            assert a['original_source']==b['original_source']
    save()
    try:
        C.ROM.write_bytes(image);target.write_bytes(image)
        assert C.ROM.read_bytes()==target.read_bytes()==image
        q['post_patch_guard']=N.Base.check(C.ROM)
        assert not q['post_patch_guard']['matching_patch_files']
        q['installed']=True
        with patch.object(N,'OUT',OUT):N.run('downloads',list(N.NAMES))
        actual=json.loads(OUT.read_bytes());q['actual_native']=actual;save()
        compare(actual,private)
        # The menu runner intentionally owns a separate output root. Give it
        # its own bounded invocation, then consume that exact receipt.
        menu_output=ROOT/'build/kirby-smb3-music-menu-native-1211'
        menu_receipt=menu_output/'receipt.json'
        assert not menu_receipt.exists(),'Retain any earlier menu result before delivery'
        command=[sys.executable,'-B','tools/audit/run_bounded_build_v1.py',
            '--output',str(menu_output),'--resume','--max-files','1','--timeout','300','--',
            sys.executable,'-B',str(Path(N.__file__).resolve()),'--mode','downloads','--menu']
        child=subprocess.run(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                             text=True,timeout=330)
        assert child.returncode==0,(child.returncode,child.stdout[-2000:],child.stderr[-3000:])
        actual=json.loads(menu_receipt.read_bytes());q['actual_menu']=actual;save()
        compare(actual,menu)
        assert menu_receipt.resolve().parent==menu_output.resolve()
        menu_receipt.unlink()
        q['final_patch_guard']=N.Base.check(C.ROM)
        assert not q['final_patch_guard']['matching_patch_files']
        assert C.ROM.read_bytes()==target.read_bytes()==image and C.inverse(image)==raw
        q['passed']=True
    except BaseException as error:
        q['failure']=repr(error)
        if OUT.exists():q['last_native_attempt']=json.loads(OUT.read_bytes())
        C.ROM.write_bytes(raw);target.write_bytes(raw);q['installed']=False
        assert C.ROM.read_bytes()==target.read_bytes()==raw and N.Base.check(C.ROM)==guard
        raise
    finally:
        save()
        print('JOINT_MUSIC_DELIVERY '+json.dumps(dict(passed=q['passed'],installed=q['installed'],
            SHA256=C.H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--source-sha',required=True)
    install(ap.parse_args().source_sha)
