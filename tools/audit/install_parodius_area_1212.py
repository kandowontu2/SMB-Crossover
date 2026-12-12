"""Verify the combined area tests, replace one local nightly and play from it."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import sys

import run_ff_playlists_native_1211 as FF
import run_parodius_area_native_1212 as Test

C,H=Test.C,Test.H
B=Test.Open.B
PIN='ae2ea6efc0c16b97369514181617d1831032936bd464e181a990200eb319687f'
OUT=C.ROOT/'build/pa-area-delivery-1212/receipt.json'
PROOFS=('pa-host','pa-fast','parodius-core','parodius-retire','parodius-player-savings',
        'pa-area-native','pa-area-mix','pa-ff-rooms','pa-all-heroes','pa-irq-verified','parodius-retire-lifecycle')


def proof(name):
    return C.ROOT/'docs/qa'/(name+'-1212.json')


def verify(raw,image):
    assert H(image)==PIN and H(raw)==C.PARENT and C.inverse(image)==raw
    assert len(image)==len(raw)==2097168 and image[:16]==raw[:16] and image[16+1048576:]==raw[16+1048576:]
    checks={}
    hashes={}
    for name in PROOFS:
        data=proof(name).read_bytes()
        hashes[name]=H(data)
        r=checks[name]=json.loads(data)
        assert r['passed'],name
        for key,value in r.get('bindings',{}).items():
            path=Path(key)
            if len(path.parts)==1:path=Path(__file__).parent/path
            if not path.is_absolute():path=C.ROOT/path
            assert H(path.read_bytes())==value,(name,key)
    assert checks['pa-host']['candidate_SHA256']==C.Fast.BASE
    assert checks['pa-fast']['ROM_SHA256']==C.HOST
    assert checks['parodius-core']['all22_tracks_source_bridge_qualified']
    prior=C.Fast.Prior.compose(raw)
    savings=checks['parodius-player-savings']
    assert H(prior)==savings['parent_SHA256'] and len(savings['tracks'])==22
    assert H(C.Page.fast_image(prior))==savings['proposed_SHA256']
    for key in PROOFS[3:]:
        if key=='parodius-player-savings':continue
        row=checks[key]
        assert row.get('ROM_SHA256',row.get('candidate_SHA256'))==PIN,key
    assert len(checks['pa-irq-verified']['cases'])==14
    assert len(checks['parodius-retire-lifecycle']['rows'])==3
    assert len(checks['pa-all-heroes']['rows'])==41
    assert checks['pa-ff-rooms']['identical_pitch_sequences']==20
    assert checks['pa-area-mix']['different_from_idle']==105
    q=checks['pa-area-native']
    assert q['parent_SHA256']==C.PARENT and q['inverse']
    for key in ('rooms','menu','loops','openings'):
        assert q[key]['passed']and q[key]['ROM_SHA256']==PIN
    assert len(q['rooms']['cases'])==15 and len(q['openings']['cases'])==11
    assert q['menu']['distinct_pitch_signatures']==7 and q['loops']['total_ticks']==24525
    assert q['loops']['max_NMI_cycles']<29780 and len(q['loops']['rows'])==7
    baseline=json.loads(proof('rogue-next-delivery').read_bytes())
    assert baseline['passed'] and baseline['installed']and baseline['candidate_SHA256']==C.PARENT
    return q,hashes,baseline['FF']


def main():
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    raw=B.ROM.read_bytes()
    before=B.check(B.ROM)
    idle=script.read_bytes()
    assert not before['matching_patch_files'] and idle.startswith(b'-- Shared Mesen queue idle.')
    assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    image=C.compose(raw)
    trial,hashes,ff=verify(raw,image)
    print('QUALIFIED',PIN,flush=True)
    if sys.argv[1:]==['--check']:return
    assert sys.argv[1:]==['--install']
    q=dict(passed=False,installed=False,parent_SHA256=H(raw),candidate_SHA256=PIN,pre_guard=before,
           proof_SHA256=hashes,installer_SHA256=H(Path(__file__).read_bytes()),captures=0,backups=0,releases=0,
           scope='Downloads cold starts, Audio Test for all five Parodius areas and all seven FF selections per class. Direct room tests use the private candidate.')
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    assert B.check(B.ROM)==before and target.read_bytes()==B.ROM.read_bytes()==raw
    try:
        B.ROM.write_bytes(image)
        target.write_bytes(image)
        q['post_guard']=B.check(B.ROM)
        assert not q['post_guard']['matching_patch_files']and target.read_bytes()==B.ROM.read_bytes()==image
        print('VERIFIED_DOWNLOADS_BYTES',PIN,flush=True)
        q['openings']=Test.Open.run(image,'downloads',OUT)
        Test.audio_match(trial['openings'],q['openings'],exact=True)
        with patch.object(Test.Short,'C',C),patch.object(Test.Rooms,'C',C):
            q['menu']=Test.Short.run(image,OUT,installed=True)
        assert q['menu']['rows']==trial['menu']['rows']
        version=SimpleNamespace(PIN=PIN,Prev=FF.Latest.Prev)
        with patch.multiple(FF,Area=C,Latest=version,OUT=OUT):
            FF.main()
        current=q['FF']=json.loads(OUT.read_bytes())
        assert current['passed']and current['ROM_SHA256']==PIN and len(current['rows'])==28
        assert current['original_calls']==8764 and current['distinct_pitch_signatures']==14
        for a,b in zip(current['rows'],ff['rows']):
            # The optimized shared owner changes cycle counts. Compare music,
            # playback cadence, display and all reported source states.
            assert {k:v for k,v in a.items() if k!='max_NMI_cycles'}=={k:v for k,v in b.items() if k!='max_NMI_cycles'}
            assert a['max_NMI_cycles']<29780
        q['final_guard']=B.check(B.ROM)
        assert not q['final_guard']['matching_patch_files']
        assert target.read_bytes()==B.ROM.read_bytes()==image and script.read_bytes()==idle
        assert set(B.SHARED.iterdir())=={target,script}
        q.update(passed=True,installed=True,paired_openings=11,FF_selections=28,Parodius_selections=15)
    except BaseException as e:
        q['failure']=repr(e)[:520]
        B.ROM.write_bytes(raw)
        target.write_bytes(raw)
        assert target.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==before
        raise
    finally:
        save()
        print('DELIVERY',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
