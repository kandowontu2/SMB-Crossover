"""Compare the first 64 native 1-1 updates with the installed predecessor."""
import json
from pathlib import Path

import verify_sky_menu_1212 as Menu

O,C=Menu.O,Menu.C
OUT=C.ROOT/'build/sky-openings-native-1212/receipt.json'
BASE_SHA='19417c7889a2487f775d7b9a28d8a79499cf9dfa22d15b003f369676e45b4233'


def compare(image,mode,out):
    q=O.controls(image,mode,out)
    q['passed']=False
    try:
        assert C.H(O.BASE.read_bytes())==BASE_SHA
        base=json.loads(O.BASE.read_bytes())
        assert base['passed'] and base['ROM_SHA256']==C.PARENT
        checks={}
        for name,row in q['cases'].items():
            prev=base['cases'][name]
            assert row['lag']==prev['lag'],('Lag change',name,row['lag'],prev['lag'])
            assert row['first64_APU_SHA256']==prev['first64_APU_SHA256'],('Hardware audio changed',name)
            checks[name]=dict(lag=row['lag'],matches_parent=True)
        assert set(checks)==set(O.NAMES)
        q.update(passed=True,controls=checks,baseline_SHA256=BASE_SHA,adapter_SHA256=C.H(Path(__file__).read_bytes()))
    except BaseException as e:
        q['failure']=repr(e)[:600]
        raise
    finally:
        out.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('SKY_COMPARISON',q['passed'],C.H(out.read_bytes()),flush=True)
    return q


if __name__=='__main__':
    raw=C.parent()
    image=C.compose(raw)
    assert C.inverse(image)==raw
    print('OPENINGS_TEST',C.H(image),flush=True)
    compare(image,'candidate',OUT)
