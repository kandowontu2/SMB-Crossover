"""Measure a private six-byte selector change on top of the installed 8929446a."""
import json
from pathlib import Path
from unittest.mock import patch
import run_rogue_long_music_1212 as Long
import compose_rogue_next_music_1212 as C

H=C.H
W=Long.W
OUT=C.ROOT/'build/rogue-next-native-1212/receipt.json'
PIN='adb520b5d99a540b62c74d88ce2cded9d393bcd6cca1bf1e423296bb7b2d9d8b'


def main():
    raw=C.ROM.read_bytes()
    image=C.compose(raw)
    assert C.H(image)==PIN and C.inverse(image)==raw
    base=C.ROOT/'docs/qa/rogue-long-music-1212.json'
    assert H(base.read_bytes())=='9a56dfb56611327695f63ee0f219b9f6a1d18495d093e16685b10df314db0e2f'
    old=json.loads(base.read_bytes())
    assert old['candidate_SHA256']==C.PARENT and old['passed']
    row=Long.B.O.G.Current.Cadence.Previous.roster(image)['ROGUE DAWN']
    b=Long.B
    target,script=b.SHARED/'candidate.nes',b.SHARED/'controller.lua'
    assert set(b.SHARED.iterdir())=={target,script} and target.read_bytes()==raw
    idle=script.read_bytes()
    guard=b.check(b.ROM)
    assert idle.startswith(b'-- Shared Mesen queue idle.') and not guard['matching_patch_files']
    q=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=PIN,cases=[],captures=0,
           bindings={str(Path(p).resolve()):H(Path(p).read_bytes()) for p in
                     (__file__,C.__file__,Long.__file__,W.__file__,base,b.Native.__file__)},
           scope='Private level-select cloud starts. Compare against the prior verified 192-update run on 8929446a.')
    def save():
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        for (world,level,offset,pre),prev in zip(W.CASES,old['cases'][1::2]):
            at=1035633+offset
            assert image[at]==pre and prev['offset']==at and prev['old']==pre
            change=prev['cloud_room']
            scene=image[:at]+bytes([change])+image[at+1:]
            case=dict(room=prev['room'],stage=prev['stage'],version='fast',offset=at,old=pre,cloud_room=change,
                      redirected=True,previous_duration=prev['duration'],previous_lag=prev['lag'])
            q['cases'].append(case)
            with patch.object(W.N,'controller',W.select_world(world,level)):
                Long.launch(scene,row,case)
            assert case['theme']==prev['theme'] and case['cloud']==[3] and case['area']==[1] and case['tones']>0
            case['delta']=case['duration']-prev['duration']
            save()
        assert len(q['cases'])==4 and all(H(Path(k).read_bytes())==v for k,v in q['bindings'].items())
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:560]
        raise
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)
        assert target.read_bytes()==C.ROM.read_bytes()==raw and b.check(b.ROM)==guard
        assert set(b.SHARED.iterdir())=={target,script}
        save()
        print('NEXT_TIMING',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
