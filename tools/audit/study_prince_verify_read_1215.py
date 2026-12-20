"""Prince transfer counter in X and one real read per verification byte."""
from unittest.mock import patch
import study_prince_stage_pages_1215 as parent

P, H, I = parent.P, parent.H, parent.isr


def rewrite(raw, reverse):
    buf = bytearray(P.Packet.carrier(raw))
    asm = parent.codec.Build.G.assemble
    edits = [(0xc1aa, b'\xc9\xd1', b'\xc9\xc9'),
             (0xc1ae, b'\xa9\xd1', b'\xa9\xc9')]
    edits += [(0xc16b, bytes.fromhex('c8b920c28dedc0a00020e8c1'), asm('''
 lda $c221,y
 sta $c0ed
 ldx $c218
 jsr $c1ec
''', 0xc16b)[0]),
        (0xc19c, bytes.fromhex('ce18c2d0d6ce19c2d0d1ea'), asm('''
 dex
 bne $c177
 lda $c219
 bne $c1e6
 nop
 nop
 nop
''', 0xc19c)[0]),
        (0xc1d0, bytes.fromhex('ee1fc2ad1fc2c910d00bee1dc2a90c8d1fc24ceec160eae aee19c24ceec1'.replace(' ','')), asm('''
 inc $c21f
 lda $c21f
 cmp #$10
 bne Return
 inc $c21d
 lda #$0c
 sta $c21f
 jsr $c1ec
Return:
 rts
High:
 dec $c219
 bpl $c177
 nop
''', 0xc1d0)[0]),
        (0xc1ee, bytes.fromhex('ae1dc2bd59c28d3051bd48c28d2351a9008d30512c0220ad1fc28d0620ad1ec28d0620ad072060'), asm('''
 ldy $c21d
 lda $c259,y
 sta $5130
 lda $c248,y
 sta $5123
 lda #0
 sta $5130
 bit $2002
 lda $c21f
 sta $2006
 lda $c21e
 sta $2006
 lda $2007
 ldy #0
 rts
''', 0xc1ec)[0])]
    # The high-count tail and page selector trade two bytes, keeping the
    # complete transport inside its original C1D0..<C215 envelope.
    a, b = edits[-2:]
    edits = edits[:-2]+[(a[0], a[1]+b[1], bytes(a[2])+bytes(b[2]))]
    for pc, a, b in edits:
        b = bytes(b)
        assert len(a) == len(b), (hex(pc), len(a), len(b))
        if reverse:
            a, b = b, a
        at = P.Packet.WORKER+pc-0xc100
        assert buf[at:at+len(a)] == a, (hex(pc), buf[at:at+len(a)].hex(), a.hex())
        buf[at:at+len(a)] = b
    return bytes(buf)


def compose(raw):
    info = parent.inspect(raw)
    data = rewrite(raw, False)
    cookie = P.Packet.Packet.cookie(info['chunks'], data[:info['used']])
    return parent.codec.mount(raw, data, cookie)


def inverse(image):
    data = rewrite(image, True)
    # Reconstruct the parent's original cookie from its exact authored bytes.
    temporary = parent.codec.mount(image, data, parent.OLD_COOKIE)
    prior = parent.codec.mount(temporary, parent.rewrite(temporary, True), parent.OLD_COOKIE)
    info = parent.codec.Build.inspect_packet(prior)
    cookie = P.Packet.Packet.cookie(info['chunks'], data[:info['used']])
    original = parent.codec.mount(image, data, cookie)
    assert compose(original) == image
    return original


def inspect(raw):
    data = P.Packet.carrier(raw)
    at = P.Packet.WORKER+0xaa
    original = inverse(raw) if data[at:at+2] == b'\xc9\xc9' else raw
    q = parent.inspect(original)
    q.update(carrier=data, header_bytes=data[:len(q['header_bytes'])],
             cookie=raw[P.COOKIE:P.COOKIE+16])
    return q


def cold(raw):
    with (patch.object(I.Base, 'Transport', I.Transport),
          patch.object(I.Base.Change, 'inspect', inspect),
          patch.object(I.Cold.C, 'compatibility', parent.codec.Build.compatibility)):
        return I.Base.cold(raw)


if __name__ == '__main__':
    raw = I.T.ROM.read_bytes()
    image = compose(raw)
    assert inverse(image) == raw
    print(H(image), flush=True)
    a, x = cold(raw)
    b, y = cold(image)
    I.Base.compare(a, b, inspect(raw), inspect(image))
    print(x['total_source_CPU_cycles']-y['total_source_CPU_cycles'], flush=True)
