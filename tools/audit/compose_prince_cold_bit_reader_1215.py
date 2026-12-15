"""Prince-only sentinel decoder in its existing47-page packet and cookie.

All four packed streams, sprite prefix, compact worker and public decoder
entries/SMC operands remain fixed.  Only254 resident decoder bytes and the
owned16-byte authentication cookie may differ.  Qualification is separate.
"""
from pathlib import Path
import struct
import prince_cold_header_compact_1130 as Packet

H=Packet.H
PAGES=Packet.PAGES
CHR=Packet.Packet.CHR
COOKIE=Packet.Packet.COOKIE
DECODER=31072
HEAD,CONFIG,TABLE=31772,31706,31738
ORDER=(0,3,1,2)
OLD=bytes.fromhex('a20020a9c09deec0e8e010d0f5a9008de6c0adecc00dedc0f06a2092c0b0202092c0b008a2082085c04c39c0a2042085c04a4a4a4aaabdeec020c8c04c12c0a2082085c08de9c0a2082085c048290f1869038debc0684a4a4a4a8deac0a50338ede9c08d6fc0a504edeac08d70c0adffffee6fc0d003ee70c020c8c0ceebc0d0ed4c12c0602092c06ee8c0cad0f7ade8c060ade6c0d00b20a9c08de7c0a9088de6c0cee6c04ee7c060adffffeeaac0d016eeabc048adabc0c9dcd00aa9808daac0a9c28dabc068609103d103d012e603d002e604adecc0d003ceedc0ceecc060686868681860000000000000000000000000000000000000000000000000')
NEW=bytes.fromhex('a20020a9c09deec0e8e010d0f5a9018de7c0adecc00dedc0f06a209cc0b020209cc0b008a2082085c04c39c0a2042085c04a4a4a4aaabdeec020c8c04c12c0a2082085c08de9c0a2082085c048290f1869038debc0684a4a4a4a8deac0a50338ede9c08d6fc0a504edeac08d70c0adffffee6fc0d003ee70c020c8c0ceebc0d0ed4c12c0604ee7c0d00820a9c0386a8de7c06ee8c0cad0edade8c060a2012085c00a60eaeaeaeaeaeaadffffeeaac0d016eeabc048adabc0c9dcd00aa9808daac0a9c28dabc068609103d103d012e603d002e604adecc0d003ceedc0ceecc060686868681860000000000000000000000000000000000000000000000000')
assert len(OLD)==len(NEW)==254
assert H(OLD)=='f8d6d9707d38546e8030297c64f5479120b141590e6b6bb9cb6e9d8cc45c7575'
assert H(NEW)=='fb9d7bc051d397d25e2785babd61b63f6e606cfec92f7feee0f00bf9dfae3f8b'
assert len(PAGES)==len(set(PAGES))==47 and PAGES[30]==617


def inspect(raw):
    raw=bytes(raw);assert len(raw)==2097168
    data=Packet.carrier(raw);decoder=data[DECODER:DECODER+254]
    assert decoder in(OLD,NEW),'Exact current Prince254B decoder required'
    canonical=bytearray(data);canonical[DECODER:DECODER+254]=OLD
    layout=Packet.layout(bytes(canonical))
    assert layout['compact']and layout['header']==HEAD and layout['config']==CONFIG and layout['table']==TABLE
    rows=tuple(struct.iter_unpack('<4H',data[CONFIG:TABLE]))
    assert tuple(r[1]for r in rows)==(0xa000,0xc800,0xc100,0xa000)
    assert tuple(lo+256*hi for lo,hi in zip(data[TABLE:TABLE+17],data[TABLE+17:HEAD],strict=True))==PAGES[-17:]
    used=HEAD+sum(r[2]for r in rows);assert used<=len(data)and data[used:]==b'\xff'*(len(data)-used)
    witnesses=[]
    for order in(ORDER,(0,1,2,3)):
        packed=[None]*4;cursor=HEAD
        for index in order:
            packed[index]=data[cursor:cursor+rows[index][2]];cursor+=rows[index][2]
        try:chunks=tuple(Packet.Packet.decode(value,row[3])for value,row in zip(packed,rows,strict=True))
        except AssertionError:continue
        if Packet.Packet.cookie(chunks,data[:used])==raw[COOKIE:COOKIE+16]:witnesses.append((order,tuple(packed),chunks))
    assert len(witnesses)==1 and witnesses[0][0]==ORDER,'Exactly one fully authenticated current four-stream order'
    order,packed,chunks=witnesses[0]
    return dict(header_bytes=data[:HEAD],rows=rows,packed=packed,chunks=chunks,cookie=raw[COOKIE:COOKIE+16],used=used,
        compact=True,decoder=decoder,optimized=decoder==NEW,carrier=data,order=order,code=layout['code'],tail=layout['tail'])


def extract(raw):
    q=inspect(raw);return q['chunks'],q['rows'],q['cookie'],q['used']


def transform(raw,reverse=False):
    raw=bytes(raw);q=inspect(raw);expected,following=(NEW,OLD)if reverse else(OLD,NEW)
    if q['decoder']==following:return raw
    assert q['decoder']==expected
    data=bytearray(q['carrier']);data[DECODER:DECODER+254]=following
    cookie=Packet.Packet.cookie(q['chunks'],data[:q['used']])
    image=bytearray(raw);image[COOKIE:COOKIE+16]=cookie
    at=CHR+PAGES[30]*1024+(DECODER%1024);assert raw[at:at+254]==expected
    image[at:at+254]=following
    image=bytes(image);check=inspect(image)
    assert(check['rows'],check['packed'],check['chunks'],check['used'])==(q['rows'],q['packed'],q['chunks'],q['used'])
    return image


def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)
