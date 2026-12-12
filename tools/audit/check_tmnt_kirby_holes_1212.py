"""Check which of the Kirby raw data pages actually supply the registered tracks."""
import json
from pathlib import Path
from unittest.mock import patch

import review_kirby_page8_reads_1211 as Review
import run_wwf_continuous_1212 as Latest

C,H,ROOT=Review.C,Review.H,Latest.C.ROOT
OUT=ROOT/'build/tmnt-kirby-holes-1212/receipt.json'
PROOF=ROOT/'docs/qa/kirby-page8-read-review-1211.json'
SLOTS=((104,0xa000,0xa044),(104,0xab00,0xc000),(107,0xaa00,0xc000))


def proposed(bank,pc):
    address=0xa000+(pc&8191)
    return any(bank==b and a<=address<z for b,a,z in SLOTS)


def original():
    raw=Latest.C.compose(Latest.C.parent())
    assert H(raw)==Latest.PIN
    return raw


def geometry(raw):
    proof=json.loads(PROOF.read_bytes())
    assert proof['passed'] and proof['complete'] and set(map(int,proof['tracks']))==set(Review.Complete.WITNESSES)
    src,_=C.Kirby.V1.source()
    payload=src[128:]
    for b in range(104,108):
        a=C.off(b,0xa000)
        assert raw[a:a+8192]==payload[(b-104)*8192:(b-103)*8192],('changed score bank',b)
    for row in proof['static']['executable_and_literal_tables']:
        a,z=row['CPU']
        assert H(raw[C.off(108,a):C.off(108,z-1)+1])==row['SHA256'],row['segment']
    used={b:set()for b in range(104,108)}
    for row in proof['tracks'].values():
        for r in row['ROM_data_domains']:
            for a,z in r['CPU_half_open']:
                used[r['bank']].update(range(a,z))
    assert all(not proposed(b,a)for b,s in used.items()for a in s)
    return proof,{b:len(s)for b,s in used.items()}


class Trapped(Review.Bus):
    def peek(self,key):
        if key>=0x8000:
            b=self.tags[(key-0x8000)//8192]
            if b in (104,107):
                assert not proposed(b,key),('Kirby read retired slot',b,hex(key),hex(self.pc))
        return super().peek(key)


def sites(image):
    banks={104,107}
    rows=C.authority()['packing']['placements']
    assert not any((a-16)//8192<=b<=(z-17)//8192 for row in rows for a,z in (row['new_span'],)for b in banks)
    pub=image[C.off(79,0xa000):C.off(79,0xa000)+8192]
    for i in range(144):
        ix=pub[0x1975+i]
        assert pub[0x1a33+ix]&127 not in banks,('Public entry',i)
    for kind,count,bo,ho in Review.Residency.RDA_TABLES:
        for i in range(count):
            assert image[bo+i]&127 not in banks,('Data entry',kind,i)


def main():
    raw=original()
    proof,used=geometry(raw)
    sites(raw)
    poison=bytearray(raw)
    for b,a,z in SLOTS:
        for at in range(C.off(b,a),C.off(b,z-1)+1):
            poison[at]^=0xff
    q=dict(passed=False,source_only=True,ROM_SHA256=H(raw),slots=SLOTS,bytes=sum(z-a for b,a,z in SLOTS),
           existing_reads=used,tracks=[],lease_granted=False,bindings={Path(p).name:H(Path(p).read_bytes())
              for p in (__file__,Review.__file__,C.__file__,PROOF)})
    def save():
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        save()
        with patch.object(Review,'Bus',Trapped):
            for track in Review.Complete.WITNESSES:
                r=Review.replay(bytes(poison),track)
                ref=proof['tracks'][str(track)]
                for k,v in json.loads(json.dumps(r)).items():
                    assert v==ref[k],(track,k)
                q['tracks'].append(dict(track=track,play_calls=r['play_calls'],instructions=r['instructions'],
                    boundary=r['canonical_boundary_SHA256'],APU_stores=r['ordered_logical_APU_stores']))
                print(track,r['play_calls'],flush=True)
                save()
        q.update(passed=True,play_calls=sum(v['play_calls'] for v in q['tracks']),
                 scope='Current identical core and four raw banks. Inverted bytes and fetch/data read traps. '
                       'Every registered Kirby and Meta Knight initial prefix plus one complete recurrence. '
                       'No old state, cross-track transition, foreign sound owner or hardware timing claim.')
    except Exception as e:
        q['failure']=repr(e)[:500]
        raise
    finally:save()


if __name__=='__main__':main()
