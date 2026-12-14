"""CV3 percussion overlay for the CV3-only E125 mirror. In-memory component."""
import json
from hashlib import sha256
from pathlib import Path
from component_cv3_music_1214 import ROOT,assemble,r,word,compile_player,EVENTS
from host_cv3_music_1214 import host
from test_cv3_context_1214 import Context,Music,call,p,encode

BASE=0xf880
SAMPLES=((0,17),(1,129),(5,257))
ROM=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
def offset(bank,pc):return 16+bank*8192+pc-0xe000

def overlay(raw):
    bass=(ROOT/'audio/bass/water-shield.dmc').read_bytes()
    assert raw[offset(127,0xf140):offset(127,0xf140)+3281]==bass
    assert raw[offset(125,0xf681):offset(125,0xfaf7)]==bass[0x541:0x9b7]
    assert raw[offset(125,0xfb7b):offset(125,0xfb8a)]==bytes.fromhex('0f0f0e0f0dc500fcd7fc44000c0c0c')
    out=bytearray(raw)
    for slot,n in SAMPLES:
        pc=BASE+64*slot
        assert 0xf681<=pc and pc+n<=0xfaf7
        pos=offset(125,pc)
        out[pos:pos+n]=r[0xe000+64*slot:0xe000+64*slot+n]
    for pc,n in ((0xf140,1089),(0xf5c0,193),(0xff00,193)):
        pos=offset(125,pc)
        assert raw[pos:pos+n]==out[pos:pos+n]
    return bytes(out)

def player(ids):
    core,score,sym=host(ids)
    _,labels,end=compile_player()
    site=labels[0x8937]-0xa000
    assert core[site:site+3]==bytes.fromhex('8d1240')
    # The sample table has one fixed offset, so no indexed lookup is needed.
    code=assemble(f"""
.segment "REMAP"
 php
 pha
 clc
 adc #{(BASE-0xc000)//64}
 sta $4012
 pla
 plp
 rts
""",{'REMAP':(end,0xaed0-end)})['images']['REMAP']
    core[site:site+3]=b'\x20'+word(end)
    core[end-0xa000:end-0xa000+len(code)]=code
    return core,score,sym

class Physical(Context):
    def __setitem__(self,a,v):
        if a==0x4012:
            self.actual=v
            v-=(BASE-0xc000)//64
            assert v in dict(SAMPLES)
        if a==0x4015 and v&16 and not self.left:
            pc=0xc000+64*self.actual
            n=1+16*self.ram[0x4013]
            slot=self.ram[0x4012]
            assert (slot,n) in SAMPLES
            addr=offset(125,pc)
            assert self.raw[addr:addr+n]==r[0xe000+slot*64:0xe000+slot*64+n]
            self.fired[slot]+=1
        super().__setitem__(a,v)

def main():
    import sys
    from collections import Counter
    brief='--brief' in sys.argv
    raw=ROM.read_bytes()
    image=overlay(raw)
    groups=json.loads((ROOT/'docs/qa/cv3-layout-1214.json').read_bytes())['playlists']
    profile=json.loads((ROOT/'docs/qa/cv3-profiles-1214.json').read_bytes())['rows']
    banks=[]
    rows=[]
    total=Counter()
    for group in groups:
        ids=group['cues']
        core,score,sym=player(ids)
        if not banks:banks.append(core)
        assert core==banks[0]
        banks.append(score)
        for i in (*ids,*EVENTS):
            m=Music()
            q=Physical(core,score)
            q.raw=image
            q.fired=Counter()
            m.ram[33]=152
            call(m,0xe227)
            call(m,0xe25f,p[0xcf80+i])
            call(q,sym['Start'],p[0xcf80+i])
            assert q.hw==[(0x4015,0)]+m.hw
            ticks=min(30 if brief else 28800,profile[i]['ticks'])
            peak=0
            for t in range(ticks):
                m.hw.clear()
                q.hw.clear()
                call(m,0xe24e)
                peak=max(peak,call(q,sym['Play']))
                assert q.hw==m.hw and m.left==q.left,(i,t)
                m.left=q.left=max(0,m.left-29781)
            rows.append(dict(cue=i,ticks=ticks,starts=dict(q.fired),peak=peak))
            total.update(q.fired)
            print(i,ticks,q.fired,flush=True)
    sizes=[len(encode(bytes(b))) for b in banks]
    print(sizes,sum(sizes),total)
    if not brief:
        assert set(total)==set(dict(SAMPLES))
        result=dict(parent=sha256(raw).hexdigest(),passed=True,rows=rows,compressed=sizes,
                    starts=dict(total),samples=SAMPLES,base=BASE,
                    scope='CPU calls with E125 resident. No live IRQ, competing SFX, DMA timing or mapper handoff.')
        out=ROOT/'build/cv3-dmc-1214'
        out.mkdir(exist_ok=True)
        (out/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
