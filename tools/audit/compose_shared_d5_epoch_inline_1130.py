"""Inline the two current epoch-prefix call paths inside native85's leases.

Both work/code prefixes and every unconditional C mapping remain. First-map
inlining removes12 cycles, work-prefix folding15, and the code-prefix tail6.
The split second-map body removes9 more. The foreground/epoch readers, public
veneers, private continuations, complete-cookie checker and retire body stay
byte-exact. No new state, CHR storage or E-window helper is used.
"""
from functools import lru_cache
from hashlib import sha256

import compose_dkjr_sonic_dispatch_1123 as Existing

PARENT='f74de388801d1f29021dfac1b99780ea2569e1eb20683ea70cc1d6bca2dfec17'
CANDIDATE='0373fa0a4601d6134244e1790663085fee44e6a6d2c1e381dc05997b0a8d2ef6'
H=lambda value:sha256(value).hexdigest()
off=lambda tag,pc:16+(tag&127)*8192+(pc&8191)
LAYOUT=dict(GATE=(0xa8dc,36),READER=(0xb08e,34),CODE=(0xb082,12),HEADER=(0xb8f0,16))
BEFORE=dict(
 GATE=bytes.fromhex('ada17d48a90220c280ae026020f0b8900d208eb0f00890034c40da4c82b0184c8ab0ffff'),
 READER=bytes.fromhex('e028902de029adffc8901aadf0c3b015')+b'\xff'*18,
 CODE=bytes.fromhex('a90320c28020f0b8684cc280'),
 HEADER=bytes.fromhex('ade0dfc9a7d005ece1dff0011860ffff'))
SOURCE=r'''.segment "GATE"
CheckEpoch:
 lda $7da1
 pha
 lda #2
 sta $7da1
 sta $5116
 ldx $6002
 jsr WorkPrefixEpoch
 beq Miss
 bcc MiniGood
 jmp $da40
MiniGood:
 jmp $b082
Miss:
 clc
 jmp $b08a
.segment "READER"
WorkPrefixEpoch:
 lda $dfe0
 cmp #$a7
 bne $b07f
 cpx $dfe1
 bne $b07f
 cpx #40
 bcc $b0bf
 cpx #41
 lda $c8ff
 bcc $b0b3
 lda $c3f0
 bcs $b0b3
MapCodePort:
 sta $5116
 jmp $b8f0
.segment "CODE"
 lda #3
 sta $7da1
 jmp MapCodePort
 pla
 jmp $80c2
.segment "HEADER"
 lda $dfe0
 cmp #$a7
 bne Invalid
 cpx $dfe1
 beq HeaderReturn
Invalid:
 clc
HeaderReturn:
 jmp $b08a
'''


@lru_cache(maxsize=1)
def program():
    p=Existing.M.assemble(SOURCE,LAYOUT)
    assert p['used']==dict(GATE=32,READER=34,CODE=12,HEADER=16)
    assert p['symbols']['CheckEpoch']==0xa8dc
    assert p['symbols']['WorkPrefixEpoch']==0xb08e
    assert p['symbols']['MapCodePort']==0xb0aa
    assert p['symbols']['HeaderReturn']==0xb8fd
    return p


@lru_cache(maxsize=1)
def static_extents(raw=None):
    p=program()
    rows=[]
    for name,(pc,size)in LAYOUT.items():
        assert len(BEFORE[name])==size
        rows.append((off(0xd5,pc),BEFORE[name],p['images'][name].ljust(size,b'\xff')))
    rows.sort()
    assert all(at+len(old)<=nxt for(at,old,_),(nxt,_,_)in zip(rows,rows[1:]))
    return tuple(rows)


def transform(raw,reverse=False):
    out=bytearray(raw)
    for at,old,new in static_extents():
        before,after=(new,old)if reverse else(old,new)
        assert raw[at:at+len(before)]==before,('D5 epoch preimage',hex(at))
        out[at:at+len(after)]=after
    # Existing independent callers and the private Sonic continuations retain
    # these exact entry addresses; the fixed setter retains its flag contract.
    for pc in(0xb0b0,0xb0bc):
        assert out[off(0xd5,pc):off(0xd5,pc)+3]==bytes.fromhex('4cdca8')
    assert out[off(0xfe,0x80c2):off(0xfe,0x80c2)+7]==bytes.fromhex('8da17d8d165160')
    assert out[off(0xd5,0xb08a):off(0xd5,0xb08a)+4]==bytes.fromhex('684cc280')
    return bytes(out)


def compose(raw):
    image=transform(raw)
    if H(raw)==PARENT:assert H(image)==CANDIDATE
    return image


def inverse(image,expected_parent=None):
    raw=transform(image,reverse=True)
    if H(image)==CANDIDATE:assert H(raw)==PARENT
    if expected_parent is not None:
        expected=H(expected_parent)if isinstance(expected_parent,bytes)else expected_parent
        assert H(raw)==expected
    return raw

