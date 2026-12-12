"""Compare real menu requests on the combined image, after Proto's whistle."""
import json
from pathlib import Path
from unittest.mock import patch

import compose_sky_music_1212 as C
import run_sky_music_1212 as V
import check_sky_openings_1212 as O

PUBLIC=V.controller
OUT=C.ROOT/'build/sky-music-native-1212/receipt.json'
BASE_SHA='342c6071a7c8cf4dfae2b301e7bbb098c43be580a62c7acfc7f49745eb7c1719'
NAMES=('MEGA MAN','PROTO MAN','SAMUS')
SONGS=(C.Mega.SELECT,(1,3,2,4,5),(1,8,16,64,32))


def controller(image):
    text=PUBLIC(image)
    # Proto resets to his whistle before each request. Fingerprint a second
    # window beyond its end, keeping the same early samples for comparison.
    text=V.A.once(text,'local intro=hash;wait(570)','local intro=hash;wait(570);if i==4 then wait(520) end')
    text=V.A.once(text,'local tone,hash,lastTone,flag,late,lo,hi,changes','local tone,hash,lastTone,flag,late,lo,hi,changes,after')
    text=V.A.once(text,'tone,hash,lastTone,flag,late,lo,hi,changes=0','after=2166136261;tone,hash,lastTone,flag,late,lo,hi,changes=0')
    text=V.A.once(text,'if nmis>300 then',"""if nmis>900 and nmis<=1300 then after=((after~(addr*256+v)~(nmis<<16))*16777619)&0xffffffff end
  if nmis>300 then""")
    text=V.A.once(text,'row.late_hash=late','row.after_hash=after;row.late_hash=late')
    V.A.Prev.LuaRuntime().compile(text)
    return text


def validate(q):
    assert C.H(V.BASE.read_bytes())==BASE_SHA
    base=json.loads(V.BASE.read_bytes())
    assert base['passed'] and base['candidate_SHA256']==C.PARENT
    rows=q['result']['receipt']['results']
    parent=base['result']['receipt']['results']
    for i,name in enumerate(NAMES):
        group=rows[i*5:i*5+5]
        assert tuple(r['song'] for r in group)==SONGS[i],(name,group)
        if i==1:
            assert [r['engine'] for r in group]==[3,2,2,2,3]
            assert len({r['pitch_hash'] for r in group})==1
            assert all(r['pitch_hash']==parent[i*5+j]['pitch_hash'] for j,r in enumerate(group))
            key='after_hash'
        else:
            for j,r in enumerate(group[:4]):
                old=parent[i*5+j]
                assert all(r[k]==old[k] for k in ('pitch_hash','late_hash','song','pixel_hash')),(name,j,r,old)
            key='late_hash'
        print('AREA_SELECTIONS',name,[r[key] for r in group],flush=True)
        assert len({r[key] for r in group})==5 and all(r[key]!=2166136261 for r in group)
        assert all(r['pitch_changes']>0 for r in group)
    return dict(passed=True,baseline_SHA256=BASE_SHA,area_count=15,distinct_per_character=5,
                proto_window=[901,1300],others_window=[401,790],original_whistle_prefix=True,
                unchanged_mega_samus_first_four=True)


def run(image,mode='candidate',out=OUT):
    bindings=[__file__,C.__file__,*(m.__file__ for m,banks in C.COMPONENTS)]
    with patch.object(V,'controller',controller):
        q=V.run(image,out,mode,bindings)
    q['passed']=False
    try:
        q['validation']=validate(q)
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:720]
        raise
    finally:
        out.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('VALIDATED_SKY_MENU',q['passed'],C.H(out.read_bytes()),flush=True)
    return q


if __name__=='__main__':
    raw=C.parent()
    image=C.compose(raw)
    assert C.inverse(image)==raw
    print('PRIVATE_SKY',C.H(image),flush=True)
    run(image)
