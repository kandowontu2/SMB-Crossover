"""Exercise the final assembled 6502 host, including channel ownership and hurry return."""
import compose_celeste_host_1214 as Host
from collections import Counter
import json
S=Host.S
class Bus(bytearray):
    def __setitem__(self,a,v):
        if isinstance(a,int):
            if 0x4000<=a<=0x4017 or 0x5000<=a<=0x5015:self.events.append((a,v))
            if a==0x4015 and v&16:
                assert self[0x5117]==253 and 219<=self[0x4012]<=225 and self[0x4013]<=3
                self.samples[self[0x4012]]+=1
        super().__setitem__(a,v)
def tick(m,z):
    cpu=S.D.NesMPU(memory=m,pc=0xdb00)
    cpu.sp=0xd0
    cpu.stPushWord(0x7aff)
    m.events=[]
    for _ in range(12000):
        if cpu.pc==0x7b00:break
        assert m[cpu.pc],hex(cpu.pc)
        cpu.step()
    else:raise AssertionError(hex(cpu.pc))
    assert cpu.sp==0xd0 and m[0x5115]==0x85 and m[0x5116]==m[0x7da1]
    assert m[:3]==b'abc' and m[0xde:0xe1]==b'def'
    for flag,base in ((0x156,0x4000),(0x157,0x4004),(0x159,0x400c)):
        if m[flag]:assert all(not base<=a<base+4 for a,v in m.events)
    return cpu.processorCycles
def main():
    payload=[]
    image,z=Host.build(S.ROM.read_bytes(),capture=payload)
    rows=[]
    for idx in range(14):
        m=Bus(65536)
        m.events=[]
        m.samples=Counter()
        m[0x7da1]=0x84
        m[:3]=b'abc'
        m[0xde:0xe1]=b'def'
        m[0xa000:0xe000]=b''.join(payload)
        m[0xe000:]=image[S.M.off(125,0xe000):S.M.off(125,0xe000)+8192]
        if idx>=7:
            m[0x101]=4
            tick(m,z)
            m[0x101]=0
        m[0x101+idx//7]=1<<(idx%7)
        peak=0
        for f in range(650):
            for a in (0x156,0x157,0x159):m[a]=int(120<=f<150)
            peak=max(peak,tick(m,z))
            if f==150:assert {0x4003,0x4007}<=set(a for a,v in m.events)
            m[0x101]=m[0x102]=0
        if idx==13:assert m[z['v_cursong']]==55
        m[0x101]=128
        tick(m,z)
        assert m[0x5015]==0 and m[0x4015]==0
        rows.append(dict(index=idx,frames=650,peak=peak,samples=m.samples))
        print(rows[-1],flush=True)
    (Host.OUT/'frames.json').write_text(json.dumps(dict(candidate=S.H(image),rows=rows),indent=2)+'\n')
if __name__=='__main__':main()
