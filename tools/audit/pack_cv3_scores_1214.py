"""Pack three five-area playlists for one resident 8K page per selection."""
from itertools import combinations
from functools import lru_cache
from hashlib import sha256
import json
from map_cv3_music_1214 import ROOT,OUT,AREAS,EVENTS,ranges,cart
from study_cv3_music_1214 import r
from component_fast_music_1214 import encode

def reads():
    path=OUT/'access.json'
    if not path.exists():path=ROOT/'docs/qa/cv3-access-1214.json'
    log=json.loads(path.read_bytes())
    assert log['source']==sha256(cart).hexdigest()
    return {int(i):{x for a,b in rec['read'] for x in range(a,b)}
            for i,rec in log['records'].items()}

def banked(x):
    return 0x108c9<=x<0x14000 or 0x147ac<=x<0x177a2

def partition(data):
    # Preserve low address bytes so score fetches can translate pages cheaply.
    # The five shorter events stay in the common bank.
    spans={}
    for i in AREAS:
        addresses=[x for x in data[i] if banked(x)]
        spans[i]=(min(addresses),max(addresses)+1)
    @lru_cache(None)
    def layout(group):
        blocks=[]
        for a,b in sorted(spans[i]for i in group):
            if blocks and (blocks[-1][1]+255)//256>=a//256:
                blocks[-1][1]=b
            else:blocks.append([a,b])
        return sum((b+255)//256-a//256 for a,b in blocks),len(blocks)
    best=None
    for left in combinations(AREAS[1:],4):
        g=(AREAS[0],*left)
        rest=tuple(i for i in AREAS if i not in g)
        for mid in combinations(rest[1:],4):
            h=(rest[0],*mid)
            k=tuple(i for i in rest if i not in h)
            groups=(g,h,k)
            (a,x),(b,y),(c,z)=map(layout,groups)
            cost=(max(a,b,c),a+b+c,x+y+z,groups)
            if not best or cost<best:best=cost
    return best

def pages(data,ids):
    required={a for i in ids for a in data[i] if banked(a)}
    selected={a>>8 for a in required}
    # Include any short gaps between visited bytes within a used span.
    for i in ids:
        span=[a for a in data[i] if banked(a)]
        selected.update(range(min(span)>>8,(max(span)>>8)+1))
    keys=sorted(selected)
    slots={key:i for i,key in enumerate(keys)}
    assert len(keys)<=32
    raw=b''.join(r[key*256:key*256+256]for key in keys).ljust(8192,b'\0')
    assert all(raw[slots[x>>8]*256+(x&255)]==r[x]for x in required)
    return raw,slots

def main():
    d=reads()
    peak,total,blocks,groups=partition(d)
    rows=[]
    for group in groups:
        raw,slots=pages(d,group)
        rows.append(dict(cues=group,pages=len(slots),compressed=len(encode(raw)),
                         mapping=slots,sha256=sha256(raw).hexdigest()))
    assert len(set().union(*groups))==15 and peak<=32
    common=set().union(*(d[i]for i in EVENTS),*({x for x in d[i] if not banked(x)}for i in AREAS))
    assert all(common.isdisjoint({x for x in d[i] if banked(x)})for i in AREAS)
    result=dict(playlists=rows,peak_pages=peak,total_pages=total,blocks=blocks,
                archive=sum(q['compressed']for q in rows),common_read_bytes=len(common),
                common_ranges=ranges(common),source=sha256(cart).hexdigest(),
                scope='Source page mapping only. Excludes interpreter relocation, common event storage, DPCM samples and host.')
    print(groups,peak,total,result['archive'],len(common))
    OUT.mkdir(exist_ok=True)
    (OUT/'layout.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
