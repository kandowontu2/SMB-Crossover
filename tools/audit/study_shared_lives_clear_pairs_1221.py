"""Two existing PRG10 clear spans; no new ROM/RAM or widened write range."""
from hashlib import sha256
from functools import lru_cache
import study_lives_clear_1215 as Parent

H=lambda b:sha256(b).hexdigest()
CURRENT=bytes.fromhex('a9008d0560a2079d0060e8e051d0f8a2719d0068e8e0d4d0f88603a0688404a860eaeaea')
ROSTER=bytes.fromhex('ad3f0729b0a8a90099066c99066d99066e99376ec8d0f1a26f8604a237860338')


@lru_cache(None)
def program(roster=False):
    if roster:return dict(code=ROSTER,labels={},source='Unchanged current staged four-store clear',origin=0xb4af)
    source='''lda #0
sta $6005
ldy #182
First:
sta $5f51,y
iny
sta $5f51,y
iny
bne First
ldy #157
Last:
sta $67d4,y
iny
bne Last
ldx #212
stx $03
ldy #104
sty $04
tay
sec
rts'''
    origin=0xa240
    code,labels=Parent.assemble(source,origin)
    assert len(code)==len(CURRENT)==36
    return dict(code=code,labels=labels,source=source,origin=origin)


def edits(raw):
    assert raw[Parent.SECOND:Parent.SECOND+32]==ROSTER,'Current staged roster clear remains literal'
    at=Parent.AT
    assert raw[at:at+36]==CURRENT,('Exact installed optimized-clear preimage',hex(at))
    return [(at,CURRENT,program()['code'])]


def compose(raw):
    image=bytearray(raw)
    for at,old,new in edits(raw):image[at:at+len(old)]=new
    return bytes(image)


def inverse(image,raw):
    restored=bytearray(image)
    for at,old,new in edits(raw):
        assert image[at:at+len(new)]==new
        restored[at:at+len(old)]=old
    assert bytes(restored)==raw
    return bytes(restored)
