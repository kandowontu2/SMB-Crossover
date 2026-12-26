"""Source-only vblank burst. Synthetic addresses, no live ROM allocation."""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import json
from py65.devices.mpu6502 import MPU
from component_compact_music_menu_1213 import assemble
import check_bgm_bank_fit_1226 as fit

# Entry: vblank just began, NMI/DMC/IRQ quiescent, increment=1.
# The caller patches the immediate operands outside the critical section.
# Restore the last selected CHR register group last (swappable pairs).
SOURCE = """
.segment "TEST"
 bit $2002
SourceUpper:
 lda #0
 sta $5130
SourcePage:
 lda #0
 sta $5127
 sta $512b
AddressH:
 lda #0
 sta $2006
AddressL:
 lda #0
 sta $2006
 lda $2007
NegativeLength:
 ldy #0
Loop:
 lda $2007
Target:
 sta $6000,y
 iny
 bne Loop
UpperA:
 lda #0
 sta $5130
LowA:
 lda #0
 sta $5127
UpperB:
 lda #0
 sta $5130
LowB:
 lda #0
 sta $512b
OldUpper:
 lda #0
 sta $5130
OldControl:
 lda #0
 sta $2000
ScrollX:
 lda #0
 sta $2005
ScrollY:
 lda #0
 sta $2005
 rts
"""


class Bus(list):
    def __init__(self,rom):
        super().__init__([0]*65536)
        self.rom=rom
        self.upper=3
        self.pages={0x5127:521,0x512b:298}
        self.last=0x5127
        self.buffer=0xa5
        self.toggle=1
        self.scroll=[]
        self.writes=[]
        self.reads=[]

    def __getitem__(self,k):
        if k==0x2002:
            self.toggle=0
            return 128
        if k==0x2007:
            assert self.pages[0x5127]==self.pages[0x512b] and not self.toggle
            pos=self.pages[self.last]*1024+(self.address&1023) if self.address<0x2000 else None
            self.reads.append(pos)
            self.buffer,old=self.rom[pos] if pos is not None else 0,self.buffer
            self.address+=1
            return old
        return super().__getitem__(k)

    def __setitem__(self,k,v):
        if k==0x5130:
            self.upper=v
        elif k in (0x5127,0x512b):
            self.pages[k]=self.upper*256+v
            self.last=k
        elif k==0x2006:
            self.address=self.address+v if self.toggle else v*256
            self.toggle^=1
        elif k==0x2005:
            self.scroll.append(v)
            self.toggle^=1
        elif k==0x2000:
            assert v==0x20
        elif 0x6000<=k<0x8000:
            self.writes.append(k)
        else:
            raise AssertionError((hex(k),v))
        super().__setitem__(k,v)


def chunks(addresses):
    start=0
    for i,a in enumerate(addresses):
        if i and (i-start==128 or a%1024==0 or a!=addresses[i-1]+1):
            yield addresses[start],i-start
            start=i
    yield addresses[start],len(addresses)-start


def execute(obj,bus,source,dest,n,last):
    code=bytearray(obj['images']['TEST'])
    z=obj['symbols']
    addr=0x1c00+(source&1023)
    args=dict(SourceUpper=source>>18,SourcePage=(source>>10)&255,
              AddressH=addr>>8,AddressL=addr&255,NegativeLength=256-n,
              UpperA=2,LowA=9,UpperB=1,LowB=42,OldUpper=3,
              OldControl=32,ScrollX=19,ScrollY=27)
    for name,v in args.items():
        code[z[name]-0x9000+1]=v
    if last==0x5127:
        a,b=z['UpperA']-0x9000,z['UpperB']-0x9000
        code[a:b],code[b:b+10]=code[b:b+10],code[a:b]
    at=z['Target']-0x9000+1
    code[at:at+2]=(dest-(256-n)).to_bytes(2,'little')
    list.__setitem__(bus,slice(0x9000,0x9000+len(code)),code)
    bus.last=last
    bus.reads.clear()
    bus.scroll.clear()
    bus.writes.clear()
    cpu=MPU(memory=bus,pc=0x9000)
    cpu.sp=0xfd
    list.__setitem__(bus,0x1fe,0xff)
    list.__setitem__(bus,0x1ff,0x8f)
    for step in range(600):
        cpu.step()
        if cpu.pc==0x9000: break
    assert cpu.pc==0x9000 and cpu.sp==255
    assert bus.upper==3 and bus.last==last and bus.pages=={0x5127:521,0x512b:298}
    assert bus.scroll==[19,27] and not bus.toggle
    assert bus.writes==list(range(dest,dest+n))
    assert bus.reads[:-1]==list(range(source,source+n))
    assert bus.reads[-1]==(source+n if (source+n)%1024 else None)
    assert cpu.processorCycles+128<2273
    return cpu.processorCycles


def exercise(obj, bus_type, segments, transfer):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    addresses=[]
    original=fit.V1.Stream.read
    def trace(s):
        v=original(s)
        addresses.append(s.linear-1 if s.linear is not None else s.base+s.pos-1-fit.V1.CHR)
        return v
    with patch.object(fit.V1.Stream,'read',trace):
        rows=fit.check(raw)

    bus=bus_type(raw[fit.V1.CHR:])
    cycles=[]
    totals=Counter()
    sunny=743*1024+613+413+225+2077+100+255
    for row in rows:
        tag=row['tag']
        size=row['encoded_bytes']
        if tag==0:
            src=list(range(sunny,sunny+size))
            sunny+=size
        else:
            src=addresses[:size]
            del addresses[:size]
        schedule=list(segments(src))
        totals[tag]+=len(schedule)
        for last in (0x5127,0x512b):
            d=0x8000-size
            list.__setitem__(bus,slice(0x6000,0x8000),[0xa5]*8192)
            for start,n in schedule:
                cycles.append(transfer(obj,bus,start,d,n,last))
                d+=n
            assert d==0x8000
            assert fit.H(bytes(bus[0x8000-size:0x8000]))==row['encoded_SHA256']
            assert all(x==0xa5 for x in bus[0x6000:0x8000-size])
    assert not addresses
    return cycles, totals


def main():
    obj=assemble(SOURCE,{'TEST':(0x9000,128)})
    cycles,totals=exercise(obj,Bus,chunks,execute)
    result=dict(nightly=fit.PIN,worker_bytes=len(obj['images']['TEST']),calls=len(cycles),
                maximum_cycles=max(cycles),transfer_windows=dict(sorted(totals.items())),
                scope='Simulated transfer only. Host schedules payloads, excludes link/header/bootstrap reads and independent verification. No mounted caller, NMI or native screen test.')
    print(result)
    Path('docs/qa/bgm-burst-1226.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    main()
