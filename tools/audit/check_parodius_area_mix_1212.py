"""Compare controller-started host NMIs with several guest effects per area."""
from pathlib import Path
from unittest.mock import patch
import json
import compose_parodius_area_1212 as C
import check_mario_native_music_1211 as Fixture

T,N,H=Fixture.T,Fixture.N,C.H
FF=('FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF')
OUT=C.ROOT/'build/pa-area-mix-1212/receipt.json'
EFFECTS=(('shot','Square1SoundQueue'),('coin','Square2SoundQueue'),('block','NoiseSoundQueue'))


def run(name,images):
    seeds=[T.Q.P.start(image,name) for image in images]
    checks=[]
    for i,role in enumerate(C.ROLES):
        ms=[N.fork(seed)for seed in seeds]
        pairs=0
        saved=0
        def pair(fields):
            nonlocal pairs,saved
            trace=[]
            for m in ms:
                N.put(m,**fields)
                T.clear(m)
                cost=T.normal_nmi(m)
                io=[(a,v) for a,v in m.joint_io_writes if a!=0x5115]
                trace.append((cost,io))
            a,b=ms
            assert trace[0][1]==trace[1][1],(name,role,fields,'Physical outputs')
            assert a.rawtags==b.rawtags and T.peek(a,0x15a,0x17b)==T.peek(b,0x15a,0x17b)
            assert a.empty_nmi['end']==b.empty_nmi['end'] and T.peek(a,0x1e1,0x200)==T.peek(b,0x1e1,0x200)
            assert T.peek(a,0x7200,0x7c00)==T.peek(b,0x7200,0x7c00),(name,role,fields,'Audio RAM')
            assert a.joint_oam_dma==b.joint_oam_dma and a.ppu_log==b.ppu_log
            pairs+=1
            saved+=trace[0][0]-trace[1][0]
            return [(a,v) for a,v in trace[1][1] if 0x4000<=a<=0x4017 or 0x5000<=a<=0x5015]
        pair(dict(AreaMusicQueue=1<<i,EventMusicQueue=0))
        for _ in range(3):pair({})
        effects={}
        for effect,field in EFFECTS:
            no=N.fork(ms[1])
            T.clear(no)
            T.normal_nmi(no)
            plain=[(a,v)for a,v in no.joint_io_writes if 0x4000<=a<=0x4017 or 0x5000<=a<=0x5015]
            hw=pair({field:1})
            effects[effect]=dict(differs_from_idle=hw!=plain,registers=sorted({a for a,v in hw if (a,v)not in plain}))
            for _ in range(5):pair({})
        checks.append(dict(area=role,pairs=pairs,cycles_saved=saved,effects=effects))
    return checks


def main():
    raw=C.parent()
    earlier=C.Fast.Prior.compose(raw)
    image=C.compose(raw)
    q=dict(passed=False,ROM_SHA256=H(image),cases={},compared_Parodius=H(earlier),compared_FF=H(raw),
           scope='Actual cold selections followed by direct NMI queue requests. Music and SFX writes, audio memory, stack, OAM and display comparisons. No physical playback timing claim.',
           bindings={Path(p).name:H(Path(p).read_bytes()) for p in (__file__,C.__file__,Fixture.__file__)})
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        with T.context(),patch.object(N,'NesMPU',Fixture.CurrentCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Fixture.CurrentCPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            for name in (*C.NAMES,*FF):
                result=run(name,(earlier if name in C.NAMES else raw,image))
                q['cases'][name]=result
                print(name,sum(r['cycles_saved'] for r in result),result[0]['effects'],flush=True)
                save()
        rows=[r for v in q['cases'].values() for r in v]
        q.update(pairs=sum(r['pairs']for r in rows),different_from_idle=sum(s['differs_from_idle']for r in rows for s in r['effects'].values()))
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:400]
        raise
    finally:save()


if __name__=='__main__':main()
