"""UNQUALIFIED WWF post-render tag-filter experiment, memory only.

The existing165-byte internal LateCore and its six complete source cookies
change. All64 OAM slots and all owning/authentication/retirement paths remain.
No ROM, receipt, capture, install or publishing API is provided here.
"""
from hashlib import sha256

import inspect_shared_header_pair_1130 as Assembly

PARENT = 'fa6f40db424c2999b37823461e02111f6e84bb275b919df56e1a4c9cdfcfa7a7'
CANDIDATE = '0e777c854e40877cbdc5098088dff4d90b94a67d13d7b0445281d1ddd6401d4a'
QUALIFIED = False
CHR = 1048592
COOKIE_AT = 794191
METADATA_OFFSETS_AT = 794530
START, END = 0xDF20, 0xDFC5
OLD = bytes.fromhex('adb4dec9a7f0034cc4dfa9008db4de20cbdea9008db7dea200bd0002c9f0b019bd02022918c908f008c910d00ca902d002a9010db7de8db7dee8e8e8e8d0daa9028db6deaeae04e04db01fadb7dec903f0082901f00ea901d00aadb5de490129018db5de8db6de20adbba200bd02022918c908f00bc910d013adb6def00ed007adb6dec901f005a9f89d0002bd020229e79d0202e8e8e8e8d0d2adb6dec902f0032006bc60')
PACKET_HASHES = (
    '841bfe2ba76ff02754a06b30813257707e81b69e2e7a252340ff488c7f7b261a',
    '4c15e50889a49ed209c192cc6195782637fe4360f9018b71822c1fb2f3967467',
    'b198cbd7680d8b1715ff77c011e0c320e56e4504ecc2ef75f7526cf2e126b413',
    '7d997aadb6b3981111cd8cf89c1fad8695820df22dfb5d11ea1768abe941a3a1',
    '4453a218181ca48678b9d4aae001d52655d2aa05ef9846ee6a5ed4de73087c2d')
SOURCE = '''
LateCore:
 lda $deb4
 cmp #$a7
 beq Consume
 rts
Consume:
 lda #0
 sta $deb4
 jsr $decb
 lda #0
 sta $deb7
 ldx #0
Scan:
 lda $0200,x
 cmp #240
 bcs ScanNext
 lda $0202,x
 and #$18
 cmp #8
 beq OwnPart
 cmp #16
 bne ScanNext
 lda #2
 bne Visible
OwnPart:
 lda #1
Visible:
 ora $deb7
 sta $deb7
ScanNext:
 inx
 inx
 inx
 inx
 bne Scan
 lda #2
 sta $deb6
 ldx $04ae
 cpx #77
 bcs PaintStart
 lda $deb7
 cmp #3
 beq Both
 and #1
 beq SetChoice
 lda #1
 bne SetChoice
Both:
 lda $deb5
 eor #1
 and #1
 sta $deb5
SetChoice:
 sta $deb6
 jsr $bbad
PaintStart:
 ldx #0
Paint:
 lda $0202,x
 and #$18
 beq PaintNext
 cmp #8
 beq PaintOwn
 cmp #16
 bne ClearTag
 lda $deb6
 beq ClearTag
 bne Hide
PaintOwn:
 lda $deb6
 cmp #1
 beq ClearTag
Hide:
 lda #248
 sta $0200,x
ClearTag:
 lda $0202,x
 and #$e7
 sta $0202,x
PaintNext:
 inx
 inx
 inx
 inx
 bne Paint
 lda $deb6
 cmp #2
 beq LateDone
 jsr $bc06
LateDone:
 rts
'''


def H(data):
    return sha256(data).hexdigest()


def program():
    code, labels = Assembly.Asm.assemble(SOURCE, START)
    assert len(code) == len(OLD) == END-START == 165
    assert labels['Paint'] == 0xDF8A and labels['PaintNext'] == 0xDFB4
    assert labels['LateDone'] == 0xDFC4
    # Every original instruction after the added zero-tag branch keeps its
    # original address; only the final loop displacement follows movedPaint.
    assert code[0x71:0x99] == OLD[0x71:0x99]
    assert code[0x9A:] == OLD[0x9A:]
    assert code[0x99] == OLD[0x99]-2
    return code, labels


def page(raw, number):
    at = CHR+1024*number
    return bytes(raw[at:at+1024])


def packet(raw):
    a1 = b''.join(page(raw, n) for n in range(637,645))
    c2 = bytearray(8192)
    for virtual, physical in zip((2,4,5,6,7),range(645,650)):
        c2[1024*virtual:1024*(virtual+1)] = page(raw,physical)
    a3 = b''.join(page(raw,n) for n in range(650,658))
    metadata = b''.join(page(raw,n) for n in range(658,666))
    bodies = b''.join(page(raw,n) for n in (*range(546,604),*range(442,460),*range(629,637)))
    return a1, bytes(c2), a3, metadata, bodies


def cookies(raw, c2=None):
    a1, original, a3, metadata, bodies = packet(raw)
    c2 = original if c2 is None else c2
    offsets = [int.from_bytes(raw[METADATA_OFFSETS_AT+2*i:METADATA_OFFSETS_AT+2*i+2],'little') for i in range(6)]
    assert offsets == [0,1267,6481,2627,3818,5202]
    result = []
    for role, offset in enumerate(offsets):
        selected = bytearray(c2)
        selected[0xA42:0xA42+1687] = metadata[offset:offset+1687]
        assert len(selected) == 8192
        result.append(bytes((167,29,role,2))+sha256(a1+selected+a3+bodies).digest()[:12])
    return b''.join(result)


def static_extents(raw):
    old_c2 = packet(raw)[1]
    new_c2 = bytearray(old_c2)
    new_c2[START&8191:END&8191] = program()[0]
    return ((CHR+649*1024+(START&1023),OLD,program()[0]),
            (COOKIE_AT,cookies(raw),cookies(raw,new_c2)))


def transform(raw, reverse=False):
    raw = bytes(raw)
    assert len(raw) == 2097168 and raw[:4] == b'NES\x1a'
    parts = list(packet(raw))
    c2 = bytearray(parts[1])
    assert c2[START&8191:END&8191] == (program()[0] if reverse else OLD)
    c2[START&8191:END&8191] = OLD
    parts[1] = bytes(c2)
    assert tuple(map(H,parts)) == PACKET_HASHES, 'Exact full WWF source/art/audio packets'
    assert raw[COOKIE_AT:COOKIE_AT+96] == cookies(raw), 'All six source-derived owner cookies'
    image = bytearray(raw)
    c2[START&8191:END&8191] = OLD if reverse else program()[0]
    at = CHR+649*1024+(START&1023)
    image[at:at+len(OLD)] = c2[START&8191:END&8191]
    image[COOKIE_AT:COOKIE_AT+96] = cookies(raw,c2)
    return bytes(image)


def compose(raw):
    assert H(raw) == PARENT, 'Exact installedfa6 study parent'
    image = transform(raw)
    if CANDIDATE is not None:
        assert H(image) == CANDIDATE
    return image


def inverse(image, expected_parent=None):
    raw = transform(image,True)
    assert transform(raw) == bytes(image)
    if expected_parent is not None:
        assert H(raw) == (expected_parent if isinstance(expected_parent,str) else H(expected_parent))
    return raw
