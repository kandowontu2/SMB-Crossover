"""Check the actual scene inputs behind Rogue Dawn's apparently shared music.

Use an initialized source world and explicit scene controls. No Mesen writes
or game image output. The selected area alone is insufficient for Rogue.
"""
from pathlib import Path
import json
import compose_mario_native_music_1211 as Schedule
import check_mega_sky_music_1212 as Test
import compose_sky_music_1212 as C

OUT=C.ROOT/'build/rogue-scene-music-1212/receipt.json'
T=Test.T
WORLDS=(1,0,3,1,0,3,1,0)
SCENES={'ground':(1,1,0),'water':(0,2,0),'underground':(2,4,0),'castle':(3,8,0),'bonus':(1,16,1)}


def main():
    raw=C.parent()
    image=C.compose(raw)
    s=Schedule.program()
    start=Schedule.off(Schedule.START)
    assert raw[start:start+len(s['new'])]==s['new']==image[start:start+len(s['new'])]
    q=dict(passed=False,ROM_SHA256=C.H(image),parent_SHA256=C.PARENT,rows={},
           scheduler_SHA256=C.H(s['new']),source_only=True,
           scope='Normal mapped audio NMIs under specified scene variables. No controller traversal or full tracks.',
           bindings={str(Path(p).resolve()):C.H(Path(p).read_bytes()) for p in
                     (__file__,C.__file__,Test.__file__,Schedule.__file__,Schedule.SOURCE,T.__file__)})
    with Test.world():
        seed=T.Q.P.start(image,'ROGUE DAWN')
        for world in range(3):
            rows=q['rows'][world+1]={}
            for name,(area,mask,cloud) in SCENES.items():
                f=T.N.fork(seed)
                T.N.put(f,WorldNumber=world,AreaType=area,AreaMusicQueue=mask,EventMusicQueue=0,CloudTypeOverride=cloud)
                r=Test.observe(f,96)
                r.pop('selection')
                theme=f[s['constants']['RdsTheme']]
                assert theme==(WORLDS[world] if area==1 else (4,0,2,5)[area]),(world,name,theme)
                rows[name]=dict(theme=theme,area=area,queue=mask,cloud=cloud,**r)
            print('ROGUE_SCENES',world+1,[(n,r['theme'],r['pitch'][:8]) for n,r in rows.items()],flush=True)
    q.update(passed=True,distinct_themes_by_world=[len({r['theme'] for r in group.values()}) for group in q['rows'].values()])
    assert all(C.H(Path(k).read_bytes())==v for k,v in q['bindings'].items())
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('ROGUE_CHECK',C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
