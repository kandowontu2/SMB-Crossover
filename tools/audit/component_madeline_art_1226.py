"""Pure in-memory Celeste small-art repack and authentic Madeline data.

Stage 1 changes four existing data records only. It does not install Madeline,
write a ROM, assemble code, run an emulator, or allocate the retired storage.
The old big records and CHR740/741 remain literal for root's later scoped
composition. ``plan`` returns reversible records plus a JSON-safe receipt;
``build`` additionally applies those records to an in-memory image.

The retirement contract is initialized normal producers, with animation
control 0..2, and their selector-before-draw/cached-draw ordering. Synthetic
Select11/24, arbitrary tuples and old savestates are deliberately excluded.
"""
from hashlib import sha256
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]
PIN = 'e27b1ed23e2a059a0908c4555956f0c675deb3a89d1094d5154c8065c9718f65'
DONOR_PIN = '260de00077cd630214483dcace09d07038192b9a513d707fdada44af3186ee14'
DONOR_PAGE_PIN = '04424c15dfced7e82c26e1125fc89221ba299e358983356ae6ea6776e3364bd0'
H = lambda data: sha256(data).hexdigest()
CHR = 1048592
ART_BANK = 98
ART_START, ART_END = 0xbaa2, 0xbdd8
RLO, RHI, LLO, LHI, BANKS = 0xbbfc, 0xbc16, 0xbd8a, 0xbda4, 0xbdbe
SELECT, GRAPHICS, DRAW = 0xb9d5, 0xb913, 0xba18
HOST_BANK = 81
HOST_GRAPHICS, HOST_DRAW, HOST_PORTRAIT = 0xbcd7, 0xbcfe, 0xbebd
NORMAL_INPUTS = (*range(11), 22, 23, 25)
NORMAL_POSES = tuple(range(12, 24))
SMALL_MAP = bytes((12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 23, 11,
                   12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 23))
RETIRED_RECORDS = (
    ('CmArt0R..CmArt11R', 0xbaa2, 0xbb6e),
    ('CmArt24R..CmArt25R', 0xbbda, 0xbbfc),
    ('CmArt0L..CmArt11L', 0xbc30, 0xbcfc),
    ('CmArt24L..CmArt25L', 0xbd68, 0xbd8a),
)
MADELINE_FRAMES = (
    ('idle', 0x20, (0x00, 0x02)),
    ('walk1', 0x24, (0x04, 0x06)),
    ('walk2', 0x28, (0x08, 0x0a)),
    ('walk3', 0x2c, (0x0c, 0x0e)),
    ('walk4', 0x30, (0x10, 0x12)),
    ('rise', 0x34, (0x14, 0x16)),
    ('fall', 0x38, (0x18, 0x1a)),
    ('wall', 0x40, (0x20, 0x22)),
    ('dash', 0x44, (0x24, 0x26)),
    ('skid', 0x48, (0x28, 0x2a)),
)

# The first JSR and public Select entry retain their original addresses.
# X doubles as the temporary state classifier; every path establishes the
# same selector before Select. Y is never used. INC replaces the original
# LDA/CLC/ADC/STA animation increment, with the same byte wrap and bounds.
COMPACT_GRAPHICS = '''
 jsr $b018
 lda $0571
 sta $075a
 lda $0f
 cmp #11
 bne Live
 ldx #22
 bne Exit
Live:
 ldx #10
 lda $0717
 bne Still
 ldx $5c02
 beq Ground
 cpx #3
 beq Climb
 lda $5c05
 bne Skid
 dex
 beq Jump
 dex
 beq Current
 ldx #0
Ground:
 lda $46
 ora $055a
 beq Stand
 lda $0702
 cmp #9
 bcc WalkCount
 lda $45
 and $053e
 beq Skid
WalkCount:
 lda #3
Animated:
 sta $5c1f
 lda $077e
 bne Check
 lda $070f
 sta $077e
 inc $0710
Check:
 lda $0710
 cmp $5c1f
 bcc Current
 lda #0
 sta $0710
Current:
 txa
 clc
 adc $0710
 tax
Exit:
 jmp $b9d5
Jump:
 ldx #4
 lda $0706
 beq Still
 inx
 lda $5c0e
 ora $0710
 bne WalkCount
 lda $0558
 bmi WalkCount
 bpl Current
Climb:
 ldx #8
 lda $8e
 beq Still
 lda #2
 bne Animated
Skid:
 ldx #3
 bne Still
Stand:
 ldx #25
Still:
 lda #0
 sta $0710
 beq Exit
'''


