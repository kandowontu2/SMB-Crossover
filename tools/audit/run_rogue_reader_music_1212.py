"""Paired Mesen cloud-room trials with both music reader speedups enabled."""
from unittest.mock import patch
import json
from pathlib import Path
import compose_rogue_reader_music_1212 as C
import run_rogue_world_clouds_1212 as Worlds

V=Worlds.V
PIN='8929446a5d8513f31bab7fdef0cbdd52f3095f5796ed208bf1639de9a0298c92'
OUT=C.ROOT/'build/rogue-reader-native-1212/receipt.json'


def main():
    raw=C.ROM.read_bytes()
    image=C.compose(raw)
    assert C.H(image)==PIN and C.inverse(image)==raw
    q=dict(passed=False,parent_SHA256=C.PARENT,candidate_SHA256=PIN,captures=0,Downloads_changed=False,
           bindings={str(Path(p).resolve()):C.H(Path(p).read_bytes()) for p in
                     (__file__,C.__file__,C.Sky.__file__,C.Fast.__file__,V.__file__,Worlds.__file__)})
    with patch.multiple(V,C=C,PIN=PIN,OUT=OUT),patch.multiple(Worlds,C=C,OUT=OUT):
        for name,run in (('starts',V.main),('worlds',Worlds.main)):
            run()
            d=q[name]=json.loads(OUT.read_bytes())
            assert d['passed']
            for a,z in zip(d['cases'][::2],d['cases'][1::2]):
                assert a['room']==z['room']
                if a['room']=='normal':assert a['APU']==z['APU']
                else:assert a['pitch']!=z['pitch']
    assert all(C.H(Path(k).read_bytes())==v for k,v in q['bindings'].items())
    q['passed']=True
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('READER_NATIVE',C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
