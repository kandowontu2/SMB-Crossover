"""Interrupt the shared lives setup at real instruction boundaries."""
from collections import Counter
from unittest.mock import patch
import sys
import qualify_lives_ready_1215 as Q
import study_card_schedule_1215 as schedule
from capture_lives_native_1214 import T

SITES = [(59,0xa200,0xa21f),(10,0xb4af,0xb4cf),(10,0xa240,0xa264),
         (3,0xb298,0xb2d9),(3,0xb37f,0xb3cc),(95,0xb89a,0xb8bc),
         (126,0x87d2,0x87ef)]


def run(name, baseline=False):
    raw=T.B.ROM.read_bytes()
    image=schedule.compose(raw)
    assert schedule.inverse(image)==raw
    if baseline:
        image=raw
    original=Q.I.recorder
    seen=set()
    counts=Counter()
    minimum=255
    changes=set()
    def probe(cpu,kind):
        if name!='MARIO' or kind!='NMI' or not 0xb37f<=cpu.pc<0xb3cc:
            return Q.ISR.probe(cpu,kind)
        # At the native portrait entry NMI can acknowledge the already
        # published request. Compare it separately from the remaining loan.
        values=[]
        loan=Q.ISR.loan
        def inspect(m):
            result=loan(m)
            values.append(result[1][0])
            return (result[0],result[1][1:],*result[2:])
        with patch.object(Q.ISR,'loan',inspect):
            result=Q.ISR.probe(cpu,kind)
        assert len(values)==2
        if values[0]!=values[1]:
            assert values==[1,0] and cpu.memory[0x6002]==0
            changes.add((cpu.memory[0x73f],cpu.memory[0x147],*values))
        return result
    def recorder(base):
        class CPU(original(base)):
            def step(self):
                nonlocal minimum
                if hasattr(self.memory,'joint_reads') and not getattr(self.memory,'portrait_isr_arena',False):
                    for bank,start,end in SITES:
                        if start<=self.pc<end and Q.T.point(self)[0]==128+bank:
                            key=(start,self.pc,self.x in (0,1,255),self.y in (0,1,255),
                                 self.memory[0x73f])
                            if key in seen:
                                break
                            seen.add(key)
                            for kind in ('IRQ','NMI'):
                                result=probe(self,kind)
                                minimum=min(minimum,result['minimum_SP'])
                                counts[(hex(start),kind,result['masked'])]+=1
                            break
                return super().step()
        return CPU
    with patch.object(Q.I,'recorder',recorder):
        Q.capture(image,name)
    print(name,len(seen),minimum,counts,flush=True)
    assert minimum>0x36 and len(seen)>0
    return seen,changes


if __name__=='__main__':
    reached=set()
    for name in sys.argv[1:]:
        seen,changes=run(name)
        if name=='MARIO':
            assert changes and changes==run(name,True)[1]
        reached.update(key[0] for key in seen)
    assert reached=={start for _,start,_ in SITES}
