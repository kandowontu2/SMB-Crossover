"""Census only addresses observed under the supplied CV3 cue profile."""
import json
from hashlib import sha256
from check_cv3_shared_code_1214 import Shared,ROOT,p,call
from study_cv3_music_1214 import ranges,cart
OUT=ROOT/'build/cv3-map-1214'
AREAS=(*range(12),13,14,17)
EVENTS=(15,18,22,26,27)

def collect():
    refs=json.loads((ROOT/'docs/qa/cv3-profiles-1214.json').read_bytes())
    assert sha256(cart).hexdigest()==refs['cartridge']
    result={}
    for ref in refs['rows']:
        idx=ref['index']
        if idx not in AREAS+EVENTS:continue
        m=Shared()
        m.ram[33]=0x98
        call(m,0xe227)
        call(m,0xe25f,p[0xcf80+idx])
        h=sha256()
        for t in range(ref['ticks']):
            if t==ref['repeated_from']:initial=m.key()
            m.hw.clear()
            call(m,0xe24e)
            m.left=max(0,m.left-29781)
            for a,v in m.hw:h.update(bytes([a&255,v]))
            h.update(b'\xff')
        assert initial==m.key() and h.hexdigest()==ref['sha']
        used=m.data|{x+0x8000 for x in m.unique}
        result[idx]=dict(read=ranges(used),fetch=ranges(m.pcs),sample=ranges(m.samples))
        print(idx,len(used),len(m.samples),flush=True)
    OUT.mkdir(exist_ok=True)
    (OUT/'access.json').write_text(json.dumps(dict(records=result,source=refs['cartridge']),separators=(',',':'))+'\n')
if __name__=='__main__':collect()
