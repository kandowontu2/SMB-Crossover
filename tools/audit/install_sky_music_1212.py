"""Verify source proofs and replay the combined MMC5 music build from Downloads."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json

import verify_sky_openings_1212 as Open
import run_ff_playlists_native_1211 as FF

Menu,C=Open.Menu,Open.C
B=Menu.V.B
H,ROOT=C.H,C.ROOT
OUT=ROOT/'build/sky-music-delivery-1212/receipt.json'
PIN='f1574e42292dad7bd9d22ac365419ddb1b649a1965d2c21c2152ac619973a630'
PROOFS={
    'mega-sky-music-1212':'ce6c92f4bb637690b450371e3127c7812eb6b628f1a62b109dc2324b6a7a6431',
    'proto-area-music-1212':'1f7b678ddf807988101bba5c2a5b6cc65ed6d0a85d1671a835486bf910326981',
    'samus-sky-music-1212':'bef4d055a0ab9c6161d17fd5e8151acd41634757525d3f03fb402ad05078f630',
    'sky-music-baseline-1212':Menu.BASE_SHA,
    'sky-openings-baseline-1212':Open.BASE_SHA,
    'sky-music-native-1212':'d351731d35fcd07922a7da756d11712fdedbab3fc47ffa5b56660b4da1699d31',
    'sky-openings-native-1212':'486e6140c2e3c08834eef7cd683cc44fe1fbf7dff1d85d7ac14ef96bc01b824b',
    'sky-music-irq-1212':'0d495021e62561b2cae4cbddc6c4d1f6c75d39054ec2842b7fb9da8dee4c9e66',
    'ff-playlists-native-1211':'4dfba307a777f00b22443120a1b5701f2d54b8814466df6de3966e85336f9b41',
}


def verify_proofs(raw,image):
    assert H(raw)==C.PARENT and C.inverse(image)==raw and H(image)==PIN
    docs={}
    for name,digest in PROOFS.items():
        p=ROOT/'docs/qa'/(name+'.json')
        assert H(p.read_bytes())==digest,name
        q=docs[name]=json.loads(p.read_bytes())
        assert q['passed'] and q.get('writer_stopped',True),name
        for k,h in q['bindings'].items():
            assert H((ROOT/k).read_bytes())==h,k
    irq=docs['sky-music-irq-1212']
    assert irq['candidate_SHA256']==PIN and sum(r['vectors'] for r in irq['cases'].values())==326
    for (source,banks),name in zip(C.COMPONENTS,PROOFS):
        q=docs[name]
        q=q.get('construction',q)
        assert q['candidate_SHA256']==irq['components'][source.__name__]==H(source.compose(raw))
        assert q['parent_SHA256']==C.PARENT
    om=docs['sky-openings-native-1212']
    assert om['ROM_SHA256']==PIN and om['adapter_SHA256']==H(Path(Open.__file__).read_bytes())
    mm=docs['sky-music-native-1212']
    assert mm['candidate_SHA256']==PIN and mm['mode']=='candidate' and mm['validation']==Menu.validate(mm)
    return mm,om,docs['ff-playlists-native-1211']


def matches(a,b):
    for key in ('script_SHA256','receipt_SHA256','emulator_SHA256','ROM_SHA256'):
        assert a[key]==b[key],key


def main():
    rom=B.ROM
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script}
    guard=B.check(rom)
    raw=rom.read_bytes()
    previous=script.read_bytes()
    assert not guard['matching_patch_files'] and target.read_bytes()==raw and H(raw)==C.PARENT
    assert previous.startswith(b'-- Shared Mesen queue idle.')
    image=C.compose(raw)
    mm,om,ff=verify_proofs(raw,image)
    q=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=PIN,pre_guard=guard,
           proof_SHA256=PROOFS,installer_SHA256=H(Path(__file__).read_bytes()),captures=0,backups=0,releases=0)
    def save():
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        assert rom.read_bytes()==target.read_bytes()==raw and B.check(rom)==guard
        rom.write_bytes(image)
        target.write_bytes(image)
        q['post_guard']=B.check(rom)
        assert rom.read_bytes()==image and not q['post_guard']['matching_patch_files']
        print('WRITTEN_VERIFIED',PIN,flush=True)
        q['menu']=Menu.run(image,'downloads',OUT)
        matches(mm['result'],q['menu']['result'])
        q['openings']=Open.compare(image,'downloads',OUT)
        for name,case in om['cases'].items():
            matches(case['result'],q['openings']['cases'][name]['result'])
        version=SimpleNamespace(PIN=PIN,Prev=Menu.V.A.Prev)
        with patch.multiple(FF,Area=C,Latest=version,OUT=OUT):
            FF.main()
        current=q['FF']=json.loads(OUT.read_bytes())
        assert current['passed'] and current['ROM_SHA256']==PIN and len(current['rows'])==28
        assert current['rows']==ff['rows'] and current['distinct_pitch_signatures']==14 and current['original_calls']==8764
        q['final_guard']=B.check(rom)
        assert not q['final_guard']['matching_patch_files']
        assert rom.read_bytes()==target.read_bytes()==image and script.read_bytes()==previous
        assert set(B.SHARED.iterdir())=={target,script}
        q.update(installed=True,passed=True,area_selections=15,FF_selections=28,paired_openings=7)
    except BaseException as e:
        q['failure']=repr(e)[:630]
        rom.write_bytes(raw)
        target.write_bytes(raw)
        assert rom.read_bytes()==target.read_bytes()==raw and B.check(rom)==guard
        raise
    finally:
        save()
        print('DELIVERY',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
