"""Check later notes for the short introductions or rests flagged by the 505-request audit."""
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import check_area_music_1212 as Area

T,C,H=Area.T,Area.C,Area.H
OUT=C.ROOT/'build/area-starts-1212/receipt.json'
AREAS=Area.First.AREAS
LONG=180


def run(raw,name,short):
    base=T.Q.P.start(raw,name)
    rows=[]
    for i,area in enumerate(AREAS):
        m=T.N.fork(base)
        T.N.put(m,AreaMusicQueue=1<<i,EventMusicQueue=0)
        pitch=sha256()
        first=None
        notes=0
        for frame in range(LONG):
            T.clear(m)
            T.normal_nmi(m)
            for a,v in m.joint_io_writes:
                if 0x4000<=a<0x400c and a&3 in (2,3):
                    pitch.update(bytes((frame,a>>8,a&255,v)))
                    notes+=1
                    if first is None:first=frame+1
            if frame==11:
                assert pitch.hexdigest()==short['results'][i]['pitch'],(name,area)
        rows.append(dict(area=area,first_tone_write=first,writes=notes,pitch=pitch.hexdigest()))
    return dict(rows=rows,shared_pitch=Area.First.group([r['pitch']for r in rows]),
                no_tone_writes=[r['area']for r in rows if not r['writes']])


def main():
    current=json.loads(Area.OUT.read_bytes())
    raw=C.compose(C.parent())
    assert current['ROM_SHA256']==H(raw)==Area.WWF.PIN and current['frames']==12
    assert set(current['flagged_before'])<=current['rows'].keys()
    names=[n for n,r in current['rows'].items() if r['shared_pitch'] or r['no_tone_writes']]
    assert names
    bindings={Path(k).name:H(Path(k).read_bytes()) for k in (__file__,Area.__file__,C.__file__,Area.First.__file__)}
    q=json.loads(OUT.read_bytes()) if OUT.exists() else dict(passed=False,ROM_SHA256=H(raw),bindings=bindings,
        rows={},frames=LONG,scope='Longer source CPU prefixes for short collisions and rests. 12-frame pitch comparison required before extending to 180 normal NMIs. This does not measure audible quality or identify original games.')
    assert q['bindings']==bindings and q['ROM_SHA256']==H(raw)
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    cpu=Area.Current.CurrentCPU
    with T.context(),patch.object(T.N,'NesMPU',cpu),patch.object(T.Q.P.O.UI.F,'NesMPU',cpu),\
         patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
        for n in names:
            if n in q['rows']:continue
            r=q['rows'][n]=run(raw,n,current['rows'][n])
            print(n,r['shared_pitch'],r['no_tone_writes'],[v['first_tone_write'] for v in r['rows']],flush=True)
            save()
    q['remaining_flags']=[n for n,r in q['rows'].items() if r['shared_pitch'] or r['no_tone_writes']]
    q['passed']=q['rows'].keys()==set(names)
    q['requests']=5*len(q['rows'])
    save()


if __name__=='__main__':main()
