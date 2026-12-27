"""Pure source-only proposal: compress the owned45-name table and add Madeline.

The original foreground A99 Huffman decoder/tree is reused literally. The
generic NamePage entry remains raw and byte-identical. Only NameIndex chooses
packed records. A bank5-only BGM gateway retains all other remote/plain names.
No file writer, installer, assembler subprocess or native runner is provided.
"""
from hashlib import sha256
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
PIN = 'e27b1ed23e2a059a0908c4555956f0c675deb3a89d1094d5154c8065c9718f65'
H = lambda data: sha256(data).hexdigest()
CHR = 1048592
FIRST, END = 0xb840, 0xbb10
NAME_INDEX, NAME_PAGE = 0xb7f9, 0xb803
NAME_LO, NAME_HIGH = 0xa676, 0xa6c1
TREE, PACKED, RAW_COPY = 0xad3e, 0xb690, 0xa444
GATEWAY = 0xa4cd
NEW_NAME = bytes(0x24 if c == ' ' else ord(c) - 55 for c in '    MADELINE    ')


def off(bank, pc):
    return 16 + bank * 8192 + (pc & 8191)


def span(raw, bank, pc, size):
    start = off(bank, pc)
    return bytes(raw[start:start + size])


def apply(raw, records, inverse=False):
    image = bytearray(raw)
    used = set()
    for row in records:
        before, after = row['before'], row['after']
        if inverse:
            before, after = after, before
        start = row['offset']
        assert len(before) == len(after)
        addresses = set(range(start, start + len(before)))
        assert not addresses.intersection(used)
        used.update(addresses)
        assert image[start:start + len(before)] == before, row['role']
        image[start:start + len(before)] = after
    assert len(image) == len(raw)
    return bytes(image)


def assemble(source, origin, imports=None):
    from py65.assembler import Assembler
    from py65.devices.mpu6502 import MPU
    lines = [line.split(';', 1)[0].strip() for line in source.splitlines()]
    symbols = {line[:-1]: origin for line in lines if line.endswith(':')}
    symbols.update(imports or {})
    compiler = Assembler(MPU(memory=[0] * 65536))
    for iteration in range(3):
        data = bytearray()
        for line in lines:
            if not line:
                continue
            if line.endswith(':'):
                symbols[line[:-1]] = origin + len(data)
                continue
            line = re.sub(r'\b[A-Za-z_][A-Za-z_0-9]*\b',
                          lambda m: '$%04x' % symbols[m[0]] if m[0] in symbols else m[0], line)
            line = re.sub(r'#(\d+)\b', lambda m: '#$%02x' % int(m[1]), line)
            if iteration == 2 and line[:3] in ('bcc', 'bcs', 'beq', 'bne', 'bmi', 'bpl'):
                delta = int(line.split('$')[1], 16) - (origin + len(data) + 2)
                assert -128 <= delta <= 127, (line, delta)
            data.extend(compiler.assemble(line, pc=origin + len(data)))
    return bytes(data), symbols


def codes(raw):
    tree = span(raw, 99, TREE, 54)
    result = {}
    def visit(node, bits=0, depth=0):
        assert depth < 28 and node < 54 and node % 2 == 0
        for bit in (0, 1):
            child = tree[node + bit]
            value = bits | bit << depth
            if child & 128:
                assert child & 127 not in result
                result[child & 127] = value, depth + 1
            else:
                visit(child, value, depth + 1)
    visit(0)
    assert len(result) == 28
    return result