def prg(bank, pc):
    return 16 + bank * 8192 + (pc & 8191)


def chr_at(page, offset=0):
    assert 0 <= page < 1024 and 0 <= offset < 1024
    return CHR + page * 1024 + offset


def at(raw, bank, pc, size):
    start = prg(bank, pc)
    return bytes(raw[start:start + size])


def apply(raw, records, inverse=False):
    """Exact preimage application, including disjointness and image length."""
    image = bytearray(raw)
    occupied = set()
    for row in records:
        before, after = row['before'], row['after']
        if inverse:
            before, after = after, before
        start = row['offset']
        assert len(before) == len(after) and 0 <= start <= len(image) - len(before)
        addresses = set(range(start, start + len(before)))
        assert not occupied.intersection(addresses), 'Overlapping component records'
        occupied.update(addresses)
        assert image[start:start + len(before)] == before, (row['role'], hex(start))
        image[start:start + len(before)] = after
    assert len(image) == len(raw)
    return bytes(image)


def _farcall_leads(raw, bank, target):
    """All exact ordinary immediate-target FarCall leads in current PRG.

    This is a byte-lead census, subsequently bound to the three actual host
    source clauses. It is not a disassembler or arbitrary computed tuple proof.
    """
    needle = bytes((0xa9, target & 255, 0x8d, 0x6c, 1,
                    0xa9, target >> 8, 0x8d, 0x6d, 1, 0xa9, bank | 128))
    rows = []
    start = 16
    while True:
        start = raw.find(needle, start, CHR)
        if start < 0:
            break
        tail = raw[start + len(needle):start + len(needle) + 3]
        assert tail in (bytes.fromhex('205a01'), bytes.fromhex('4c5a01'))
        source_bank, offset = divmod(start - 16, 8192)
        rows.append(dict(bank=source_bank, bank_offset=offset,
                         file_offset=start, target_PC=target,
                         tail=tail.hex()))
        start += 1
    return rows


