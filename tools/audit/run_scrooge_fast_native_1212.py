"""Qualify the combined faster reader via one guarded Mesen queue."""
from pathlib import Path
from unittest.mock import patch
import json
import compose_scrooge_fast_1212 as C
import run_scrooge_native_1212 as Trial
import run_scrooge_ff_rooms_1212 as FF
import run_scrooge_openings_1212 as Opening

H,B,one,Music,Previous=C.H,Trial.B,C.one,Trial.Music,Trial.Previous
PIN='fea5fdd8ef33c03c50d0ddc17308f8005bd58ec3945c78688ed479b84b0d3feb'
OUT=C.ROOT/'build/scrooge-native-1212/receipt.json'
OPEN=C.ROOT/'build/scrooge-fast-opening-1212/receipt.json'
OBSERVE=Music.observer


def observer(menu=False):
    text=OBSERVE(menu)
    # Original E0/E1 are idle. Our physical E0/E1 hold E4/E5.
    text=one(text,' return table.concat(a)',"""
 a[17],a[18],a[21],a[22]=a[21],a[22],a[17],a[18]
 return table.concat(a)""")
    for point in C.program()['sc']['observer_points']:
        text+="""
emu.addMemoryCallback(guarded(function()
 if not pa.current or not paBank(%d,49)then return end
 local ev=pa.current.events
 ev[#ev+1]={%d,emu.getState()['cpu.a']}
end),emu.callbackType.exec,%d)
"""%(point['PC'],point['register'],point['PC'])
    return text


def playlist(image,installed):
    with patch.object(Trial,'C',C),patch.multiple(Music,C=C,observer=observer):
        return Trial.playlist(image,installed)


def compare(before,after,delivery=False):
    assert before['passed']and after['passed']and before['cases'].keys()==after['cases'].keys()==set(Opening.NAMES)
    delta={}
    for name,r in before['cases'].items():
        new=after['cases'][name]
        assert new['measured_Main']==r['measured_Main']
        delta[name]=new['lag']-r['lag']
        if delivery:assert not delta[name]
        assert (r['APU_SHA256']==new['APU_SHA256'])==(delivery or name!=C.NAME),name
    return delta


def main():
    raw=C.parent()
    image=C.compose(raw)
    assert H(image)==PIN and C.inverse(image)==raw
    paths=(__file__,C.__file__,C.Core.__file__,C.Loan.__file__,C.Writer.__file__,C.Base.__file__,
           Trial.__file__,FF.__file__,Opening.__file__,Music.__file__,B.Native.__file__)
    q=dict(passed=False,parent_SHA256=H(raw),candidate_SHA256=PIN,captures=0,
           bindings={Path(p).name:H(Path(p).read_bytes())for p in paths})
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        a=q['openings']=json.loads(OPEN.read_bytes())
        assert a['ROM_SHA256']==PIN and a['mode']=='candidate'
        def reference(name):
            return json.loads((C.ROOT/f'docs/qa/scrooge-{name}-1212.json').read_bytes())
        q['lag_delta']=compare(reference('opening-base'),a)
        assert all(v<=0 for k,v in q['lag_delta'].items() if k!=C.NAME)
        old=reference('opening')['cases'][C.NAME]
        assert a['cases'][C.NAME]['APU_SHA256']==old['APU_SHA256']and a['cases'][C.NAME]['lag']<old['lag']
        q['menu']=playlist(image,False)
        for r,s in zip(q['menu']['rows'],reference('playlist')['menu']['rows'],strict=True):
            assert r['pitch_SHA256']==s['pitch_SHA256'] and r['APU_writes']==s['APU_writes']
        save()
        with patch.multiple(Music,C=C,observer=observer):
            q['rooms']=Music.run(image,OUT)
        for r,s in zip(q['rooms']['cases'],reference('rooms')['cases'],strict=True):
            assert r['requests']==s['requests']and r['pitch_SHA256']==s['pitch_SHA256']
        save()
        with patch.object(Trial,'C',C):
            q['browser']=Trial.browser(image,OUT)
        save()
        q['FF_rooms']=FF.candidate(C,OUT)
        assert all(H(Path(p).read_bytes())==q['bindings'][Path(p).name]for p in paths)
        assert all(q[k]['passed']for k in ('menu','rooms','browser','FF_rooms'))
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:600]
        raise
    finally:save()


if __name__=='__main__':main()
