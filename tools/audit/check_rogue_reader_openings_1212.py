"""Eight gameplay controls with the stable Rogue timing candidate."""
from unittest.mock import patch
from pathlib import Path
import json

import run_rogue_reader_music_1212 as R
import check_sky_openings_1212 as O

C=R.C
OUT=C.ROOT/'build/rogue-reader-openings-1212/receipt.json'
ROSTER=('ROGUE DAWN',)+O.NAMES
BASE='55266ed7c4b377d128e510e1ab0104e9a5acab7fcec17c03213fcfc386a13765'
SKY='6c3ce659dd597defa3cc24a9ab3109cb3cd155d2940e816f4671e0603ad65036'


def controls(image,mode,out):
    assert C.H(image)==R.PIN
    base=C.ROOT/'docs/qa/sky-music-delivery-1212.json'
    sky=C.ROOT/'docs/qa/rogue-reader-native-1212.json'
    assert C.H(base.read_bytes())==BASE and C.H(sky.read_bytes())==SKY
    original=json.loads(base.read_bytes())
    assert original['installed'] and original['candidate_SHA256']==C.PARENT
    expected=original['openings']['cases']
    e=json.loads(sky.read_bytes())
    assert e['passed'] and e['candidate_SHA256']==R.PIN
    ground=e['starts']['cases'][0]
    assert not ground['redirected'] and ground['version']=='current'
    expected['ROGUE DAWN']=dict(lag=ground['lag'],first64_APU_SHA256=ground['APU'])
    with patch.multiple(O,M=C,NAMES=ROSTER):
        q=O.controls(image,mode,out)
    q.update(passed=False,adapter_SHA256=C.H(Path(__file__).read_bytes()),previous=BASE,sky=SKY)
    try:
        assert set(q['cases'])==set(expected)==set(ROSTER)
        for name,r in q['cases'].items():
            a=expected[name]
            assert r['lag']==a['lag'] and r['first64_APU_SHA256']==a['first64_APU_SHA256'],name
        q.update(passed=True,identical_lag_and_APU=8)
    except BaseException as err:
        q['failure']=repr(err)[:480]
        raise
    finally:
        out.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('ROGUE_CONTROLS',q['passed'],C.H(out.read_bytes()),flush=True)
    return q


if __name__=='__main__':
    controls(C.compose(C.parent()),'candidate',OUT)