def caller_closure(raw, source_root=ROOT):
    """Bind current selectors, host order, cached draw, and source premises."""
    assert H(raw) == PIN and len(raw) == CHR + 1024 * 1024
    expected = {
        GRAPHICS: [(81, 0x1cdd)],
        SELECT: [(81, 0x1ed0)],
        DRAW: [(81, 0x1cef), (81, 0x1d01), (81, 0x1ee2)],
    }
    calls = {}
    for target, wanted in expected.items():
        rows = _farcall_leads(raw, ART_BANK, target)
        assert [(r['bank'], r['bank_offset']) for r in rows] == wanted
        calls[hex(target)] = rows
    graphics = at(raw, HOST_BANK, HOST_GRAPHICS, HOST_DRAW - HOST_GRAPHICS)
    assert graphics == bytes.fromhex(
        '209abb8d6a01a9138d6c01a9b98d6d01a9e2205a01'
        '8d6a01a9188d6c01a9ba8d6d01a9e24c5a01')
    cached = at(raw, HOST_BANK, HOST_DRAW, 18)
    assert cached == bytes.fromhex('8d6a01a9188d6c01a9ba8d6d01a9e24c5a01')
    assert not _farcall_leads(raw, HOST_BANK, HOST_DRAW)
    assert at(raw, HOST_BANK, 0xbec8, 8) == bytes.fromhex('209abba2178d6a01')
    assert at(raw, HOST_BANK, 0xbedc, 39) == bytes.fromhex(
        '205a018d6a01a9188d6c01a9ba8d6d01a9e2205a01'
        '8d6a01a97c8d6c01a9b08d6d01a99a205a01')
    # Select must pass through the mapper; its only explicit same-bank
    # incoming JMPs are death and the common animated selection continuation.
    owner = at(raw, ART_BANK, 0xa000, 8192)
    assert owner[SELECT - 0xa000:SELECT - 0xa000 + 6] == bytes.fromhex('20d8bdbdbebd')
    jumps = [0xa000 + i for i in range(8190)
             if owner[i:i + 3] == bytes.fromhex('4cd5b9')]
    assert jumps == [0xb926, 0xb9c8]
    assert at(raw, ART_BANK, 0xbdd8, 34) == bytes.fromhex('bde0bdaa8e1d5c60') + SMALL_MAP
    assert at(raw, ART_BANK, DRAW, 56) == bytes.fromhex(
        'ad1e5c1869e48d1f5ca000b94701cd1f5cd007b9e073c982f010'
        'ad1f5c994701a98299e073a9018d4601ee1f5cc8c001d0d94cfabdeaeaea')
    # These source clauses state what the bound instructions implement. Their
    # complete hashes are recorded, without pretending the source is a full
    # independently reassembled reproduction of the current cartridge.
    clauses = {
        'src/celeste_mario_host.s': (
            '.proc CmHostGraphics\n jsr CmHostEnsure\n farcall CmGraphics\n farcall CmDraw,jmp',
            '.proc CmHostDraw\n farcall CmDraw,jmp',
            'ldx #23\n farcall CmGraphics::Select\n farcall CmDraw\n farcall HpPrepareNativePointers',
        ),
        'src/celeste_mario_render_small_host.inc': (
            'Select:\n jsr CmSmallPoseSelect\n lda CmArtBanks,x',
            'Fall:\n ldx #0\n jmp CurrentFrame',
            'cmp CmTemp\n bcc CurrentFrame',
            'cpy #1',
        ),
        'src/celeste_mario_core_small_host.inc': (
            'sta PlayerAnimCtrl\n sta PlayerAnimTimer\n sta PlayerAnimTimerSet',
        ),
        'src/samus.s': ('lda #.bank(CmArtStart)|MMC5_PRG_ROM',),
        'src/megaman_weapons.s': ('lda #.bank(CmArtStart)|MMC5_PRG_ROM',),
    }
    source = {}
    named_cached = []
    for name, required in clauses.items():
        blob = (Path(source_root) / name).read_bytes()
        text = blob.decode('utf-8').replace('\r\n', '\n')
        assert all(piece in text for piece in required), name
        source[name] = dict(SHA256=H(blob), required_clauses=list(required))
        named_cached += [(name, line.strip()) for line in text.splitlines()
                         if 'CmHostDraw' in line]
    assert named_cached == [('src/celeste_mario_host.s', '.proc CmHostDraw')]
    return dict(
        immediate_FarCall_leads=calls, host_graphics_PC=HOST_GRAPHICS,
        host_portrait_PC=HOST_PORTRAIT, standalone_cached_draw_PC=HOST_DRAW,
        standalone_cached_draw_immediate_callers=[],
        bound_order='CmHostGraphics Ensure -> Graphics/Select -> Draw; portrait Ensure -> Select23 -> Draw -> pointer snapshot -> record consumer.',
        cached_draw_scope='No ordinary immediate FarCall caller of CmHostDraw in exact E27B; existing cached draw may only reuse a preceding normal selected pose. No source declaration is a new caller grant.',
        normal_selector_inputs=list(NORMAL_INPUTS), mapped_poses=list(NORMAL_POSES),
        explicit_same_bank_Select_JMPs=jumps, source_bindings=source,
        animation_invariant='CmEnsure clears PlayerAnimCtrl; Still writes0; Animated bounds to2 or3; Fall/current swim retain the preceding initialized0..2 value. Native size-change paths must remain bypassed for this always-small owner.',
        normal_producer_source_review=True, complete_computed_transport_closure=False,
        remaining=['Root qualification of all actual Main/menu/lives/BGM cached-draw and native size-change bypass continuations.',
                   'Normal lifecycle induction for PlayerAnimCtrl0..2; arbitrary Select11/24 and old savestates are excluded.',
                   'IRQ/NMI/cold/warm/scene transitions, hardware PPU reads and final rendered pixels remain root-owned native gates.'])


