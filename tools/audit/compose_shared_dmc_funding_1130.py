"""Compact the authenticated CV3 fixed DMC gate; native bytes only.

The sole game caller restores status and immediately overwrites A/N/Z.
Keep EntryA/SavedC writes, all manager/owner code, and all four E aliases.
The resulting FE2C..FE40 lease is FF-filled; another component owns its use.
"""
from hashlib import sha256
import json

PARENT = '0b731bb8ac16c3b1bc1eaadc618cb4f58e6b0c9d9e18ef22f6f8d211dd586cdf'
ALIASES = (119, 120, 125, 127)
START, SIZE, LEASE, LEASE_SIZE = 0xFE15, 43, 0xFE2C, 20
OLD = bytes.fromhex(
    '8d6071ada17d8d5f71a9fd8da17d8d1651ad607120f7da4808'
    'ad5f718da17d8d1651286860') + b'\xff' * 6
PREFIX = bytes.fromhex('8d6071ada17d8d5f71a9fd20c28020f7daad5f714cc280')
NEW = PREFIX + b'\xff' * LEASE_SIZE
MAP_C = bytes.fromhex('8da17d8d165160')
CALLER = bytes.fromhex(
    'ad5e710d5d71d0034c43a408ad0760d011a50fc90bf00bad5e71f01f'
    '2015fe4cacdfa9008d5e71ad0b7cc903d008a90020e1fe4cacdf'
    'a9008d5d71284c43a4')
# Other byte-pattern hits are unchanged imported sound/music data. The genuine
# caller is the one generated code entry in CV_WRAP, offset 1F8D.
NEAR = [
    (23, 0x1693, 0xFE20, 0x20), (28, 0x0EC4, 0xFE20, 0x20),
    (28, 0x1F8D, 0xFE15, 0x20), (42, 0x1CD5, 0xFE22, 0x4C),
    (47, 0x12A2, 0xFE30, 0x4C), (54, 0x14AD, 0xFE18, 0x20),
    (54, 0x1FD2, 0xFE18, 0x20), (56, 0x1DBF, 0xFE21, 0x20),
    (109, 0x07A6, 0xFE30, 0x20), (110, 0x11D6, 0xFE3E, 0x20),
    (112, 0x0169, 0xFE1A, 0x4C), (122, 0x1333, 0xFE20, 0x20)]


def H(value):
    return sha256(value).hexdigest()


def off(bank, pc):
    return 16 + bank * 8192 + (pc & 8191)


def static_extents(raw=None):
    return [(off(bank, START), OLD, NEW) for bank in ALIASES]


def ownership(raw):
    assert len(raw) == 2097168 and raw[:4] == b'NES\x1a'
    assert len(OLD) == SIZE and len(PREFIX) == LEASE - START
    assert raw[off(126, 0x80C2):off(126, 0x80C2)+7] == MAP_C
    assert raw[off(28, 0xDF71):off(28, 0xDF71)+len(CALLER)] == CALLER
    assert raw[off(27, 0xA443):off(27, 0xA443)+2] == bytes.fromhex('a5e2')
    for at, old, _ in static_extents():
        assert raw[at:at+SIZE] == old, ('DMC gate preimage', hex(at))
    near, far = [], []
    for bank in range(128):
        q = raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            target = q[i+1] | q[i+2] << 8
            if q[i] in (0x20, 0x4C) and START <= target < 0xFE40:
                near.append((bank, i, target, q[i]))
        for i in range(8180):
            if (q[i] == q[i+5] == q[i+10] == 0xA9 and
                q[i+2:i+5] == bytes.fromhex('8d6c01') and
                q[i+7:i+10] == bytes.fromhex('8d6d01')):
                target = q[i+1] | q[i+6] << 8
                if START <= target < 0xFE40:
                    far.append((bank, i, target, q[i+11]))
    assert near == NEAR and not far, (near, far)
    p = raw[off(79, 0xA000):off(79, 0xA000)+8192]
    for row in range(144):
        ix = p[0x1975+row]
        target = p[0x18E5+row] | p[0x1A05+ix] << 8
        assert not START <= target < 0xFE40
    # Actual immutable table locations; lower192/upper32 select no E alias.
    for count, at in ((192, 0x7DBB7), (32, 0x7DE4F)):
        assert all((tag & 127) not in ALIASES for tag in raw[at:at+count])
    import prince_cold_header_compact_1130 as Header
    chunks = Header.extract(raw)[0]
    for q in chunks:
        for i in range(len(q)-2):
            if q[i] in (0x20, 0x4C):
                assert not START <= (q[i+1] | q[i+2] << 8) < 0xFE40
    return dict(
        source_owned_span=['FE15', 'FE40'], aliases=list(ALIASES),
        original_gate_SHA256=H(OLD), genuine_native_caller=[28, 'DF8D', 'FE15'],
        unchanged_imported_audio_opcode_aliases=11,
        native_far_entries=far, public144_excludes_gate=True,
        RDA224_excludes_all_four_E_aliases=True, decoded_private4_excludes_gate=True,
        caller_status_restore='DFAC PLP', caller_A_NZ_overwrite='27:A443 LDA E2',
        original_sample_gap_assertions='FE11 rates; FE15 gate; FE40 Link sample',
        no_new_RAM=True, SavedC_and_EntryA_writes_retained=True,
        lease=[LEASE, LEASE+LEASE_SIZE],
        private_chunks_SHA256=[H(q) for q in chunks])


def transform(raw, *, reverse=False):
    if not reverse:
        ownership(raw)
    out = bytearray(raw)
    for at, old, new in static_extents():
        before, after = (new, old) if reverse else (old, new)
        assert raw[at:at+SIZE] == before, ('DMC funding extent', hex(at), reverse)
        out[at:at+SIZE] = after
    image = bytes(out)
    if reverse:
        ownership(image)
    return image


def compose(raw):
    return transform(raw)


def inverse(image, expected_parent=None):
    raw = transform(image, reverse=True)
    assert compose(raw) == image
    if expected_parent is not None:
        assert raw == expected_parent
    return raw

