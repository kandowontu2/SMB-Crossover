"""Check cache end, carry, literal length and fragment bounds."""
import json
from py65.devices.mpu6502 import MPU
from qualify_bgm_quick_1226 import Q,quick,PIN,SHA,QA

def run():
    raw=Q.ROM.read_bytes()
    assert Q.H(raw)==PIN
    data,z=quick.candidate(raw)
    assert Q.H(data)==SHA
    start=1048592+493*1024+512
    m=[0]*65536
    m[0xda2c:0xdbfe]=data[start:start+466]
    assert m[z['LitLimit']:z['LitLimit']+3]==[0xcd,0x26,0xda] and m[0xda38]==0xa9
    m[0xdf68:0xdfe8]=range(128)
    m[4]=0xf3
    m[5]=0x60
    sample=0
    hits=0
    slow=0
    for legacy in (False,True):
        m[z['LitLimit']+1]=0x38 if legacy else 0x26
        for token in range(128):
            # All distinct compare outcomes, plus byte endpoints.
            for count in sorted({0,token,token+1,255}):
                for index in sorted({0,1,126,127,128,129,254,255,127-token,128-token,255-token}):
                    fast=(legacy or token<count) and index+token<128
                    m[1]=index
                    m[0xda26]=count
                    m[0x60f2:0x6174]=[192]*130
                    c=MPU(memory=m,pc=z['LitLimit'])
                    c.a=c.x=token
                    c.y=0
                    c.p=0x31
                    while c.pc not in (z['Lit'],z['Advance']):
                        c.step()
                        assert c.processorCycles<3600
                    assert (c.pc==z['Advance'])==fast
                    if fast:
                        hits+=1
                        assert c.y==token+1 and m[1]==index+token+1
                        assert m[0xda26]==(count-token-1)&255
                        assert m[0x60f3:0x60f4+token]==list(range(index,index+token+1))
                        assert m[0x60f2]==m[0x60f4+token]==192
                    else:
                        slow+=1
                        assert c.x==token and c.y==0 and m[1]==index and m[0xda26]==count
                        assert m[0x60f2:0x6174]==[192]*130
                    sample+=1
    q=dict(parent=PIN,candidate=SHA,CPU_boundary_samples=sample,fast=hits,fallback=slow,
        scope='All token lengths, fragment equality and one-past, cursor limit and carry boundaries. C4 fragment metadata is private to each load.')
    print(q)
    (QA/'bgm-quick-boundaries-1226.json').write_text(json.dumps(q,indent=2)+'\n')

if __name__=='__main__':
    run()