def _pose(raw, index, face):
    low, high = (RLO, RHI) if face == 'R' else (LLO, LHI)
    pointer = at(raw, ART_BANK, low + index, 1)[0] + 256 * at(raw, ART_BANK, high + index, 1)[0]
    pc = pointer - 0x2000
    assert ART_START <= pc < ART_END
    size = at(raw, ART_BANK, pc, 1)[0]
    assert size in (8, 16)
    record = at(raw, ART_BANK, pc, size + 1)
    page = 740 + at(raw, ART_BANK, BANKS + index, 1)[0]
    return page, pc, record


def _pixels(raw, page, record):
    """Immutable source pixel classes, including geometry and horizontal flip."""
    result = {}
    for i in range(1, len(record), 4):
        tile, attr, dy, dx = record[i:i + 4]
        assert tile % 2 == 0 and tile + 1 < 64 and attr in (0, 64)
        for y in range(16):
            address = chr_at(page, (tile + y // 8) * 16 + y % 8)
            plane0, plane1 = raw[address], raw[address + 8]
            for x in range(8):
                value = ((plane0 >> (7 - x)) & 1) | (((plane1 >> (7 - x)) & 1) << 1)
                coordinate = (dx + (7 - x if attr & 64 else x), dy + y)
                assert coordinate not in result
                result[coordinate] = value
    return result


def retirement(raw):
    """Exact existing-owner preimages; these rows are not allocation grants."""
    spans = []
    for name, begin, end in RETIRED_RECORDS:
        blob = at(raw, ART_BANK, begin, end - begin)
        spans.append(dict(role=name, physical_PRG=ART_BANK,
                          A_half_open=[begin, end], C_alias_half_open=[begin + 0x2000, end + 0x2000],
                          offset=prg(ART_BANK, begin), bytes=len(blob), SHA256=H(blob)))
    assert sum(row['bytes'] for row in spans) == 476
    pages = [dict(page=page, offset=chr_at(page), bytes=1024,
                  SHA256=H(raw[chr_at(page):chr_at(page) + 1024])) for page in (740, 741)]
    return dict(allocation_granted=False, installed=False, owner='Existing Celeste art only',
                condition='After exact normal producer, reader and cached-draw qualification of Stage1.',
                CHR_pages=pages, metadata_spans=spans, metadata_bytes=476,
                original_big_records_retained_literal=True,
                arbitrary_Select11_24_compatibility_retained_in_Stage1=True,
                arbitrary_Select11_24_excluded_from_later_retirement=True)


def plan(raw, *, source_root=ROOT):
    """Return four exact Stage1 records and its source-only receipt."""
    raw = bytes(raw)
    closure = caller_closure(raw, source_root)
    original = {}
    used = set()
    for index in NORMAL_POSES:
        for face in ('R', 'L'):
            page, pc, record = _pose(raw, index, face)
            assert len(record) == 9 and page == (741 if index == 23 else 742)
            original[index, face] = (page, pc, record)
            if index != 23:
                used.update(record[1::4])
    assert used == set(range(0, 28, 2)) | set(range(32, 44, 2))
    assert not used.intersection(range(44, 48))
    source = raw[chr_at(741, 0x300):chr_at(741, 0x340)]
    assert H(source) == '33e49315ee9af5e30f1920a466ed2832e1ba573fedc750e8fd2f28aff472a38a'
    start = chr_at(742, 0x2c0)
    records = [dict(offset=start, before=raw[start:start + 64], after=source,
                    role='Exact existing Celeste small stand cells741:48..51 ->742:44..47')]
    for face in ('R', 'L'):
        _, pc, before = original[23, face]
        assert before[1::4] == bytes((48, 50))
        after = bytearray(before)
        after[1], after[5] = 44, 46
        records.append(dict(offset=prg(ART_BANK, pc), before=before, after=bytes(after),
                            role='Retile existing Celeste small stand23' + face))
    start = prg(ART_BANK, BANKS + 23)
    assert raw[start:start + 1] == b'\x01'
    records.append(dict(offset=start, before=b'\x01', after=b'\x02',
                        role='Existing Celeste small stand23 uses consolidated742'))
    image = apply(raw, records)
    assert apply(image, records, True) == raw
    pixels = 0
    for index in NORMAL_POSES:
        for face in ('R', 'L'):
            page, _, before = original[index, face]
            revised_page, _, after = _pose(image, index, face)
            assert revised_page == 742
            assert _pixels(raw, page, before) == _pixels(image, revised_page, after)
            if index != 23:
                assert before == after
            else:
                assert all(before[i] == after[i] for i in range(9) if i not in (1, 5))
            pixels += 1
    for low, high in ((RLO, RHI + 26), (LLO, LHI + 26)):
        assert at(raw, ART_BANK, low, high - low) == at(image, ART_BANK, low, high - low)
    for _, low, high in RETIRED_RECORDS:
        assert at(raw, ART_BANK, low, high - low) == at(image, ART_BANK, low, high - low)
    assert image[chr_at(740):chr_at(742)] == raw[chr_at(740):chr_at(742)]
    changed = [i for row in records for i in range(row['offset'], row['offset'] + len(row['before']))
               if raw[i] != image[i]]
    receipt = dict(
        parent_SHA256=H(raw), candidate_SHA256=H(image), source_only=True,
        installed=False, allocation_granted=False, public_PCs_unchanged=True,
        opcode_bytes_literal=True, pointer_tables_literal=True,
        all_other_bytes_literal=True, reversible=True,
        exact_source_pixel_class_pairs=pixels, both_faces_all12_normal_poses=True,
        actual_body_pages_after=[742], unused_destination_tile_starts=[44, 46],
        copy_source_SHA256=H(source), changed_bytes=len(changed),
        records=[dict(offset=row['offset'], bytes=len(row['before']), role=row['role'],
                      before_SHA256=H(row['before']), after_SHA256=H(row['after'])) for row in records],
        caller_closure=closure, retirement=retirement(raw),
        scope='Data-only source bitmap equivalence and current immediate/source caller binding. No source CPU execution, native rendering, allocation or installation qualification.')
    return records, receipt


def build(raw, *, source_root=ROOT):
    records, receipt = plan(raw, source_root=source_root)
    image = apply(raw, records)
    assert H(image) == receipt['candidate_SHA256']
    return image, dict(receipt, records=records)


def _small_record(pair, face):
    left, right = pair
    if face == 'R':
        return bytes((8, left, 0, 16, 0, right, 0, 16, 8))
    assert face == 'L'
    return bytes((8, left, 64, 16, 8, right, 64, 16, 0))


def madeline_data(donor, *, placements=None):
    """Extract authentic page/palette/ten poses; optional exact-cell reindex.

    ``placements`` maps native names to two even 8x16 tile starts. The caller
    may choose pairs from existing small records after the repack. Shared
    destination cells must be byte-identical; conflicting requests fail.
    Every source read is from the immutable original page. No animation state
    assignment, new palette, sprite editing or cartridge placement is implied.
    """
    donor = bytes(donor)
    assert len(donor) == 655376 and H(donor) == DONOR_PIN
    assert donor[:4] == b'NES\x1a' and donor[4] == 32 and donor[5] == 16
    base = 16 + donor[4] * 16384
    start = base + 123 * 1024
    page = donor[start:start + 1024]
    assert H(page) == DONOR_PAGE_PIN
    assert donor[0x29b27:0x29b2e] == bytes.fromhex('7d7a7b7b7c7f77')
    assert donor[0x29c89:0x29c93] == bytes(frame[1] for frame in MADELINE_FRAMES)
    palette = donor[0x7f848:0x7f84b]
    assert palette == bytes((0x16, 0x37, 0x21))
    known = {name: pair for name, _, pair in MADELINE_FRAMES}
    placements = {} if placements is None else dict(placements)
    assert set(placements).issubset(known)
    output = bytearray(page)
    writes = {}
    records, rows = {}, []
    for name, offset, source_pair in MADELINE_FRAMES:
        assert donor[0x29c1f + offset:0x29c1f + offset + 4] == bytes((255, 255, *source_pair))
        target_pair = tuple(placements.get(name, source_pair))
        assert len(target_pair) == 2 and all(isinstance(t, int) and 0 <= t <= 62 and t % 2 == 0 for t in target_pair)
        for source_tile, target_tile in zip(source_pair, target_pair):
            blob = page[source_tile * 16:source_tile * 16 + 32]
            if target_tile in writes:
                assert writes[target_tile] == blob, ('Conflicting exact native cells', name, target_tile)
            writes[target_tile] = blob
            output[target_tile * 16:target_tile * 16 + 32] = blob
        records[name] = {face: _small_record(target_pair, face) for face in ('R', 'L')}
        rows.append(dict(name=name, native_table_offset=offset,
                         source_tiles=list(source_pair), target_tiles=list(target_pair)))
    # A moved cell may overlap an otherwise retained original pose. Verify
    # every resulting record against its source cells before returning data.
    for name, source_pair in known.items():
        target_pair = tuple(placements.get(name, source_pair))
        for source_tile, target_tile in zip(source_pair, target_pair):
            assert output[target_tile * 16:target_tile * 16 + 32] == page[source_tile * 16:source_tile * 16 + 32]
    return dict(page=bytes(output), records=records, palette=palette,
                receipt=dict(donor_SHA256=H(donor), original_page_SHA256=H(page),
                             page_SHA256=H(output), source_page=123,
                             donor_file_half_open=[start, start + 1024],
                             source_chr_half_open=[123 * 1024, 124 * 1024],
                             frames=rows, palette=list(palette), walk_order=['walk1', 'walk2', 'walk3', 'walk4'],
                             native_walk_timer_reload=6, original_cells_only=True,
                             reindexed=bool(placements), allocation_granted=False, installed=False,
                             missing_native_records=['separate crouch', 'death', 'ladder climb'],
                             scope='Authentic active donor costume, not the excluded COMMENTOUT hair renderer. Existing Celeste physics/state assignment is a separate root component.'))


def assemble_graphics(source=COMPACT_GRAPHICS, origin=GRAPHICS):
    """Three-pass py65 assembler; no subprocess, temporary file or compiler tree."""
    from py65.assembler import Assembler
    from py65.devices.mpu6502 import MPU
    lines = [line.split(';', 1)[0].strip() for line in source.splitlines()]
    symbols = {line[:-1]: origin for line in lines if line.endswith(':')}
    compiler = Assembler(MPU(memory=[0] * 65536))
    for iteration in range(3):
        image = bytearray()
        for line in lines:
            if not line:
                continue
            if line.endswith(':'):
                symbols[line[:-1]] = origin + len(image)
                continue
            line = re.sub(r'\b[A-Za-z_][A-Za-z_0-9]*\b',
                          lambda m: '$%04x' % symbols[m[0]] if m[0] in symbols else m[0], line)
            line = re.sub(r'#(\d+)\b', lambda m: '#$%02x' % int(m[1]), line)
            if iteration == 2 and line[:3].lower() in ('bcc', 'bcs', 'beq', 'bne', 'bmi', 'bpl'):
                delta = int(line.split('$')[1], 16) - (origin + len(image) + 2)
                assert -128 <= delta <= 127, (line, delta)
            image.extend(compiler.assemble(line, pc=origin + len(image)))
    assert image[:3] == bytes.fromhex('2018b0')
    assert len(image) <= SELECT - GRAPHICS
    return bytes(image), symbols


def pointer_retirement(raw):
    """Scattered unused pointer/bank bytes under the same typed pose closure.

    All five live table envelopes retain their original addresses and all
    entries12..23. The fourteen other entries in each table are conditional
    data funding; this function changes none of them. Unused mapper input
    bytes are listed separately rather than silently increasing the request.
    """
    unused = (*range(12), 24, 25)
    result = []
    for table in (RLO, RHI, LLO, LHI, BANKS):
        for begin, end in ((table, table + 12), (table + 24, table + 26)):
            before = at(raw, ART_BANK, begin, end - begin)
            result.append(dict(A_half_open=[begin, end], offset=prg(ART_BANK, begin),
                               bytes=end - begin, SHA256=H(before)))
    assert sum(row['bytes'] for row in result) == 70
    unused_inputs = [i for i in range(26) if i not in NORMAL_INPUTS]
    mapper = [dict(index=i, PC=0xbde0 + i, offset=prg(ART_BANK, 0xbde0 + i),
                   before=SMALL_MAP[i]) for i in unused_inputs]
    assert len(mapper) == 12
    return dict(allocation_granted=False, unused_pose_indices=list(unused),
                five_table_scattered_spans=result, bytes=70,
                separate_unused_mapper_inputs=mapper, separate_mapper_bytes=12,
                condition='Normal graphics and portrait ingress only; original tables and mapper remain literal until separately composed root grant.')


def compact_graphics_plan(raw):
    """Return source-only prefix replacement and conditional funding receipt."""
    raw = bytes(raw)
    assert H(raw) == PIN
    code, symbols = assemble_graphics()
    before = at(raw, ART_BANK, GRAPHICS, SELECT - GRAPHICS)
    assert before[:3] == code[:3] == bytes.fromhex('2018b0')
    after = code.ljust(len(before), b'\xea')
    record = dict(offset=prg(ART_BANK, GRAPHICS), before=before, after=after,
                  role='Equivalent Celeste primary selector prefix; public Select fixed')
    receipt = dict(source_only=True, allocation_granted=False, installed=False,
                   entry_PC=GRAPHICS, public_Select_PC=SELECT,
                   original_bytes=len(before), compact_bytes=len(code),
                   conditional_tail_A_half_open=[GRAPHICS + len(code), SELECT],
                   conditional_tail_bytes=len(before) - len(code),
                   original_prefix_SHA256=H(before), compact_source_SHA256=H(COMPACT_GRAPHICS.encode()),
                   compact_code_SHA256=H(code), symbols=symbols,
                   first_CmEnsure_JSR_PC_literal=True, public_Select_and_successor_literal=True,
                   only_scratch_X_reused_before_final_selector=True, Y_never_written=True,
                   A_N_Z_C_at_Select_dead='Select immediately loads map/index and bank; facing CMP overwritesC before it is read, then finalCLC initializes published CHR arithmetic. Original return I/D/V and downstream normal output remain obligations.',
                   animation_semantics='INC animation control has exactly the original modulo256 increment, followed by the same extent comparison/reset. Timer reload, CmTemp upper extent and nonanimated cached values remain exact.',
                   pointer_data=pointer_retirement(raw),
                   remaining=['Source CPU equivalence and real CmEnsure caller composition.',
                              'Native input cadence/IRQ/NMI/stack/scene and hardware-rendering qualification.'])
    return [record], receipt


def qualify_graphics(raw, *, sweep_bytes=True):
    """Finite prefix equivalence in memory, with the shared Ensure call stubbed.

    Both CPUs execute the same genuine initial JSR/RTS stack transport. Input
    fields describe the shared CmEnsure return boundary. No cold constructor
    equivalence or native run is claimed. This factored decision coverage is
    not advertised as the Cartesian product of arbitrary corrupted RAM.
    """
    from py65.devices.mpu6502 import MPU

    class NesCPU(MPU):
        def opADC(self, operand):
            decimal = self.p & self.DECIMAL
            self.p &= ~self.DECIMAL
            super().opADC(operand)
            self.p = (self.p & ~self.DECIMAL) | decimal

    class Memory(list):
        def __init__(self):
            super().__init__([0] * 65536)
            self.writes = []

        def __setitem__(self, address, value):
            if isinstance(address, int):
                self.writes.append((address, value))
            super().__setitem__(address, value)

    records, receipt = compact_graphics_plan(raw)
    compact = apply(raw, records)
    memories = [Memory(), Memory()]
    for memory, image in zip(memories, (raw, compact)):
        memory[0xa000:0xc000] = image[prg(ART_BANK, 0xa000):prg(ART_BANK, 0xa000) + 8192]
        memory[0xb018] = 0x60
    fields = dict(engine=0x0f, crouch=0x717, state=0x5c02, wall=0x5c05,
                  speed=0x46, keys=0x55a, absolute=0x702, moving=0x45,
                  facing=0x53e, yspeed=0x8e, water=0x706, jump_time=0x5c0e,
                  ctrl=0x710, timer=0x77e, timer_set=0x70f)
    ordinary = dict(engine=8, crouch=0, state=0, wall=0, speed=0, keys=0,
                    absolute=0, moving=1, facing=1, yspeed=0, water=0,
                    jump_time=0, ctrl=0, timer=1, timer_set=6)
    profiles = [dict(ordinary, **changes) for changes in (
        {}, dict(engine=11), dict(crouch=1), dict(state=1, wall=1),
        dict(state=2, ctrl=2), dict(state=1), dict(state=3),
        dict(state=3, yspeed=1, ctrl=2), dict(state=1, water=1),
        dict(state=1, water=1, jump_time=1), dict(speed=1, absolute=8),
        dict(speed=1, absolute=9), dict(speed=1, absolute=9, moving=2),
        dict(state=6, speed=1, absolute=9),
    )]
    writable = {0x75a, 0x5c1f, 0x77e, 0x710}
    cases = 0
    maximum_steps = [0, 0]
    cycles = []
    entry_ensure_calls = [0, 0]
    def case(values, serial):
        nonlocal cases
        results = []
        for number, memory in enumerate(memories):
            for name, address in fields.items():
                memory[address] = values[name]
            memory[0x571] = (serial * 37) & 255
            memory[0x75a] = 199
            memory[0x558] = values.get('ab', 0)
            memory[0x5c1f] = (serial * 19 + 7) & 255
            memory.writes = []
            cpu = NesCPU(memory=memory, pc=GRAPHICS)
            cpu.a, cpu.x, cpu.y = 117, 193, (serial * 13) & 255
            cpu.p, cpu.sp = (serial & 0xcf) | 0x20, 0xe0 + serial % 16
            initial_sp = cpu.sp
            for steps in range(180):
                if cpu.pc == SELECT:
                    break
                if cpu.pc == 0xb018:
                    entry_ensure_calls[number] += 1
                cpu.step()
            else:
                raise AssertionError(('Prefix instruction bound', values, hex(cpu.pc)))
            assert cpu.sp == initial_sp
            assert all(address in writable or 0x100 <= address < 0x200 for address, _ in memory.writes)
            maximum_steps[number] = max(maximum_steps[number], steps)
            result = (cpu.x, cpu.y, cpu.sp, cpu.p & 0x4c,
                      tuple(memory[address] for address in sorted(writable)),
                      tuple((address, value) for address, value in memory.writes if 0x100 <= address < 0x200))
            results.append((result, cpu.processorCycles))
        assert results[0][0] == results[1][0], ('Prefix equivalence', values, results)
        cycles.append(results[1][1] - results[0][1])
        cases += 1
    for profile in profiles:
        case(profile, cases)
        if sweep_bytes:
            for field in (*fields, 'ab'):
                for value in range(256):
                    case(dict(profile, **{field: value}), cases)
    # Cross animation-state bounds, both timer branches and timer reload bytes.
    for profile in (profiles[7], profiles[9], profiles[10]):
        for ctrl in range(256):
            for timer in (0, 1, 255):
                for timer_set in (0, 1, 6, 255):
                    case(dict(profile, ctrl=ctrl, timer=timer, timer_set=timer_set), cases)
    assert entry_ensure_calls == [cases, cases]
    receipt.update(prefix_equivalence_passed=True, source_CPU_cases=cases,
                   common_first_JSR_RTS_calls=entry_ensure_calls, maximum_instructions=maximum_steps,
                   cycle_delta_range=[min(cycles), max(cycles)],
                   X_Y_SP_I_D_V_animation_scroll_CmTemp_and_JSR_stack_exact=True,
                   all15_input_byte_axes_plus_AB_swept_per14_flow_profiles=sweep_bytes,
                   animation_cross_product_cases=3 * 256 * 3 * 4,
                   cold_CmEnsure_stubbed=True, native_run=False,
                   remaining=['Real unchanged CmEnsure cold/warm return composition and root native interrupt/cadence gates.'])
    return receipt
