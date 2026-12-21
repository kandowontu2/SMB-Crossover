"""Source-only aligned output-Y cursor in Prince's existing254+80B lease."""
from functools import lru_cache
from hashlib import sha256
import study_prince_output_end_1215 as Parent
G=Parent.parent.parent.codec.Build.G
Codec=Parent.parent.parent.codec
P=Parent.P
H=lambda b:sha256(b).hexdigest()
_parents={}

@lru_cache(None)
def program():
    old=Parent.program();main=old['main_source'];extra=old['extra_source']
    before='lda $03\nclc\nadc Remaining\nsta EndLow+1\nlda $04\nadc Remaining+1\nsta EndHigh+1\n'
    after='lda Remaining\nsta EndLow+1\nlda $04\nclc\nadc Remaining+1\nsta EndHigh+1\n'
    assert main.count(before)==1;main=main.replace(before,after)
    before='Token:\nlda $03\nEndLow:\neor #255\n'
    assert main.count(before)==1;main=main.replace(before,'Token:\nEndLow:\ncpy #255\n')
    before='Done:\nldx #0\nclv\nrts\n'
    assert main.count(before)==1;main=main.replace(before,'Done:\nsty $03\nldy #0\nldx #0\nclv\nrts\n')
    before='Setup:\nlda $03\n'
    assert extra.count(before)==1;extra=extra.replace(before,'Setup:\ntya\n')
    fields=dict(old['labels'],Token=old['labels']['Token']-2)
    for _ in range(4):
        ext,more=G.assemble(extra,0xc26a,fields)
        code,names=G.assemble(main,0xc000,dict(fields,**more));fields.update(more);fields.update(names)
    put,putlabels=G.assemble('''PutByte:
sta ($03),y
cmp ($03),y
bne FailedAdapter
iny
bne Return
inc $04
Return:
rts
FailedAdapter:
sty $03
ldy #0
jmp $c0e0
''',0xc0c8)
    assert len(code)==169 and len(ext)==79 and len(put)==19,(len(code),len(ext),len(put))
    assert fields['Token']==0xc020 and putlabels['Return']==0xc0d3 and putlabels['FailedAdapter']==0xc0d4
    return dict(old=old,main=code,extra=ext.ljust(80,b'\xea'),extra_used=len(ext),put=put.ljust(24,b'\xea'),
        labels=dict(fields,**putlabels),main_source=main,extra_source=extra,wrap=old['wrap'])

def edits(raw):
    p=program();data=P.Packet.carrier(raw);base=P.DECODER
    expected=bytes.fromhex('9103d103d012e603d002e60460')+b'\xea'*11
    assert data[base+0xc8:base+0xe0]==expected,data[base+0xc8:base+0xe0].hex()
    assert data[base:base+169]==p['old']['main']
    assert data[P.Packet.WORKER+0x16a:P.Packet.WORKER+0x16a+80]==p['old']['extra']
    return [(base,p['old']['main'],p['main']),
        (P.Packet.WORKER+0x16a,p['old']['extra'],p['extra']),
        (base+0xc8,expected,p['put'])]

def compose(raw):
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
