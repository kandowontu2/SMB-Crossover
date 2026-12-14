"""Verify a single common copy of the two CV3 score readers under both selectors."""
import json
from profile_cv3_tracks_1214 import Music,call,ROOT,OUT,p,r
from hashlib import sha256

class Shared(Music):
    def __init__(self):
        super().__init__()
        self.switches=[0,0]
        self.shared=[0,0]
        self.unique=set()
    def __getitem__(self,address):
        if 0x8000<=address<0x875e and self.banks[0] in (16,20):
            slot=int(self.banks[0]==20)
            if address==0x8000:
                self.switches[slot]+=1
                return (0x88,0x8a)[slot]
            self.shared[slot]+=1
            self.unique.add(address)
            return r[0x10000+address-0x8000]
        return super().__getitem__(address)
def main():
    assert r[0x10001:0x1075e]==r[0x14001:0x1475e]
    assert (r[0x10000],r[0x14000])==(0x88,0x8a)
    pinned=json.loads((ROOT/'docs/qa/cv3-original-1214.json').read_bytes())
    references=json.loads((OUT/'profiles.json').read_bytes())
    assert references['cartridge']==pinned['source']
    tests=[]
    unique=set()
    for ref in references['rows']:
        m=Shared()
        m.ram[33]=0x98
        call(m,0xe227)
        call(m,0xe25f,p[0xcf80+ref['index']])
        h=sha256()
        initial=None
        for t in range(ref['ticks']):
            if t==ref['repeated_from']:initial=m.key()
            m.hw.clear()
            call(m,0xe24e)
            m.left=max(0,m.left-29781)
            for a,v in m.hw:h.update(bytes([a&255,v]))
            h.update(b'\xff')
        assert initial==m.key() and h.hexdigest()==ref['sha']
        unique.update(m.unique)
        tests.append(dict(index=ref['index'],ticks=ref['ticks'],header_reads=m.switches,code_reads=m.shared))
    q=dict(passed=True,cues=len(tests),ticks=sum(t['ticks']for t in tests),common_bytes=0x75d,used=len(unique),
           per_bank=[sum(t['code_reads'][j]for t in tests)for j in range(2)],tests=tests,
           scope='Single virtual reader copy in the source CPU model. Does not relocate or install code.')
    print(q['ticks'],q['used'],q['per_bank'])
    (OUT/'shared.json').write_text(json.dumps(q,indent=2)+'\n')
if __name__=='__main__':main()
