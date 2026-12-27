"""Pure, source-only retirement of the current Celeste core's unused data.

``transform(engine, donor, reference, rom=installed_rom)`` returns an 8192-byte
engine and a compact receipt.  It writes nothing and does not assemble, run an
emulator, install a ROM, or grant a new range.  The optional ``items`` argument
accepts already parsed authentic score items, avoiding a second parser pass.

Only the exact E27B engine/host and its initialized Init/Play contract qualify.
The native sound channels remain independent of the original Karmic SFX
queues.  Arbitrary direct entry, stale states and corrupted queues do not.
All instruction PCs, instrument IDs, table addresses and unrelated bytes stay
fixed.  The newly contiguous tail is a proposed data child in the existing
core packet; the caller must separately qualify score placement and delivery.
"""

from hashlib import sha256

import compact_celeste_chase_1226 as Score


ENGINE_SHA256 = '2b7270180cef66b4dc421f9edf835eca10ffa19c441f7544482e6199a38a38e6'
ROM_SHA256 = 'e27b1ed23e2a059a0908c4555956f0c675deb3a89d1094d5154c8065c9718f65'
DONOR_SHA256 = '260de00077cd630214483dcace09d07038192b9a513d707fdada44af3186ee14'
CORE_SHA256 = '9825c602b5fa7648fc34143d40f5c09707baeedb458adff234cdf5f03add40f2'
SONGS = (23, 2, 25, 27, 58, 44, 32, 35, 10, 9, 48, 15, 51, 52)
BASE = 0xc000
TABLES = dict(volume=(0xcc09, 0xcc70), arp=(0xccd7, 0xcd3e),
              duty=(0xcda5, 0xce0c), release=0xce73)
READERS = dict(volume=(0xc2fc, 0xc301), arp=(0xc39c, 0xc3a1),
               duty=(0xc357, 0xc35c), release=0xc2a4)
TABLE_START, ARENA_START, ARENA_END = 0xcc09, 0xceb4, 0xd709
SOURCE_TABLES = dict(volume=(0x8c07, 0x8c6e), arp=(0x8cd5, 0x8d3c),
                     duty=(0x8da3, 0x8e0a), release=0x8e71)
CURRENT_TRACKS = (23, 2, 25, 27, 58, 25, 44, 32, 32, 35, 10, 32, 35, 9)
NATIVE_ENTRIES = (0xab7a, 0xaced, 0xadf0)
H = lambda data: sha256(data).hexdigest()


def _word(data, at, origin=BASE):
    return data[at - origin] + 256 * data[at + 1 - origin]


