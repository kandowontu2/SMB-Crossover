"""Verify the six-byte C97 follow-up against the delivered music build."""
from pathlib import Path
from unittest.mock import patch
import json
import run_rogue_next_music_1212 as Trial
import check_rogue_reader_music_1212 as Prev
import check_rogue_reader_openings_1212 as Open

C,H,PIN=Trial.C,Trial.H,Trial.PIN
T,N,V,F=Prev.T,Prev.N,Prev.V,Prev.F
OUT=C.ROOT/'build/rogue-next-qualified-1212/receipt.json'
PROOFS={'rogue-reader-delivery':'9bb204265aa1392a808a369b321c50a7d7775a5b69d95c4046a604a66c8f6158',
        'rogue-next-music':'e24ae32012af2c97f66ee9fad6841c3182f0959d7f5383740830f4dd46b603c0',
        'rogue-next-native':'703425e5f7e6f00dba9b1ffb761ba53ee79c82f907a41718239eed26a7a52994'}


def proofs():
    docs=[]
    for k,h in PROOFS.items():
        data=(C.ROOT/'docs/qa'/(k+'-1212.json')).read_bytes()
        assert H(data)==h
        q=json.loads(data)
        assert q['passed'] and q['candidate_SHA256']==(C.PARENT if k=='rogue-reader-delivery' else PIN)
        assert all(H(Path(f).read_bytes())==v for f,v in q.get('bindings',{}).items())
        docs.append(q)
    prev,source,clouds=docs
    assert source['stages']['finite']['cases']==68096
    assert [r['delta'] for r in clouds['cases']]==[-2,-2,-3,0]
    return prev


def irq(image):
    seen=set()
    with T.context(),patch.object(N,'NesMPU',F.CurrentCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',F.CurrentCPU),patch.object(V.Q,'CPU',F.CurrentCPU):
        start=T.Q.P.start(image,'ROGUE DAWN')
        for world,sky in ((0,0),(2,3)):
            m=N.fork(start)
            N.put(m,NmiDisable=0,WorldNumber=world,AreaType=1,CloudTypeOverride=sky,AreaMusicQueue=16 if sky else 1)
            T.clear(m)
            c=F.CurrentCPU(memory=m,pc=0x5b00)
            c.a,c.x,c.y,c.p,c.sp=0xa7,23,61,0x31,224
            before=T.regs(c)
            c.nmi()
            points={}
            for _ in range(500000):
                if (c.pc,c.sp)==(0x5b00,224):break
                tag,pc=T.point(c)
                if tag==0xe1 and C.START<=pc<C.END:
                    key=(world,pc,c.sp,c.y if c.y<=4 else 5)
                    if key not in seen:
                        points[key]=V.clone(c)
                        seen.add(key)
                c.step()
            else:raise AssertionError('NMI failed to return')
            assert T.regs(c)==before and points
            loop=C.program()['new_assembly']['symbols']['Copy']
            assert {k[3] for k in points if k[1]==loop}=={0,1,2,3}
            for cut in points.values():
                for pending in (0,128):
                    result=V.vector(cut,pending,c)
                    assert not result['masked'] and result['IRQ_cycles']==120
    return dict(passed=True,points=len(seen),vectors=len(seen)*2)


def controls(image,mode,out):
    expected=proofs()['openings']['cases']
    with patch.multiple(Open.O,M=C,NAMES=Open.ROSTER):
        result=Open.O.controls(image,mode,out)
    assert result['passed'] and set(result['cases'])==set(expected)
    for name,v in result['cases'].items():
        old=expected[name]
        assert old['first64_APU_SHA256']==v['first64_APU_SHA256'] and v['lag']<=old['lag'],name
    return result


def main():
    raw=C.ROM.read_bytes()
    image=C.compose(raw)
    assert C.inverse(image)==raw and H(image)==PIN
    q=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=PIN,captures=0,proof_SHA256=PROOFS,
        bindings={str(Path(f).resolve()):H(Path(f).read_bytes()) for f in
                  (__file__,C.__file__,V.__file__,Trial.__file__,Open.__file__,Open.O.__file__)})
    try:
        q['irq']=irq(image)
        print('NEXT_IRQ',q['irq'],flush=True)
        q['openings']=controls(image,'candidate',OUT)
        assert all(H(Path(f).read_bytes())==v for f,v in q['bindings'].items())
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:500]
        raise
    finally:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('NEXT_QUALIFIED',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
