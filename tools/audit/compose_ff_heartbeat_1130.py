"""Private FF heartbeat validation reuse; native local preimages, no new RAM.

A full check precedes the trusted palette tick. Public tick/force entries stay
unchanged. A cost-neutral CF/Hogan tail shares its identical existing setup,
funding the nine-byte private entry without growing any native/source stream.
"""
from hashlib import sha256

BANK = 62
TAG = 190
PARENT = 'f7e26f1e35ff981c8450109d8c065d6fb08cd3480073c83d994c46c7e7017d9e'
CANDIDATE = '768364d91a656fe916976fabb8684dd3003c4aa5e176c385b45fb3236b94c003'
H = lambda b: sha256(b).hexdigest()
offset = lambda pc: 16 + BANK * 8192 + (pc & 8191)
CHANGES = (
    (0xAE24, '2040b308202daa901128', '08202daa901420f5b328'),
    (0xB3F3, '8d6c01a9b98d6d01a9e0d0e3ea', 'd0e308488a4898484c5ab3eaea'),
)
CONTEXTS = (
    (0xAE24, 0xAE46, '7165cd0a4302957b31b3ee1aff7ce1efbec454080cce44cb855bf09069aa1d68'),
    (0xB336, 0xB3C5, '60a7ae966192421e8355672a88ac0db7670c48b8c54901a1d06a3672d64e77b0'),
    (0xB3C5, 0xB400, 'f62f7a7f46eea8917e8275aa2dcaf142d7be87d6adaeae13afed82f42d0a92c3'),
)


def static_extents(raw=None):
    """Return exact offset/old/new edits; optionally validate a composed image."""
    if raw is not None:
        inverse(raw)
    return tuple((offset(pc), bytes.fromhex(old), bytes.fromhex(new))
                 for pc, old, new in CHANGES)


def describe():
    return [dict(bank=TAG, start=pc, end=pc + len(bytes.fromhex(old)),
                 file_offset=offset(pc), old=old, new=new)
            for pc, old, new in CHANGES]


def ownership(raw):
    """Close all known native entry mechanisms before retiring the old tail."""
    assert raw[:4] == b'NES\x1a'
    for lo, hi, digest in CONTEXTS:
        assert H(raw[offset(lo):offset(hi)]) == digest, (hex(lo), 'FF context')
    page = raw[offset(0xA000):offset(0xA000) + 8192]
    for i in range(8190):
        if page[i] in (0x20, 0x4C):
            target = page[i + 1] + 256 * page[i + 2]
            assert not 0xB3F3 <= target < 0xB400, (hex(0xA000 + i), hex(target))
    for i in range(8191):
        if page[i] in (0x10, 0x30, 0x50, 0x70, 0x90, 0xB0, 0xD0, 0xF0):
            displacement = page[i + 1]
            target = 0xA002 + i + (displacement if displacement < 128 else displacement - 256)
            assert not 0xB3F5 <= target < 0xB400, (hex(0xA000 + i), hex(target))
    # Include retained source carriers as well as executable PRG banks.
    for target in range(0xB3F3, 0xB400):
        pattern = bytes((0xA9, target & 255, 0x8D, 0x6C, 1,
                         0xA9, target >> 8, 0x8D, 0x6D, 1, 0xA9, TAG))
        assert pattern not in raw, ('Far target into retired tail', hex(target))
    public = raw[16 + 79 * 8192:16 + 80 * 8192]
    for row in range(144):
        index = public[0x1975 + row]
        target = public[0x18E5 + row] + 256 * public[0x1A05 + index]
        assert not (public[0x1A33 + index] == TAG and 0xB3F3 <= target < 0xB400), row
    return dict(full144_public_targets=True, no_near_branch_or_far_interior_ingress=True,
                funding_raw_bytes=11, private_trusted_entry_bytes=9, new_RAM=0,
                public_B336_B340_unchanged=True)


def compose(raw):
    raw = bytes(raw)
    ownership(raw)
    out = bytearray(raw)
    for at, before, after in static_extents():
        assert raw[at:at + len(before)] == before
        out[at:at + len(after)] = after
    image = bytes(out)
    if H(raw) == PARENT:
        assert H(image) == CANDIDATE
    return image


transform = compose


def inverse(image):
    image = bytes(image)
    out = bytearray(image)
    for at, before, after in static_extents():
        assert image[at:at + len(after)] == after, (at, 'FF heartbeat inverse')
        out[at:at + len(before)] = before
    raw = bytes(out)
    ownership(raw)
    if H(image) == CANDIDATE:
        assert H(raw) == PARENT
    return raw
