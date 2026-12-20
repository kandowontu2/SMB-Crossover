"""Private experiment only. Reuse the existing native font decoder footprint.

CHR331 readers outside the typed actor ledger and visible transport remain
unqualified. This module must not be used for nightly installation.
"""
from hashlib import sha256
import study_jay_pending_current_1215 as current
import study_jay_inner_preserve_1215 as font

P = current.packet.P
FONT = 1387536


def compose(raw):
    image = bytearray(current.compose(raw))
    code, _ = font.kernel()
    assert len(code) <= 257
    assert raw[FONT:FONT+6] == bytes.fromhex('a50848a50948')
    image[FONT:FONT+257] = code.ljust(257, b'\xea')
    cookie = bytes.fromhex('aa102014')+sha256(b'Jay font slice source1215'+bytes(image)).digest()[:12]
    data = bytearray(P.carrier(image))
    assert len(data) == 10048
    data[0x3a5:0x3b5] = cookie
    for i, page in enumerate(P.PAGES):
        image[P.CHR+page*1024:P.CHR+(page+1)*1024] = data[i*1024:(i+1)*1024]
    image[P.CHR+P.WAVE*1024+192:P.CHR+(P.WAVE+1)*1024] = data[9216:]
    for at in P.COOKIE_SITES[:2]:
        image[at:at+16] = cookie
    return bytes(image)


if __name__ == '__main__':
    p = current.pending
    raw = p.Inputs.S.T.ROM.read_bytes()
    image = compose(raw)
    def timing(spans, slow, pages):
        assert not slow
        print('maximum', max(spans), 'quanta', len(spans), flush=True)
    for name in ('JAY MCCRAY', 'STEVE HERMANN'):
        p.early(image, name, expected=current.reference()[2]['decoded'], inner_fixture=timing)
