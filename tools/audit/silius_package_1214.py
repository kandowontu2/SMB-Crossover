"""Combine area data, relocated code, gate and E125 sample table in two WRAM banks."""
import json
import re
from pathlib import Path
from collections import Counter
from silius_bridge_1214 import ENTRY, GATE, check
from silius_state_1214 import AREAS, Trace, probe, ROOT, S, SOURCE, START, STATE
import silius_kit_1214 as kit


def receipt(name):
    return json.loads((ROOT/f'docs/qa/{name}-1214.json').read_bytes())


def package(raw,plan):
    assert S.H(raw)==SOURCE
    mask=bytearray(16384)
    for song in AREAS:
        trace=Trace([0]*65536)
        probe(raw,song,bus=lambda _:trace)
        mask[:]=bytes(map(max,mask,trace.reads[:16384]))
    for gap in re.finditer(b'\0+',mask):
        if len(gap[0])<=2:
            mask[gap.start():gap.end()]=b'\1'*len(gap[0])
    assert not any(mask[ENTRY-0x8000:kit.TABLE-0x8000+208])
    body=raw[START:START+16384]
    mem=bytearray(65536)
    mem[0x8000:0xc000]=bytes(b if m else 0 for b,m in zip(body,mask))
    for pc in plan['patches']:
        assert mem[pc+2]==7
        mem[pc+2]=STATE>>8
    mem[ENTRY:ENTRY+len(GATE)]=GATE
    mem[0xbf51:0xbfc1]=body[0x3f51:0x3fc1]
    kit.install(mem)
    mem[0xbf51:0xbfc1]=bytes(112)
    return [bytes(mem[p:p+8192]) for p in (0x8000,0xa000)]


def main():
    raw=Path('C:/NES/Journey to Silius (USA).nes').read_bytes()
    plan=receipt('silius-state')
    banks=package(raw,plan)
    sizes=[len(S.encode(b)) for b in banks]
    print(sizes,sum(sizes),flush=True)
    ref=receipt('silius-kit')
    rom=S.ROM.read_bytes()
    assert S.H(rom)==ref['parent']
    from pack_music_suffixes_1214 import I,place
    extra=receipt('music-small-probe')
    assert extra['parent']==ref['parent'] and [778,928] in extra['accepted']
    pages=[tuple(pair) for pair in receipt('silius-fill')['loader']['pages']]+[(778,928)]
    fixture=place(rom,pages,b''.join(map(S.encode,banks)))
    machine=I.machine(fixture,I.assemble([(2,pages)]))
    loaded=I.run(machine,8)
    assert loaded['banks'][5:7]==list(map(S.H,banks))
    assert set(loaded['pages'])=={493,*(p for p,_ in pages)}
    banks=[bytes(machine[0].ram[i]) for i in (5,6)]
    for key,row in ref['rows'].items():
        plan['areas'][key]['comparison_hash']=row['hash']
    def prepare(mem):
        mem[0x8000:0xc000]=b''.join(banks)
        mem[0xc000:0xe000]=bytes(8192)
        mem[0xe000:]=rom[16+125*8192:16+126*8192]
    counts=Counter()
    result=check(raw,plan,prepare=prepare,observe=kit.observer(counts,False))
    assert sum(counts.values())==ref['requests']
    report=dict(parent=ref['parent'],source=SOURCE,sizes=sizes,hashes=list(map(S.H,banks)),
        rows=result,requests=sum(counts.values()),pages=pages,cycles=loaded['cycles'],
        scope='Cold-loaded WRAM image. CPU simulation with E125 selected. No mapper dispatch or DMA.')
    out=ROOT/'build/silius-package-1214/proof.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
