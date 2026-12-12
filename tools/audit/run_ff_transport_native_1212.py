"""Compare exact-input native openings for the narrower FF wrapper."""
from pathlib import Path
from unittest.mock import patch
import json
import compose_ff_transport_1212 as C
import run_tmnt_baseline_1212 as Open

H,B=C.H,Open.B
PARENT=C.PARENT
PIN='07a763da6d487780ecdfbe081d57ec534e84dde1c3a547a7d2c0f9c0818b065b'
OUT=C.ROOT/'build/ff-transport-native-1212/receipt.json'
NAMES=('FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF','LEONARDO','KIRBY','SMB3 MARIO','PIT','MARIO','DARKWING DUCK')


def run(image,out=OUT,installed=False):
    assert H(image)==PIN
    with patch.object(Open,'PARENT',C.PARENT):
        q=Open.run(image,'downloads'if installed else'candidate',out,NAMES)
    q['passed']=False
    try:
        old=json.loads((C.ROOT/'docs/qa/tmnt-opening-1212.json').read_bytes())
        assert old['passed']and old['ROM_SHA256']==C.PARENT
        for name,row in q['cases'].items():
            before=old['cases'][name]
            assert row['APU_SHA256']==before['APU_SHA256']and row['writes']==before['writes'],name
            row['previous_lag']=before['lag']
            assert row['lag']<=before['lag'],(name,row['lag'],before['lag'])
        q['bindings']={Path(p).name:H(Path(p).read_bytes())for p in (__file__,C.__file__,Open.__file__)}
        q['passed']=True
    finally:out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    return q


if __name__=='__main__':run(C.compose(C.parent()))
