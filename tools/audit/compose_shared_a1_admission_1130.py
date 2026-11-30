"""Shorten only the owned A1 side admission, keeping all original services.

The foreign arm ends at the same D9:BC58 with the selected raw ID in SFC0179.
No caller, D9/CF code, fixed helper, RAM, CHR or owning service is replaced.
"""
from functools import lru_cache
from hashlib import sha256
import compose_dkjr_public_side_forward_1123 as Original

PARENT='61357f1e5ba59f6ec2fe34ebb1e4d0e59d774bd4966971826104bd562a6d9dab'
CANDIDATE='1c48c0220c5b89349c62d07175aa77908aa7ae5028c83699a89e6cd6e232693a'
OLD_SIDE=bytes.fromhex('08a9b08d6c01a9bf8d6d01ad0260d04ba99c205a019030a9558d6c01a9b78d6d0128a9024c5a01c921f02bc92af0274ce1bfeaeaeaea6828a9588d6c01a9bc8d6d01a9d94c2cfead6a0148ad0260c904f0e4c90bb0d168284c38bf4ca4bf')
OLD_TAIL=bytes.fromhex('8d7901a99c8d62014ce9bec91cd0f128a9e68d6c01a9bc8d6d01d0276828088a48a9dc8d6c01a9a88d6d01a9d5205a0168aa9004284c8b9528a9b68d6c01a9b08d6d01a9c14c5a01c926d0138a48a9b08d6d01a9d5205a0168aa90074c90bfc928f0b94cd8be00')
SOURCE=r'''
.segment "SIDE"
Entry:
 php
 lda $6002
 beq Mario
 jmp Selector
Mario:
 lda #$b0
 sta $016c
 lda #$bf
 sta $016d
 lda #$9c
 jsr $015a
 bcc NativeReady
 lda #$55
 sta $016c
 lda #$b7
 sta $016d
 plp
 lda #2
 jmp $015a
NativeRejected:
 lda #$9c
 sta $0162
 lda #$b0
 sta $016c
 lda #$bf
 sta $016d
NativeReady:
 lda $016a
 plp
 jmp $bf38
Classic:
 plp
 lda #$e6
 sta $016c
 lda #$bc
 sta $016d
CommonC1:
 lda #$c1
 jmp $015a
DkSlow:
 plp
 lda #$b6
 sta $016c
 lda #$b0
 sta $016d
 bne CommonC1
.segment "TAIL"
Selector:
 cmp #28
 beq GoClassic
 sta $0179
 cmp #4
 beq Foreign
 cmp #11
 bcc GoNative
 cmp #33
 beq GoNative
 cmp #42
 beq GoNative
 cmp #38
 beq Prince
 cmp #40
 beq Dk
Foreign:
 plp
 lda #$58
 sta $016c
 lda #$bc
 sta $016d
 lda #$d9
 jmp $fe2c
GoNative:
 jmp NativeRejected
GoClassic:
 jmp Classic
Prince:
 txa
 pha
 lda #$b0
 sta $016c
 sta $016d
 lda #$d5
 jsr $015a
 pla
 tax
 bcc Foreign
 jmp NativeHot
Dk:
 txa
 pha
 lda #$dc
 sta $016c
 lda #$a8
 sta $016d
 lda #$d5
 jsr $015a
 pla
 tax
 bcc GoDkSlow
NativeHot:
 plp
 jmp $958b
GoDkSlow:
 jmp DkSlow
'''
H=lambda data:sha256(data).hexdigest()
off=lambda tag,pc:16+(tag&127)*8192+(pc&8191)


@lru_cache(maxsize=1)
def program():
    p=Original.M.assemble(SOURCE,dict(SIDE=(0xbea2,94),TAIL=(0xbf99,103)))
    assert p['used']==dict(SIDE=93,TAIL=103)
    return p


def static_extents(raw=None):
    p=program()
    return ((off(0xa1,0xbea2),OLD_SIDE,p['images']['SIDE'].ljust(94,b'\xea')),
            (off(0xa1,0xbf99),OLD_TAIL,p['images']['TAIL']))


def transform(raw,reverse=False):
    """Preimage-local native edit; caller owns the descendant's parent binding."""
    out=bytearray(raw)
    for at,old,new in static_extents():
        before,after=(new,old)if reverse else(old,new)
        assert raw[at:at+len(before)]==before,('A1 preimage',hex(at))
        out[at:at+len(after)]=after
    return bytes(out)


def compose(raw):
    assert H(raw)==PARENT
    image=transform(raw)
    assert H(image)==CANDIDATE
    return image


def inverse(image,expected_parent=None):
    parent=transform(image,True)
    if expected_parent is None:
        assert H(image)==CANDIDATE and H(parent)==PARENT
    else:
        assert H(parent)==expected_parent
    assert transform(parent)==image
    return parent

