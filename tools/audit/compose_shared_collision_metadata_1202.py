"""Guarded native collision metadata prefix, using its own Adder envelope.

Only exact-ID arguments22 or >=27 except41 may bypass FC's selector prefix. The
unchanged CF Adder/Box services retain every owner, auth and retirement path.
Seven paired mapper suffixes fund both guards; Box's public entry stays fixed.
This source-only prototype is not yet qualified for native use.
"""
from functools import lru_cache
from hashlib import sha256

import prince_private_first_1129 as Asm

PARENT='162150086b92963695fcf40a9b39791d1eaf5744d7d7f0f73c205092086c5216'
CANDIDATE='7ca003690c9ea089afbf1b036ac764cc967f5fb39e09a05ebac3df4de5429178'
CURRENT_PARENT='0cfac45ac9036a29206896dfd84d770e9d086dfd7d1d6edfe04bc1795986b003'
CURRENT_CANDIDATE='fa6f40db424c2999b37823461e02111f6e84bb275b919df56e1a4c9cdfcfa7a7'
QUALIFIED=False
TAG,START,END=0xC2,0xB20C,0xB2E7
BOX,BOX_END,BOX_HOOK=0xB2E7,0xB3C2,0xB317
BOX_SHA256='8d2e59800bc8a1ab4484556346ffcd39bf7464abea9cf19a797fa9106e9c6c22'
FC_SHA256='e9f425840deb0d1d3e9f0d1af406d84595ddf9afa698a3cf6ed70d6c28a5b409'
OLD=bytes.fromhex(
 '0848ad0260c909d019adeb5ff01468288d6a01a9448d6c01a9ad8d6d01a9cf4c5a01'
 '6848cd0260f0034cd3b2c91490034cd3b2c90e9026f038c90ff048c910f04ac911f05a'
 'c912f06a68288d6a01a9c68d6c01a9aa8d6d01a9d94c5a0168288d6a01a9d48d6c'
 '01a9ac8d6d01a9c84c2cfe68288d6a01a9b18d6c01a9a88d6d01a9cf4c5a016828'
 'a000386068288d6a01a98d8d6c01a9a78d6d01a9e04c5a0168288d6a01a9558d6c'
 '01a9ac8d6d01a9da4c5a0168288d6a01a98f8d6c01a9ab8d6d01a9cd4c5a016828'
 '8d6a01a92e8d6c01a9a68d6d01a9fc4c2cfe')
SHARED={
 'Roll':(0xB2FC,bytes.fromhex('8d6c01a9ad8d6d01a9cf4c5a01')),
 'Turtle':(0xB337,bytes.fromhex('8d6c01a9aa8d6d01a9d94c5a01')),
 'Kirby':(0xB34B,bytes.fromhex('8d6c01a9ac8d6d01a9c84c2cfe')),
 'Chip':(0xB35F,bytes.fromhex('8d6c01a9a88d6d01a9cf4c5a01')),
 'Mike':(0xB379,bytes.fromhex('8d6c01a9a78d6d01a9e04c5a01')),
 'Mario3':(0xB38D,bytes.fromhex('8d6c01a9ac8d6d01a9da4c5a01')),
 'LegacyFC':(0xB3B5,bytes.fromhex('8d6c01a9a68d6d01a9fc4c2cfe')),
}
H=lambda value:sha256(value).hexdigest()
off=lambda pc:16+(TAG&127)*8192+(pc&8191)

