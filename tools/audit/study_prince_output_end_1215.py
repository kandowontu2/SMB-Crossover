"""Private Prince byte decoder using an end pointer inside its existing code."""
from unittest.mock import patch
import study_prince_verify_read_1215 as parent
from qualify_cf_history_cursor_1215 import adapt

P, I, H = parent.P, parent.I, parent.H
COOKIE = bytes.fromhex('a726024d4cc897d686d2938835f75dba')


def program():
    G = parent.parent.codec.Build.G
    make = adapt(G, G.program, [
        ('Token=0xc013', 'Token=0xc022'),
        ("main='''\nEntry:\n", """main='''\nEntry:
lda $03
clc
adc Remaining
sta EndLow+1
lda $04
adc Remaining+1
sta EndHigh+1
"""),
        ('lda #0\nsta BitsLeft\nsta Value\n', 'stx BitsLeft\nstx Value\n'),
        ('Token:\nlda Remaining\nora Remaining+1\nbeq Done\n', '''Token:
lda $03
EndLow:
eor #255
bne Control
lda $04
EndHigh:
eor #255
beq Done
'''),
        ('Cached:\nand #15\ntax\nlda #0\nsta Value\n', 'Cached:\nand #15\ntax\nasl Value\n'),
        ('RawEntry:\njsr GetByte\njsr PutByte\nlda Remaining\nora Remaining+1\nbne RawEntry\n', ''),
        ('bcs Long\nclc\nadc #1', 'bcs Long\nadc #1'),
        ('Long:\nand #127\nclc\nadc #19', 'Long:\nand #127\nadc #18'),
    ])
    result = make(0xc26a)
    assert len(result['main']) == 169 and len(result['extra']) == 80
    assert result['labels']['Token'] == 0xc022 and result['wrap'] == 0xc2c0
    return result


def rewrite(raw, reverse):
    data = bytearray(P.Packet.carrier(raw))
    old = parent.parent.codec.Build.G.program(0xc26a)
    new = program()
    edits = [
        (P.DECODER, old['main'].ljust(169, b'\xea'), new['main']),
        (P.Packet.WORKER+0x16a, old['extra'], new['extra']),
        (P.DECODER+0xd4, bytes.fromhex('adec c0d003ce edc0ce ecc060'.replace(' ', '')), b'\x60'+b'\xea'*11),
    ]
    for at, a, b in edits:
        if reverse:
            a, b = b, a
        assert len(a) == len(b) and data[at:at+len(a)] == a, hex(at)
        data[at:at+len(a)] = b
    return bytes(data)


def compose(raw):
    q = parent.inspect(raw)
    data = rewrite(raw, False)
    cookie = P.Packet.Packet.cookie(q['chunks'], data[:q['used']])
    return parent.parent.codec.mount(raw, data, cookie)


def inverse(image):
    data = rewrite(image, True)
    raw = parent.parent.codec.mount(image, data, COOKIE)
    assert compose(raw) == image
    return raw


def inspect(raw):
    data = P.Packet.carrier(raw)
    at = P.DECODER+0xd4
    original = inverse(raw) if data[at] == 0x60 else raw
    q = parent.inspect(original)
    q.update(carrier=data, header_bytes=data[:len(q['header_bytes'])],
             cookie=raw[P.COOKIE:P.COOKIE+16])
    return q


def cold(raw):
    with (patch.object(I.Base, 'Transport', I.Transport),
          patch.object(I.Base.Change, 'inspect', inspect),
          patch.object(I.Cold.C, 'compatibility', parent.parent.codec.Build.compatibility)):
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
