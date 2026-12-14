"""Check relocation of the Silius state page while retaining source DMC mapping."""
from pathlib import Path
import json
from py65.disassembler import Disassembler
from silius_music_1214 import MPU, Bus, SOURCE, probe
from silius_sparse_1214 import ROOT, START, Trace, S

STATE=0xbd00
AREAS=(7,8,9,10,5)


class Coverage(MPU):
    def step(self):
        self.code.add(self.pc)
        return super().step()


class Protected(Bus):
    def __setitem__(self,k,v):
        if isinstance(k,int) and not (0xe0<=k<0xf0 or 0x100<=k<0x200
                or STATE<=k<STATE+256 or 0x4000<=k<=0x4015):
            raise ValueError(('unexpected write',hex(k)))
        super().__setitem__(k,v)


def relocate(body,code,mask):
    if any(mask[STATE-0x8000:STATE-0x8000+256]):
        raise ValueError('Live score at proposed RAM')
    m=MPU()
    m.memory[0x8000:0xc000]=body
    d=Disassembler(m)
    result=bytearray(body)
    patches=[]
    for pc in sorted(code):
        n,_=d.instruction_at(pc)
        if n==3 and m.memory[pc+2]==7:
            result[pc+2-0x8000]=STATE>>8
            patches.append(pc)
    return bytes(result),patches


def main():
    raw=Path('C:/NES/Journey to Silius (USA).nes').read_bytes()
    assert S.H(raw)==SOURCE
    catalog=json.loads((ROOT/'docs/qa/silius-music-1214.json').read_bytes())
    mask=bytearray(16384)
    Coverage.code=set()
    expected={}
    for song in AREAS:
        trace=Trace([0]*65536)
        expected[song]=probe(raw,song,bus=lambda _:trace,cpu=Coverage)
        assert expected[song]['apu_write_hash']==catalog['cues'][str(song)]['apu_write_hash']
        mask[:]=bytes(map(max,mask,trace.reads[:16384]))
    body=raw[START:START+16384]
    import re
    for gap in re.finditer(b'\0+',mask):
        if len(gap[0])<=2:
            mask[gap.start():gap.end()]=b'\1'*len(gap[0])
    sparse=bytes(b if m else 0 for b,m in zip(body,mask))
    relocated,patches=relocate(sparse,Coverage.code,mask)
    print(len(patches),flush=True)
    test=raw[:START]+relocated+raw[START+16384:]
    for song in AREAS:
        result=probe(test,song,bus=Protected,state=STATE)
        if result!=expected[song]:
            raise ValueError((song,result))
        print(song,result['frames'],flush=True)
    sizes=[len(S.encode(relocated[i:i+8192])) for i in (0,8192)]
    report=dict(source=SOURCE,state=STATE,patches=patches,sizes=sizes,areas=expected,
        scope='Source fixed bank and isolated zero page. CPU-only comparison through catalog stopping points.')
    out=ROOT/'build/silius-state-1214/proof.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(sizes)


if __name__=='__main__':
    main()
