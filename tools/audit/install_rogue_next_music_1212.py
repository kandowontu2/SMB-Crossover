"""Reuse the guarded eight-opening and 28-selection installer on the C97 follow-up."""
import json
from pathlib import Path
from unittest.mock import patch
import install_rogue_reader_music_1212 as Delivery
import qualify_rogue_next_music_1212 as Checks

C,PIN,H=Checks.C,Checks.PIN,Checks.H
OUT=C.ROOT/'build/rogue-next-delivery-1212/receipt.json'
PROOFS={**Checks.PROOFS,'rogue-next-qualified':'ff60b3f562f0758425fba63e3609bf2b2981055f3466c6a36baa7080d2f0b057'}


def verify(raw,image):
    assert H(raw)==C.PARENT and H(image)==PIN and C.inverse(image)==raw
    assert len(raw)==len(image) and sum(x!=y for x,y in zip(raw,image))==6
    base=Checks.proofs()
    data=(C.ROOT/'docs/qa/rogue-next-qualified-1212.json').read_bytes()
    assert H(data)==PROOFS['rogue-next-qualified']
    r=json.loads(data)
    assert r['passed'] and r['candidate_SHA256']==PIN and r['parent_SHA256']==C.PARENT
    assert all(H(Path(p).read_bytes())==h for p,h in r['bindings'].items())
    assert r['irq']==dict(passed=True,points=165,vectors=330)
    trial=r['openings']
    assert trial['passed'] and trial['mode']=='candidate' and trial['ROM_SHA256']==PIN
    assert len(trial['cases'])==8
    assert all(H(Path(p).read_bytes())==h for p,h in trial['bindings'].items())
    assert r['proof_SHA256']==Checks.PROOFS
    cloud=json.loads((C.ROOT/'docs/qa/rogue-next-native-1212.json').read_bytes())
    deltas={v['stage']:v['delta'] for v in cloud['cases']}
    assert deltas=={'2-1':-2,'3-1':-2,'5-2':-3,'6-2':0}
    return trial,base['FF'],deltas


def main():
    with patch.multiple(Delivery,Open=Checks,C=C,PIN=PIN,OUT=OUT,PROOFS=PROOFS,verify=verify):
        Delivery.main()
    if OUT.is_file():
        record=json.loads(OUT.read_bytes())
        assert record['installed'] and record['passed'] and record['candidate_SHA256']==PIN
        record['adapter_SHA256']=H(Path(__file__).read_bytes())
        OUT.write_text(json.dumps(record,separators=(',',':'))+'\n')
        print('NEXT_FINAL',H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
