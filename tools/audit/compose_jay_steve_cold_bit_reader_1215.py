"""Scoped shared Jay/Steve sentinel reader in the existing cold packet.

Only the original36-byte reader, its two private flag call operands, its
one-byte init operand, and the three existing16-byte cookie views may change.
ReadByte, PPU source mapping/wrapping, scatter table and both compare passes
stay literal. Qualification is separate; this module emits no files.
"""
from hashlib import sha256
import struct

H=lambda b:sha256(b).hexdigest()
CHR=1048592
PAGES=(371,375,379,336,338,167,304,306,307)
WAVE=739
CAPACITY=10048
PACKET_SHA='9ac1a5f69b27085547268c2ceaf1d895db1051456996cc6961e82f3983fdfe2e'
COOKIE=bytes.fromhex('aa10200ea90dc687ba45c39a3923ed6f')
COOKIE_SITES=(534328,774911,1429421)
OLD=bytes.fromhex('20f5b96ed3bacad0f7add3ba60add1bad00b200cba8dd2baa9088dd1baced1ba4ed2ba60')
NEW=bytes.fromhex('4ed2bad008200cba386a8dd2ba6ed3bacad0edadd3ba60a20120e8b90a60eaeaeaeaeaea')
assert len(OLD)==len(NEW)==36


def carrier(raw):
    return b''.join(raw[CHR+p*1024:CHR+(p+1)*1024]for p in PAGES)+raw[CHR+WAVE*1024+192:CHR+(WAVE+1)*1024]


def mutate(packet,reverse=False):
    data=bytearray(packet)
    changes=((0xf5,b'\xd1',b'\xd2'),(0x133,b'\xf5',b'\xff'),(0x138,b'\xf5',b'\xff'),(0x1e8,OLD,NEW))
    for at,old,new in changes:
        before,after=(new,old)if reverse else(old,new)
        assert data[at:at+len(before)]==before,('Exact current Jay/Steve decoder',at)
        data[at:at+len(after)]=after
    return bytes(data)


def following(packet):
    # Hash the complete already authenticated old packet and the complete new
    # packet with its historical embedded cookie. No self-referential hash.
    data=bytearray(packet);data[0x39d:0x3ad]=COOKIE
    return bytes.fromhex('aa10200f')+sha256(b'Jay Steve shared cold sentinel1215\0'+COOKIE+bytes.fromhex(PACKET_SHA)+bytes(data)).digest()[:12]


def decode(data,size):
    dictionary=data[:16];tokens=int.from_bytes(data[16:],'little');bits=0;output=bytearray()
    def take(count):
        nonlocal tokens,bits
        assert bits+count<=8*(len(data)-16)
        v=tokens&((1<<count)-1);tokens>>=count;bits+=count;return v
    while len(output)<size:
        if take(1):
            low,other=take(8),take(8);distance=low+((other&240)<<4);length=(other&15)+3
            assert 0<distance<=len(output)and len(output)+length<=size
            for _ in range(length):output.append(output[-distance])
        else:output.append(dictionary[take(4)]if take(1)else take(8))
    used=16+(bits+7)//8
    assert data[used:]==b'\xff'*(len(data)-used)
    assert tokens&((1<<((-bits)&7))-1)==0
    return bytes(output),used


def inspect(raw):
    raw=bytes(raw);assert len(raw)==2097168
    data=carrier(raw);assert len(data)==CAPACITY
    optimized=data[0x1e8:0x20c]==NEW
    assert optimized or data[0x1e8:0x20c]==OLD
    expected=following(data)if optimized else COOKIE
    assert all(raw[at:at+16]==expected for at in COOKIE_SITES),'All three actual cookie views'
    canonical=bytearray(mutate(data,True)if optimized else data);canonical[0x39d:0x3ad]=COOKIE
    assert H(canonical)==PACKET_SHA,'Complete current Jay/Steve source packet'
    assert data[0x297:0x29a]==bytes.fromhex('6ef024'),'Exact110-byte scatter table bound'
    rows=tuple(struct.iter_unpack('<HBH',data[0x32f:0x39d]));assert len(rows)==22
    assert all(bank in(1,2,3)and 0xc000<=address<0xe000 and 0<size<=2048 for address,bank,size in rows)
    decoded,used=decode(data[0x3ad:],sum(size for address,bank,size in rows))
    return dict(carrier=data,optimized=optimized,cookie=expected,rows=rows,decoded=decoded,
        packed=data[0x3ad:0x3ad+used],used=0x3ad+used,header=data[:0x3ad])


def transform(raw,reverse=False):
    raw=bytes(raw);q=inspect(raw)
    if q['optimized']==(not reverse):return raw
    packet=mutate(q['carrier'],reverse);cookie=COOKIE if reverse else following(packet)
    image=bytearray(raw)
    at=CHR+371*1024
    for start,end in((0xf5,0xf6),(0x133,0x134),(0x138,0x139),(0x1e8,0x20c)):
        image[at+start:at+end]=packet[start:end]
    for site in COOKIE_SITES:image[site:site+16]=cookie
    result=bytes(image);check=inspect(result)
    assert(check['rows'],check['decoded'],check['packed'],check['used'])==(q['rows'],q['decoded'],q['packed'],q['used'])
    return result


def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)