def encode(text, mapping):
    text = bytes(text).rstrip(b'\x24')
    assert 0 < len(text) <= 16
    bits = length = 0
    for glyph in text:
        value, width = mapping[glyph]
        bits |= value << length
        length += width
    return bytes(((len(text) << 3) | (bits & 7),)) + (bits >> 3).to_bytes((max(0, length - 3) + 7) // 8, 'little')


def decode(encoded, tree, width=16):
    first = encoded[0]
    count, byte, available, cursor = first >> 3, first & 7, 3, 1
    assert 0 < count <= width
    output = []
    for _ in range(count):
        node = 0
        for _depth in range(28):
            if not available:
                byte, cursor, available = encoded[cursor], cursor + 1, 8
            child = tree[node + (byte & 1)]
            byte >>= 1
            available -= 1
            if child & 128:
                output.append(child & 127)
                break
            node = child
        else:
            raise AssertionError('Huffman depth')
    return bytes(output).ljust(width, b'\x24')


def reader_closure(raw):
    assert H(raw) == PIN
    assert span(raw, 81, NAME_INDEX, 10) == bytes.fromhex('48a9408505a9b8850668')
    assert span(raw, 81, NAME_PAGE, 61) == bytes.fromhex(
        'c9109007e60638e910b0f50a0a0a0aa8aeae04a9239daf04a9289db004'
        'a9109db1048503b1059db204e8c8c603d0f58a186903aa8eae04a9009daf0460')
    assert span(raw, 81, 0xbfc1, 5) == bytes.fromhex('a92c4cf9b7')
    assert span(raw, 99, 0xac02, 3) == bytes.fromhex('2044a4')
    assert span(raw, 99, 0xa3c0, 3) == bytes.fromhex('4cccab')
    assert span(raw, 99, 0xa3d8, 6) == bytes.fromhex('aec9734caaa3')
    assert span(raw, 99, 0xa3aa, 8) == bytes.fromhex('bd76a68503bdc1a6')
    assert span(raw, 99, 0xa381, 10) == bytes.fromhex('e8e04b9002a200bc3fab')
    assert set(span(raw, 99, 0xab3f, 75)) == set(range(75))
    assert span(raw, 99, 0xabf1, 3) == bytes.fromhex('b994ab')
    assert span(raw, 99, 0xac88, 3) == bytes.fromhex('bd94ab')
    tags = span(raw, 99, 0xab94, 8)
    assert tags == span(raw, 99, GATEWAY, 8) == bytes.fromhex('e38cc2cccfd1d5e1')
    assert span(raw, 99, GATEWAY + 8, 3) == b'\xea' * 3
    glyph = span(raw, 99, 0xa49d, 48)
    assert glyph == bytes.fromhex(
        '8a48a200a506d010a000b1038507e603d002e604a90885064607c6069001e8'
        'bd3ead3004aa4ca1a4297fa868aa981860')
    assert 0xa49d + len(glyph) == GATEWAY and glyph[-1] == 0x60
    assert span(raw, 99, 0xb6c1, 3) == bytes.fromhex('209da4')
    assert span(raw, 99, 0xb6d2, 3) == bytes.fromhex('4c9aa4')
    assert span(raw, 99, 0xa49a, 3) == bytes.fromhex('4c35ad')
    assert span(raw, 99, 0xad35, 9) == bytes.fromhex('6885086885064c63a4')
    source_clauses = {
        'tools/audit/component_bgm_remote_names_1214.py': (
            "def data(self,put):put('RemoteBanks',bytes(b|128 for b in self.tags))",
            ' lda RemoteBanks,y\n sta $7da1',
            "image[off(99,0xa4cd):off(99,0xa4cd)+8]=bytes(b|128 for b in self.tags)",
            "return Prior.Old.chunk(raw,0xa4cd,8)",
        ),
        'tools/audit/component_bgm_navigation_1214.py': (
            'if custom is not None:custom.data(put)',
            '|addresses).items()',
        ),
        'tools/audit/component_bgm_ui_huffman_1214.py': (
            ' lda ${TREE:04x},x',
            'PackedLeaf:\n and #$7f\n tay\n pla\n tax\n tya\n clc\n rts',
        ),
    }
    source_bindings = {}
    for path, required in source_clauses.items():
        blob = (ROOT / path).read_bytes()
        text = blob.decode('utf-8').replace('\r\n', '\n')
        assert all(clause in text for clause in required), path
        source_bindings[path] = dict(SHA256=H(blob), checked_clauses=list(required))
    # The current source-relocated bank table is AB94. The older A4CD copy
    # has no absolute/indexed reader in its owning A99 instructions. Preserve
    # raw byte leads from other banks as non-owner numeric aliases.
    owner = span(raw, 99, 0xa000, 8192)
    reads = [0xa000 + i for i in range(8190)
             if owner[i] in (0xad, 0xbd, 0xb9, 0xae, 0xbe, 0xac, 0xbc)
             and owner[i + 1:i + 3] == GATEWAY.to_bytes(2, 'little')]
    assert not reads
    # Close the actual indirect text readers too. Cue descriptors have13
    # source profiles; their current heads are A782, not the retired B511
    # operand location. Each packed label ends at its real Huffman bit bound.
    profiles = span(raw, 99, 0xa70c, 38)
    groups = 1 + max((profiles[i // 2] >> (4 * (i & 1))) & 15 for i in range(75))
    assert groups == 13 and span(raw, 99, 0xb50d, 3) == bytes.fromhex('bd82a7')
    tree = span(raw, 99, TREE, 54)
    packed_roots = {0xab2c, 0xab35}
    for profile in range(groups):
        total, common, cl, ch, sl, sh = [span(raw, 99, 0xa782 + column * groups + profile, 1)[0] for column in range(6)]
        for pointer, count in ((cl | ch << 8, common), (sl | sh << 8, total - common)):
            for i in range(count):
                kind, _, low = span(raw, 99, pointer + 3 * i, 3)
                packed_roots.add(low | (0xa0 | kind >> 4) << 8)
    packed_roots.update(low | high << 8 for low, high in zip(span(raw, 99, 0xa7de, 14), span(raw, 99, 0xa7ec, 14)))
    names = span(raw, 81, FIRST, END - FIRST)
    assert len(names) == 45 * 16 and all(g in codes(raw) for g in names)
    lo, high = span(raw, 99, NAME_LO, 75), span(raw, 99, NAME_HIGH, 75)
    borrowed = []
    other = []
    for row, (low, encoded) in enumerate(zip(lo, high)):
        if encoded >> 5 == 0:
            packed_roots.add(0xa000 | low | encoded << 8)
        if encoded >> 5 != 5:
            continue
        pointer = low | (encoded & 31) << 8
        if (FIRST & 8191) <= pointer < (END & 8191):
            assert (pointer - (FIRST & 8191)) % 16 == 0
            borrowed.append(dict(row=row, index=(pointer - (FIRST & 8191)) // 16,
                                 old_bank_offset=pointer))
        else:
            other.append(dict(row=row, old_bank_offset=pointer))
    assert len(borrowed) == 43 and not other
    packed_ranges = []
    for pointer in sorted(packed_roots):
        first = span(raw, 99, pointer, 1)[0]
        remaining, byte, available, cursor = first >> 3, first & 7, 3, pointer + 1
        assert 0 < remaining <= 24
        for _ in range(remaining):
            node = 0
            for _depth in range(28):
                if not available:
                    byte, available = span(raw, 99, cursor, 1)[0], 8
                    cursor += 1
                child = tree[node + (byte & 1)]
                byte >>= 1
                available -= 1
                if child & 128:
                    break
                node = child
            else:
                raise AssertionError('Current label Huffman depth')
        assert not (pointer < GATEWAY + 11 and GATEWAY < cursor)
        packed_ranges.append([pointer, cursor])
    generic = []
    for pc, expected in (
        (0xb07c, '38e9020a0a0a0a18697f8505a9b069008506a9004c03b8'),
        (0xbf87, 'a99e8505a9bf8506a9004c03b8'),
        (0xbfdd, 'ad0a7338e9050a0a0a0a1869d08505a9b069008506a9004c03b8'),
    ):
        clause = bytes.fromhex(expected)
        begin = pc + 3 - len(clause)
        assert span(raw, 81, begin, len(clause)) == clause
        generic.append(dict(tail_JMP_PC=pc, source_clause_PC=begin, source_clause=expected))
    return dict(original_names=45, actual_BGM_borrowed_rows=borrowed,
                generic_NamePage_PC=NAME_PAGE, generic_NamePage_retained_literal=True,
                obsolete_A4CD_bank_copy_absolute_indexed_readers=reads,
                glyph_code_A_half_open=[0xa49d, GATEWAY], glyph_code_SHA256=H(glyph),
                glyph_last_instruction_RTS_PC=0xa4cc,
                actual_glyph_dictionary_read_PC=0xa4bc, dictionary_read_domain=[TREE, TREE + 54],
                decoder_finish_chain=[0xb6d2, 0xa49a, 0xad35, 0xa463],
                source_relocated_bank_table_bindings=source_bindings,
                relocated_bank_table_PC=0xab94,
                bank_table_actual_reader_PCs=[0xabf1, 0xac88],
                hooked_raw_copy_call_PC=0xac02, GroupHero_tail_call_PC=0xa3c0,
                changed_path_reloads_Hero_X_before_name=True,
                initialized_Hero_range=[0, 74], actual_directory_is_permutation_of75=True,
                current_tag5_roots_all_owned_names=True, other_plain_C81_roots_at_hook=[],
                narrowed_gateway_contract='Initialized actual BGM hero-name producers only. All43 old tag5 pointers are rebound to the new packed pool, plus admitted row1. No arbitrary/corrupt tuples, generic A444 calls, or old states.',
                actual_Huffman_label_read_ranges=packed_ranges,
                all_current_packed_text_roots_exclude_obsolete_bank_copy=True,
                generic_NamePage_three_custom_source_callers=generic,
                obsolete_bank_copy_scope='Source-owned tail of the existing64B Huffman reader, after its glyph RTS. Current runtime maps through AB94; legacy Python metadata bank_tags() must use that current table after this proposal.',
                source_producer_paths=['src/new_roster_dispatch.s::NameIndex/NamePage',
                                       'component_bgm_delta_queue_1214.Custom.patch',
                                       'component_bgm_remote_names_1214.Custom.program'],
                actual101_menu_all45_usage_inherited_from_root=True,
                remaining=['Root full source/indirect-reader closure and allocation review of old45-name table and obsolete11B bank copy.',
                           'Native FarCall/data-window/IRQ/NMI and all101 menu/HUD/lives producers after composition.'])


MENU = '''
 tax
 pha
 lda $04
 pha
 lda $07
 pha
 lda $7da1
 pha
 lda #$d1
 sta $7da1
 sta $5116
 lda Low,x
 sta $03
 lda #High0
 cpx #Cross
 bcc HighReady
 lda #High1
HighReady:
 sta $04
 lda #16
 sta $05
 lda #$23
 sta $06
 lda #$28
 sta $07
 sta $016a
 lda #$90
 sta $016c
 lda #$b6
 sta $016d
 lda #$e3
 jsr $015a
 pla
 sta $7da1
 sta $5116
 pla
 sta $07
 pla
 sta $04
 pla
 pha
 asl a
 asl a
 asl a
 asl a
 clc
 adc #16
 tay
 pla
 lsr a
 lsr a
 lsr a
 lsr a
 clc
 adc #$b8
 sta $06
 lda #$40
 sta $05
 lda #0
 sta $03
 rts
'''

BGM = '''
 php
 lda $03
 pha
 lda $04
 pha
 lda $05
 pha
 lda $07
 pha
 jsr $b690
 pla
 sta $07
 pla
 sta $05
 pla
 sta $04
 pla
 sta $03
 ldy $05
 plp
 lda #0
 rts
'''

SELECTOR = '''
 lda #44
 bit FlagAddress
 bpl Original
 lda #45
Original:
 jmp $b7f9
'''


def selector_source(flag_mask=128):
    assert 0 < flag_mask < 256 and not flag_mask & (flag_mask - 1)
    if flag_mask in (64, 128):
        return SELECTOR.replace('bpl Original', 'bvc Original' if flag_mask == 64 else 'bpl Original')
    return '''
 lda FlagAddress
 and #Mask
 beq Primary
 lda #45
 bne Name
Primary:
 lda #44
Name:
 jmp $b7f9
'''


def directory_plan(raw):
    """Bind the actual directory reader and retain all other relative order."""
    assert span(raw, 99, 0xa388, 3) == bytes.fromhex('bc3fab')
    before = span(raw, 99, 0xab3f, 75)
    assert sorted(before) == list(range(75))
    names = {row: bgm_name16(raw, row).strip(b'\x24') for row in range(75)}
    order = [row for row in before if row != 1]
    new_name = NEW_NAME.strip(b'\x24')
    index = next((i for i, row in enumerate(order) if names[row] > new_name), len(order))
    order.insert(index, 1)
    after = bytes(order)
    assert sorted(after) == list(range(75))
    assert [row for row in after if row != 1] == [row for row in before if row != 1]
    assert names[after[index - 1]] <= new_name <= names[after[index + 1]]
    aliases = span(raw, 99, 0xab89, 11)
    assert span(raw, 99, 0xab8b, 2) == bytes.fromhex('1c2f')
    return dict(actual_reader_PC=0xa388, actual_reader_hex='bc3fab', bank=99,
                table_PC=0xab3f, bytes=75, before_hex=before.hex(), after_hex=after.hex(),
                old_row1_position=before.index(1), Madeline_row1_position=index,
                permutation=True, other74_relative_order_literal=True,
                neighbors=[after[index - 1], 1, after[index + 1]],
                already_correct_after_rename=before == after,
                aliases28_and47_PC=0xab8b, aliases28_and47_hex='1c2f',
                original_aliases_hex=aliases.hex())


def plan(raw, *, register_madeline=True, unalias=True, flag_address=0x7ffc, flag_mask=128):
    raw = bytes(raw)
    closure = reader_closure(raw)
    texts = [span(raw, 81, FIRST + 16 * i, 16) for i in range(45)] + [NEW_NAME]
    mapping = codes(raw)
    encoded = [encode(text, mapping) for text in texts]
    tree = span(raw, 99, TREE, 54)
    assert all(decode(data, tree) == text for data, text in zip(encoded, texts))
    pool = FIRST + 46
    pointers, data = [], bytearray()
    for value in encoded:
        pointers.append(pool + len(data) + 0x2000)
        data.extend(value)
    data_end = pool + len(data)
    menu_pc = data_end
    high_values = sorted({pointer >> 8 for pointer in pointers})
    assert len(high_values) == 2 and high_values[1] == high_values[0] + 1
    cross = next(i for i, pointer in enumerate(pointers) if pointer >> 8 == high_values[1])
    assert all(pointer >> 8 == high_values[int(i >= cross)] for i, pointer in enumerate(pointers))
    menu, menu_symbols = assemble(MENU, menu_pc, dict(Low=FIRST, High0=high_values[0], High1=high_values[1], Cross=cross))
    bgm_pc = menu_pc + len(menu)
    bgm, bgm_symbols = assemble(BGM, bgm_pc + 0x2000,
                                dict(BeginLo=(pool + 0x2000) & 255, BeginHi=(pool + 0x2000) >> 8,
                                     EndLo=(data_end + 0x2000) & 255, EndHi=(data_end + 0x2000) >> 8))
    selector_pc = bgm_pc + len(bgm)
    assert 0 <= flag_address <= 65535
    selected_source = selector_source(flag_mask)
    selector, _ = assemble(selected_source, selector_pc, dict(FlagAddress=flag_address, Mask=flag_mask))
    used_end = selector_pc + len(selector)
    assert used_end <= END, ('Existing720B names lease', used_end - FIRST, END - FIRST)
    gateway, _ = assemble('''
 tya
 eor #5
 beq Packed
 jmp $a444
Packed:
 jmp PackedTarget
''', GATEWAY, dict(PackedTarget=bgm_pc + 0x2000))
    assert len(gateway) == 11
    payload = bytes(p & 255 for p in pointers) + data + menu + bgm + selector
    assert len(payload) == used_end - FIRST
    records = []
    def add(bank, pc, after, role):
        after = bytes(after)
        records.append(dict(offset=off(bank, pc), before=span(raw, bank, pc, len(after)),
                            after=after, role=role))
    add(81, FIRST, payload.ljust(END - FIRST, b'\xea'), 'Owned45-name table:46 packed names and scoped gateways')
    add(81, NAME_INDEX, b'\x4c' + menu_pc.to_bytes(2, 'little'), 'Public NameIndex packed gateway')
    add(99, GATEWAY, gateway, 'Retired duplicate bank table becomes tag5-only BGM gateway')
    add(99, 0xac02, b'\x20' + GATEWAY.to_bytes(2, 'little'), 'Remote copy chooses packedC81 only for bank tag5')
    lows, highs = bytearray(span(raw, 99, NAME_LO, 75)), bytearray(span(raw, 99, NAME_HIGH, 75))
    for row in closure['actual_BGM_borrowed_rows']:
        pointer = pointers[row['index']] & 8191
        lows[row['row']], highs[row['row']] = pointer & 255, 5 << 5 | pointer >> 8
    if register_madeline:
        pointer = pointers[45] & 8191
        lows[1], highs[1] = pointer & 255, 5 << 5 | pointer >> 8
        add(81, 0xbfc1, (b'\x4c' + selector_pc.to_bytes(2, 'little')).ljust(5, b'\xea'), 'Admitted Celeste name leaf uses explicit carrier')
        add(99, 0xa5e1, span(raw, 99, 0xa5e0 + 66, 1), 'BGM hero1 clones actual Celeste raw/route tuple66')
        add(99, 0xa62c, span(raw, 99, 0xa62b + 66, 1), 'BGM hero1 clones Celeste variant dictionary tuple66')
        if unalias:
            assert span(raw, 99, 0xab8a, 1) == b'\x01'
            add(99, 0xab8a, b'\xff', 'BGM hero1 remains a distinct Madeline music row')
            assert span(raw, 99, 0xa388, 20) == bytes.fromhex('bc3fabadca73d00cc001f0dfc01cf0dbc02ff0d7')
            add(99, 0xa391, b'\xff', 'Navigation admits Madeline instead of skipping old Luigi row1')
    directory = directory_plan(raw)
    if register_madeline and directory['before_hex'] != directory['after_hex']:
        add(99, directory['table_PC'], bytes.fromhex(directory['after_hex']), 'Alphabetic Madeline row1 directory; retain other74 order')
    add(99, NAME_LO, lows, 'Rebind43 live BGM canonical pointers plus optional Madeline')
    add(99, NAME_HIGH, highs, 'Rebind only name high/offset tag5; SFX profiles literal')
    records.sort(key=lambda row: row['offset'])
    image = apply(raw, records)
    assert apply(image, records, True) == raw
    assert span(image, 81, NAME_PAGE, 61) == span(raw, 81, NAME_PAGE, 61)
    assert span(image, 99, TREE, 54) == tree
    assert span(image, 99, 0xa70c, 38) == span(raw, 99, 0xa70c, 38)
    assert span(image, 99, 0xab8b, 2) == span(raw, 99, 0xab8b, 2)
    receipt = dict(source_only=True, allocation_granted=False, installed=False,
                   parent_SHA256=H(raw), candidate_SHA256=H(image), reader_closure=closure,
                   old_name_bytes=720, name_count=46, pointer_bytes=46, compressed_text_bytes=len(data),
                   pointer_high_constants=high_values, pointer_high_cross_index=cross,
                   menu_gateway_bytes=len(menu), BGM_conditional_bytes=len(bgm), selector_bytes=len(selector),
                   obsolete_bank_copy_gateway_bytes=len(gateway), used_bytes=len(payload),
                   conditional_spare_A_half_open=[used_end, END], conditional_spare_bytes=END - used_end,
                   packed_pool_A_half_open=[pool, data_end], menu_gateway_PC=menu_pc,
                   BGM_C_gateway_PC=bgm_pc + 0x2000, selector_PC=selector_pc,
                   name_pointers=pointers, original45_decoded_names_exact=True,
                   generic_NamePage_literal=True, original_decoder_and_tree_literal=True,
                   SFX_profiles_and_all_other_metadata_literal=True,
                   register_madeline=register_madeline, hero1_unaliased=register_madeline and unalias,
                   flag_address=flag_address, flag_mask=flag_mask, alphabetic_directory=directory,
                   BGM_helper_R0_R1_R2_R3_R4_R5_full_return_contract='Initialized tag5 owned-name pointers only; restore original pointer/count/destination/temporary; preserveC/I/D/V; X=queueend andY=count match rawCopy. Other bank tags still enter rawA444. EntryA/N/Z dead before output stores.',
                   menu_helper_return_contract='Preserve R1/R4/R5; restore old R0=0,R2=40,R3=B8+index//16,Y=(index+1)*16mod256,X=queueend,A=0 and normal flags.',
                   source_SHA256=H((MENU + BGM + selected_source).encode()),
                   remaining=['Bounded CPU packet/ABI comparisons, real foreground FarCall composition and indirect-source closure.',
                              'Root allocation, all101 menu/lives/HUD and BGM native interrupt/cadence/rendering qualification.'])
    return records, receipt


def build(raw, **kwargs):
    records, receipt = plan(raw, **kwargs)
    return apply(raw, records), dict(receipt, records=records)


def _name_pointers(image):
    entry = int.from_bytes(span(image, 81, NAME_INDEX + 1, 2), 'little')
    code = span(image, 81, entry, 90)
    matches = list(re.finditer(b'\xa9(.)\xe0(.)\x90\x02\xa9(.)\x85\x04', code, re.S))
    assert len(matches) == 1
    high0, cross, high1 = (value[0] for value in matches[0].groups())
    assert high1 == high0 + 1 and 0 < cross < 46
    return [span(image, 81, FIRST + i, 1)[0] | (high1 if i >= cross else high0) << 8 for i in range(46)]


def menu_name16(image, index):
    """Read the exact current representation without the obsolete bank copy."""
    if span(image, 81, NAME_INDEX, 1) != b'\x4c':
        assert 0 <= index < 45
        return span(image, 81, FIRST + index * 16, 16)
    assert 0 <= index < 46
    pointer = _name_pointers(image)[index]
    return decode(span(image, 81, pointer, 32), span(image, 99, TREE, 54))


def bgm_name16(image, row):
    """Version-aware75-row label API; group presentation overrides are separate.

    Legacy component_bgm_remote_names.bank_tags() reads A4CD as a Python
    convenience. The actual current runtime table is AB94, retained here.
    New tag5 records are Huffman names; other bank pointers remain raw16.
    """
    assert 0 <= row < 75
    low = span(image, 99, NAME_LO + row, 1)[0]
    encoded = span(image, 99, NAME_HIGH + row, 1)[0]
    tag, pointer = encoded >> 5, low | (encoded & 31) << 8
    tree = span(image, 99, TREE, 54)
    if not tag:
        return decode(span(image, 99, 0xa000 | pointer, 32), tree)
    bank = span(image, 99, 0xab94 + tag, 1)[0] & 127
    if tag == 5 and span(image, 81, NAME_INDEX, 1) == b'\x4c':
        pointers = _name_pointers(image)
        if (0xc000 | pointer) in pointers:
            return decode(span(image, 81, pointer, 32), tree)
    return span(image, bank, pointer, 16)


def qualify(raw, *, flag_address=0x7ffc, flag_mask=128):
    """CPU packet/ABI controls; only FarCall transport is modeled explicitly.

    The actual current A99 decoder, glyph reader, tree and line finish execute.
    The modeled foreground FarCall dispatch keeps the C data window and maps
    A99 until its real RTS. Native FarCall/interrupt stack depth is separate.
    """
    from py65.devices.mpu6502 import MPU
    records, receipt = plan(raw, flag_address=flag_address, flag_mask=flag_mask)
    candidate = apply(raw, records)
    assert all(menu_name16(raw, i) == menu_name16(candidate, i) for i in range(45))
    assert menu_name16(candidate, 45) == NEW_NAME
    assert all(bgm_name16(raw, i) == bgm_name16(candidate, i) for i in range(75) if i != 1)
    assert bgm_name16(candidate, 1) == NEW_NAME
    class CPU(MPU):
        def opADC(self, operand):
            decimal = self.p & self.DECIMAL
            self.p &= ~self.DECIMAL
            super().opADC(operand)
            self.p = (self.p & ~self.DECIMAL) | decimal
        def opSBC(self, operand):
            decimal = self.p & self.DECIMAL
            self.p &= ~self.DECIMAL
            super().opSBC(operand)
            self.p = (self.p & ~self.DECIMAL) | decimal
    class Memory(list):
        def __init__(self, image, bank=81, c_bank=12):
            super().__init__([0] * 65536)
            self.image, self.a_bank, self.c_bank = image, bank, c_bank
            self.map_a(bank)
            self.map_c(c_bank)
            self[0x7da1] = c_bank | 128
        def map_a(self, bank):
            self.a_bank = bank
            list.__setitem__(self, slice(0xa000, 0xc000), span(self.image, bank, 0xa000, 8192))
        def map_c(self, bank):
            self.c_bank = bank
            list.__setitem__(self, slice(0xc000, 0xe000), span(self.image, bank, 0xc000, 8192))
        def __setitem__(self, address, value):
            super().__setitem__(address, value)
            if address == 0x5116:
                self.map_c(value & 127)
    def invoke(memory, pc, *, a=0, x=0, y=113, p=0x61):
        cpu = CPU(memory=memory, pc=pc)
        cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = a, x, y, p, 0xdf
        cpu.stPushWord(0x799f)
        pending = []
        for steps in range(12000):
            if cpu.pc == 0x79a0:
                assert not pending and cpu.sp == 0xdf
                return cpu
            if pending and cpu.pc == pending[-1][0] and cpu.sp == pending[-1][1]:
                _, _, bank = pending.pop()
                memory.map_a(bank)
            if cpu.pc == 0x015a:
                target = memory[0x16c] + 256 * memory[0x16d]
                return_pc = memory[0x101 + cpu.sp] + 256 * memory[0x102 + cpu.sp] + 1
                pending.append((return_pc, (cpu.sp + 2) & 255, memory.a_bank))
                memory.map_a(cpu.a & 127)
                cpu.a = memory[0x16a]
                cpu.pc = target
                continue
            cpu.step()
        raise AssertionError(('CPU name instruction bound', hex(cpu.pc)))
    def seed(image, offset, bank=81):
        memory = Memory(image, bank)
        for i in range(3, 9):
            memory[i] = i * 19
        memory[0x4ae] = offset
        memory[0x4af:0x503] = bytes([0xa5]) * 84
        return memory
    menu_cases = 0
    for index in range(46):
        for offset in (0, 19, 46, 65):
            pairs = []
            for image in (raw, candidate):
                if index == 45 and image is raw:
                    pairs.append(None)
                    continue
                memory = seed(image, offset)
                cpu = invoke(memory, NAME_INDEX, a=index)
                packet = bytes(memory[0x4af + offset:0x4af + offset + 20])
                expected = span(raw, 81, FIRST + index * 16, 16) if index < 45 else NEW_NAME
                assert packet == bytes((0x23, 0x28, 16)) + expected + b'\0'
                assert memory[0x4ae] == offset + 19 and memory.c_bank == 12
                assert tuple(memory[i] for i in (3, 4, 5, 6, 7, 8)) == (0, 76, 64, 0xb8 + index // 16, 133, 152)
                result = (cpu.a, cpu.x, cpu.y, cpu.p & 0xcf, cpu.sp, tuple(memory[3:9]))
                pairs.append(result)
            if index < 45:
                assert pairs[0] == pairs[1], ('Menu name ABI', index, offset, pairs)
            menu_cases += 1
    bgm_cases = 0
    selector_cases = 0
    for alternates in range(256):
        memory = seed(candidate, 0)
        memory[flag_address] = alternates
        cpu = invoke(memory, 0xbfc1)
        index = 45 if alternates & flag_mask else 44
        expected = NEW_NAME if index == 45 else menu_name16(raw, 44)
        assert bytes(memory[0x4af:0x4af + 20]) == bytes((0x23, 0x28, 16)) + expected + b'\0'
        assert cpu.y == ((index + 1) * 16) & 255 and memory[6] == 0xb8 + index // 16
        assert memory[flag_address] == alternates and memory.c_bank == 12
        selector_cases += 1
    for row in range(75):
        for kind in (0, 1):
            outputs = []
            for image in (raw, candidate):
                memory = seed(image, 0, 99)
                low, high = span(image, 99, NAME_LO + row, 1)[0], span(image, 99, NAME_HIGH + row, 1)[0]
                memory[3], memory[4], memory[5], memory[6], memory[7] = low, high, 16, 0x20, 0xc8
                memory[0x73ca] = kind
                cpu = invoke(memory, 0xabcc, x=row)
                output = bytes(memory[0x4af:0x4af + 20])
                outputs.append((output, (cpu.a, cpu.x, cpu.y, cpu.p & 0xcf, cpu.sp), tuple(memory[5:9])))
                assert memory.c_bank == 12
            if row != 1:
                assert outputs[0] == outputs[1], ('BGM canonical packet/ABI', row, kind, outputs)
            else:
                assert outputs[1][0] == bytes((0x20, 0xc8, 16)) + NEW_NAME + b'\0'
            bgm_cases += 1
    receipt.update(CPU_qualified=True, menu_packet_and_full_return_cases=menu_cases,
                   admitted_Celeste_name_selector_all256_alternate_bytes=selector_cases,
                   BGM_all75_rows_both_kinds_packet_and_return_cases=bgm_cases,
                   root_native_claimed=False, modeled_FarCall_transport=True,
                   remaining=['Actual foreground FarCall frame/SMC/ISR composition, native101 menu/lives/HUD and BGM controls.',
                              'Root allocation and installation are not granted by this receipt.'])
    return receipt


# Existing persistent level preference: bits0..4 select a stage and bit5 marks
# an explicitly changed stage. Its current semantic readers mask bits6/7.
MADELINE_CARRIER = 0x7ffc
CHEATS_PREFIX = '''
 lda $7308
 and #$40
 beq Navigate
 lda #2
 sta $7eb9
 lda #3
 sta $7307
 lda #1
 sta $0775
 rts
Navigate:
 lda $7308
 and #$0c
 beq Change
 and #8
 beq Down
 dec $7eb9
 bpl Changed
 lda #5
 bne Focus
Down:
 inc $7eb9
 lda $7eb9
 cmp #6
 bcc Changed
 lda #0
Focus:
 sta $7eb9
 bpl Changed
Change:
 lda $7308
 and #$b3
 beq Done
 ldx $7eb9
 cpx #1
 beq Level
 lda $7ffb
 eor $a07a,x
 sta $7ffb
 bpl Changed
Level:
 lsr a
 lsr a
 lda $7ffc
 ora #$20
 bcc Forward
 sbc #1
 bcs Wrap
Forward:
 adc #1
Wrap:
 and #$9f
 ora #$20
 sta $7ffc
Changed:
 lda #1
 sta $0104
 jsr $a080
Done:
 rts
'''


def carrier_plan(raw):
    """Scoped source-only carrier proposal; no allocation or install claim.

    The admitted producer has level bit6=0 and cheat flags in0..31. This is
    the existing cold-init/menu producer closure, not arbitrary SRAM input.
    All public entries/data PCs remain fixed, including Bits and Queue.
    """
    raw = bytes(raw)
    assert H(raw) == PIN
    before = span(raw, 63, 0xa000, 128)
    assert H(before) == '09ef30e71cdff443a852ecb4dbbd777496e172db1912009d03553707b67585ee'
    code, symbols = assemble(CHEATS_PREFIX, 0xa000)
    assert len(code) <= 122
    after = code.ljust(122, b'\xea') + bytes.fromhex('010002040810')
    assert len(after) == len(before) and after[-6:] == before[-6:]
    records = [dict(offset=off(63, 0xa000), before=before, after=after,
                    role='Existing Cheats input preserves Madeline carrier bit7 in place')]
    bindings = [(20, 0xbe58, 'adfc7f2920'), (20, 0xbe5f, 'adfc7f291f'),
                (63, 0xa0c5, 'adfc7f291f'), (63, 0xa0d2, 'adfc7f2903'),
                (10, 0xa1d8, '8dfc7f')]
    for bank, pc, expected in bindings:
        assert span(raw, bank, pc, len(bytes.fromhex(expected))) == bytes.fromhex(expected)
    addresses = [a | b << 8 for a, b in zip(span(raw, 99, 0xa732, 32), span(raw, 99, 0xa752, 32))]
    assert MADELINE_CARRIER not in addresses
    closure = carrier_closure(raw)
    receipt = dict(source_only=True, allocation_granted=False, installed=False,
        carrier_address=MADELINE_CARRIER, carrier_mask=128, new_RAM_bytes=0,
        PRG_bank=63, prefix_A_half_open=[0xa000, 0xa080], prefix_bytes=128,
        public_entries_and_data=dict(CheatsInput=0xa000, Bits=0xa07a, Queue=0xa080),
        prefix_SHA256_before=H(before), prefix_SHA256_after=H(after),
        source_SHA256=H(CHEATS_PREFIX.encode()), symbols=symbols,
        direct_reader_bindings=[dict(bank=b, PC=p, hex=h) for b, p, h in bindings],
        BGM_context_dictionary=list(addresses), BGM_current_dictionary_cannot_write_carrier=True,
        source_and_current_reader_closure=closure,
        initialized_contract='Level bit6=0; level bit5 and all32 stage values admitted; cheat flags use only bits0..4. Power/reset clears7FFC. NativeRAM InitializeMemory only addresses0000..07FF; InventoryInit is bounded to its inventory arena; level/life reset retains7FFC.',
        compression='Level enters with pressed AND B3 in A. TwoLSRs transfer Left bit1 intoC. LDAlevel/ORA20 bounds arithmetic to20..BF; C1 SBC1 decrements, C0 ADC1 increments, AND9F/ORA20 preservesbit7 and normalizeslow7. Queue retires temporaryC/V before anyread. Focus JMP becomes BPL(A0/5), Toggle JMP becomes BPL(cheat flags0..31). Bits and Queue remain fixed.',
        low7_behavior='Every admitted change still publishes exactly (oldstage +/-1)&31 |32. Bit7 is retained even on first left change atstage0. Bit6 remains0.',
        remaining=['Actual pointer/encoded-cache reader closure and scoped root qualification.',
                   'Root native changed level controls, cold reset, Start/life/area/title/GameOver and interrupts.'])
    return records, receipt


def qualify_carrier(raw):
    """Actual input and queue code execute in memory; no transport is stubbed."""
    from py65.devices.mpu6502 import MPU
    records, receipt = carrier_plan(raw)
    candidate = apply(raw, records)
    class NesCPU(MPU):
        def opADC(self, operand):
            decimal = self.p & self.DECIMAL
            self.p &= ~self.DECIMAL
            super().opADC(operand)
            self.p = (self.p & ~self.DECIMAL) | decimal
        def opSBC(self, operand):
            decimal = self.p & self.DECIMAL
            self.p &= ~self.DECIMAL
            super().opSBC(operand)
            self.p = (self.p & ~self.DECIMAL) | decimal
    def run(image, pressed, focus, level, flags, p):
        memory = [0] * 65536
        memory[0xa000:0xc000] = span(image, 63, 0xa000, 8192)
        memory[0x7308], memory[0x7eb9], memory[0x7ffc], memory[0x7ffb] = pressed, focus, level, flags
        memory[0x4ae] = 7
        cpu = NesCPU(memory=memory, pc=0xa000)
        cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = 0x91, 0x55, 0xa3, p, 0xdf
        cpu.stPushWord(0x799f)
        for steps in range(3000):
            if cpu.pc == 0x79a0:
                assert cpu.sp == 0xdf
                return cpu, memory
            cpu.step()
        raise AssertionError(('Cheats input instruction bound', hex(cpu.pc)))
    cases = set()
    for pressed in range(256):
        for focus in range(6):
            for high in (0, 128):
                cases.add((pressed, focus, high | 11, 0x15, 0x61))
    for low in range(64):
        for high in (0, 128):
            for pressed in (1, 2, 3, 0x10, 0x20, 0x80):
                cases.add((pressed, 1, high | low, 0x15, 0x61))
    for flags in range(32):
        for focus in range(6):
            for high in (0, 128):
                cases.add((0x80, focus, high | 0x3f, flags, 0x61))
    for p in (0x20 | c | v | d | i for c in (0, 1) for v in (0, 64) for d in (0, 8) for i in (0, 4)):
        for pressed in (0, 1, 2, 4, 8, 0x40, 0x80):
            for focus in range(6):
                cases.add((pressed, focus, 0x80, 0x1f, p))
    digest = sha256()
    cycle_deltas = set()
    for pressed, focus, level, flags, p in sorted(cases):
        a, ma = run(raw, pressed, focus, level & 127, flags, p)
        b, mb = run(candidate, pressed, focus, level, flags, p)
        assert (a.a, a.x, a.y, a.p, a.sp) == (b.a, b.x, b.y, b.p, b.sp), (pressed, focus, level, flags, p)
        assert mb[0x7ffc] == ma[0x7ffc] | (level & 128), (pressed, focus, level, flags, p, ma[0x7ffc], mb[0x7ffc])
        # Genuine call stacks differ in private return PCs after compaction.
        assert ma[:0x100] == mb[:0x100]
        assert ma[0x200:0x7ffc] == mb[0x200:0x7ffc]
        assert ma[0x7ffd:0xa000] == mb[0x7ffd:0xa000]
        cycle_deltas.add(b.processorCycles - a.processorCycles)
        digest.update(bytes((pressed, focus, level, flags, p, mb[0x7ffc], b.a, b.x, b.y, b.p)))
    receipt.update(CPU_qualified=True, actual_input_queue_cases=len(cases),
                   exact_AXYP_SP=True, complete_nonstack_RAM_equal_except_carrier=True,
                   instruction_cycle_deltas=sorted(cycle_deltas),
                   case_SHA256=digest.hexdigest(), native_claimed=False)
    return receipt


def carrier_closure(raw):
    """Source and current-opcode closure of the existing preference field.

    Numeric byte leads are bound separately from initialized pointer domains;
    this does not claim that arbitrary generated pointers cannot name SRAM.
    Native lifecycle/interrupt qualification belongs to root composition.
    """
    assert H(raw) == PIN
    opcodes = {0xad, 0xae, 0xac, 0xbd, 0xb9, 0xbe, 0xbc, 0x8d, 0x8e, 0x8c,
               0x9d, 0x99, 0x0d, 0x2d, 0x4d, 0xcd, 0xec, 0xcc, 0x6d, 0xed,
               0xee, 0xce, 0x2c, 0x0e, 0x4e, 0x2e, 0x6e}
    direct = []
    for bank in range(128):
        data = span(raw, bank, 0xa000, 8192)
        for i in range(8190):
            if data[i] in opcodes and data[i + 1:i + 3] == b'\xfc\x7f':
                direct.append([bank, 0xa000 + i, data[i]])
    assert direct == [[10,0xa1d8,0x8d],[20,0xbe58,0xad],[20,0xbe5f,0xad],
                      [63,0xa05e,0xce],[63,0xa064,0xee],[63,0xa067,0xad],
                      [63,0xa06e,0x8d],[63,0xa0c5,0xad],[63,0xa0d2,0xad]]
    clauses = {
        'src/cheats.s': ['CheatStartLevel: .res 1', 'lda CheatStartLevel\n  and #$20',
                         'lda CheatStartLevel\n  and #31', 'sta OffScr_WorldNumber'],
        'src/cheats_four.s': ['dec CheatStartLevel', 'Forward:inc CheatStartLevel',
                             'Wrap:lda CheatStartLevel\n and #31\n ora #$20',
                             'lda CheatStartLevel\n and #3'],
        'src/characters.s': ['.proc CrossoverInit', 'sta CheatStartLevel'],
        'src/reset.s': ['farcall CrossoverInit', 'ldx #$07', 'stx InitializeMemoryRAMHi',
                        'sta (InitializeMemoryRAMLo),y', 'dex               ;go onto the next page'],
        'src/inventory.s': ['.proc InventoryInit', 'lda #<InventoryRamStart',
                            'cpx #<InventoryRamEnd', 'cpx #>InventoryRamEnd'],
        'src/game.s': ['InitializeGame:', 'ldy #<WorldSelectNumber', 'InitializeArea:',
                       'ldy #<SecondaryMsgCounter'],
        'tools/audit/component_bgm_pictures_1214.py': ['ldx #31\nSaveContext:',
            'lda ContextLo,x', 'lda ContextHi,x', 'cpx #32\n bcc RestoreContext'],
        'tools/audit/compose_shared_ui_preview_1214.py': ['lda #$c7', 'lda #$b2', 'lda #$83'],
        'src/x5_menu_ui.s': ['.proc X5PortraitRender', 'farcall CmHostPortraitRender,jmp'],
        'src/celeste_mario_host.s': ['.proc CmHostPortraitRender', 'ldx #23', 'farcall CmGraphics::Select'],
    }
    source_bindings = {}
    for path, required in clauses.items():
        data = (ROOT / path).read_bytes()
        text = data.decode('utf-8').replace('\r\n', '\n')
        assert all(value in text for value in required), path
        source_bindings[path] = H(data)
    # Current route0 Full enters ordinary SetupIntermediate. Its temporary2
    # is at0747, not Menu7307. The current generic preview gates Mode2 paths
    # by reading7307, and the actual Celeste portrait contains no write to it.
    route = [(111,0xbf98,34),(3,0xb2c7,37),(66,0xaad5,18),(91,0xaf32,42),(81,0xbebd,110)]
    bindings = []
    for bank, pc, count in route:
        code = span(raw, bank, pc, count)
        assert b'\x8d\x07\x73' not in code
        bindings.append(dict(bank=bank, PC=pc, bytes=count, SHA256=H(code)))
    assert span(raw, 3, 0xb2c7, 37) == bytes.fromhex('ad470748ad5b0748a900ae0260d0038d5b07a9028d470720acb4688d5b07688d47074c61b6')
    assert span(raw, 111, 0xbfaa, 13) == bytes.fromhex('a9508d6c01a9bb8d6d01a9c220')
    portrait = (ROOT/'src/celeste_mario_host.s').read_text().split('.proc CmHostPortraitRender',1)[1].split('.endproc',1)[0]
    assert 'CrossoverMenuState' not in portrait
    return dict(current_direct_operand_heads=direct, semantic_readers_mask_bit7=True,
        source_preference_field_has_no_indexed_reader=True, source_SHA256=source_bindings,
        current_BGM_pointer_dictionary_excludes_7FFC=True,
        lifecycle='Only CrossoverInit on mapper reset/power clears the preference. Title/GameOver InitializeGame and area/life InitializeArea call native InitializeMemory restricted to0000..07FF. InventoryInit uses its named bounded arena; it does not reset cheat preferences. Existing options change only stage bits via the replaced writer.',
        BGM_portrait=dict(actual_route_bindings=bindings,
            borrowed_native_phase_address=0x0747, borrowed_native_phase_value=2,
            Mode8_not_replaced_by_Mode2_in_bound_route=True,
            scope='Bound route snippets plus source Celeste callback. Root actual whole-route/native watch remains required; no generic all-callgraph claim.'),
        pointer_scope='Initialized existing preference producers and current explicit BGM dictionary only; arbitrary/corrupt indirect pointers and old savestates excluded.',
        encoded_code_scope='Relocated actor/audio private RAM executes within its existing owner bounds. This source result does not replace root complete encoded-reader/native lifecycle qualification.')
