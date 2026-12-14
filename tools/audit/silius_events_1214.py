"""Build the 14-slot version of Jay's player, with an isolated DMC lookup."""
import json,re
from pathlib import Path
from unittest.mock import patch
from silius_state_1214 import Coverage, Trace, probe, relocate, S, ROOT, SOURCE, START, STATE
from silius_bridge_1214 import ENTRY, GATE
import silius_dispatch_1214 as J
import silius_kit_1214 as K

OUT=ROOT/'build/silius-events-1214'
TRACKS=(7,9,8,10,5,2,4,1,3,13,12,1,13,3)
TABLE=0xba30
HOST=J.SRC.replace(' bne Return',' beq Active\n jmp Return\nActive:',1).replace(
    ' lda $0102\n bne Stop',' lda $0102\n bmi Stop\n bne Event').replace(
    ' ldx #0\nFind:', ' ldx #0\n beq Find\nEvent:\n ldx #7\nFind:').replace(
    ' cpx #5\n bcs Stop','').replace(' .byte 7,9,8,10,5',' .byte '+','.join(map(str,TRACKS)))


def component(raw,recipe):
    assert S.H(raw)==SOURCE
    mem=bytearray(65536)
    for a,b in recipe['ranges']:
        mem[0x8000+a:0x8000+b]=raw[START+a:START+b]
    for pc in recipe['patches']:
        assert mem[pc+2]==7
        mem[pc+2]=STATE>>8
    assert not any(mem[TABLE:STATE+256])
    # The original cue zero is a song, but the host uses zero to advance.
    # Point duplicate ID four at that song without changing native ID two.
    mem[0xbf03:0xbf05]=mem[0xbefb:0xbefd]
    mem[ENTRY:ENTRY+len(GATE)]=GATE
    mem[0xbf51:0xbfc1]=raw[START+0x3f51:START+0x3fc1]
    with patch.object(K,'TABLE',TABLE):
        K.install(mem)
    mem[0xbf51:0xbfc1]=bytes(112)
    scores={'JAY MCCRAY':(bytes(mem[0x8000:0xa000]),bytes(mem[0xa000:0xc000]))}
    return J.embed(scores,source=HOST,table=TABLE-0xa000)['JAY MCCRAY']


def study(raw):
    assert S.H(raw)==SOURCE
    Coverage.code=set()
    mask=bytearray(16384)
    catalog=J.receipt('silius-music')['cues']
    for song in sorted(set(TRACKS)-{4}|{0}):
        trace=Trace([0]*65536)
        observed=probe(raw,song,bus=lambda _:trace,cpu=Coverage)
        assert catalog[str(song)]['apu_write_hash']==observed['apu_write_hash']
        mask[:]=bytes(map(max,mask,trace.reads[:16384]))
    assert not any(mask[TABLE-0x8000:STATE-0x8000+256]),hex(0x8000+max(i for i in range(0x3e00) if mask[i]))
    for gap in re.finditer(b'\0{1,}',mask):
        if len(gap[0])<=2:mask[gap.start():gap.end()]=b'\1'*len(gap[0])
    _,patches=relocate(raw[START:START+16384],Coverage.code,mask)
    return dict(source=SOURCE,patches=patches,ranges=[m.span() for m in re.finditer(b'\1+',mask)])


if __name__=='__main__':
    raw=Path('C:/NES/Journey to Silius (USA).nes').read_bytes()
    plan=study(raw)
    banks=component(raw,plan)
    plan.update(tracks=TRACKS,hashes=list(map(S.H,banks)),sizes=[len(S.encode(b)) for b in banks],
                scope='Source read coverage and compilation only. Adapted E110 samples, provisional event mapping.')
    print(plan['sizes'],flush=True)
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(plan,indent=2)+'\n')
