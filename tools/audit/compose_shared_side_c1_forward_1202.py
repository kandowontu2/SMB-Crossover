"""Forward only the already selected C1 side family past pure CF transport.

The original D9 owner/27/41 guards and every C1 owner/auth/retire operation
remain. Two foreign A8 emitters share the existing death emitter; their
22 retired bytes fund the21-byte typed branch. No file writer or RAM lease.
"""
from hashlib import sha256

PARENT = '9bcdafeb9d210eb1a70846075fe3de37212b897faa1d8122f22795e730d31754'
CANDIDATE = 'f5100dbb9e84dff50c9d9f7b90124b46f51c5a6fe318f3e8d235acc94819b6f9'
BANK = 0xD9
H = lambda data: sha256(data).hexdigest()
off = lambda tag, pc: 16 + (tag & 127)*8192 + (pc & 8191)

# A9CB: CMP37/BCC oldCF; LDA B6/STA FarLo/BNE AA06.
# AA06: LDA B0/STA FarHi/LDA C1/JMP the existing PLP+naked-tail finish.
EDITS = (
    (0xA91A, '4cafa9', '4ccba9'),
    (0xA9C7, 'a9f08d6c01a9a88d6d01a9cf4c5a01',
     'a9f0d0c6c92590e0a9b68d6c01d030'),
    (0xAA02, 'a9438d6c01a9a88d6d01a9cf4c5a01',
     'a943d08ba9b08d6d01a9c14c78bcea'),
)

# Bind the downstream selection, not merely a selected-character assumption.
# CF's row14 saves/restores input P/Y and chooses C1 for every raw>=37 except
# its earlier Mini41 route. The unchanged D9 guard excludes41 before our CMP.
GUARDS = (
    (0xD9, 0xA912, 'c91b9052c929f04e'),
    (0xD9, 0xA991, '8d6c01a9a88d6d01a9cf4c5a01'),
    (0xD9, 0xBC58, '08ad0260c913d004284c9cabc90ff016c922f033'),
    (0xD9, 0xBC6F, 'a9b68d6d01a9cfd000284c2cfe'),
    (0xCF, 0xB6E0, '8d6a01089848a00e4c40b8'),
    (0xCF, 0xB83B, 'c9294cdaaa'),
    (0xCF, 0xAADA, 'd00e'),
    (0xCF, 0xAAEA, '4c3cb5'),
    (0xCF, 0xB53C, 'ad0260c9224c7ebf'),
    (0xCF, 0xBF7E, 'd02d'),
    (0xCF, 0xBFAD, 'c020d00668a8284ce7ba8c6c01a002c9244c'),
    (0xCF, 0xA707, '9005f00dc8d00aad6c01490ac901982aa8ad6c010a6d6c0179bfbf8d6c01b9c3bf8d6d01b9c7bf8d62014cb2b8'),
    (0xCF, 0xBFBF, '07a7888c6d6daab0bfabc1c1'),
    (0xCF, 0xB8B2, '68a8284c5d01'),
)


def static_extents(raw=None):
    return tuple((off(BANK, pc), bytes.fromhex(a), bytes.fromhex(b))
                 for pc, a, b in EDITS)


def guard(raw):
    assert len(raw) == 2097168 and raw[:4] == b'NES\x1a'
    for tag, pc, text in GUARDS:
        at = off(tag, pc); expected = bytes.fromhex(text)
        assert raw[at:at+len(expected)] == expected, ('C1 side dependency', hex(tag), hex(pc))


def transform(raw, reverse=False):
    raw = bytes(raw); guard(raw); image = bytearray(raw)
    for at, old, new in static_extents():
        before, after = (new, old) if reverse else (old, new)
        assert len(before) == len(after) and raw[at:at+len(before)] == before, ('C1 side preimage', hex(at), reverse)
        image[at:at+len(after)] = after
    result = bytes(image); guard(result)
    return result


def compose(raw):
    image = transform(raw)
    if H(raw) == PARENT:
        assert H(image) == CANDIDATE
    return image


def inverse(image, expected_parent=None):
    raw = transform(image, True)
    assert transform(raw) == image
    if expected_parent is not None:
        assert H(raw) == (expected_parent if isinstance(expected_parent, str) else H(expected_parent))
    if H(image) == CANDIDATE:
        assert H(raw) == PARENT
    return raw
