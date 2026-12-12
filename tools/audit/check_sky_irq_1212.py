"""Exercise IRQ timing cuts at the reached area selectors in the combined ROM."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json
import compose_sky_music_1212 as C
import review_darkwing_joint_host_v3_1211 as R

T,IRQ,CPU=R.T,R.IRQ,R.CPU
OUT=C.ROOT/'build/sky-music-irq-1212/receipt.json'


def test(image,name):
    m=T.Q.P.start(image,name)
    # For direct area tests the Proto whistle has already played. Real
    # whistle-to-area transitions are a separate native menu requirement.
    if name=='PROTO MAN':
        T.N.put(m,ProtoAudioState=2)
    seen=set()
    cycles=Counter()
    covered=Counter()
    masked=0
    low=255
    contexts=0
    sam=C.Samus
    proto=C.Proto.program()
    selector_ranges=[(r['PC'],r['PC']+len(r['after'])) for r in proto['rows']]
    def watch(c):
        nonlocal low,masked
        tag,pc=T.point(c)
        b=tag&127
        if b in C.E_VIEWS and sam.START<=pc<sam.END:
            region='samus-selector'
        elif b==12 and 0xd3bc<=pc<0xd3e1:
            region='mega-area'
        elif b==65 and 0xd3bc<=pc<0xd3e1:
            region='proto-area'
        elif b==65 and (0xd455<=pc<proto['save_span'][1] or any(a<=pc<z for a,z in selector_ranges)):
            region='proto-engine'
        else:return
        key=(tag,pc,c.sp,bool(c.p&4),tuple(c.memory.rawtags),T.N.get(c.memory,'MmAudioEngine') if b==65 else 0)
        if key in seen:return
        seen.add(key)
        covered[region]+=1
        low=min(low,c.sp)
        if c.p&4:
            regs=T.regs(c)
            clock=c.processorCycles
            c.irq()
            assert T.regs(c)==regs and c.processorCycles==clock
            masked+=1
        else:
            for pending in (0,128):
                cost,_=IRQ.vector(c,pending,reference)
                cycles[cost]+=1
    for i in (16,2,4,8,1,32,64,128,0):
        f=T.N.fork(m)
        T.N.put(f,AreaMusicQueue=i,EventMusicQueue=0,GamePauseStatus=int(i==0))
        for k in range(2):
            if k and i==16:T.N.put(f,Square1SoundQueue=0x20)
            g=T.N.fork(f)
            reference=IRQ.full(f)
            IRQ.full(g,watch)
            contexts+=1
    assert set(cycles)=={120} and cycles[120]==2*(len(seen)-masked) and len(seen)>0,(covered,cycles)
    if name=='PROTO MAN':assert 'proto-engine' in covered and 'proto-area' in covered
    return dict(contexts=contexts,reached=dict(covered),masked=masked,cycles=dict(cycles),vectors=sum(cycles.values()),
                minimum_SP=low,unmasked_cases_per_pending_bit=len(seen)-masked)


def main():
    raw=C.parent()
    image=C.compose(raw)
    assert C.inverse(image)==raw
    paths=[__file__,T.__file__,IRQ.__file__,R.__file__,C.__file__,*(m.__file__ for m,b in C.COMPONENTS)]
    q=dict(passed=False,parent_SHA256=C.PARENT,candidate_SHA256=C.H(image),cases={},
        changed_bytes=sum(a!=b for a,b in zip(raw,image)),components={s.__name__:C.H(s.compose(raw)) for s,b in C.COMPONENTS},
        bindings={str(Path(p).resolve()):C.H(Path(p).read_bytes()) for p in paths},
        scope='Reached selector windows. Both pending IRQ values with actual interrupt-mask state. Full resumed NMI checks. Excludes nested NMI, DMA timing and unreached paths.')
    print('SKY_IRQ',q['candidate_SHA256'],flush=True)
    def save():
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        q['fixed']=IRQ.fixed(raw,image)
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            CPU.recorder=CPU.watch=None
            for name in ('MEGA MAN','PROTO MAN','SAMUS ARAN'):
                q['cases'][name]=test(image,name)
                print(name,q['cases'][name],flush=True)
                save()
        assert all(C.H(Path(k).read_bytes())==h for k,h in q['bindings'].items())
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:820]
        raise
    finally:
        save()
        print('SKY_IRQ_RESULT',q['passed'],C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
