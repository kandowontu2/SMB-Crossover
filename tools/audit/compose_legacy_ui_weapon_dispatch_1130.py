"""Local legacy dispatcher factoring; no new storage or public stub protocol."""
from functools import lru_cache
from hashlib import sha256

import prince_private_first_1129 as Asm

H = lambda b: sha256(b).hexdigest()
UI_AT = 16 + 79 * 8192 + 0x1c79
WEAPON_AT = 16 + 95 * 8192
UI_OLD = bytes.fromhex('0848ad0260c914b028c902f03dc900d007ad0a73c904f01968288d6a01a98f8d6c01a9aa8d6d01a9cd8d620168684c610168288d6a01a98d8d6c01a9a88d6d01a9fc8d620168684c6101adee5fc901d0c768288d6a01a9968d6c01a9bb8d6d01a9f98d620168684c6101')
WEAPON_OLD = bytes.fromhex('0848ad0260c913d01468288d6a01a9008d6c01a9a08d6d01a9d94c5a01682808488d6a01a90c8d6c01a9a08d6d01a9dd205a0190034c4ca068288d6a01a9648d6c01a9a28d6d01a9fc4c5a016828ad4a07f0034c73a1')
assert len(UI_OLD) == 106 and len(WEAPON_OLD) == 86

UI_SOURCE = '''Entry:
 sta $016a
 php
 tya
 pha
 lda $6002
 beq Mario
 cmp #20
 bcs Modern
 cmp #2
 beq Samus
 cmp #18
 beq Vic
 and #$fe
 cmp #4
 beq Cv
Native:
 ldy #0
 beq Ready
Mario:
 lda $730a
 cmp #4
 beq Modern
 bne Native
Modern:
 ldy #1
 bne Ready
Samus:
 lda $5fee
 cmp #1
 bne Native
 ldy #4
 bne Ready
Vic:
 ldy #2
 bne Ready
Cv:
 ldy #3
Ready:
 lda Lo,y
 sta $016c
 lda Hi,y
 sta $016d
 lda Bank,y
 sta $0162
 pla
 tay
 plp
 pla
 pla
 jmp $0161
'''

WEAPON_SOURCE = '''Entry:
 sta $016a
 php
 lda $6002
 cmp #19
 beq Turtle
 cmp #13
 bcc OldCheck
 cmp #15
 beq Mac
Generic:
 lda #$64
 sta $016c
 lda #$a2
 sta $016d
 plp
 lda #$fc
Send:
 jmp $015a
Turtle:
 lda #0
 sta $016c
 lda #$a0
 sta $016d
 plp
 lda #$d9
 bmi Send
OldCheck:
 and #$f7
 cmp #2
 beq Generic
 lda $5fe5
 and #$20
 bne Generic
 lda #$df
 sta $016c
 lda #$a1
 sta $016d
 plp
 lda #$a5
 bmi Send
Mac:
 plp
 lda $074a
 beq $a056
 rts
'''


@lru_cache(maxsize=1)
def replacements():
    assemble = Asm.Pipe.Cold.Lift.assemble
    code, _ = assemble(UI_SOURCE, dict(Lo=0xbd00, Hi=0xbd05, Bank=0xbd0a), 0xbc79)
    assert len(code) == 89
    end = 0xbc79 + len(code)
    code, _ = assemble(UI_SOURCE, dict(Lo=end, Hi=end+5, Bank=end+10), 0xbc79)
    # The exact raw18 arm has authenticated the Vv predicate.  Keep its real
    # stage/engine checks at AA94, skipping only that repeated predicate.
    targets = ((0xbb, 0xa67b), (0xfc, 0xa88d), (0xcd, 0xaa94), (0xd2, 0xaee9), (0xf9, 0xbb96))
    ui = code + bytes(p & 255 for _, p in targets) + bytes(p >> 8 for _, p in targets) + bytes(b for b, _ in targets)
    assert len(ui) == 104
    weapon, _ = assemble(WEAPON_SOURCE, {}, 0xa000)
    assert len(weapon) == 85
    return ui.ljust(106, b'\xea'), weapon.ljust(86, b'\xea')


def static_extents(raw=None):
    ui, weapon = replacements()
    return ((UI_AT, UI_OLD, ui), (WEAPON_AT, WEAPON_OLD, weapon))


def compose(raw, *, ui=True, weapons=True):
    out = bytearray(raw)
    for enabled, (at, old, new) in zip((ui, weapons), static_extents()):
        if enabled:
            assert raw[at:at+len(old)] == old, (hex(at), 'dispatcher preimage')
            out[at:at+len(new)] = new
    return bytes(out)


def inverse(raw):
    out = bytearray(raw)
    changed = 0
    for at, old, new in static_extents():
        actual = raw[at:at+len(old)]
        assert actual in (old, new), (hex(at), 'dispatcher inverse preimage')
        if actual == new:
            changed += 1
            out[at:at+len(old)] = old
    assert changed
    return bytes(out)
