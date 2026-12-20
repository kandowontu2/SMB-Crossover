"""Private same-size indexed raw transfers for Jay and Steve."""
from hashlib import sha256
import compose_jay_output_tail_1215 as tail

P=tail.P
OLD=bytes.fromhex('bdeeba85062036baad0720a000ae36b8d0029103d103f0034cb4b9e603d002e60420bfbad0e2')
ROWS=bytes.fromhex('00c4030a0000000400c8030b0000000400cc030c0000000400d4020e0000000400d0030f4000bf03')
SOURCE='''
 ldx #4
 jsr $ba36
 ldy #0
Loop:
 lda $2007
 bit $b836
 bmi Compare
 sta ($03),y
Compare:
 cmp ($03),y
 beq Equal
 jmp $b9b4
Equal:
 iny
 bne Same
 inc $04
Same:
 cpy $05
 bne Loop
 dex
 bne Loop
 ldy #0
'''


def swap(raw,reverse):
    data=bytearray(P.P.carrier(raw))
    code,_=tail.Build.B.Assemble.assemble(SOURCE,0xb881)
    assert len(code)==len(OLD),(len(code),len(OLD))
    assert data[0x2e7:0x30f]==ROWS
    # Keep the AA/10 family identity used by foreign-scene retirement.
    cookie=bytes.fromhex('aa102014')+sha256(tail.NEW_COOKIE+bytes(code)+b'indexed-raw').digest()[:12]
    before,after=(cookie,tail.NEW_COOKIE) if reverse else (tail.NEW_COOKIE,cookie)
    assert all(raw[i:i+16]==before for i in P.P.COOKIE_SITES)
    assert data[0x39d:0x3ad]==before
    for off,a,b in ((0x81,OLD,code),(0xaf,b'\xee\x36\xb8',b'\xce\x36\xb8')):
        if reverse:a,b=b,a
        assert data[off:off+len(a)]==a
        data[off:off+len(a)]=b
    data[0x39d:0x3ad]=after
    return P.mount(raw,data,after)


def compose(raw):
    return swap(raw,False)


def inverse(raw):
    return swap(raw,True)
