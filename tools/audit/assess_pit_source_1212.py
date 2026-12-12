"""Numeric source inventory for potential Pit area themes. No score output."""
from pathlib import Path
import json
from hashlib import sha256
from py65.devices.mpu6502 import MPU

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/pit-source-1212/receipt.json'
SOURCE=Path('C:/NES/Kid Icarus (USA, Europe) (Rev 1).nes')
PIN='335d09f48e5ebb1d7123d1599c5867b9e52b5b4393b7ad92c39cf6a064424233'
H=lambda data:sha256(data).hexdigest()


class Memory(list):
    def __init__(self,source):
        super().__init__([0]*65536)
        self[0x8000:0xc000]=source[16+4*16384:16+5*16384]
        self[0xc000:]=source[16+7*16384:16+8*16384]
        self.writes=[]
        self.addresses=set()
        self.ram=set()
    def __setitem__(self,a,v):
        if isinstance(a,int):
            if 0x4000<=a<=0x4017:self.writes.append((a,v))
            elif a<0x800:self.ram.add(a)
            else:raise AssertionError(('Unexpected external store',hex(a)))
        return super().__setitem__(a,v)
    def __getitem__(self,a):
        if isinstance(a,int):
            if a>=0x8000:self.addresses.add(a)
            elif a>=0x800:raise AssertionError(('Unexpected external read',hex(a)))
        return super().__getitem__(a)


def invoke(cpu,pc):
    cpu.pc=pc
    cpu.a=cpu.x=cpu.y=0
    cpu.sp=0xfd
    cpu.p=0x24
    cpu.memory.writes.clear()
    cpu.memory[0x1fe]=0xff
    cpu.memory[0x1ff]=0x7e
    before=cpu.processorCycles
    for _ in range(16000):
        if cpu.pc==0x7f00:
            assert cpu.sp==255
            return cpu.processorCycles-before
        assert cpu.pc>=0x8000 and cpu.memory[cpu.pc]!=0,hex(cpu.pc)
        cpu.step()
    raise AssertionError('Unbounded source call')


def sample(raw,queue,mask):
    m=Memory(raw)
    cpu=MPU(memory=m)
    invoke(cpu,0xa000)
    m[queue]=mask
    tones=sha256()
    pulses=[]
    cost=[]
    dmc=0
    for frame in range(900):
        cost.append(invoke(cpu,0xa003))
        for at,v in m.writes:
            if 0x4000<=at<=0x400b and at%4>=2:
                pulses.append(frame)
                tones.update(bytes((frame>>8,frame&255,at&255,v)))
            if at==0x4015 and v&16:dmc+=1
    return dict(queue=queue,mask=mask,pitch_writes=len(pulses),last_pitch=max(pulses,default=-1),
                pitch_SHA256=tones.hexdigest(),peak=max(cost),mean=round(sum(cost)/len(cost),2),
                DMC_enables=dmc,bytes_read=len(m.addresses),outside_A000_BFFF=sum(not 0xa000<=a<0xc000 for a in m.addresses),
                zp=sorted(x for x in m.ram if x<256)),m.addresses


def main():
    raw=SOURCE.read_bytes()
    assert H(raw)==PIN and raw[0x12010:0x12016]==bytes.fromhex('4c06a04cfda0')
    rows=[]
    union=set()
    for q in (0x385,0x384):
        for i in range(8):
            r,touched=sample(raw,q,1<<i)
            print(hex(q),r['mask'],r['pitch_writes'],r['last_pitch'],r['bytes_read'],r['peak'],flush=True)
            rows.append(r)
            if r['last_pitch']>=800:union.update(touched)
    sig={r['pitch_SHA256']for r in rows if r['last_pitch']>=800}
    doc=dict(passed=True,source_only=True,ROM_files=0,source_SHA256=PIN,observations=rows,
             distinct_late_pitch_prefixes=len(sig),combined_addresses=len(union),
             source_code_SHA256=H(Path(__file__).read_bytes()),init=0xa000,tick=0xa003,bank=4,frames=900,
             scope='One queue bit on the first call after reset. Late pitch writes indicate candidates only. No song label, complete loop or relocation claim.')
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(doc,separators=(',',':'))+'\n')


if __name__=='__main__':main()