def _instructions(memory, entries, low, high, *, external=(), indirect=(), _unpruned=frozenset()):
    """Conservative direct control-flow walk, following both branch arms.

    Calls are traversed as separate roots and their fallthrough is retained.
    No indexed or indirect jump target is guessed.  The returned instruction
    set is useful for binding direct callers and possible memory writes.
    """
    from py65.devices.mpu6502 import MPU
    from py65.disassembler import Disassembler
    cpu = MPU(memory=memory)
    dis = Disassembler(cpu)
    pending, rows, outside, constant_branches = list(entries), {}, [], []
    while pending:
        pc = pending.pop()
        if pc in rows:
            continue
        assert low <= pc < high, ('Unbounded executable target', hex(pc))
        op, mode = cpu.disassemble[memory[pc]]
        assert op not in ('???', 'BRK'), ('Unknown instruction', hex(pc), memory[pc])
        length, text = dis.instruction_at(pc)
        assert pc + length <= high
        value = memory[pc + 1] if length == 2 else _word(memory, pc + 1, 0) if length == 3 else None
        target = None
        if mode == 'rel':
            target = pc + length + (value if value < 128 else value - 256)
        elif op in ('JSR', 'JMP') and mode == 'abs':
            target = value
        taken = None
        prior = rows.get(pc - 2)
        if pc not in _unpruned and mode == 'rel' and op in ('BEQ', 'BNE', 'BMI', 'BPL') and prior is not None and prior['op'] in ('LDA', 'LDX', 'LDY') and prior['mode'] == 'imm':
            # Provisional until the completed graph proves that the immediate
            # load is this branch's only ingress. This handles vanilla BNE
            # veneers immediately before embedded sound-data tables.
            immediate = memory[pc - 1]
            taken = dict(BEQ=immediate == 0, BNE=immediate != 0,
                         BMI=bool(immediate & 128), BPL=not immediate & 128)[op]
            constant_branches.append((pc, pc - 2))
        rows[pc] = dict(PC=pc, opcode=memory[pc], op=op, mode=mode,
                        length=length, value=value, target=target, text=text,
                        branch_taken=taken)
        if op in ('RTS', 'RTI'):
            continue
        if op == 'JMP' and mode != 'abs':
            assert pc in indirect, ('Unqualified indirect jump', hex(pc), text)
            continue
        if target is not None and taken is not False:
            if low <= target < high:
                pending.append(target)
            else:
                assert target in external, ('Unqualified external target', hex(pc), hex(target))
                outside.append((pc, op, target))
        if op != 'JMP' and taken is not True:
            pending.append(pc + length)
    # A target in the middle of a decoded instruction is always an error.
    occupied = {}
    for pc, row in rows.items():
        for at in range(pc, pc + row['length']):
            assert at not in occupied, ('Overlapping instruction decode', hex(pc), hex(occupied.get(at, 0)))
            occupied[at] = pc
    unproved = set()
    for branch, load in constant_branches:
        assert load in rows and rows[load]['op'] in ('LDA', 'LDX', 'LDY') and rows[load]['mode'] == 'imm'
        if _predecessors(rows, branch) != {load} or branch in entries:
            unproved.add(branch)
    if unproved:
        # A later-discovered edge can invalidate a provisional local proof.
        # Expand both arms at those sites and close the entire graph again.
        return _instructions(memory, entries, low, high, external=external,
                             indirect=indirect, _unpruned=_unpruned | unproved)
    return rows, sorted(outside)


def _possible_writes(rows, index_domains=None):
    """Return direct write spans, using only separately proved index domains."""
    index_domains = index_domains or {}
    writes = []
    for pc, row in rows.items():
        if row['op'] not in ('STA', 'STX', 'STY', 'INC', 'DEC', 'ASL', 'LSR', 'ROL', 'ROR'):
            continue
        mode = row['mode']
        if mode in ('acc', 'imp'):
            continue
        assert mode in ('zpg', 'zpx', 'zpy', 'abs', 'abx', 'aby'), (
            'Unqualified indirect write', hex(pc), row['text'])
        low = row['value']
        if mode.startswith('zp'):
            # Indexed zero-page accesses wrap and never reach private state.
            high = 256 if mode != 'zpg' else low + 1
            low = 0 if mode != 'zpg' else low
        else:
            if mode in ('abx', 'aby'):
                first, last = index_domains.get(pc, (0, 255))
                assert 0 <= first <= last <= 255
                high = low + last + 1
                low += first
            else:
                assert pc not in index_domains
                high = low + 1
        writes.append((pc, low, high))
    return writes


def _predecessors(rows, target):
    """All incoming edges in the already closed direct instruction graph."""
    incoming = set()
    for pc, row in rows.items():
        if row['target'] == target and row.get('branch_taken') is not False:
            incoming.add(pc)
        if row['op'] not in ('JMP', 'RTS', 'RTI') and row.get('branch_taken') is not True and pc + row['length'] == target:
            incoming.add(pc)
    return incoming


