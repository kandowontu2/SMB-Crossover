"""Self-funded compact wide-CHR publisher; no cartridge writer or aliasing.

Replaces only the existing 418-byte A62 body. Direct modes keep their literal
physical page, mode84/85 still enter the original shim, and special slots 4/8
retain their current overrides. The retired tail is conditional space only.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json
import traceback
from unittest.mock import patch

import component_chr_zero_alias_local_1212 as Base

ROOT,H,ROM,PIN=Base.ROOT,Base.H,Base.ROM,Base.PIN
OUT=ROOT/'build/chr-compact-local-1212/receipt.json'
START,END,BANK=Base.START,Base.END,Base.BANK
SOURCE=Base.SOURCE

COMPACT='''
.segment "LOCAL"
CompactWide:
php
txa
pha
ldx #0
CompactLoop:
cpx #4
beq CompactSpecial4
cpx #8
beq CompactSpecial8
CompactMode:
lda X5ChrMode,x
bpl CompactLegacy
cpx #0
bne CompactDirect
cmp #$84
beq CompactSpecial0
cmp #$85
beq CompactSpecial0
CompactDirect:
and #3
sta $5130
lda CurrentCHRBank,x
jmp CompactStore
CompactLegacy:
lda #0
sta $5130
lda CurrentCHRBank,x
tay
lda ChrPhysicalMap,y
CompactStore:
sta $5120,x
inx
cpx #12
bne CompactLoop
lda #0
sta $5130
pla
tax
plp
lda X5ChrMode+11
bmi CompactReturnDirect
ldy CurrentCHRBank+11
lda ChrPhysicalMap,y
rts
CompactReturnDirect:
lda CurrentCHRBank+11
rts
CompactSpecial0:
jsr $a9c0
jmp CompactStore
CompactSpecial4:
ldy SsChrActive
beq CompactMode
lda X5SpecialChrUpper
and #3
sta $5130
lda SsChrPhysical
jmp CompactStore
CompactSpecial8:
ldy InvHudActive
beq CompactMode
lda X5HudChrUpper
and #3
sta $5130
lda InvHudPhysical
jmp CompactStore
'''


@lru_cache(None)
def program():
    raw=ROM.read_bytes();assert H(raw)==PIN
    source=COMPACT
    a=Base.Prior.Compiler.Joint.Kirby.V1.assemble(
        Base.Prior.Compiler.Joint.declarations(Base.CONSTANTS)+source,
        {'LOCAL':(START,END-START)})
    blob=bytes(a['images']['LOCAL'])
    assert 0<len(blob)<200,(len(blob),a['symbols'])
    original=Base.program()
    assert len(original['before'])==418
    p=dict(a,images={'LOCAL':blob},slots={'LOCAL':(START,END-START)},
        before=original['before'],publisher=original['publisher'],
        original_instructions=original['original_instructions'],source=source,
        retired=(START+len(blob),END),local_source_references=[])
    return p


def plan(raw):
    raw=bytes(raw);assert H(raw)==PIN
    p=program();blob=p['images']['LOCAL']
    after=blob+b'\xea'*(END-START-len(blob))
    at=16+BANK*8192+START-0xa000
    assert raw[at:at+len(after)]==p['before']
    return (dict(bank=BANK,PC=START,offset=at,before=p['before'],after=after),)


def compose(raw):
    image=bytearray(raw)
    for row in plan(raw):image[row['offset']:row['offset']+len(row['after'])]=row['after']
    return bytes(image)


def inverse(image):
    p=program();raw=bytearray(image);at=16+BANK*8192+START-0xa000
    after=p['images']['LOCAL']+b'\xea'*(END-START-len(p['images']['LOCAL']))
    assert raw[at:at+len(after)]==after
    raw[at:at+len(after)]=p['before'];assert H(raw)==PIN
    return bytes(raw)


def main():
    q=dict(passed=False,installed=False,ROM_files=0,allocation_granted=False)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n',encoding='utf-8')
    save()
    try:
        raw=ROM.read_bytes();p=program();image=compose(raw);assert inverse(image)==raw
        q.update(parent_SHA256=H(raw),candidate_memory_only_SHA256=H(image),
            original_body_bytes=418,new_body_bytes=len(p['images']['LOCAL']),
            contiguous_bytes_retired=418-len(p['images']['LOCAL']),
            conditional_retired_executable_span=[START+len(p['images']['LOCAL']),END],
            physical_aliasing_used=False,
            exact_journal=[dict(bank=r['bank'],PC=r['PC'],offset=r['offset'],
                bytes=len(r['before']),before_SHA256=H(r['before']),after_SHA256=H(r['after']))for r in plan(raw)],
            mode84_85_literal_shim=[0xa9c0,0xa9f3],
            other_A62_bytes_and_all_other_banks_and_CHR_literal=True,inverse_exact=True)
        save()
        # Without six-page substitutions, the expected hardware write stream
        # is exactly the original direct/legacy/special stream.
        with patch.object(Base.Prior,'TARGETS',()):proof=Base.verify(raw,p)
        q.update(proof=proof,passed=True,
            bindings={str(path.relative_to(ROOT)):H(path.read_bytes()) for path in
                (Path(__file__),SOURCE,Path(Base.__file__),Path(Base.Prior.__file__),
                 Path(Base.Prior.Compiler.__file__),Path(Base.Prior.Compiler.Joint.Kirby.V1.__file__))},
            scope='Read-only current 4fa CPU fixture; full direct-domain, P-edge and mode84/85 verifier reused with zero alias targets. No physical CHR aliases, ROM output, Mesen, installed bytes, or space grant.')
    except BaseException as e:
        q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:
        q['writer_stopped']=True;save()
        print('CHR_COMPACT_LOCAL',q.get('passed'),H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
