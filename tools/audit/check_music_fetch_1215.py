"""Differential tests for the generic music reader, including PPU accesses."""
from hashlib import sha256
from pathlib import Path
from py65.devices.mpu6502 import MPU
import study_music_fetch_1215 as trial


class Bus(bytearray):
    def __getitem__(self, addr):
        if addr in (0x2002,0x2007):
            self.events.append(('r',addr))
            return next(self.values) if addr==0x2007 else 0
        return super().__getitem__(addr)

    def __setitem__(self, addr, value):
        if addr in (0x2006,0x5127,0x512b,0x5130):
            self.events.append(('w',addr,value))
        super().__setitem__(addr,value)


def run(bus, count, index, meta, length):
    bus.events=[]
    bus.values=iter((0x77,length&255,length>>8,0x81,0x33,0xc5))
    bus[0xda26]=count&255
    bus[0xda27]=count>>8
    bus[0xd767]=index
    bus[0xd768+index]=meta
    bus[0xdb07+index]=0x55
    cpu=MPU(memory=bus,pc=trial.START)
    cpu.sp=0xe0
    cpu.stPushWord(0x8122)
    cpu.a,cpu.x,cpu.y,cpu.p=meta,length&255,index,0x30|(meta&0xc7)
    for _ in range(90):
        if cpu.pc==0x8123:
            return ((cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp,bus.events,bus[0xda26:0xda28],
                     bus[0xd767:0xd780],bus[0xdb07:0xdb1f]),cpu.processorCycles)
        cpu.step()
    raise AssertionError(hex(cpu.pc))


if __name__=='__main__':
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    image=trial.compose(raw)
    assert trial.inverse(image)==raw
    assert sha256(image).hexdigest()=='d5b82c982bfa8f484ed3cbb5075ce59fc774ea6cf062147188c290b9c1731e8b'
    buses=[]
    for code in trial.reader():
        b=Bus(65536)
        b[trial.START:0xdb07]=code
        buses.append(b)
    cases=[(n,n%24,n%256,n) for n in range(1,1025)]
    cases.extend((0,i,m,n) for i in range(24) for m in range(256)
                 for n in ((1,255,256,257,512,768,1020) if i>=16 else (1,)))
    savings=set()
    for args in cases:
        (left,old),(right,new)=[run(bus,*args) for bus in buses]
        assert left==right,args
        savings.add(old-new)
    print(len(cases),'reader comparisons passed. Cycle savings',sorted(savings))
