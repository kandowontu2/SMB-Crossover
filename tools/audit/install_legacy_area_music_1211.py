"""Replace Downloads, reproduce 30 menu selections and replay all 28 FF cues."""
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import run_legacy_area_music_1211 as Test
import run_ff_playlists_native_1211 as FF

C,B=Test.C,Test.B
OUT=C.ROOT/'build/legacy-area-music-delivery-1211/receipt.json'
PROOFS={
    'legacy-area-music-source':'c8c352624913f604431c54e7fa2a1e977ba50460c16d58bca43602051a9d50a7',
    'legacy-area-music-native':'75840bb8b15e6afd64c39fb440cdfd47eb6bd0c75f9ffe0c55a4f5c941915371',
    'ff-playlists-native':'4dfba307a777f00b22443120a1b5701f2d54b8814466df6de3966e85336f9b41',
}


def proof(key):
    data=(C.ROOT/f'docs/qa/{key}-1211.json').read_bytes()
    assert C.H(data)==PROOFS[key]
    q=json.loads(data)
    assert q['passed']
    for p,h in q['bindings'].items():
        assert C.H(Path(p).read_bytes())==h,p
    return q


def main():
    source,private,previous=[proof(k) for k in PROOFS]
    assert previous['ROM_SHA256']==C.PARENT and len(previous['rows'])==28
    assert source['changed']==[220453,220455,236839] and set(source['rows'])==set(C.HEROES)
    for item in (source,private):
        assert item['parent_SHA256']==C.PARENT and item['candidate_SHA256']==Test.PIN
    assert private['mode']=='candidate' and private['audio_ticks']==20193
    rom=B.ROM
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script}
    raw=rom.read_bytes()
    guard=B.check(rom)
    assert not guard['matching_patch_files'] and C.H(raw)==C.PARENT and target.read_bytes()==raw
    image=C.compose(raw)
    assert C.H(image)==Test.PIN and C.inverse(image)==raw
    q=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=Test.PIN,
           proof_SHA256=PROOFS,installer_SHA256=C.H(Path(__file__).read_bytes()),pre_guard=guard,
           captures=0,backups=0,releases=0)
    try:
        assert rom.read_bytes()==raw and target.read_bytes()==raw
        rom.write_bytes(image)
        target.write_bytes(image)
        q['post_guard']=B.check(rom)
        assert not q['post_guard']['matching_patch_files'] and rom.read_bytes()==image
        actual=q['actual']=Test.run('downloads',OUT)
        assert actual['passed']
        for key in ('script_SHA256','receipt_SHA256','emulator_SHA256','ROM_SHA256'):
            assert actual['result'][key]==private['result'][key],key
        version=SimpleNamespace(PIN=Test.PIN,Prev=Test.A.Prev)
        with patch.multiple(FF,Area=C,Latest=version,OUT=OUT):
            FF.main()
        ff=q['FF']=json.loads(OUT.read_bytes())
        assert ff['passed'] and ff['ROM_SHA256']==Test.PIN
        assert ff['rows']==previous['rows'] and ff['distinct_pitch_signatures']==14
        q['final_guard']=B.check(rom)
        assert not q['final_guard']['matching_patch_files']
        assert rom.read_bytes()==target.read_bytes()==image and set(B.SHARED.iterdir())=={target,script}
        q.update(passed=True,installed=True,area_selections_replayed=30,FF_selections_replayed=28)
    except BaseException as exc:
        q['failure']=repr(exc)[:960]
        rom.write_bytes(raw)
        target.write_bytes(raw)
        assert B.check(rom)==guard and rom.read_bytes()==target.read_bytes()==raw
        raise
    finally:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('LEGACY_DELIVERY',q['installed'],C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
