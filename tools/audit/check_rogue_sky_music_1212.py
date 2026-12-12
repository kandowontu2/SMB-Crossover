"""Compare current and proposed Rogue Dawn selectors and source audio paths."""
from pathlib import Path
import json
import compose_rogue_sky_music_1212 as C
import check_mario_native_music_1211 as Flat
import audit_rogue_scenes_1212 as Scenes

OUT=C.ROOT/'build/rogue-sky-music-1212/receipt.json'
T,Test=Scenes.T,Scenes.Test


def vectors(raw,image):
    p=C.program()
    k=p['constants']
    mem=[Flat.Flat(r) for r in (raw,image)]
    entries=[p[r]['CommitContext'] for r in ('old_symbols','symbols')]
    count=0
    for world in range(8):
        for area,cloud in ((0,0),(1,0),(2,0),(3,0),(1,3)):
            ground=area==1
            index=world+(cloud&1) if ground else world
            theme=C.WORLDS[index] if ground else (4,0,2,5)[area]
            for prev in (theme,theme^7):
                for queue in (0,1,2,4,8,16,32,64,128,255):
                    for pause in (0,1,2,255):
                        fields={k['AreaType']:area,k['GamePauseStatus']:pause,
                                k['RdsTheme']:prev,k['AreaMusicQueue']:queue,
                                k['RdsNeedTheme']:0x91,p['cloud']:cloud,
                                k['RdMissileMode']:1,k['RdGear']:2,k['RdVY']:3,k['RdBeamSfx']:4}
                        # World 9 isn't an ordinary world. Its bonus index
                        # represents the same looping ground song as world 3.
                        oracle=(index if index<8 else 2)
                        status=(0x20,0x33,0x71,0xe5)[(queue+pause)%4]
                        a,z=[Flat.flat_call(m,pc,{**fields,k['WorldNumber']:w},status)
                             for m,pc,w in zip(mem,entries,(oracle,world))]
                        assert (a.a,a.p,a.sp)==(z.a,z.p,z.sp),(area,world,queue,cloud,pause,prev,hex(status),hex(p['cloud']),hex(k['WorldNumber']),(a.a,a.p,a.sp),(z.a,z.p,z.sp),[m.writes for m in mem])
                        writes=lambda m:[item for item in m.writes if not 0x100<=item[0]<0x200]
                        assert writes(mem[0])==writes(mem[1]),(area,world,queue,cloud)
                        assert mem[1][k['RdsTheme']]==theme
                        count+=1
    return dict(cases=count,exact_ordered_nonstack_writes_and_AP_SP=True)


def sample(m,w,area,queue,cloud):
    f=T.N.fork(m)
    T.N.put(f,WorldNumber=w,AreaType=area,AreaMusicQueue=queue,EventMusicQueue=0,CloudTypeOverride=cloud)
    r=Test.observe(f,96)
    r.pop('selection')
    r['theme']=f[C.program()['constants']['RdsTheme']]
    return r


def main():
    raw=C.ROM.read_bytes()
    image=C.compose(raw)
    assert C.inverse(image)==raw
    paths=[__file__,C.__file__,C.Old.__file__,Flat.__file__,Scenes.__file__,Test.__file__,C.Old.SOURCE,
           C.ROOT/'src/level_tiles.s']
    q=dict(passed=False,parent_SHA256=C.PARENT,candidate_SHA256=C.H(image),changed_bytes=sum(a!=b for a,b in zip(raw,image)),
        fixed_scheduler_bytes=407,new_bank_bytes=0,source_only=True,rows={},
        bindings={str(Path(p).resolve()):C.H(Path(p).read_bytes()) for p in paths})
    def save():
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        print('ROGUE_TRIAL',C.H(image),q['changed_bytes'],flush=True)
        q['selectors']=vectors(raw,image)
        print(q['selectors'],flush=True)
        save()
        with Test.world():
            old=T.Q.P.start(raw,'ROGUE DAWN')
            new=T.Q.P.start(image,'ROGUE DAWN')
            covers={}
            for world in range(3):
                group=q['rows'][world+1]={}
                for name,(area,queue,cloud) in Scenes.SCENES.items():
                    r=sample(new,world,area,queue,3*cloud)
                    group[name]=r
                    expected=C.WORLDS[world+cloud] if area==1 else (4,0,2,5)[area]
                    assert r['theme']==expected
                    key=(world if area==1 else 0,area)
                    if not cloud:
                        if key not in covers:covers[key]=sample(old,world,area,queue,0)
                        assert covers[key]['pitch']==r['pitch'] and covers[key]['tone_writes']==r['tone_writes']
                    else:
                        assert r['theme']!=group['ground']['theme']
                print('SCENE',world+1,[(v['theme'],v['pitch'][:8]) for v in group.values()],flush=True)
                assert len({v['theme'] for v in group.values()})==5
                assert len({v['pitch'] for v in group.values()})==5
                save()
        assert all(C.H(Path(k).read_bytes())==h for k,h in q['bindings'].items())
        q.update(passed=True,scope='Scene fixtures under source emulation. No deployment. Legacy caller entry analysis, whole NMI, IRQ, 1-1 controls and a controller-earned sky visit remain.')
    except BaseException as e:
        q['failure']=repr(e)[:500]
        raise
    finally:
        save()
        print('ROGUE_SKY_SOURCE',q['passed'],C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
