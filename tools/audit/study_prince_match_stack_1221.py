"""Bounded match-X revision; the rejected indexed-match source stays literal."""
from functools import lru_cache
from hashlib import sha256
import study_prince_match_cursor_1221 as Draft
import study_prince_y_cursor_1221 as Parent

G,Codec,P=Parent.G,Parent.Codec,Parent.P
H=lambda b:sha256(b).hexdigest()
_parents={}


@lru_cache(None)
def program():
    old=Draft.program();extra=old['extra_source']
    assert extra.count('php\n')==extra.count('plp\n')==1
    extra=extra.replace('php\n','').replace('plp\n','')
    before='sta Back+2\nldx #0\n'
    assert extra.count(before)==1
    extra=extra.replace(before,'sta Back+2\nSaveMatchX:\ntxa\npha\nldx #0\n')
    before='bne Copy\njmp Token\n'
    assert extra.count(before)==1
    extra=extra.replace(before,'bne Copy\nRestoreMatchX:\npla\ntax\njmp Token\n')
    assert extra.count('jmp $c0e2')==1;extra=extra.replace('jmp $c0e2','jmp $c0e0')
    fields=dict(old['labels'])
    for _ in range(4):
        ext,more=G.assemble(extra,0xc26a,fields)
        code,names=G.assemble(old['main_source'],0xc000,dict(fields,**more))
        fields.update(more);fields.update(names)
    adapter,adapterlabels=G.assemble('''NormalFailed:
sty $03
ldy #0
pla
pla
txa
pha
jmp $c0e0
''',0xc0d4)
    tail=bytes.fromhex('68aa68681860')
    assert len(code)==169 and len(ext)==80 and len(adapter)==11
    assert fields['ShortMatch']==fields['LongMatch']==0xc26a
    return dict(main=code,extra=ext,extra_used=80,adapter=adapter.ljust(12,b'\xea'),tail=tail,
        labels=dict(fields,**adapterlabels),wrap=0xc2c0,main_source=old['main_source'],extra_source=extra)


def edits(raw):
    old=Parent.program();new=program();base=P.DECODER
    rows=[(base,old['main'],new['main']),
        (P.Packet.WORKER+0x16a,old['extra'],new['extra']),
        (base+0xb8,bytes.fromhex('c9dc'),bytes.fromhex('49dc')),
        (base+0xd4,old['put'][12:],new['adapter']),
        (base+0xe0,bytes.fromhex('686868681860'),new['tail'])]
    data=P.Packet.carrier(raw)
    for at,a,b in rows:assert len(a)==len(b)and data[at:at+len(a)]==a,(hex(at),data[at:at+len(a)].hex(),a.hex())
    return rows


def compose(raw):
    """Accept exactly the frozen Y-cursor parent, with disjoint changes intact."""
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
