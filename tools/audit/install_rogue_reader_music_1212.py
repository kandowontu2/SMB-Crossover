"""Install the tested private MMC5 music update and replay from Downloads."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import sys

import check_rogue_reader_openings_1212 as Open
import install_sky_music_1212 as Previous

C,FF,B=Open.C,Previous.FF,Open.O.B
H,PIN=C.H,Open.R.PIN
OUT=C.ROOT/'build/rogue-reader-delivery-1212/receipt.json'
PROOFS={
    'sky-music-delivery':Open.BASE,
    'rogue-sky-music':'f5fd14869acae8699a51e7b929afb63e487f6f799f8f0365e46ded4ee36f7438',
    'rogue-sky-gate':'bcc3aa8eb7dfc6a709958d8e4205f3a429cad157e6a1f2da528b856e4f2e304b',
    'rogue-audio-entries':'306131d79af0f815029cb3862e9c78f9d11b99066712942b4db0c34a1710cab0',
    'rogue-fast-music':'38afb93e45eba115930e0be7130a108395fce8387f8000ea7150a4141791c8e6',
    'rogue-reader-music':'f8462659a5e5a265d67bf2fee25f5d8b39dbe19463c4eb0b8399720d5c47af3d',
    'rogue-combined-scenes':'07d584a75d0f203bf6e67e150b8c7b12bcd94385d8c2ea904ff6235481537b33',
    'rogue-reader-native':Open.SKY,
    'rogue-long-music':'9a56dfb56611327695f63ee0f219b9f6a1d18495d093e16685b10df314db0e2f',
    'rogue-reader-openings':'9ccd744c4d6e6ba544617e0b1d4a7352f12bcb80b89717115ef11264fd19d8db',
    'ff-area-rooms':'6ed1b29fea4e2ac0e161bf86e4504ceb448d48e40611387d15a1cfcc2a256d3b',
}


def verify(raw,image):
    assert H(raw)==C.PARENT and H(image)==PIN and C.inverse(image)==raw and len(raw)==len(image)
    proofs={}
    for name,digest in PROOFS.items():
        data=(C.ROOT/'docs/qa'/(name+'-1212.json')).read_bytes()
        assert H(data)==digest,name
        p=proofs[name]=json.loads(data)
        assert p['passed']
        for k,v in p.get('bindings',{}).items():
            assert H((C.ROOT/k).read_bytes())==v,k
    for name in ('rogue-sky-music','rogue-sky-gate','rogue-audio-entries'):
        assert proofs[name]['candidate_SHA256']==C.Fast.PARENT
    assert proofs['rogue-sky-gate']['irq']['total']==1070
    assert proofs['rogue-fast-music']['fast_component']['candidate_SHA256']==C.FAST
    for name in ('rogue-reader-music','rogue-combined-scenes','rogue-reader-native','rogue-long-music'):
        assert proofs[name]['candidate_SHA256']==PIN
    assert proofs['rogue-reader-music']['irq']['vectors']==478
    assert proofs['rogue-reader-music']['reader']['calls']==4224
    stages=proofs['rogue-combined-scenes']['stages']
    assert stages['controls']['complete_pairs']==212
    assert sum(r['paired_ticks'] for r in stages['scene_pairs']['rows'])==1440
    for name in ('rogue-reader-native','rogue-long-music'):
        result=proofs[name]
        cases=(result if name=='rogue-long-music' else result['worlds'])['cases']
        assert len(cases)==8
        for a,z in zip(cases[::2],cases[1::2]):
            assert a['pitch']!=z['pitch'] and a['stage']==z['stage'] and a['theme']!=z['theme']
    # Preserve individual timings as well as aggregate performance.
    long=proofs['rogue-long-music']['cases']
    deltas={a['stage']:z['duration']-a['duration'] for a,z in zip(long[::2],long[1::2])}
    assert deltas=={'2-1':-64,'3-1':9,'5-2':-63,'6-2':5}
    trial=proofs['rogue-reader-openings']
    assert trial['adapter_SHA256']==H(Path(Open.__file__).read_bytes())
    assert trial['ROM_SHA256']==PIN and trial['identical_lag_and_APU']==8 and trial['mode']=='candidate'
    assert proofs['ff-area-rooms']['ROM_SHA256']==C.PARENT
    ff=proofs['sky-music-delivery']['FF']
    assert ff['ROM_SHA256']==C.PARENT
    return trial,ff,deltas


def main():
    rom=B.ROM
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    guard=B.check(rom)
    raw=rom.read_bytes()
    idle=script.read_bytes()
    assert not guard['matching_patch_files'] and idle.startswith(b'-- Shared Mesen queue idle.')
    assert set(B.SHARED.iterdir())=={target,script} and target.read_bytes()==raw
    image=C.compose(raw)
    trial,ff,deltas=verify(raw,image)
    print('QUALIFIED',PIN,deltas,flush=True)
    if sys.argv[1:]==['--check']:return
    assert sys.argv[1:]==['--install']
    q=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=PIN,pre_guard=guard,
           proof_SHA256=PROOFS,installer_SHA256=H(Path(__file__).read_bytes()),captures=0,backups=0,releases=0,
           private_room_frame_deltas_for_192_updates=deltas,scope='Eight Downloads 1-1 openings plus 28 FF Audio Test selections. Cloud-room timing uses private level-select redirects, no vine traversal.')
    def save():
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    assert target.read_bytes()==rom.read_bytes()==raw and B.check(rom)==guard
    try:
        rom.write_bytes(image)
        target.write_bytes(image)
        q['post_guard']=B.check(rom)
        assert not q['post_guard']['matching_patch_files'] and rom.read_bytes()==target.read_bytes()==image
        print('VERIFIED_DOWNLOADS_BYTES',PIN,flush=True)
        q['openings']=Open.controls(image,'downloads',OUT)
        for name,case in trial['cases'].items():
            Previous.matches(case['result'],q['openings']['cases'][name]['result'])
        version=SimpleNamespace(PIN=PIN,Prev=Previous.Menu.V.A.Prev)
        with patch.multiple(FF,Area=C,Latest=version,OUT=OUT):
            FF.main()
        current=q['FF']=json.loads(OUT.read_bytes())
        assert current['passed'] and current['ROM_SHA256']==PIN and len(current['rows'])==28
        assert current['rows']==ff['rows'] and current['original_calls']==8764 and current['distinct_pitch_signatures']==14
        q['final_guard']=B.check(rom)
        assert not q['final_guard']['matching_patch_files']
        assert rom.read_bytes()==target.read_bytes()==image and script.read_bytes()==idle
        assert set(B.SHARED.iterdir())=={target,script}
        q.update(passed=True,installed=True,paired_openings=8,FF_selections=28)
    except BaseException as err:
        q['failure']=repr(err)[:600]
        rom.write_bytes(raw)
        target.write_bytes(raw)
        assert rom.read_bytes()==target.read_bytes()==raw and B.check(rom)==guard
        raise
    finally:
        save()
        print('DELIVERY',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
