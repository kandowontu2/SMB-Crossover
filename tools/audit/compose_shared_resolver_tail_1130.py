"""Apply the fixed-size 1115 shared Wf foreign-tail proposal to current bytes.

Only the 67-byte resolver body changes.  Its 108-byte command table and every
other ROM byte remain exact.  Entry is the existing real SFC-only boundary.
"""
from functools import lru_cache
from hashlib import sha256

import prince_private_first_1129 as Asm

H=lambda data:sha256(data).hexdigest()
BASE,FILE,SIZE=0xB799,792489,175
OLD=bytes.fromhex('b02888f00fa92b8d6c01a9b28d6d01a9c34c5a01a82039b6900fb9dcb78d6c01b9ddb78d6d01b9deb760a9c08d6c018e6d01a9dd205a0190cc8d6c01a9a08d6d019860e6b2e0f1b3e047b5e0cdb2e0cdb2e013a1bbdba686cdb2e03aaf88cbb2e08795fecdb2e0cdb2e0cdb2e08b95fee8b6e0c3b6c246b6e0a0bbccefa6e0cdb2e0cdb2e0cdb2e0dba7fc71af83cdb2e081b6e0cdb2e0f0e1ffcdb2e033b7e0cdb2e0e7bacf99b28acdb2e0cdb2e0')
assert len(OLD)==SIZE and H(OLD)=='1db29ae7f1b6ecc475f5282287b4e0aba1865fe4892bf8e54cd2a63abfbb8119'
SOURCE='''Entry:
 bcs Fast
 dey
 beq Own
Foreign:
 ldx #$b2
 lda #$2b
 bne Setup
Own:
 tay
 jsr $b639
 bcc Return
 lda $b7dc,y
 sta $016c
 lda $b7dd,y
 sta $016d
 lda $b7de,y
Return:
 rts
Fast:
 lda #$c0
Setup:
 sta $016c
 stx $016d
 bcc ForeignTail
 lda #$dd
 jsr $015a
 bcc Foreign
 sta $016c
 lda #$a0
 sta $016d
 tya
 rts
ForeignTail:
 pla
 pla
 lda #$c3
 jmp $0163
'''


NEUTRAL_SOURCE='''Entry:
 bcs Fast
 dey
 beq Own
Foreign:
 lda #$2b
 sta $016c
 lda #$b2
 sta $016d
 pla
 pla
 lda #$c3
 jmp $0163
Own:
 tay
 jsr $b639
 bcc Return
 lda $b7dc,y
 sta $016c
 lda $b7dd,y
 sta $016d
 lda $b7de,y
Return:
 rts
Fast:
 lda #$c0
 sta $016c
 stx $016d
 lda #$dd
 jsr $015a
 bcc Foreign
 sta $016c
 lda #$a0
 sta $016d
 tya
 rts
'''
MACRO=16+87*8192+0x10D3
MACRO_OLD=bytes.fromhex('a9998d6c01a9b78d6d01a9e0205a01')


@lru_cache(maxsize=2)
def replacement(bt_neutral=False):
    code,labels=Asm.Pipe.Cold.Lift.assemble(NEUTRAL_SOURCE if bt_neutral else SOURCE,{},BASE-2*bt_neutral)
    assert len(code)==(69 if bt_neutral else 67)
    image=code+OLD[67:]
    if not bt_neutral:assert H(image)=='1e2a39fb24a91467d578292b0a759402bd9319c2292157d552ae0f386f1d02a3'
    return image,labels


def compose(parent,bt_neutral=False):
    start=FILE-2*bt_neutral
    old=bytes.fromhex('0060')+OLD if bt_neutral else OLD
    assert parent[start:FILE+SIZE]==old,'Unexpected shared resolver preimage'
    # The tail resumes the real SFC after its original bank-push, at0163.
    assert H(parent[8208:8241])=='c22c9c8d9efbb1836af4549d0601292c8150da3b3609c83d8192e2b0bb51fd4c'
    new=replacement(bt_neutral)[0]
    image=parent[:start]+new+parent[FILE+SIZE:]
    if bt_neutral:
        assert parent[MACRO:MACRO+15]==MACRO_OLD
        image=image[:MACRO+1]+bytes((0x97,))+image[MACRO+2:]
    assert inverse(image)==parent
    return image


def inverse(image):
    if image[FILE-2:FILE+SIZE]==replacement(True)[0]:
        assert image[MACRO:MACRO+15]==MACRO_OLD[:1]+bytes((0x97,))+MACRO_OLD[2:]
        restored=image[:FILE-2]+bytes.fromhex('0060')+OLD+image[FILE+SIZE:]
        return restored[:MACRO+1]+bytes((0x99,))+restored[MACRO+2:]
    assert image[FILE:FILE+SIZE]==replacement()[0],'Unexpected optimized resolver'
    return image[:FILE]+OLD+image[FILE+SIZE:]


def static_extents(image):
    if image[FILE-2:FILE+SIZE]==replacement(True)[0]:
        return ((224,BASE-2-0xA000,replacement(True)[0]),(215,0x10D3,image[MACRO:MACRO+15]))
    assert image[FILE:FILE+SIZE]==replacement()[0]
    return ((224,BASE-0xA000,replacement()[0]),)
