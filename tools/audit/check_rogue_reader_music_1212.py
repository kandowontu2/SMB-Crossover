"""Exact C97 music-lookup and IRQ checks on the assembled combined candidate."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json
import check_rogue_fast_music_1212 as Fast
import check_rogue_audio_entries_1212 as Entries
import run_rogue_reader_music_1212 as Native

C,T,N,F=Native.C,Fast.T,Fast.N,Fast.F
V=Entries.Gate.IRQ.V
OUT=C.ROOT/'build/rogue-reader-music-1212/receipt.json'


def calls(seed,original,image):
    pair=[Fast.clone(seed,code) for code in (original,image)]
    counts=Counter()
    for entry in (0xc409,0xc410,0xc451):
        # Six score banks of 32 pages each, plus the single common view.
        # Include both low-byte extremes and both halves of each page.
        rng=entry==0xc451
        for page in range(256 if rng else 224):
            for low in (0,1,127,128,254,255):
                case=(entry,page,low)
                cpus=[]
                for m in pair:
                    for at,v in ((0x23,page//32 if page<192 else 5),(0x2f,page),(0x2e,low),
                                 (0xe8,low),(0xe9,(0x80 if page<192 else 0xa0)+page%32)):
                        list.__setitem__(m,at,v)
                    cpus.append(Fast.direct(m,entry,(page*17+low)&255,low))
                a,b=cpus
                saved=a.processorCycles-b.processorCycles
                assert T.regs(a)==T.regs(b),(case,T.regs(a),T.regs(b))
                assert saved>=0 and (not rng or saved>0),(case,saved)
                Fast.compare(*pair,case)
                counts[(hex(entry),saved)]+=1
        print('C97_EXACT',hex(entry),sum(counts.values()),flush=True)
    return dict(calls=sum(counts.values()),savings=[dict(entry=k[0],cycles=k[1],calls=n) for k,n in counts.items()])


def cuts(seed):
    # Test each distinct PC and stack depth once across real NMI paths.
    reached=set()
    cases=[]
    for world,cloud,busy,count in ((0,0,0,1),(1,0,0,2),(2,3,0,1),(2,0,1,0)):
        m=N.fork(seed)
        N.put(m,WorldNumber=world,AreaType=1,CloudTypeOverride=cloud,AreaMusicQueue=16 if cloud else 1)
        list.__setitem__(m,0x5fff,count*2+busy)
        T.clear(m)
        N.put(m,NmiDisable=0)
        c=F.CurrentCPU(memory=m,pc=0x5b00)
        c.a,c.x,c.y,c.p,c.sp=0xa7,23,61,0x31,224
        before=T.regs(c)
        c.nmi()
        targets={}
        for _ in range(500000):
            if (c.pc,c.sp)==(0x5b00,224):break
            tag,pc=T.point(c)
            ours=(tag==0xbe and 0xbd76<=pc<0xbe2b or tag==0xe1 and 0xc410<=pc<0xc469)
            key=(tag,pc,c.sp)
            if ours and key not in reached:
                reached.add(key)
                targets[key]=V.clone(c)
            c.step()
        else:raise AssertionError('Modified NMI failed to return')
        assert T.regs(c)==before
        for cut in targets.values():
            for pending in (0,128):
                result=V.vector(cut,pending,c)
                assert not result['masked'] and result['IRQ_cycles']==120
        cases.append(dict(world=world+1,cloud=cloud,busy=busy,completed=count,unique=len(targets)))
        print('IRQ_NEXT',cases[-1],flush=True)
    for target in ((0xe1,0xc410),(0xe1,0xc451),(0xbe,0xbd76)):
        assert any(k[:2]==target for k in reached),target
    return dict(cases=cases,unique_instructions_and_depths=len(reached),vectors=len(reached)*2)


def main():
    raw=C.ROM.read_bytes()
    image=C.compose(raw)
    assert C.inverse(image)==raw and C.H(image)==Native.PIN
    before=C.reader(image,True)
    paths=(__file__,C.__file__,C.Fast.__file__,C.Sky.__file__,Entries.__file__,V.__file__,F.__file__,
           Fast.__file__,Native.__file__,C.ROOT/'src/rogue_dawn_audio_rng_v4.inc')
    q=dict(passed=False,parent_SHA256=C.PARENT,candidate_SHA256=Native.PIN,pre_reader_SHA256=C.H(before),
           bindings={str(Path(p).resolve()):C.H(Path(p).read_bytes()) for p in paths},
           scope='Actual C97 lower six banks and upper 32 pages at six offsets per page. All RNG seeds. Reached helper IRQ cuts in four actual NMI paths. No ROM outputs.')
    def save():
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        q['entry']=Entries.check_rom(image,C.Sky.program()['symbols'])
        q['bytes_changed']=sum(x!=y for x,y in zip(raw,image))
        assert len(image)==len(raw)
        save()
        with T.context(),patch.object(N,'NesMPU',F.CurrentCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',F.CurrentCPU),patch.object(V.Q,'CPU',F.CurrentCPU):
            seed=T.Q.P.start(image,'ROGUE DAWN')
            q['reader']=calls(seed,before,image)
            save()
            q['irq']=cuts(seed)
        assert all(C.H(Path(k).read_bytes())==h for k,h in q['bindings'].items())
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:610]
        raise
    finally:
        save()
        print('C97_AUDIO',q['passed'],C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
