"""UNQUALIFIED guarded WWF side forwarding inside source-owned D9 spans.

The original roster rejection and every marker84 path stay on the original
ladder.  The accepted arm keeps the original fixed native sampler and naked
SFC transport.  No RAM, cookie, private packet, ROM writer, or installer.
The 27-byte Draw lease requires the separate independent ingress proof.
"""
from functools import lru_cache
from hashlib import sha256

import prince_private_first_1129 as Asm

PARENT = '701c113fd0238b54e9607d5da9fa7aae7a9f29cb8b9f8aafc82115cd8e58b94f'
CANDIDATE = None
QUALIFIED = False
BANK = 0xD9
H = lambda data: sha256(data).hexdigest()
off = lambda tag, pc: 16 + (tag & 127)*8192 + (pc & 8191)

FIELDS = dict(OldCF=0xA9AF, OldC1High=0xAA06, CommonCF=0xA991,
              CommonD7=0xA94D, Finish=0xBC78, Marker=0xA97A,
              Roster=0xA504, C1Low=0xAAEC)

SOURCES = {
    0xA504: '''lda $5fe8
and #7
cmp #6
bcc Native
jmp OldCF
Native:
lda #$8b
sta $016c
lda #$95
sta $016d
lda #$fe
jmp Finish
''',
    0xA976: '''lda #$9e
bne CommonD7
lda $01fa
eor #$84
beq OldCF
jmp Roster
nop
''',
    0xA9CB: '''cmp #29
beq Marker
cmp #37
bcc OldCF
jmp C1Low
''',
    0xAAE7: '''lda #$d1
jmp CommonCF
lda #$b6
sta $016c
jmp OldC1High
nop
nop
''',
}
BEFORE = {
    0xA504: 'a901850aa90085068d6a01a9ba8d6c01a9a58d6d01a984205a0160',
    0xA976: 'a99e8d6c01a9ac8d6d01a9d74c5a01',
    0xA9CB: 'c92590e0a9b68d6c01d030',
    0xAAE7: 'a9d18d6c01a9a88d6d01a9cf4c5a01',
}

# These are dependencies of the skipped normal forwarding arm, not leases.
# A future change to one must receive a new interaction proof before mounting.
DEPENDENCIES = (
    (0xA1, 0xBEA2, 94, 'fd72d2ed3d5d35452d3b324208d61741b92aaf27756a172bf8f210251b42f32b'),
    (0xA1, 0xBF99, 103, '36514a7e47d58f27c461544889a6fff3a556c227800f651e1f7692b168e9907d'),
    (0xCF, 0xA000, 8192, 'af67d07f10e5f8f7b61107fe6165fdc4de98374c7a8e5383b2decf3d56ceb235'),
    (0xD7, 0xB020, 224, 'b43be8d28f39186dd7d02a214d8604cf2e0ffaeaaacf10b07954c39061231d81'),
    (0xE0, 0xB639, 13, 'd807466d89de88efa142e48d67bbd6246c8115dd09c73aca598f94c87957728a'),
    (0xE0, 0xB797, 177, 'f8035fd33822189dcaa6edf8780128556e0875321ae2291d84c2a3e810d6496c'),
    (0xFE, 0x958B, 76, 'f141621c89a69dbccf9aaedbe79bfdaa3d1c633290a21015a92388f9532afb6b'),
    (0xFF, 0xE497, 3, '8765a882bbc3f0c73c2ec7c9f4a8d383c42549c54faa21711b557a71ef3f7b74'),
    (0xFE, 0x90E4, 27, '3a58f9e0b83f3c74ca15acb664dd75f6f0411457d66b38496531e20f893b7106'),
)
D9_GUARDS = (
    (0xA912, 'c91b9052c929f04e4ccba9'),
    (0xA94D, '8d6c01a9ac8d6d01a9d74c5a01'),
    (0xA991, '8d6c01a9a88d6d01a9cf4c5a01'),
    (0xA9AF, 'a9e08d6c014c6fbc'),
    (0xAA06, 'a9b08d6d01a9c14c78bc'),
    (0xBC58, '08ad0260c913d004284c9cabc90ff016c922f0334c12a9'),
    (0xBC6F, 'a9b68d6d01a9cfd000284c2cfe'),
)


