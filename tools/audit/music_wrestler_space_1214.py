"""Locate unaddressed trailing 8x16 slots across all six wrestler pose tables."""
from hashlib import sha256

CHR=1048592
PAGES=(*range(546,604),*range(442,460),*range(629,637))
OFFSETS=(0,1267,6481,2627,3818,5202)
COOKIE=794191


def page(raw,p):
    return raw[CHR+1024*p:CHR+1024*(p+1)]


def cookies(raw):
    def group(start):
        return b''.join(page(raw,p) for p in range(start,start+8))
    a1,a3,meta=map(group,(637,650,658))
    bodies=b''.join(page(raw,p) for p in PAGES)
    c=bytearray(8192)
    for i,p in zip((2,4,5,6,7),range(645,650)):
        c[i*1024:(i+1)*1024]=page(raw,p)
    result=[]
    for r,o in enumerate(OFFSETS):
        c[0xa42:0xa42+1687]=meta[o:o+1687]
        result.append(bytes((167,29,r,2))+sha256(a1+c+a3+bodies).digest()[:12])
    return b''.join(result)


def spans(raw):
    assert raw[COOKIE:COOKIE+96]==cookies(raw)
    assert raw[794530:794542]==b''.join(o.to_bytes(2,'little') for o in OFFSETS)
    meta=raw[CHR+658*1024:CHR+666*1024]
    used=[set() for _ in PAGES]
    poses=0
    for o in OFFSETS:
        m=meta[o:o+1687]
        for i in range(m[1]):
            pos=2+2*(m[0]+i)
            ptr=int.from_bytes(m[pos:pos+2],'little')
            addr=ptr&2047
            slots=used[m[addr]]
            assert 0<ptr>>11<32
            # Facing mirrors X and attributes only. Bit zero selects palette.
            for k in range(ptr>>11):
                slots.add(m[addr+1+3*k]>>1)
            poses+=1
    assert poses==195 and sum(map(len,used))==2340
    result=[]
    for p,slots in zip(PAGES,used,strict=True):
        assert slots==set(range(len(slots))) and len(slots)<=32
        at=32*len(slots)
        assert not any(page(raw,p)[at:])
        if at<1024:
            result.append((p,at,1024))
    assert sum(b-a for p,a,b in result)==11136
    return sorted(result,key=lambda row:row[1])


def bind(raw,image):
    starts={p:a for p,a,b in spans(raw)}
    for p in PAGES:
        a=starts.get(p,1024)
        assert page(raw,p)[:a]==page(image,p)[:a]
    assert image[COOKIE:COOKIE+96]==raw[COOKIE:COOKIE+96]
    image[COOKIE:COOKIE+96]=cookies(image)
