"""Relocate the three-channel Goblins player into the C window."""
from compact_cd_music_1214 import H,ROOT,ROM,START,END,PARENT
from component_fast_music_1214 import encode
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler
from pathlib import Path
import json
OUT=ROOT/'build/arthur-core-1214'
def original():
    raw=Path("C:/NES/Ghosts'n Goblins (USA).nes").read_bytes()
    assert H(raw)=='a263db625853b563aca356a8651f69c9092428dd2b665b6fd5c75ea5b1439d31'
    return bytes(32768)+raw[16+49152:16+65536]+raw[16+114688:16+131072]
def relocate():
    src=original()
    out=bytearray(8192)
    out[0x380:0x16fe]=src[0x8380:0x96fe]
    d=Disassembler(MPU(memory=bytearray(src)))
    # Relocate jump vectors, then walk instructions excluding embedded tables.
    for i in (0x382,0x385,0x387,0x389):out[i]+=64
    pc=0x838a
    while pc<0x883a:
        n,t=d.instruction_at(pc)
        assert t!='???'
        if n==3:
            h=src[pc+2]
            if 0x83<=h<=0x89:out[pc-0x8000+2]+=64
            elif h==6:out[pc-0x8000+2]=0xdf
            else:assert h in (0,0x40),(hex(pc),t)
        pc+=n
    assert pc==0x883a
    out[0x3ec]=0xc9
    out[0x3ff]=out[0x42c]=0xdf
    for off in range(0x83b,0x846,2):out[off]+=64
    # Only the fifteen three-voice songs are callable. Effects stay native
    # to the crossover. Keep every original pitch and duration table.
    out[0x9af+15*12:0xb8f]=bytes(25*12)
    for i in range(15):
        for off in (3,5,7):
            k=0x9af+i*12+off
            assert 0x8b<=out[k]<=0x96
            out[k]+=64
    for i in range(0xb8f,0x16f8):
        if out[i]==1:
            assert out[i+2]==0x89
            out[i+2]+=64
        if out[i]==2:
            assert out[i+1]==255 and 0x8b<=out[i+3]<=0x96
            out[i+3]+=64
    return bytes(out)
class Bus(bytearray):
    def __setitem__(self,a,v):
        if isinstance(a,int):
            if a<256:self.zp.add(a)
            elif 0x4000<=a<=0x4017:self.events.append((a,v))
            else:assert 0x100<=a<0x200 or self.base<=a<self.base+80,hex(a)
        super().__setitem__(a,v)
def call(m,pc,a):
    c=MPU(memory=m,pc=pc)
    c.a=a
    c.sp=0xdc
    c.stPushWord(0x7aff)
    m.events=[]
    for _ in range(2000):
        if c.pc==0x7b00:break
        assert m[c.pc],hex(c.pc)
        c.step()
    else:raise AssertionError(hex(c.pc))
    assert c.sp==0xdc
    return c.processorCycles
def compare(count):
    src=original()
    core=relocate()
    print('packed',len(encode(core)),flush=True)
    rows=[]
    zp=set()
    for song in range(15):
        old=Bus(src)
        new=Bus(65536)
        new[0xc000:0xe000]=core
        for m,base in ((old,0x680),(new,0xdf80)):
            m.base=base
            m.zp=zp
            m[base:base+80]=bytes(80)
        peak=0
        events=[]
        periods=set()
        last=0
        for f in range(-1,count):
            pc=0x8383 if f<0 else 0x8380
            call(old,pc,song)
            peak=max(peak,call(new,pc+16384,song))
            assert old.events==new.events,(song,f,old.events,new.events)
            if new.events:
                last=f
                periods.update(v for a,v in new.events if a in (0x4002,0x4006,0x400a))
            events.extend(new.events)
        rows.append(dict(song=song,peak=peak,last=last,periods=len(periods),writes=len(events),digest=H(bytes(q for a,v in events for q in (a&255,v)))))
        print(song,last,len(periods),peak,flush=True)
    return dict(rows=rows,frames=count,zp=sorted(zp),packed=len(encode(core)))
if __name__=='__main__':
    import sys
    OUT.mkdir(exist_ok=True)
    result=compare(int(sys.argv[1]) if len(sys.argv)>1 else 3600)
    print(result['zp'])
    (OUT/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
