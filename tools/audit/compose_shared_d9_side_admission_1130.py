"""Pre-admit the proved rare side prefix, funded by four identical CF tails.

No head code is retired: Quick's parallel guest table still owns BC83.
The original turtle/Mac/GetSu side branches and the owning CF handler remain.
"""
from functools import lru_cache
from hashlib import sha256

import prince_private_first_1129 as Asm

PARENT = '61357f1e5ba59f6ec2fe34ebb1e4d0e59d774bd4966971826104bd562a6d9dab'
CANDIDATE = 'cc1c65e062d1ea8eced1db6872881b05b3ebab0d2fb1c4276eab80fd543bc83e'
BANK = 0xD9
SHARED = 0xA93B
FUNDER = ((0xA90E, 0x58), (0xA964, 0x9B), (0xA9AB, 0xB5), (0xAA1E, 0xCF))
COMMON = bytes.fromhex('8d6c01a9a78d6d01a9cf4c5a01')
SIDE = bytes.fromhex('08ad0260c913d004284c9cabc90ff016c922f033a9d98d6c01a9aa8d6d01a9fc284c2cfeeaea284c60bdea')
FIELDS = dict(Shared=SHARED, Guard=0xA912, LegacyLow=0xA968,
              EligibleLow=0xA9AF, LegacyBank=0xAA23,
              DirectSuffix=0xBC6F, Finish=0xBC78)
SOURCE = {
    0xA912: '''cmp #$1b
bcc LegacyLow
cmp #$29
beq LegacyLow
jmp EligibleLow
''',
    0xA968: '''lda #$d9
sta $016c
lda #$aa
jmp LegacyBank
''',
    0xA9AF: '''lda #$e0
sta $016c
jmp DirectSuffix
''',
    0xAA23: '''sta $016d
lda #$fc
jmp Finish
''',
    0xBC6C: '''jmp Guard
lda #$b6
sta $016d
lda #$cf
bne Finish
''',
}


def H(raw):
    return sha256(raw).hexdigest()


def off(tag, pc):
    return 16+(tag & 127)*8192+(pc & 8191)


def assemble(source, origin):
    return Asm.Pipe.Cold.Lift.assemble(source, FIELDS, origin)[0]


@lru_cache(maxsize=1)
def static_extents(raw=None):
    rows = []
    for start, low in FUNDER:
        old = bytes((0xA9, low))+COMMON
        if start == 0xAA1E:
            lead = assemble('lda #$cf\njmp Shared\n', start)
        else:
            lead = assemble(f'lda #${low:02x}\nbne Shared\n', start)
        entry = start+len(lead)
        worker = assemble(SOURCE[entry], entry)
        new = (lead+worker).ljust(15, b'\xea')
        assert len(old) == len(new) == 15
        rows.append((off(BANK, start), old, new))
    old = bytes.fromhex('a9d98d6c01a9aa8d6d01a9fc')
    new = assemble(SOURCE[0xBC6C], 0xBC6C)
    assert len(old) == len(new) == 12
    rows.append((off(BANK, 0xBC6C), old, new))
    return tuple(rows)


def ownership(raw):
    assert len(raw) == 2097168
    assert raw[off(BANK, SHARED):off(BANK, SHARED)+len(COMMON)] == COMMON
    assert raw[off(BANK, 0xBC58):off(BANK, 0xBC83)] == SIDE
    # The Quick head vector is parallel, not a contiguous bank/word triple.
    assert raw[0xC4F6C:0xC4F78] == bytes.fromhex('180ce783b8b2b2bccec2c2d9')
    assert raw[off(BANK, 0xBC9F):off(BANK, 0xBCAD)] == bytes.fromhex('a92a8d6c01a9b48d6d01a99dd0cb')
    for at, old, _ in static_extents():
        assert raw[at:at+len(old)] == old, ('D9 preimage', hex(at))


def transform(raw, *, reverse=False):
    if not reverse:
        ownership(raw)
    out = bytearray(raw)
    for at, old, new in static_extents():
        before, after = (new, old) if reverse else (old, new)
        assert raw[at:at+len(before)] == before, ('D9 extent', hex(at), reverse)
        out[at:at+len(after)] = after
    image = bytes(out)
    if reverse:
        ownership(image)
    return image


def compose(raw):
    image = transform(raw)
    if CANDIDATE is not None and H(raw) == PARENT:
        assert H(image) == CANDIDATE
    return image


def inverse(image, expected_parent=None):
    raw = transform(image, reverse=True)
    assert compose(raw) == image
    if expected_parent is not None:
        assert raw == expected_parent
    return raw


def describe():
    return dict(parent_SHA256=PARENT, candidate_SHA256=CANDIDATE,
                changed_regions=5, owned_bytes=72,
                retained_side_owners=[15, 19, 34], rare_scope='raw>=27 except41',
                existing_CF_emitter=[BANK, SHARED],
                foreign_funders=[[BANK, pc, low] for pc, low in FUNDER],
                live_Quick_head_and_34_side_setup_unchanged=True,
                no_new_RAM=True)
