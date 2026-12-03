"""Bind the source-domain EnemyDataOffset consumer review; no writer.

This is a named/literal instruction census and pointer-domain supplement.
Actual interrupt continuations/read audits remain a separate required proof.
It is not a theorem about arbitrary indirect pointers or corrupted streams.
"""
from pathlib import Path
from hashlib import sha256
import re
import profile_current_cpu_pages_1130 as P

ROOT=Path(__file__).resolve().parents[2]
H=lambda data:sha256(data).hexdigest()
OPS=r'lda|ldx|ldy|sta|stx|sty|adc|sbc|and|ora|eor|bit|cmp|cpx|cpy|inc|dec|asl|lsr|rol|ror'
INSTRUCTION=re.compile(r'^(?:[\w.:]+:\s*)?(?:'+OPS+r')\s+(.+)$',re.I)
FIELD=re.compile(r'\bEnemyDataOffset\b|\$(?:0?73c|0?f3c|173c|1f3c)\b',re.I)


def qualify(raw):
    raw=bytes(raw)
    symbols=P.W.Symbols.bundle()
    assert P.W.address(symbols,'EnemyDataOffset')==0x073c
    files=sorted(p for folder in('src','tools/reference','build/generated/guest-audio')
        for p in(ROOT/folder).rglob('*')if p.is_file()and p.suffix in('.s','.inc'))
    references=[];bound={}
    for path in files:
        data=path.read_bytes();name=path.relative_to(ROOT).as_posix()
        bound[name]=H(data)
        for number,line in enumerate(data.decode().splitlines(),1):
            code=line.split(';',1)[0].strip()
            match=INSTRUCTION.match(code)
            if match and FIELD.search(match[1]):
                references.append(dict(file=name,line=number,instruction=code))
    assert {r['file']for r in references}=={'src/level_tiles.s','src/level_variants.s'}
    expanded=(ROOT/'src/expanded_audio.s').read_text()
    assert expanded.count('lda (XgAudioPtr),y')==1
    assert expanded.count('lda (XgLzCopy),y')==1
    assert expanded.count('sta (XgLzPosition),y')==1
    assert 'cmp #$c0\n  bne EndByte\n  lda #$a0' in expanded
    assert 'cmp #>XgLzHistory+8' in expanded and 'adc #8' in expanded
    history=P.W.address(symbols,'XgLzHistory')
    assert history%256==0 and history>=0x6000 and history+2048<=0x8000
    remaining=(ROOT/'src/remaining_audio.s').read_text()
    assert 'Byte:\n  ldy #0\n  lda (R0),y' in remaining
    assert 'pla\n  sta R1\n  pla\n  sta R0' in remaining
    irq=raw[16+126*8192:16+126*8192+68]
    assert H(irq)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    for path in(__file__,P.__file__):
        p=Path(path).resolve();bound[p.relative_to(ROOT).as_posix()]=H(p.read_bytes())
    return dict(passed=True,source_CPU_only=True,Mesen=False,input_SHA256=H(raw),
        counter_CPU_address=0x073c,source_files=len(files),references=references,
        named_or_literal_audio_NMI_consumers=[],
        expanded_indirect_domains=dict(stream=[0xa000,0xc000],
            initialized_ring=[history,history+2048],ring_bytes=2048),
        remaining_source_SFX='R0/R1 temporarily hold the initialized immutable source-SFX ROM stream, then both are restored. It is not the enemy data pointer.',
        IRQ68_SHA256=H(irq),IRQ_fields='0137/2005/2006/5128, no EnemyDataOffset consumer.',
        admission='Current initialized native/guest audio pointer and source-command domains. LevelEnemyInit/GroupInit consumers execute in the foreground enemy parser, not audio dispatch.',
        limits=['Source instruction census does not prove arbitrary computed pointers safe.',
            'Imported audio retains its established initialized ROM/private-state relocation contracts; do not infer a fresh all-owner compiled CFG from this census.',
            'Actual old/new IRQ/NMI continuation and mirrored073C read audits remain required.'],
        source_SHA256=bound,outputs=0,ROM_files=0)
