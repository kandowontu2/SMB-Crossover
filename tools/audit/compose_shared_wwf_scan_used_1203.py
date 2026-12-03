"""UNQUALIFIED memory-only bounded WWF visibility scan over strict DAAC.

Paint still cleans all64 OAM records. The internal Core and all six complete
source cookies change; no new RAM, image writer or installation entry exists.
The completed rotated DrawAll producer theorem is a required checker gate.
"""
from functools import lru_cache
from hashlib import sha256

import compose_shared_wwf_oam_tag_skip_1202 as Prior

PARENT='daac7f71a55ccaa8d63235e0ea5698adeff9a6339e62b2040f06cc7c2212d925'
CANDIDATE=None
QUALIFIED=False
START,END=0xdf20,0xdfc5
H=lambda q:sha256(q).hexdigest()
PACKETS=(
 '841bfe2ba76ff02754a06b30813257707e81b69e2e7a252340ff488c7f7b261a',
 '07e466e6dcef46250073915f1135946815f38b8a995506327b248945ced0854e',
 'b198cbd7680d8b1715ff77c011e0c320e56e4504ecc2ef75f7526cf2e126b413',
 '7d997aadb6b3981111cd8cf89c1fad8695820df22dfb5d11ea1768abe941a3a1',
 '4453a218181ca48678b9d4aae001d52655d2aa05ef9846ee6a5ed4de73087c2d')
SOURCE='''
LateCore:
 lda $deb4
 cmp #$a7
 beq Consume
 rts
Consume:
 lda #0
 sta $deb4
 sta $deb7
 jsr $decb
 lda $6c0a
 lsr a
 lsr a
 tay
 beq ScanDone
 ldx $6c08
Scan:
 lda $0200,x
 cmp #240
 bcs ScanNext
 lda $0202,x
 and #$18
 beq ScanNext
 cmp #$18
 beq ScanNext
 lsr a
 lsr a
 lsr a
 ora $deb7
 sta $deb7
ScanNext:
 inx
 inx
 inx
 inx
 dey
 bne Scan
ScanDone:
 lda #2
 sta $deb6
 ldx $04ae
 cpx #77
 bcs PaintStart
 lda $deb7
 cmp #3
 beq Both
 and #1
 bpl SetChoice
Both:
 lda $deb5
 eor #1
 and #1
 sta $deb5
SetChoice:
 sta $deb6
 jsr $bbad
PaintStart:
 ldx #0
Paint:
 lda $0202,x
 and #$18
 beq PaintNext
 cmp #8
 beq PaintOwn
 cmp #16
 bne ClearTag
 lda $deb6
 beq ClearTag
 bne Hide
PaintOwn:
 lda $deb6
 cmp #1
 beq ClearTag
Hide:
 lda #248
 sta $0200,x
ClearTag:
 lda $0202,x
 and #$e7
 sta $0202,x
PaintNext:
 inx
 inx
 inx
 inx
 bne Paint
 lda $deb6
 cmp #2
 beq LateDone
 jsr $bc06
LateDone:
 rts
'''


@lru_cache(maxsize=1)
def program():
 code,labels=Prior.Assembly.Asm.assemble(SOURCE,START)
 assert len(code)==164 and H(code)=='1214e404ac68de27f2c57a0c080b605ed2d9fed562a4232d04989f23d8c76954'
 return dict(code=code+b'\xea',labels=labels,used=164,owned=165,source=SOURCE)


def native_guard(raw):
 # Exact saved-frame caller and full restore. Native E0 also contains the
 # changed expected-cookie table, so authenticate every other byte there.
 block=bytearray(raw[16+96*8192:16+97*8192])
 relative=Prior.COOKIE_AT-(16+96*8192)
 block[relative:relative+96]=bytes(96)
 assert H(block)==NATIVE_E0_WITHOUT_COOKIES
 assert H(raw[16+4*8192:16+5*8192])==DRAW_BANK_SHA256
 assert H(raw[16+72*8192:16+73*8192])==ROTATION_BANK_SHA256


def static_extents(raw):
 native_guard(raw)
 packets=Prior.packet(raw);assert tuple(map(H,packets))==PACKETS
 assert packets[1][START&8191:END&8191]==Prior.program()[0]
 assert raw[Prior.COOKIE_AT:Prior.COOKIE_AT+96]==Prior.cookies(raw)
 c2=bytearray(packets[1]);c2[START&8191:END&8191]=program()['code']
 return ((Prior.CHR+649*1024+(START&1023),Prior.program()[0],program()['code']),
         (Prior.COOKIE_AT,Prior.cookies(raw),Prior.cookies(raw,bytes(c2))))


def transform(raw,reverse=False):
 raw=bytes(raw);native_guard(raw)
 if reverse:
  packets=Prior.packet(raw);assert packets[1][START&8191:END&8191]==program()['code']
  assert raw[Prior.COOKIE_AT:Prior.COOKIE_AT+96]==Prior.cookies(raw)
  c2=bytearray(packets[1]);c2[START&8191:END&8191]=Prior.program()[0]
  image=bytearray(raw)
  at=Prior.CHR+649*1024+(START&1023)
  image[at:at+165]=Prior.program()[0]
  image[Prior.COOKIE_AT:Prior.COOKIE_AT+96]=Prior.cookies(raw,bytes(c2))
  parent=bytes(image);assert transform(parent)==raw
  return parent
 image=bytearray(raw)
 for at,old,new in static_extents(raw):
  assert raw[at:at+len(old)]==old and len(old)==len(new)
  image[at:at+len(new)]=new
 return bytes(image)


def compose(raw):
 assert H(raw)==PARENT
 image=transform(raw)
 if CANDIDATE is not None:assert H(image)==CANDIDATE
 return image


def inverse(image,expected_parent=None):
 parent=transform(image,True)
 if expected_parent is not None:
  assert H(parent)==(expected_parent if isinstance(expected_parent,str)else H(expected_parent))
 return parent


# Bound below from the actual current bytes, not a historical source label.
NATIVE_E0_WITHOUT_COOKIES='7aa080198a25d0c7f81beb3434a3778d40b9505230ffaa4a218ed0de5dec0792'
DRAW_BANK_SHA256='c54e5f17d0828dc19175bc813e4fe0d89a1506ff38ba30550b8dfcca1ed82085'
ROTATION_BANK_SHA256='7de531161c606e7f43f844bd7fde7c27a7dcac563e5432b13c60f70106bfd03c'
