"""Private compatibility checks for the Rogue Dawn sky scheduler."""
from pathlib import Path
from unittest.mock import patch
import json

import check_rogue_sky_music_1212 as Sky
import check_mario_music_irq_1211 as IRQ

C,F,T=Sky.C,Sky.Flat,Sky.Flat.T
OUT=C.ROOT/'build/rogue-sky-gate-1212/receipt.json'
H=C.H


def gate(raw,image):
    p=C.program()
    memories=[F.Flat(rom) for rom in (raw,image)]
    entries=[p[s]['Foreign'] for s in ('old_symbols','symbols')]
    count=0
    assert entries[0]-entries[1]==4
    for owner in range(256):
        for mode in (0,1,2):
            for alt in (0,8):
                for prior in (0x82,0xff):
                    for status in (0x20,0x21,0x65,0xe1):
                        fields={0x6002:owner,0x771:mode,0x5fe5:alt,0x5fff:0xa5,0x72da:prior}
                        a,z=[F.flat_call(m,pc,fields,status,True) for m,pc in zip(memories,entries)]
                        assert T.regs(a)==T.regs(z) and a.processorCycles==z.processorCycles
                        assert memories[0].writes==memories[1].writes
                        count+=1
    return dict(passed=True,foreign_inputs=count,exact_regs_cycles_writes=True)


def irq(image):
    summary=[]
    with patch.object(IRQ.V.Q,'CPU',F.CurrentCPU):
        for name in ('ROGUE DAWN','MINI MARIO','SMB1 BOWSER','SAMUS ARAN'):
            start=T.Q.P.start(image,name)
            cases=('ground','pause','cloud','busy','new','busy-new') if name=='ROGUE DAWN' else ('ground',)
            for case in cases:
                m=T.N.fork(start)
                if case=='pause':T.N.put(m,GamePauseStatus=1)
                if case=='cloud':T.N.put(m,CloudTypeOverride=3,AreaType=1,WorldNumber=7,AreaMusicQueue=16)
                if 'new' in case:T.N.put(m,GuestAudioCharacter=0xff)
                if 'busy' in case:list.__setitem__(m,0x5fff,1)
                cuts={};ref=IRQ.full(m,cuts)
                assert cuts
                for cut in cuts.values():
                    for pending in (0,128):
                        v=IRQ.V.vector(cut,pending,ref)
                        assert not v['masked'] and v['IRQ_cycles']==120
                summary.append(dict(name=name,case=case,instructions=len(cuts),vectors=2*len(cuts)))
                print('RDS_IRQ',summary[-1],flush=True)
    return dict(passed=True,cases=summary,total=sum(r['vectors'] for r in summary))


def main():
    raw=C.ROM.read_bytes()
    image=C.compose(raw)
    assert C.inverse(image)==raw
    assert H(image)=='78003167dd6b4d6aa5ab60dc10f465769dfd84a023f9c52b9633245ccf80ea3b'
    q=dict(passed=False,parent_SHA256=C.PARENT,candidate_SHA256=H(image),
        bindings={str(Path(p).resolve()):H(Path(p).read_bytes()) for p in
                  (__file__,C.__file__,C.Old.__file__,F.__file__,T.__file__,IRQ.__file__,IRQ.V.__file__)},
        scope='Source checks only. No controller route or deployment.')
    def save():
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        q['gate']=gate(raw,image)
        print('GATE',q['gate'],flush=True)
        save()
        with T.context(),patch.object(T.N,'NesMPU',F.CurrentCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',F.CurrentCPU):
            q['foreign']=F.foreign_controls(raw,image,('MINI MARIO','SMB1 BOWSER','FF FIGHTER','PROTO MAN','SAMUS ARAN'))
            save()
            q['irq']=irq(image)
        assert all(H(Path(k).read_bytes())==v for k,v in q['bindings'].items())
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:660]
        raise
    finally:
        save()
        print('GATE_COMPLETE',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