SOURCE='''
Entry:
 php
 pha
 lda $6002
 cmp #9
 bne CheckArgument
 lda $5feb
 beq CheckArgument
 pla
 plp
 sta $016a
 lda #$44
 jmp Roll
CheckArgument:
 pla
 pha
 cmp $6002
 beq SameArgument
 jmp Legacy
SameArgument:
 cmp #20
 bcc LowOwner
 jmp AdmitAdder
LowOwner:
 cmp #14
 bcc KirbyEntry
 beq ChipEntry
 cmp #15
 beq MacEntry
 cmp #16
 beq MikeEntry
 cmp #17
 beq Mario3Entry
 cmp #18
 beq VicEntry
 pla
 plp
 sta $016a
 lda #$c6
 jmp Turtle
KirbyEntry:
 pla
 plp
 sta $016a
 lda #$d4
 jmp Kirby
ChipEntry:
 pla
 plp
 sta $016a
 lda #$b1
 jmp Chip
MacEntry:
 pla
 plp
 ldy #0
 sec
 rts
MikeEntry:
 pla
 plp
 sta $016a
 lda #$8d
 jmp Mike
Mario3Entry:
 pla
 plp
 sta $016a
 lda #$55
 jmp Mario3
VicEntry:
 pla
 plp
 sta $016a
 lda #$8f
 sta $016c
 lda #$ab
 sta $016d
 lda #$cd
 jmp $015a
Legacy:
 pla
 plp
 sta $016a
 lda #$2e
 jmp LegacyFC
AdmitAdder:
 cmp #22
 beq FastAdder
 cmp #27
 bcc Legacy
 cmp #41
 beq Legacy
FastAdder:
 pla
 plp
 sta $016a
 lda #$c0
 sta $016c
 lda #$b6
 sta $016d
 lda #$cf
 jmp $fe2c
AdmitBox:
 cmp #22
 beq FastBox
 cmp #27
 bcc RejectBox
 cmp #41
 beq RejectBox
FastBox:
 pla
 plp
 sta $016a
 lda #$d0
 sta $016c
 lda #$b6
 sta $016d
 lda #$cf
 jmp $fe2c
RejectBox:
 jmp $b3ae
'''


@lru_cache(maxsize=1)
def program():
 code,labels=Asm.Pipe.Cold.Lift.assemble(SOURCE,
     {name:pc for name,(pc,_)in SHARED.items()},START)
 assert len(OLD)==END-START==219
 assert len(code)==216 and labels['AdmitAdder']==0xB2A1 and labels['AdmitBox']==0xB2C1
 return dict(code=code.ljust(len(OLD),b'\xea'),labels=labels,
     source_SHA256=H(SOURCE.encode()),bytes=219,unused_bytes=3,
     factored_suffixes=7,freed_bytes=70,new_guard_bytes=67)


def static_extents(raw=None):
 p=program();target=p['labels']['AdmitBox']
 return ((off(START),OLD,p['code']),
         (off(BOX_HOOK),bytes.fromhex('4caeb3'),bytes((0x4C,target&255,target>>8))))


def ownership(raw):
 assert len(raw)==2097168
 assert raw[off(START):off(END)]==OLD,'Current complete HotCollisionAdder'
 assert H(raw[off(BOX):off(BOX_END)])==BOX_SHA256,'Current complete HotCollisionBox'
 assert H(raw[16+124*8192:16+125*8192])==FC_SHA256,'Skipped FC selector/route dependency'
 for name,(pc,code)in SHARED.items():
  assert raw[off(pc):off(pc)+len(code)]==code,('Paired live Box suffix',name)
 # CF is the unchanged owning entry, with service indices12 and13.
 for pc,index in((0xB6C0,12),(0xB6D0,13)):
  at=16+79*8192+(pc&8191)
  assert raw[at:at+11]==bytes.fromhex('8d6a01089848a0')+bytes((index,))+bytes.fromhex('4c40b8')


def transform(raw,reverse=False):
 raw=bytes(raw)
 if not reverse:ownership(raw)
 image=bytearray(raw)
 for at,old,new in static_extents():
  before,after=(new,old)if reverse else(old,new)
  assert raw[at:at+len(before)]==before,('Collision metadata local preimage',hex(at),reverse)
  image[at:at+len(after)]=after
 image=bytes(image)
 if reverse:ownership(image)
 return image


def compose(raw):
 parent=H(raw)
 assert parent in(PARENT,CURRENT_PARENT)
 image=transform(raw)
 assert H(image)==(CANDIDATE if parent==PARENT else CURRENT_CANDIDATE)
 assert transform(image,True)==raw
 return image


def inverse(image,expected_parent=None):
 raw=transform(image,True)
 assert transform(raw)==image
 if expected_parent is not None:
  assert H(raw)==(H(expected_parent)if isinstance(expected_parent,bytes)else expected_parent)
 return raw