def _host_fill_domain(memory, rows):
    """Prove the single DD02,X publication loop stores only X=5,4,...,0.

    The LDX #5 ingress and DEX/BPL back edge are the only predecessors of
    the store.  No branch enters its body or the decrement.  This proof
    narrows that one store; every other indexed write keeps its full domain.
    """
    candidates = [pc for pc, row in rows.items()
                  if row['op'] == 'STA' and row['mode'] == 'abx' and row['value'] == 0xdd02]
    assert len(candidates) == 1, ('Host FF-fill writer', candidates)
    fill = candidates[0]
    assert memory[fill - 4:fill + 6] == bytes.fromhex('a9ffa2059d02ddca10fa')
    assert rows[fill - 2]['op'] == 'LDX' and rows[fill - 2]['mode'] == 'imm'
    assert rows[fill - 2]['value'] == 5
    assert rows[fill + 3]['op'] == 'DEX' and rows[fill + 4]['op'] == 'BPL'
    assert rows[fill + 4]['target'] == fill
    assert _predecessors(rows, fill) == {fill - 2, fill + 4}
    assert _predecessors(rows, fill + 3) == {fill}
    assert _predecessors(rows, fill + 4) == {fill + 3}
    return fill, {fill: (0, 5)}


def qualify_callers(engine, rom):
    """Bind the actual host and native SFX callees to the pinned image.

    The core proof is inductive: host publication fills DD02..DD07 with FF;
    Init clears DD3D..DD40; Play's FF comparison skips SFX admission; the only
    positive timer setter and SFX-instrument setter are inside that skipped
    block.  Its later DEC is reachable only after a nonzero timer read.
    """
    assert len(engine) == 8192 and H(engine) == ENGINE_SHA256
    assert H(rom) == ROM_SHA256
    mem = bytearray(65536)
    mem[BASE:BASE + len(engine)] = engine
    native = rom[16 + 5 * 8192:16 + 6 * 8192]
    assert len(native) == 8192
    mem[0xa000:0xc000] = native
    host, host_out = _instructions(mem, (0xdb00,), 0xdb00, 0xdd00,
                                  external=NATIVE_ENTRIES + (0xc6cd, 0xc129, 0xe7fd))
    calls = [(pc, target) for pc, op, target in host_out if op == 'JSR']
    assert sorted(target for _, target in calls) == sorted(NATIVE_ENTRIES + (0xc6cd, 0xc6cd, 0xc129)), calls
    assert all(op == 'JSR' or target == 0xe7fd for _, op, target in host_out)
    fill, host_index_domains = _host_fill_domain(mem, host)
    host_writes = _possible_writes(host, host_index_domains)
    queue_writers = [pc for pc, low, high in host_writes if low < 0xdd08 and high > 0xdd04]
    assert len(queue_writers) == 1, ('Host queue writer closure', queue_writers)
    assert queue_writers == [fill]
    assert mem[fill:fill + 6] == bytes.fromhex('9d02ddca10fa')
    assert mem[fill - 4:fill] == bytes.fromhex('a9ffa205')
    # The second Init immediately follows the completed FF publication.
    tail = bytes(mem[fill + 6:fill + 22])
    assert tail.startswith(bytes.fromhex('ce03dd6848a820cdc6'))
    assert not any(low < 0xdd41 and high > 0xdd3d for _, low, high in host_writes)
    native_rows, native_out = _instructions(mem, NATIVE_ENTRIES, 0xa000, 0xc000)
    assert not native_out
    native_writes = _possible_writes(native_rows)
    assert not any(low < 0xe000 and high > 0xdd00 for _, low, high in native_writes), (
        'Native SFX can write core state', [(hex(pc), hex(low), hex(high)) for pc, low, high in native_writes
                                         if low < 0xe000 and high > 0xdd00])
    assert engine[0x1ca8:0x1cb6] == bytes(CURRENT_TRACKS)
    # Original Play PCs precede the two-byte relocation expansion in Init.
    assert engine[0x124:0x129] == bytes.fromhex('a9ff8d1740')
    assert engine[0x146:0x14b] == bytes.fromhex('a203dd04dd')
    assert engine[0x14b] == 0xf0 and 0xc14d + (engine[0x14c] if engine[0x14c] < 128 else engine[0x14c] - 256) == 0xc1ab
    setters = [BASE + i for i in range(0x6cd) if engine[i:i + 3] == bytes.fromhex('9d3ddd')]
    decrements = [BASE + i for i in range(0x6cd) if engine[i:i + 3] == bytes.fromhex('de3ddd')]
    timer_loads = [BASE + i for i in range(0x6cd) if engine[i:i + 3] == bytes.fromhex('bd3ddd')]
    queue_stores = [BASE + i for i in range(0x6cd) if engine[i:i + 3] == bytes.fromhex('9d04dd')]
    assert len(setters) == len(decrements) == 1
    assert 0xc14d <= setters[0] < 0xc1ab
    assert len(queue_stores) == 1 and 0xc14d <= queue_stores[0] < 0xc1ab
    assert len(timer_loads) == 1
    timer_branch = timer_loads[0] + 3
    assert engine[timer_branch - BASE] == 0xd0
    displacement = engine[timer_branch + 1 - BASE]
    timer_target = timer_branch + 2 + (displacement if displacement < 128 else displacement - 256)
    assert timer_target == 0xc516
    assert engine[0x516:0x51d] == bytes.fromhex('c9fff003de3ddd')
    assert decrements == [0xc51a]
    assert engine[0x6cd:0x6df].count(bytes.fromhex('a980')) == 1
    init_clear = bytes.fromhex('a25a9d36ddca10fa')
    assert engine[0x6cd:0x730].count(init_clear) == 1
    sfx_readers = {}
    for name, target in (('sfx_lo', ARENA_START), ('sfx_hi', ARENA_START + 37)):
        needle = bytes((0xb9, target & 255, target >> 8))
        hits = [BASE + i for i in range(0x6cd) if engine[i:i + 3] == needle]
        assert len(hits) == 1 and 0xc14d <= hits[0] < 0xc1ab, (name, hits)
        sfx_readers[name] = hits[0]
    return dict(qualified=True, normal_initialized_current_host_only=True,
                host_calls=calls, host_queue_fill=fill,
                host_proved_index_domains=host_index_domains,
                native_entries=list(NATIVE_ENTRIES), native_instruction_count=len(native_rows),
                native_possible_write_spans=native_writes,
                SFX_queue_half_open=[0xdd04, 0xdd08], queue_value=255,
                SFX_timer_half_open=[0xdd3d, 0xdd41], timer_value=0,
                positive_timer_setter=setters[0], guarded_timer_decrement=decrements[0],
                nonzero_timer_branch=timer_branch, core_queue_store=queue_stores[0],
                unreachable_SFX_data_readers=sfx_readers,
                proof='Host FF queue publication plus Init zero timers; Play admission skip is inductive. Native SFX direct-flow closure cannot write DD00..DFFF. Host calls only two Init sites and one Play site in the core.',
                required_initial_state='Fresh decoded core state, or a prior valid initialized host state; DD04..07=FF and DD3D..40=0 before an admitted Play. Host song changes establish these through FF publication and Init.',
                limits='No arbitrary direct core entry, corrupted tuples, old savestates, new host producers, or interrupt/runtime qualification.')


