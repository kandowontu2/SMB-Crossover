"""Exact-membership callback recovery in the current FC dispatcher.

The fifteen linked return checksums remain the complete accepted set. Invalid
keys still BRK after restoring the old trap's AXYP and live stack. Five owned
emitter suffixes share their existing emitters, costing three cycles each when
taken. No RAM, CHR, mapper protocol, public entry or owner table is added.
"""
from functools import lru_cache
from hashlib import sha256

import compose_shared_a1_admission_1130 as A1
import compose_shared_nr_public_tail_1130 as Nr

PARENT = 'b96c8832f0565e52fb11c137d6ff07072ffca289979ce8a599ca1ac3f22f091f'
CANDIDATE = '9115cc43d702c7c6c5761e0613f0b9ae46922ae536c2a3951d10c915a194f7ec'
KEYS = bytes.fromhex('89eb4cae0f70f95abc1d7e7ff5588c')
FUNDERS = ((0xa9c1, 0xc0, 0xb3, 0xa917),
           (0xaaca, 0xaa, 0xb3, 0xa917),
           (0xad49, 0x6f, 0xb3, 0xa917),
           (0xad8c, 0x15, 0xb3, 0xa917),
           (0xa8a0, 0x25, 0xbd, 0xa33b))
LAYOUT = dict(CORE=(0xa4fb, 104), TAIL=(0xa824, 10),
              CHECK=(0xa9c6, 10), LOAD=(0xaacf, 10),
              COMPARE=(0xad4e, 10), VALID=(0xad91, 10), BAD=(0xa8a5, 10))
H = lambda value: sha256(value).hexdigest()
off = A1.off


@lru_cache(maxsize=1)
def program():
    table = [0x10 if index < 16 else 0 for index in range(9, 32)]
    for row, key in enumerate(KEYS[:-1]):
        table[(key & 31)-9] = (key & 0xf0) | row
    source = '''.segment "CORE"
Rare:
 txa
 tay
 tsx
 lda $0101,x
 adc $0102,x
FindFast:
 ldx #14
 cmp #$8c
 beq Found
 pha
 and #$1f
 tax
 jmp CheckIndex
Found:
 jmp $a716
HashMap:
 .byte ''' + ','.join('$%02x' % value for value in table) + '''
PublicTail:
 txa
 asl a
 asl a
 asl a
 asl a
 sta $016c
 lda #$b6
 sta $016d
 tya
 tax
 pla
 pla
 pla
 tay
 plp
 jmp $a827
Reset:
 php
 pha
 lda $6002
 bne CheckSelected
 lda $730a
 cmp #4
 beq $a563
 lda #0
CheckSelected:
 cmp #20
 beq $a563
 cmp #21
 beq $a563
 cmp #23
 beq $a563
 pla
 plp
 jmp $a404
.segment "TAIL"
 jmp PublicTail
 lda #$cf
 jmp $fe2c
 nop
 nop
.segment "CHECK"
CheckIndex:
 cmp #9
 bcs ValidIndex
 jmp BadOne
ValidIndex:
 jmp LoadEncoded
.segment "LOAD"
LoadEncoded:
 lda HashMap-9,x
 pha
 tsx
 jmp CompareKey
 nop
 nop
.segment "COMPARE"
CompareKey:
 eor $0102,x
 and #$f0
 beq ValidKey
 jmp BadTwo
.segment "VALID"
ValidKey:
 pla
 and #$0f
 tax
 pla
 jmp Found
 nop
 nop
.segment "BAD"
BadTwo:
 pla
BadOne:
 pla
 cmp #$89
 ldx #$ff
InvalidKeyTrap:
 brk
 nop
 nop
 nop
'''
    result = A1.Original.M.assemble(source, LAYOUT)
    assert result['used'] == {name: size for name, (_, size) in LAYOUT.items()}
    assert result['symbols']['Reset'] == 0xa542
    assert result['symbols']['Rare'] == 0xa4fb
    return result


@lru_cache(maxsize=1)
def static_extents(raw=None):
    p = program()
    current_core = bytes.fromhex('a20edd24a5f004ca10f8004c16a7') + Nr.static_extents()[0][2]
    assert len(current_core) == 104 and current_core[41:56] == KEYS
    extents = [(off(0xfc, 0xa4fb), current_core, p['images']['CORE']),
               (off(0xfc, 0xa824), bytes.fromhex('8a0a0a4c09a5eaeaeaea'), p['images']['TAIL']),
               (off(0xfc, 0xa1e2), bytes.fromhex('4c55a5'), bytes.fromhex('4cfba4')),
               (off(0xdd, 0xa096), bytes((0x33,)), bytes((0x42,)))]
    for pc, low, high, shared in FUNDERS:
        before = bytes((0xa9, low)) + bytes.fromhex('8d6c01a9') + bytes((high,)) + bytes.fromhex('8d6d01a9d14c5a01')
        name = next(name for name, (origin, _) in LAYOUT.items() if origin == pc+5)
        after = bytes((0xa9, low, 0x4c, shared & 255, shared >> 8)) + p['images'][name]
        assert len(before) == len(after) == 15
        extents.append((off(0xfc, pc), before, after))
    extents.sort()
    assert all(at+len(old) <= nxt for (at, old, _), (nxt, _, _) in zip(extents, extents[1:]))
    return tuple(extents)


def transform(raw, reverse=False):
    result = bytearray(raw)
    for at, old, new in static_extents():
        before, after = (new, old) if reverse else (old, new)
        assert raw[at:at+len(before)] == before, ('FC lookup preimage', hex(at))
        result[at:at+len(after)] = after
    # Both shared emitters are retained byte-for-byte and remain callable.
    for high, shared in ((0xb3, 0xa917), (0xbd, 0xa33b)):
        expected = bytes.fromhex('8d6c01a9') + bytes((high,)) + bytes.fromhex('8d6d01a9d14c5a01')
        assert result[off(0xfc, shared):off(0xfc, shared)+13] == expected
    return bytes(result)


def compose(raw):
    image = transform(raw)
    if H(raw) == PARENT:
        assert H(image) == CANDIDATE
    return image


def inverse(image, expected_parent=None):
    parent = transform(image, reverse=True)
    if H(image) == CANDIDATE:
        assert H(parent) == PARENT
    if expected_parent is not None:
        expected = H(expected_parent) if isinstance(expected_parent, bytes) else expected_parent
        assert H(parent) == expected
    return parent
