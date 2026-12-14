"""Execute the area driver through a 6502 zero-page preserving call gate."""
import hashlib
import json
from pathlib import Path
from silius_state_1214 import AREAS, MPU, Protected, ROOT, SOURCE, START, STATE, S

ENTRY=0xbc00
# A=0 ticks the current song. A nonzero selects a new area and ticks once.
# WRAM $bce0..$bcee saves gameplay's zero page, $bcf0..$bcf3 holds channel flags.
GATE=bytes.fromhex("""
 a8
 a2 0e
 b5 e0 9d e0 bc ca 10 f8
 a2 03
 bd f0 bc 95 eb ca 10 f8
 98 f0 09
 48 20 06 80 68 20 03 80 ea
 20 00 80
 a2 03
 b5 eb 9d f0 bc ca 10 f8
 a2 0e
 bd e0 bc 95 e0 ca 10 f8
 60
""")


class Memory(Protected):
    def __setitem__(self,k,v):
        if isinstance(k,int) and 0xbce0<=k<=0xbcf3:
            return list.__setitem__(self,k,v)
        super().__setitem__(k,v)


def check(raw,plan,*,prepare=None,observe=None,reference=False):
    body=bytearray(raw[START:START+16384])
    for pc in plan['patches']:
        assert body[pc+2-0x8000]==7
        body[pc+2-0x8000]=STATE>>8
    mem=Memory([0]*65536)
    mem[0x8000:0xc000]=body
    mem[0xc000:]=raw[16+14*8192:16+16*8192]
    mem[ENTRY:ENTRY+len(GATE)]=GATE
    mem[0xbce0:0xbcf4]=bytes(20)
    if prepare:
        prepare(mem)
    cpu=MPU(memory=mem)
    rows={}
    for song in AREAS:
        expected=plan['areas'][str(song)]
        digest=hashlib.sha256()
        peak=0
        for i in range(expected['frames']):
            game=bytes((i*13+j*31+song)&255 for j in range(15))
            mem[0xe0:0xef]=game
            mem.events=bytearray()
            cpu.a=song if not i else 0
            cpu.pc=ENTRY
            cpu.stPushWord(0x5fff)
            start=cpu.processorCycles
            while cpu.pc!=0x6000:
                if i==0 and cpu.pc==0x8000:
                    mem.events.clear()
                if cpu.processorCycles-start>30000:
                    raise ValueError(hex(cpu.pc))
                cpu.step()
            if bytes(mem[0xe0:0xef])!=game or cpu.sp!=255:
                raise ValueError((song,i,'game state'))
            events=observe(song,mem.events) if observe else mem.events
            digest.update(events+b'\xff')
            if i:
                peak=max(peak,cpu.processorCycles-start)
            else:
                first=cpu.processorCycles-start
        if not reference and digest.hexdigest()!=expected.get('comparison_hash',expected['apu_write_hash']):
            raise ValueError((song,'audio mismatch'))
        rows[song]=dict(frames=expected['frames'],peak=peak,initial=first,hash=digest.hexdigest())
        print(song,peak,first,flush=True)
    return rows


if __name__=='__main__':
    raw=Path('C:/NES/Journey to Silius (USA).nes').read_bytes()
    assert S.H(raw)==SOURCE
    plan=json.loads((ROOT/'docs/qa/silius-state-1214.json').read_bytes())
    rows=check(raw,plan)
    out=ROOT/'build/silius-bridge-1214/proof.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(dict(source=SOURCE,rows=rows,gate_bytes=len(GATE),
        scope='CPU test, injected gate, original fixed bank, no DMC DMA. Gameplay scratch changed every frame.'),
        indent=2)+'\n')