def authentic_items(donor, reference, songs=SONGS):
    """Parse only user-supplied original score banks, without filesystem IO."""
    assert H(donor) == DONOR_SHA256 == reference['original_SHA256']
    items = {}
    for song in songs:
        row = reference['songs'][song]
        at = 16 + (row['bank_tag'] & 127) * 8192
        bank = bytes(donor[at:at + 8192])
        assert H(bank) == row['score_bank_SHA256'] and row['exact_original_score_bank']
        base = row['header_PC']
        fields, records, patterns = Score.sequence_graph(bank, base, 0xa000, 0xc000)
        parsed = {pc: Score.pattern_stream(bank, pc, 0xa000, 0xc000) for pc in patterns}
        items[song] = dict(bank=bank, base=base, fields=fields, records=records, patterns=parsed)
    return items


def instrument_domain(items):
    """Every short/long instrument and enabled echo instrument, plus reset0."""
    live = {0}
    per_song = {}
    for song, item in items.items():
        domain = {0}
        for blob, boundaries in item['patterns'].values():
            domain.update(blob[pos] - 0xc0 for pos in boundaries if blob[pos] >= 0xc0)
            domain.update(blob[pos + 1] for pos in boundaries if blob[pos] == 0x57)
            domain.update(blob[pos + 3] for pos in boundaries if blob[pos] == 0x61 and blob[pos + 1])
        assert all(0 <= i < 65 for i in domain), ('Foreign/SFX instrument producer', song, sorted(domain))
        live.update(domain)
        per_song[song] = sorted(domain)
    return live, per_song


