"""Private inline matched-byte cursor child of the frozen Prince Y decoder."""
from functools import lru_cache
from hashlib import sha256
import study_prince_y_cursor_1221 as Parent

G,Codec,P=Parent.G,Parent.Codec,Parent.P
H=lambda b:sha256(b).hexdigest()
_parents={}


@lru_cache(None)
def program():
    old=Parent.program()
    extra='''
ShortMatch:
LongMatch:
SharedOffsets:
php
jsr GetByte
sta OffsetLow
jsr GetByte
plp
bcc StoreHigh
pha
and #15
clc
adc #3
sta MatchLeft
pla
lsr a
lsr a
lsr a
lsr a
StoreHigh:
sta OffsetHigh
Setup:
tya
sec
sbc OffsetLow
sta Back+1
lda $04
sbc OffsetHigh
sta Back+2
ldx #0
Copy:
Back:
lda $ffff,x
InlinePut:
sta ($03),y
InlineCompare:
cmp ($03),y
bne MatchFailed
iny
bne Next
inc $04
Next:
inx
dec MatchLeft
bne Copy
jmp Token
MatchFailed:
sty $03
ldy #0
jmp $c0e2
'''
    fields=dict(old['labels'])
    for _ in range(4):
        ext,more=G.assemble(extra,0xc26a,fields)
        code,names=G.assemble(old['main_source'],0xc000,dict(fields,**more))
        fields.update(more);fields.update(names)
    assert len(code)==169 and len(ext)<=80,(len(code),len(ext))
    assert fields['ShortMatch']==fields['LongMatch']==0xc26a
    assert fields['Token']==0xc020 and old['wrap']==0xc2c0
    return dict(main=code,extra=ext.ljust(80,b'\xea'),extra_used=len(ext),
        labels=fields,wrap=old['wrap'],main_source=old['main_source'],extra_source=extra)


def edits(raw):
    old=Parent.program();new=program();data=P.Packet.carrier(raw)
    rows=[(P.DECODER,old['main'],new['main']),
        (P.Packet.WORKER+0x16a,old['extra'],new['extra'])]
    for at,a,b in rows:
        assert len(a)==len(b)and data[at:at+len(a)]==a,hex(at)
    return rows


def compose(raw):
    """Accept an image already composed by study_prince_y_cursor_1221."""
    info=Parent.inspect(raw);data=bytearray(P.Packet.carrier(raw))
    for at,old,new in edits(raw):data[at:at+len(old)]=new
    cookie=P.Packet.Packet.cookie(info['chunks'],data[:info['used']])
    image=Codec.mount(raw,bytes(data),cookie);_parents[H(image)]=raw
    assert inverse(image,raw)==raw
    return image


def inverse(image,raw):
    data=bytearray(P.Packet.carrier(image))
    for at,old,new in edits(raw):
        assert data[at:at+len(new)]==new
        data[at:at+len(old)]=old
    restored=Codec.mount(image,bytes(data),raw[P.COOKIE:P.COOKIE+16])
    assert restored==raw
    return restored


def inspect(raw):
    parent=_parents.get(H(raw))
    if parent is None:return Parent.inspect(raw)
    q=Parent.inspect(parent);data=P.Packet.carrier(raw)
    q.update(carrier=data,header_bytes=data[:len(q['header_bytes'])],decoder=data[P.DECODER:P.DECODER+254],
        cookie=raw[P.COOKIE:P.COOKIE+16])
    return q
