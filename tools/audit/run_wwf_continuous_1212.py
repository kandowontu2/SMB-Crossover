"""Verify new room themes and unchanged opening audio for each WWF identity."""
from unittest.mock import patch
from pathlib import Path
import json
import compose_wwf_continuous_1212 as C
import run_wwf_music_rooms_1212 as Trial

OUT=C.ROOT/'build/wwf-continuous-1212/receipt.json'
B,H=Trial.B,C.H
PIN='49c43b0fa56d658f24d90db10f95c3d694e3bd48c547862752910734a3b2b5f8'


def run(image,out=OUT,installed=False):
    assert H(image)==PIN
    old=json.loads((C.ROOT/'docs/qa/wwf-rooms-1212.json').read_bytes())
    assert old['passed']and old['ROM_SHA256']==C.OLD and len(old['cases'])==30
    with patch.multiple(Trial,C=C,PIN=PIN):
        q=Trial.run(image,out,installed)
    q['passed']=False
    try:
        for i,r in enumerate(q['cases']):
            before=old['cases'][i]
            assert (r['name'],r['area'],r['theme'])==(before['name'],before['area'],before['theme'])
            assert r['lag']<=before['lag']
            if r['area']=='ground':
                assert r['lag_delta']<=0 and r['ground_audio_unchanged'] and len(r['driver']['inits'])==1,r['name']
            else:
                assert r['pitch_SHA256']==before['pitch_SHA256']and r['driver']['inits']==before['driver']['inits'],r['name']
        q['bindings'][Path(__file__).name]=H(Path(__file__).read_bytes())
        q.update(passed=True,all_six_ground_tracks_continuous=True,ground_audio_unchanged=True)
    except BaseException as e:q['failure']=repr(e)[:500];raise
    finally:out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    return q


if __name__=='__main__':run(C.compose(C.parent()))
