"""Restore the original Mike draw-gate stack epilogue with one branch byte.

The historical Steve composer is intentionally unchanged. Its shortened
variant guard branches two bytes beyond PLA/PLP for Mike's zero variant.
This component changes only that displacement; all nonzero routes are exact.
"""
from hashlib import sha256

PARENT = 'f74de388801d1f29021dfac1b99780ea2569e1eb20683ea70cc1d6bca2dfec17'
CANDIDATE = 'dec55fa8880f737880667930f2b5ac7f50b19139554c7d9ebe5ace2a708e9d4e'
BANK, ENTRY, BRANCH, RESTORE, HUD_ENTRY, HUD = 98, 0xAA62, 0xAA69, 0xAA8F, 0xAA91, 0xAAB1
OFFSET = 805498
OLD, NEW = b'\x26', b'\x24'
CONTEXT = bytes.fromhex('0848ad0b732960f026eaeaad066b8503ad076b8504f004a000b1038d6a01a97f8d6c01a9b28d6d01a9de205a01682820b1aa60')
HUD_SHA256 = '5ee088420a4d41fc0cc0b7cc3dc1f841152769ecf628e4e7095f31f2be5266bb'
H = lambda data: sha256(data).hexdigest()


def off(pc):
    return 16 + BANK * 8192 + (pc & 8191)


def transform(raw, reverse=False):
    raw = bytes(raw)
    before, after = (NEW, OLD) if reverse else (OLD, NEW)
    assert raw[:4] == b'NES\x1a' and OFFSET == off(BRANCH + 1)
    assert raw[OFFSET:OFFSET+1] == before, 'Mike draw return displacement preimage'
    normalized = raw[:OFFSET] + OLD + raw[OFFSET+1:]
    assert normalized[off(ENTRY):off(ENTRY)+len(CONTEXT)] == CONTEXT
    assert H(raw[off(HUD):off(0xAB66)]) == HUD_SHA256
    return raw[:OFFSET] + after + raw[OFFSET+1:]


def compose(raw):
    image = transform(raw)
    if H(raw) == PARENT:
        assert H(image) == CANDIDATE
    return image


def inverse(image, expected_parent=None):
    raw = transform(image, reverse=True)
    if expected_parent is not None:
        assert H(raw) == (expected_parent if isinstance(expected_parent, str) else H(expected_parent))
    return raw


def static_extents(raw=None):
    if raw is not None:
        (inverse if raw[OFFSET:OFFSET+1] == NEW else transform)(raw)
    return [dict(bank=BANK, start=BRANCH+1, end=BRANCH+2, file_offset=OFFSET,
                 old=OLD.hex(), new=NEW.hex(), purpose='BEQ to original PLA/PLP before HUD')]
