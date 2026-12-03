"""UNQUALIFIED empty WWF proxy admission in its original 53-byte prefix.

The remaining occupied Snapshot body and ReturnC are byte-identical.  This
module has no file writer, installer, native runner, cache, or new RAM lease.
"""
from functools import lru_cache
from hashlib import sha256

import prince_private_first_1129 as Asm
import compose_shared_wwf_side_current_1203 as Side

PARENT = Side.CANDIDATE
CANDIDATE = None
QUALIFIED = False
BANK, START, SLOW, END = 0xE0, 0xAEC2, 0xAEF7, 0xB02A
OLD = bytes.fromhex('8e21c808488a489848a207b50348ca10faa9008d10c88d1fc88d31c8ae21c8'
                    'e00690034c0db0b510d0034c0db010034c0db08d22c8')
BODY_SHA256 = 'f8daccf6fb296fa3a3f3ca0c9573c89557068d1afb5a98ee0cb6faccd8d4e3f5'
H = lambda data: sha256(data).hexdigest()
off = lambda tag, pc: 16+(tag&127)*8192+(pc&8191)
SOURCE = '''stx $c821
php
pha
lda #0
sta $c810
sta $c81f
sta $c831
cpx #6
bcs Empty
lda $10,x
beq Empty
bmi Empty
sta $c822
txa
pha
tya
pha
ldx #7
SaveR:
lda $03,x
pha
dex
bpl SaveR
ldx $c821
lda $10,x
jmp $aef7
Empty:
pla
plp
clc
rts
'''


@lru_cache(maxsize=1)
def program():
    code, labels = Asm.Pipe.Cold.Lift.assemble(SOURCE, {}, START)
    assert len(code) == len(OLD) == SLOW-START == 53
    assert labels['Empty']+4 == SLOW
    assert code[-4:] == bytes.fromhex('68281860')
    return dict(code=code, labels=labels, source=SOURCE,
                used=53, spare=0, occupied_body_half_open=(SLOW, END))


def guard(raw):
    assert len(raw) == 2097168 and raw[:4] == b'NES\x1a'
    assert H(raw[off(BANK,SLOW):off(BANK,END)]) == BODY_SHA256
    assert raw[off(BANK,0xB00D):off(BANK,END)] == bytes.fromhex(
        'ba bd0c01 29fe 0d10c8 9d0c01 a200 68 9503 e8 e008 90f8 68a8 68aa 682860')


def static_extents(raw=None):
    if raw is not None:
        guard(raw)
    return ((off(BANK,START), OLD, program()['code']),)


def transform(raw, reverse=False):
    raw=bytes(raw); guard(raw); image=bytearray(raw)
    for at, old, new in static_extents():
        before,after=(new,old) if reverse else (old,new)
        assert raw[at:at+len(before)] == before
        image[at:at+len(after)] = after
    image=bytes(image); guard(image)
    assert image[1048592:] == raw[1048592:]
    return image


def compose(raw):
    assert H(raw) == PARENT
    image=transform(raw)
    assert transform(image,True) == bytes(raw)
    if CANDIDATE is not None:
        assert H(image) == CANDIDATE
    return image


def inverse(image, expected_parent=None):
    raw=transform(image,True)
    assert compose(raw) == bytes(image)
    if expected_parent is not None:
        assert H(raw) == (expected_parent if isinstance(expected_parent,str) else H(expected_parent))
    return raw


def current_parent(raw):
    """Capture once: admit only the exact installed side parent or candidate."""
    raw=bytes(raw)
    if H(raw) == Side.PARENT:
        raw=Side.compose(raw)
    assert H(raw) == PARENT
    return raw
