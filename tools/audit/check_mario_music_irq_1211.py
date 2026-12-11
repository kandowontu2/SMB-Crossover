"""Actual A63 scheduler/fallback/context cuts with fixed scanline IRQ.

Normal and paused audio API entries start from genuine initialized worlds.
The independently qualified fixed-vector runner preserves full native and
audio state and retains the IRQ's precise physical display effects.
"""
import json
from pathlib import Path
from unittest.mock import patch

import compose_mario_music_current_1211 as C
import check_mario_native_music_1211 as Q
import check_chip_music_irq_1211 as V

T=Q.T
OUT=C.ROOT/'build/mario-music-irq-1211/receipt.json'


def full(m,cuts):
    T.clear(m);T.N.put(m,NmiDisable=0)
    c=Q.CurrentCPU(memory=m,pc=0x5b00)
    c.a,c.x,c.y,c.p,c.sp=0xa7,23,61,0x31,224
    before=T.regs(c);c.nmi()
    for _ in range(500000):
        if(c.pc,c.sp)==(0x5b00,224):break
        tag,pc=T.point(c)
        key=(tag,pc,c.sp)
        if tag==0xbf and Q.C.START<=pc<Q.C.END and key not in cuts:
            cuts[key]=V.clone(c)
        c.step()
    else:raise AssertionError(('Native music NMI bound',T.point(c)))
    assert T.regs(c)==before
    return c


def qualify(image):
    rows=[]
    with T.context(),patch.object(T.N,'NesMPU',Q.CurrentCPU),\
         patch.object(T.Q.P.O.UI.F,'NesMPU',Q.CurrentCPU),patch.object(V.Q,'CPU',Q.CurrentCPU):
        for name in ('MINI MARIO','SMB1 BOWSER','SMB3 BOWSER','ROGUE DAWN'):
            seed=T.Q.P.start(image,name)
            for paused in (0,1):
                m=T.N.fork(seed);T.N.put(m,GamePauseStatus=paused)
                cuts={};reference=full(m,cuts);vectors=[]
                for key,cut in cuts.items():
                    for pending in(0,128):
                        vectors.append(dict(cut=key,result=V.vector(cut,pending,reference)))
                assert cuts and all(not r['result']['masked']for r in vectors)
                rows.append(dict(name=name,paused=paused,passed=True,instruction_cuts=len(cuts),vectors=vectors))
                print('MARIO_MUSIC_IRQ_CASE '+json.dumps(dict(name=name,paused=paused,cuts=len(cuts),vectors=len(vectors))),flush=True)
    from check_shared_sonic_point_main_1204 import bindings
    return dict(passed=True,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
        source_CPU_only=True,Mesen=False,ROM_files=0,rows=rows,bindings=bindings(),
        scope='Every reached current A63 gate/fallback/context head in actual normal/paused NMI API entries from four initialized worlds; both fixed IRQ statuses, strict resumed NMI native/private/SMC/audio hardware state and actual display effects. No recursive audio NMI theorem or arbitrary raw private-entry claim.')


if __name__=='__main__':
    raw=Q.C.ROM.read_bytes();image=C.compose(raw);assert C.inverse(image)==raw
    q=qualify(image)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('MARIO_MUSIC_IRQ_RECEIPT '+C.H(OUT.read_bytes()),flush=True)
