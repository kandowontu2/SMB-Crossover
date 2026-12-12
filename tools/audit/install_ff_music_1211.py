"""Replace the one Downloads nightly, verifying its actual launch context."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import compose_ff_joint_host_addon_v2_1211 as C
import run_ff_music_native_v2_1211 as N

ROOT=C.ROOT
SOURCE=ROOT/'docs/qa/ff-music-qualified-1211.json'
PRIVATE=ROOT/'docs/qa/ff-music-openings-native-1211.json'
MENU=ROOT/'docs/qa/ff-music-menu-native-1211.json'
OUT=ROOT/'build/ff-music-delivery-1211/receipt.json'


def install(source_sha):
    assert C.H(SOURCE.read_bytes())==source_sha
    proof=json.loads(SOURCE.read_bytes());assert proof['passed']and proof['qualification_complete']and proof['source_qualified']
    for n,h in proof['bindings'].items():assert C.H(Path(n).read_bytes())==h,('Changed qualification input',n)
    private=json.loads(PRIVATE.read_bytes());menu=json.loads(MENU.read_bytes());pin=proof['candidate_SHA256']
    assert private['passed']and menu['passed']and private['candidate_SHA256']==menu['candidate_SHA256']==pin
    rom=N.N.Base.ROM;raw=rom.read_bytes();assert C.H(raw)==proof['parent_SHA256']==C.PARENT
    image=C.compose(raw);assert C.H(image)==pin and C.inverse(image)==raw
    target,script=N.N.Base.SHARED/'candidate.nes',N.N.Base.SHARED/'controller.lua'
    assert set(N.N.Base.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    guard=N.N.Base.check(rom);assert not guard['matching_patch_files']
    q=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=pin,pre_patch_guard=guard,
        source_proof_SHA256=source_sha,private_SHA256=C.H(PRIVATE.read_bytes()),private_menu_SHA256=C.H(MENU.read_bytes()),
        installer_SHA256=C.H(Path(__file__).read_bytes()),no_backups=True,no_releases=True,captures=0,
        scope='Four actual Downloads controller starts and41-row MusicTest must match private controller and observation hashes. No full-campaign claim.')
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    def compare(actual,reference):
        assert actual['passed']and actual['mode']=='downloads'
        assert [r['name']for r in actual['cases']]==[r['name']for r in reference['cases']]
        for a,b in zip(actual['cases'],reference['cases']):
            assert a['result']['script_SHA256']==b['result']['script_SHA256'],('Actual controller bytes',a['name'])
            assert a['result']['receipt_SHA256']==b['result']['receipt_SHA256'],('Actual observations',a['name'])
            assert a['original_source']==b['original_source']
    save()
    try:
        rom.write_bytes(image);target.write_bytes(image);q['installed']=True
        q['post_patch_guard']=N.N.Base.check(rom);assert not q['post_patch_guard']['matching_patch_files']
        # The versioned adapter exposes both paths explicitly, so each run
        # shares this one owned receipt. Retain each observation in q before
        # the next run; no nested runner or stray menu file is needed.
        with patch.object(N,'OUT',OUT),patch.object(N,'MENU_OUT',OUT):
            N.run('downloads',list(N.N.NAMES));actual=json.loads(OUT.read_bytes())
            q['actual_native']=actual;save();compare(actual,private)
            N.run('downloads',list(N.N.NAMES),menu=True);actual=json.loads(OUT.read_bytes())
            q['actual_menu']=actual;save();compare(actual,menu)
        q['final_patch_guard']=N.N.Base.check(rom);assert not q['final_patch_guard']['matching_patch_files']
        assert rom.read_bytes()==target.read_bytes()==image and C.inverse(image)==raw
        q['passed']=True
    except BaseException as error:
        q['failure']=repr(error)
        if OUT.exists():q['last_native_attempt']=json.loads(OUT.read_bytes())
        rom.write_bytes(raw);target.write_bytes(raw);q['installed']=False
        assert rom.read_bytes()==target.read_bytes()==raw and N.N.Base.check(rom)==guard
        raise
    finally:
        save();print('FF_DELIVERY '+json.dumps(dict(passed=q['passed'],installed=q['installed'],SHA256=C.H(OUT.read_bytes()))),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--source-sha',required=True);install(ap.parse_args().source_sha)
