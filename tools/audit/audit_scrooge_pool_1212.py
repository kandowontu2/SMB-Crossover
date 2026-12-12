"""Post-Scrooge residual music space. Addresses are half-open file offsets."""
from pathlib import Path
import json
import compose_scrooge_fast_1212 as C

OUT=C.ROOT/'build/scrooge-pool-1212/receipt.json'
H=C.H


def audit(raw,image):
    p=C.program()['sc']
    free=sorted((a,z) for a,z in p['free'] if z>a)
    placed=sorted((f['offset'],f['offset']+len(f['data'])) for f in p['fragments'])
    pool=C.Core.pool()
    retained=[t['new_span']for t in C.Host.Joint.authority()['packing']['placements']if t['id'] not in (29,47)]
    assert len(retained)==52
    remaining=sum(z-a for a,z in free)
    used=sum(z-a for a,z in placed)
    assert remaining+used==sum(z-a for a,z in pool)
    assert used==2248+4104
    assert all(b<=x for (a,b),(x,y) in zip(sorted(free+placed),sorted(free+placed)[1:]))
    spans=[]
    for a,z in free:
        assert image[a:z]==raw[a:z]
        bank=(a-16)//8192
        assert bank==(z-17)//8192
        assert all(z<=x or a>=y for x,y in retained)
        assert all(z<=C.off(b,x)or a>=C.off(b,y)for b,x,y in C.Core.RESERVED)
        spans.append(dict(bank=bank,file=[a,z],size=z-a,SHA256=H(image[a:z])))
    assert C.inverse(image)==raw
    return dict(passed=True,candidate_SHA256=H(image),parent_SHA256=H(raw),
        bindings={Path(p).name:H(Path(p).read_bytes())for p in (__file__,C.__file__,C.Core.__file__,C.Writer.__file__,C.Loan.__file__)},
        score_bytes=4104,player_bytes=2248,unused_bytes=remaining,largest_gap=max(z-a for a,z in free),
        file_offsets_exclusive=True,untouched_spans=spans,
        scope='Only unused fragments of the approved Scrooge score and player pool. Excludes all host, bridge and Darkwing reservations and unused bank 51 helper candidates.')


if __name__=='__main__':
    raw=C.parent()
    q=audit(raw,C.compose(raw))
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print(q['candidate_SHA256'],q['unused_bytes'],q['largest_gap'])