def envelope_reads(engine, kind, pointer, release=None):
    """Typed bounded envelope closure, including release and relative loops.

    FF's argument is an index relative to the original program base, not an
    address.  F9/FA/FB consume an arp argument.  Other envelope tokens consume
    one byte.  Retaining the complete min/max program span preserves indices.
    """
    assert ARENA_START <= pointer < ARENA_END
    pending = [0]
    if release is not None and release < 128:
        pending.append(release)
    seen, reads = set(), set()
    while pending:
        index = pending.pop()
        if index in seen:
            continue
        assert 0 <= index < 128, ('Envelope index escaped', kind, hex(pointer), index)
        seen.add(index)
        at = pointer + index
        assert ARENA_START <= at < ARENA_END
        reads.add(at)
        value = engine[at - BASE]
        if value == 0xfe:
            continue
        if value == 0xff or kind == 'arp' and value in (0xf9, 0xfa, 0xfb):
            assert index + 1 < 128 and at + 1 < ARENA_END
            reads.add(at + 1)
            argument = engine[at + 1 - BASE]
            pending.append(argument if value == 0xff else index + 2)
        else:
            pending.append(index + 1)
    return reads


def transform(engine, donor, reference, *, rom, items=None, songs=SONGS):
    """Return ``(new_engine, receipt)``; no score producer or ROM mutation.

    Consumers may stage new authenticated score records only in the returned
    contiguous child after qualifying their own score-reader maps.  This
    function leaves that child zero, and records every changed data byte.
    """
    engine, donor, rom = bytes(engine), bytes(donor), bytes(rom)
    callers = qualify_callers(engine, rom)
    assert tuple(songs) == SONGS, 'The typed producer union is deliberately fixed'
    authentic = authentic_items(donor, reference, songs)
    if items is not None:
        assert set(items) == set(authentic)
        for song in authentic:
            assert items[song]['bank'] == authentic[song]['bank']
            assert items[song]['base'] == authentic[song]['base']
            assert items[song]['patterns'] == authentic[song]['patterns']
    items = authentic
    live, per_song = instrument_domain(items)
    source_at = reference['music_core_file_half_open'][0]
    source = donor[source_at:source_at + 8192]
    assert H(source) == CORE_SHA256 == reference['music_core_SHA256']
    references, spans = [], []
    for kind in ('volume', 'arp', 'duty'):
        lo, hi = TABLES[kind]
        oldlo, oldhi = SOURCE_TABLES[kind]
        for reader, table in zip(READERS[kind], (lo, hi)):
            assert engine[reader - BASE:reader - BASE + 3] == bytes((0xb9, table & 255, table >> 8))
        for instrument in sorted(live):
            old = source[oldlo - 0x8000 + instrument] + 256 * source[oldhi - 0x8000 + instrument]
            pointer = engine[lo - BASE + instrument] + 256 * engine[hi - BASE + instrument]
            assert old and pointer == old + 0x4002, (kind, instrument, hex(old), hex(pointer))
            release = engine[TABLES['release'] - BASE + instrument] if kind == 'volume' else None
            if release is not None:
                assert release == source[SOURCE_TABLES['release'] - 0x8000 + instrument]
            reads = envelope_reads(engine, kind, pointer, release)
            low, high = min(reads), max(reads) + 1
            assert engine[low - BASE:high - BASE] == source[low - 0x4002 - 0x8000:high - 0x4002 - 0x8000]
            spans.append([low, high])
            references.append(dict(kind=kind, instrument=instrument, pointer=pointer,
                                   release=release, reads=sorted(reads), span=[low, high]))
    release_reader = READERS['release']
    assert engine[release_reader - BASE:release_reader - BASE + 3] == bytes((0xb9, TABLES['release'] & 255, TABLES['release'] >> 8))
    programs = Score.merge_spans(spans)
    code, mapping, cursor = bytearray(engine), {}, ARENA_START
    code[ARENA_START - BASE:ARENA_END - BASE] = bytes(ARENA_END - ARENA_START)
    for low, high in programs:
        code[cursor - BASE:cursor + high - low - BASE] = engine[low - BASE:high - BASE]
        mapping.update((pc, cursor + pc - low) for pc in range(low, high))
        cursor += high - low
    patches = []
    for ref in references:
        kind, instrument, old = ref['kind'], ref['instrument'], ref['pointer']
        new = mapping[old]
        assert all(mapping[pc] == new + pc - old for pc in ref['reads'])
        for table, value in zip(TABLES[kind], (new & 255, new >> 8)):
            at = table + instrument
            code[at - BASE] = value
            patches.append(at)
        ref['new_pointer'] = new
    inactive_cells = []
    for kind in ('volume', 'arp', 'duty'):
        for table in TABLES[kind]:
            for instrument in range(103):
                if instrument not in live:
                    at = table + instrument
                    code[at - BASE] = 0
                    inactive_cells.append(at)
    for instrument in range(65):
        if instrument not in live:
            at = TABLES['release'] + instrument
            code[at - BASE] = 0
            inactive_cells.append(at)
    allowed = set(patches) | set(inactive_cells) | set(range(ARENA_START, ARENA_END))
    changes = [BASE + i for i, (a, b) in enumerate(zip(engine, code)) if a != b]
    assert set(changes) <= allowed
    assert bytes(code[:TABLE_START - BASE]) == engine[:TABLE_START - BASE]
    assert bytes(code[ARENA_END - BASE:]) == engine[ARENA_END - BASE:]
    assert ARENA_END - cursor >= 646, ('Insufficient existing-data retirement', ARENA_END - cursor)
    revised = bytes(code)
    from component_fast_music_1214 import encode
    old_packed, new_packed = len(encode(engine)), len(encode(revised))
    # Keep the receipt small: full byte maps remain derivable from spans.
    for ref in references:
        ref['read_bytes'] = len(ref.pop('reads'))
    receipt = dict(source_only=True, installed=False, native_qualified=False,
                   runtime_score_placement_qualified=False, new_allocation=False,
                   input_engine_SHA256=H(engine), output_engine_SHA256=H(revised),
                   source_ROM_SHA256=H(donor), current_ROM_SHA256=H(rom),
                   songs=list(songs), music_instruments=sorted(live), per_song_instruments=per_song,
                   original_core_SFX_unreachable=True, caller_closure=callers,
                   table_addresses=TABLES, reader_addresses=READERS,
                   instrument_IDs_preserved=True, code_PCs_preserved=True,
                   arena_half_open=[ARENA_START, ARENA_END],
                   retained_program_spans=programs, retained_program_bytes=cursor - ARENA_START,
                   envelope_references=references,
                   proposed_score_child_half_open=[cursor, ARENA_END],
                   proposed_score_child_bytes=ARENA_END - cursor,
                   inactive_table_cells=Score.merge_spans([[at, at + 1] for at in inactive_cells]),
                   inactive_table_cell_bytes=len(inactive_cells),
                   changed_data_spans=Score.merge_spans([[at, at + 1] for at in changes]),
                   changed_data_bytes=len(changes), engine_packed_bytes_before=old_packed,
                   engine_packed_bytes_after=new_packed, engine_archive_saving=old_packed - new_packed,
                   limits='Pinned current initialized host Init/Play producers only. Score relocation, new DPCM dependencies, interrupt cuts, native playback, archive capacity after score addition and delivery remain separate gates.')
    return revised, receipt
