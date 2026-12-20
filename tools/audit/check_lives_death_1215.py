"""Interrupt cuts in the death dispatch using an initialized MMC5 fixture."""
from unittest.mock import patch
from collections import Counter
import compose_lives_death_1215 as D
import qualify_thomas_lives_palette_1215 as P

def run(component=D, sunny=False, bowser=None):
    image=component.compose(D.M.T.B.ROM.read_bytes())
    assert D.H(component.inverse(image))==component.BASE
    seeds={owner:P.Q.capture(image,name)[1].ready_pre_NMI
           for owner,name in [(31,'BURNS'),(41,'MINI MARIO'),(1,'MEGA MAN')]}
    counts=Counter()
    if sunny:
        seeds[23]=P.Q.capture(image,'SUNNY')[1].ready_pre_NMI
    if bowser:
        seeds[27]=P.Q.capture(image,bowser)[1].ready_pre_NMI
    sites=set()
    minimum=255
    with P.T.context(),patch.object(P.N,'NesMPU',P.F.CurrentAuditCPU):
        for owner in (0,1,2,3,6,8,31,41)+((23,) if sunny else ())+((27,) if bowser else ()):
            m=P.Q.ISR.clone(seeds.get(owner,seeds[1]))
            if owner in seeds:assert m[0x6002]==owner
            print('dispatch owner',owner,flush=True)
            m[0x145]=m[0x5115]=0x81
            P.N.put(m,NmiDisable=255,GameEngineSubroutine=11,SelectedCharacter=owner)
            c=P.F.CurrentAuditCPU(memory=m,pc=0xa49b)
            c.sp=0xea
            c.p=0x30
            for _ in range(32):
                if c.pc in (0x15a,0xa4fe):break
                assert P.T.point(c)==(0x81,c.pc) and 0xa49b<=c.pc<0xa4fe
                sites.add(c.pc)
                for kind in ('IRQ','NMI'):
                    result=P.probe_current(c,kind)
                    assert not result['masked']
                    minimum=min(minimum,result['minimum_SP'])
                    counts[kind]+=1
                c.step()
            else:raise AssertionError(owner)
            if owner in (31,41) or (sunny and owner==23) or (bowser and owner==27):
                assert (c.pc,c.a,m[0x16a],m[0x16c],m[0x16d])==(0x15a,0x88,owner,0x3a,0xaf)
    return dict(image=D.H(image),heads=len(sites),cuts=dict(counts),minimum_SP=minimum)

if __name__=='__main__':print(run())
