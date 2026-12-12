"""Single Mesen queue for the combined five-area build. No saved media."""
from pathlib import Path
from unittest.mock import patch
import json
import compose_parodius_area_1212 as C
import run_parodius_openings_1212 as Open
import run_parodius_playlist_1212 as Short
import run_parodius_loops_1212 as Long
import run_parodius_rooms_1212 as Rooms

OUT=C.ROOT/'build/pa-area-native-1212/receipt.json'
H=C.H


def audio_match(a,b,exact=False):
    assert a['passed'] and b['passed'] and a['cases'].keys()==b['cases'].keys()
    for name,v in a['cases'].items():
        other=b['cases'][name]
        for k in ('APU_SHA256','measured_Main','writes'):
            assert other[k]==v[k],(name,k,other[k],v[k])
        if exact:assert other['lag']==v['lag']


def main():
    raw=C.parent()
    image=C.compose(raw)
    assert C.inverse(image)==raw
    base=C.Fast.Prior.compose(raw)
    # The two changes commute. Each has a separate source-level comparison.
    assert image==C.Fast.Prior.apply(C.Page.fast_image(base),C.Fast.overlay())
    assert H(raw)==C.PARENT and H(base)==C.Fast.BASE
    print('PRIVATE',H(image),flush=True)
    paths=(__file__,C.__file__,C.Fast.__file__,C.Fast.Prior.__file__,C.Core.__file__,
           C.Gate.__file__,Open.__file__,Short.__file__,Long.__file__,Rooms.__file__,Open.B.Native.__file__)
    q=dict(passed=False,ROM_SHA256=H(image),parent_SHA256=H(raw),source_joint=H(base),
           inverse=True,captures=0,bindings={Path(k).name:H(Path(k).read_bytes()) for k in paths})
    try:
        with patch.object(Short,'C',C),patch.object(Rooms,'C',C),patch.multiple(Long,C=C,OUT=OUT):
            openings=q['openings']=Open.run(image,'candidate',OUT)
            first=json.loads((C.ROOT/'build/pa-openings-test-1212/receipt.json').read_bytes())
            assert first['ROM_SHA256']==C.Fast.BASE
            audio_match(first,openings)
            before=json.loads(Open.BASE.read_bytes())
            assert before['passed'] and before['ROM_SHA256']==C.PARENT
            q['lag_delta']={k:r['lag']-before['cases'][k]['lag'] for k,r in openings['cases'].items()}
            for name in Open.NAMES[3:]:
                assert q['lag_delta'][name]<=0
                assert before['cases'][name]['APU_SHA256']==openings['cases'][name]['APU_SHA256']
            q['rooms']=Rooms.run(image,OUT)
            q['menu']=Short.run(image,OUT)
            Long.main()
            q['loops']=json.loads(OUT.read_bytes())
            assert all(q[k]['passed']and q[k]['ROM_SHA256']==H(image)for k in ('openings','rooms','menu','loops'))
            assert all(H(Path(k).read_bytes())==q['bindings'][Path(k).name] for k in paths)
            q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:600]
        if OUT.exists():
            d=json.loads(OUT.read_bytes())
            if not d.get('passed'):q['failed_stage']=d.get('failure')
        raise
    finally:
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('NATIVE',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
