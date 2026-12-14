"""Four TMNT playlists. Reconstruct prior data from the original project sources."""
from pathlib import Path
from unittest.mock import patch
import json
import review_tmnt_extra_lease_current_1212 as Lease
import compose_tmnt_joint_1212 as Joint
import component_turtle_scores_1213 as Scores
import component_turtle_selector_1213 as Selector

H,off,ROOT=Lease.H,Lease.off,Lease.ROOT
OUT=ROOT/'build/turtle-compose-1213/receipt.json'

def inverse(image):
    data=bytearray(image)
    original=Lease.Holes.C.Kirby.V1.source()[0][128:]
    for bank,a,z in Scores.SPANS:
        pos=(bank-104)*8192+(a&8191)
        data[off(bank,a):off(bank,a)+z-a]=original[pos:pos+z-a]
    old=Joint.Fast.program()['helper']['images']['TN_HOST_HELPER']
    dw=Joint.Dw.program()['old']['source_payload']
    a=off(50,0xc3da)
    data[a:a+len(old)]=old
    data[a+len(old):off(50,0xc76f)]=dw[0x23da+len(old):0x276f]
    assert H(data)==Lease.CURRENT,H(data)
    return bytes(data)

def verify_ranges(raw):
    assert H(raw)==Lease.CURRENT
    assert set(Lease.SPANS)<=set(Scores.SPANS)
    assert sum(z-a for _,a,z in Scores.SPANS)==2411
    Lease.Holes.sites(raw)
    assert all(raw[off(38,0xc0fc)+i]&127 not in (104,107) for i in range(66))
    occupied=set(Lease.Packed.plan()[1])
    for bank,a,z in Scores.SPANS:
        assert bank==(104 if a<0xa000 else 107) and a<z
        assert occupied.isdisjoint(range(a,z))
        occupied.update(range(a,z))
    with patch.object(Lease,'SPANS',Scores.SPANS):
        return Lease.keeper_review(raw)

def compose(raw):
    assert H(raw)==Lease.CURRENT
    data=Selector.apply(raw)
    assert data[:off(50,0xc3da)]==raw[:off(50,0xc3da)]
    assert data[off(50,0xc76f):]==raw[off(50,0xc76f):]
    scores=Scores.apply(raw)
    a,z=off(50,0xc3da),off(50,0xc76f)
    assert scores[a:z]==raw[a:z]
    result=scores[:a]+data[a:z]+scores[z:]
    assert inverse(result)==raw
    return result

if __name__=='__main__':
    raw=Lease.ROM.read_bytes()
    review=verify_ranges(raw)
    image=compose(raw)
    proof=dict(passed=True,parent=H(raw),candidate=H(image),reversible=True,keeper_review=review,
               changes=sum(a!=b for a,b in zip(raw,image)),spans=Scores.SPANS,
               bindings={Path(f).name:H(Path(f).read_bytes()) for f in (__file__,Scores.__file__,Selector.__file__)})
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(proof,separators=(',',':'))+'\n')
    print(H(image))
