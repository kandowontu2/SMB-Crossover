"""Measure the shared loader's copy cost. Private CPU study, no ROM output."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch
import qualify_common_cold_verify_pair_1215 as Q


def candidate(raw):
    at=Q.Change.AT
    old=Q.Change.images()[1]
    assert raw[at:at+139]==old
    # Study only: test the observed zero-low pointer input explicitly.
    assert old[17:19]==bytes.fromhex('8403')
    head=old.index(bytes.fromhex('ad07209103c8d0f8e604cad0f3'))
    code=bytearray(old[:17]+old[19:head]+old[head:head+6]*2+
                   bytes.fromhex('d0f2e604cad0ed')+old[head+13:-6]+old[-2:])
    assert len(code)==139 and old[-6:-2]==b'\xea'*4
    # Retarget each failure and the next-row branch after expansion.
    for pos in (code.index(bytes.fromhex('d103d0'))+2,
                code.index(bytes.fromhex('d103d0'),head)+2,
                code.rindex(bytes.fromhex('d103d0'))+2):
        assert 0<=137-pos-2<=127
        code[pos+1]=137-pos-2
    row=code.index(bytes.fromhex('a203a505c8'))
    assert code[-5]==0xd0
    code[-4]=(row-(len(code)-3))&255
    return raw[:at]+bytes(code)+raw[at+139:],{0xaf40+i for i in range(head,len(code)) if code[i:i+2]==b'\xd1\x03'}


def run(output):
    raw=Q.T.ROM.read_bytes()
    image,heads=candidate(raw)
    assert len(heads)==2
    original=Q.compare_heads
    rows=[]
    with patch.object(Q,'compare_heads',lambda r:heads if r is image else original(r)):
        for name in Q.SPECS:
            seed,entry=Q.seed(raw,name)
            assert seed.memory[3]==0
            a,left=Q.execute(seed,raw)
            b,right=Q.execute(seed,image)
            Q.equal(a.memory,b.memory,left,right,name)
            saved=left['CPU']-right['CPU']
            assert saved>0 and right['verified_bytes']==entry['rows']*1024
            rows.append(dict(name=name,entry=entry,cycles_saved=saved,base=left,trial=right))
            print(name,saved,flush=True)
    path=output/'receipt.json'
    data=json.loads(path.read_bytes())
    data['Common_copy_pairs_1215']=dict(parent=Q.Change.H(raw),trial=Q.Change.H(image),
        rows=rows,source_only=True,requires_zero_R0=True,installable=False)
    path.write_text(json.dumps(data,separators=(',',':'))+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args().output)
