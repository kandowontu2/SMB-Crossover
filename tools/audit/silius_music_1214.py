from py65.devices.mpu6502 import MPU
from pathlib import Path
import hashlib

import json

SOURCE = '12f5c5e413a2aa5bff75b5077e4477497d7e49aa432560c2e8c3fd3cc71910cc'


class Bus(list):
    def __setitem__(self, address, value):
        if isinstance(address, int) and 0x4000 <= address <= 0x4017:
            self.events.extend((address & 255, value))
        super().__setitem__(address, value)


def probe(raw, song, frames=36000, *, bus=Bus, cpu=MPU, state=0x700):
    b=raw[16:16+raw[4]*16384]
    m=cpu(memory=bus([0]*65536))
    m.memory.events=bytearray()
    a=m.memory
    a[32768:]=b[81920:98304]+b[-16384:]
    def call(pc,v=0):
        m.pc=pc
        m.a=v
        m.stPushWord(0x5fff)
        start=m.processorCycles
        while m.pc!=0x6000:
            if not 0x8000<=m.pc or m.processorCycles-start>50000:
                raise ValueError(hex(m.pc),song)
            m.step()
        return m.processorCycles-start
    call(0x8006)
    call(0x8003,song)
    pitches=set()
    peak=0
    seen={}
    digest=hashlib.sha256()
    repeat=None
    for i in range(frames):
        a.events.clear()
        peak=max(peak,call(0x8000))
        pitches.add(tuple(a[0x4002:0x400b:4]))
        digest.update(bytes(a.events)+b'\xff')
        if not any(a[state+2:state+10]):
            kind='ended'
            break
        key=bytes(a[state:state+256]+a[0xe0:0x100])
        if key in seen:
            first=seen[key]
            repeat=[first+1,i-first]
            kind='repeated driver state'
            break
        seen[key]=i
    else:
        kind='limit'
    return dict(status=kind,frames=i+1,repeat=repeat,peak_cycles=peak,
                pitch_tuples=len(pitches),apu_write_hash=digest.hexdigest())


if __name__=='__main__':
    raw=Path('C:/NES/Journey to Silius (USA).nes').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE:
        raise ValueError('Unexpected source revision')
    table=16+10*8192+0x3efb
    ids={}
    cues={}
    for song in range(16):
        pointer=int.from_bytes(raw[table+2*song:table+2*song+2],'little')
        original=ids.setdefault(pointer,song)
        result=probe(raw,song) if original==song else dict(alias=original)
        cues[song]=dict(pointer=hex(pointer),**result)
        print(song,result.get('status'),result.get('frames'),result.get('repeat'),flush=True)
    output=Path('build/silius-music-1214/proof.json')
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(
        json.dumps(dict(source=SOURCE,scope='Source driver, no DMC DMA or IRQ simulation',cues=cues),
                   indent=2)+'\n',encoding='utf-8')