@lru_cache(maxsize=1)
def program():
    chunks, labels = {}, {}
    for origin, text in SOURCES.items():
        code, symbols = Asm.Pipe.Cold.Lift.assemble(text, FIELDS, origin)
        assert len(code) == len(bytes.fromhex(BEFORE[origin])), (hex(origin), len(code))
        chunks[origin] = code
        labels.update(symbols)
    assert chunks[0xA504][:12] == bytes.fromhex('ade85f2907c90690034cafa9')
    return chunks, labels


def static_extents(raw=None):
    chunks, _ = program()
    rows = tuple((off(BANK, pc), bytes.fromhex(BEFORE[pc]), chunks[pc]) for pc in sorted(chunks))
    assert all(a+len(x) <= b for (a, x, _), (b, y, z) in zip(rows, rows[1:]))
    if raw is not None:
        guard(raw)
    return rows


def guard(raw):
    assert len(raw) == 2097168 and raw[:4] == b'NES\x1a'
    for tag, pc, size, digest in DEPENDENCIES:
        at = off(tag, pc)
        assert H(raw[at:at+size]) == digest, ('WWF side dependency', hex(tag), hex(pc))
    for pc, encoded in D9_GUARDS:
        before = bytes.fromhex(encoded); at = off(BANK, pc)
        assert raw[at:at+len(before)] == before, ('Retained D9 dependency', hex(pc))
    assert raw[off(0xE0, 0xB806):off(0xE0, 0xB809)] == bytes.fromhex('8b95fe')
    assert raw[off(0xFF, 0xFE2C):off(0xFF, 0xFE34)] == bytes.fromhex('8d620168684c6101')


def transform(raw, reverse=False):
    raw = bytes(raw); guard(raw); result = bytearray(raw)
    for at, old, new in static_extents():
        before, after = (new, old) if reverse else (old, new)
        assert raw[at:at+len(before)] == before, ('WWF side exact preimage', hex(at), reverse)
        result[at:at+len(after)] = after
    result = bytes(result)
    assert result[1048592:] == raw[1048592:], 'All private packets/CHR unchanged'
    guard(result)
    return result


def compose(raw):
    assert H(raw) == PARENT
    image = transform(raw)
    assert transform(image, True) == bytes(raw)
    if CANDIDATE is not None:
        assert H(image) == CANDIDATE
    return image


def inverse(image, expected_parent=None):
    raw = transform(image, True)
    assert transform(raw) == bytes(image)
    if expected_parent is not None:
        assert H(raw) == (expected_parent if isinstance(expected_parent, str) else H(expected_parent))
    else:
        assert H(raw) == PARENT
    return raw


def describe(raw):
    image = compose(raw)
    return dict(parent_SHA256=H(raw), candidate_SHA256=H(image), qualified=False,
        owned_bytes=sum(len(old) for at, old, new in static_extents()),
        orphan_Draw_bytes=27, portrait_retired_bytes=11, box_retired_bytes=10,
        new_RAM_bytes=0, ROM_files=0, CHR_private_packets_unchanged=True,
        fast_scope='raw29 after original D9 ownership gates; (5FE8&7)<6; 01FA!=84',
        old_marker84_C1_route='All marker84 values take original CF/D7 path; its exact original shadow-C test remains unchanged.',
        transport='Same fixed958B leaf via existing nakedSFC FE2C; only original CF frame omitted.',
        funder_costs='Portrait native emitter +3cycles; foreignBox emitter +3cycles. Other renderer paths unchanged.',
        pending=['Independent complete Draw/funder ingress and readers',
                 'Exact whole callback/flags/SMC/stack and caller domains',
                 'Whole Main and changed-cut IRQ/NMI continuations',
                 'Root private native/Downloads qualification'])
