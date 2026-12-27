"""Pure source packet for Madeline's supplied-score alternate.

No filesystem writes, emulator, installer, new allocation or historical
composer. ``build`` returns two banks, a receipt and the address maps consumed
by ``verify``. Pattern bytes remain literal; whole control/pattern units use
RAM5 and the separately proved existing core-data child. Current adapted DPCM
kit behavior, including the later five-area D4C0 alias, is preserved.
"""
from collections import Counter
from hashlib import sha256
import json

import compact_celeste_chase_1226 as S
import compact_celeste_instruments_1226 as I
import component_celeste_dmc_1214 as Kit
import component_celeste_native_1212 as C
import plan_celeste_dmc_entry_1225 as P
from component_fast_music_1214 import encode

SONGS = I.SONGS
EXTRA = (48, 15, 51, 52)
PRIMARY = I.CURRENT_TRACKS
MADELINE = (48, 2, 25, 27, 58, 25, 15, 52, 52, 51, 10, 52, 51, 9)
DEFAULT_ORDER = (2, 10, 35, 25, 9, 58, 27, 32, 44, 23, 48, 15, 51, 52)
SELECTOR = 0xdcca
# Explicit later source transform: celeste_five_areas_1214.build, not an
# invented kit substitution. Bind its actual currently live source table
# counterpart before using it for an additional score.
ADAPTED_ALIASES = dict(Kit.ALIASES)
ADAPTED_ALIASES[177, 0xd4c0] = 1
H = lambda data: sha256(data).hexdigest()


def selector(engine, *, flag_address, flag_mask=128):
    assert 0<=flag_address<=65535 and flag_mask in (1,2,4,8,16,32,64,128)
    assert engine[0x1b7d:0x1b80] == bytes.fromhex('bda8dc')
    assert engine[0x1ca8:0x1cb6] == bytes(PRIMARY)
    assert engine[SELECTOR - 0xc000:0x1d00] == bytes(0xdd00 - SELECTOR)
    body, labels = P.assemble('''
 php
 lda $730a
 cmp #4
 bne Primary
 lda $7307
 cmp #8
 beq Browser
 lda FlagAddress
 and #FlagMask
 beq Primary
Madeline:
 plp
 lda Tracks,x
 rts
Browser:
 lda $73c9
 cmp #1
 beq Madeline
Primary:
 plp
 lda $dca8,x
 rts
Tracks:
 .byte 48,2,25,27,58,25,15,52,52,51,10,52,51,9
''', SELECTOR,dict(FlagAddress=flag_address,FlagMask=flag_mask))
    assert len(body) == 53 and SELECTOR + len(body) == 0xdcff
    out = bytearray(engine)
    out[0x1b7d:0x1b80] = bytes((0x20, SELECTOR & 255, SELECTOR >> 8))
    out[SELECTOR - 0xc000:SELECTOR - 0xc000 + len(body)] = body
    assert out[0x1ca8:0x1cb6] == bytes(PRIMARY)
    return bytes(out), dict(hook=0xdb7d, helper_half_open=[SELECTOR, SELECTOR + len(body)],
        table=labels['Tracks'], bytes=len(body), primary=list(PRIMARY), Madeline=list(MADELINE),
        primary_table_literal=True, flag_address=flag_address,flag_mask=flag_mask,
        typed_entry='Variant4; qualified normal identity flag, or mode8 Hero1',
        preserved='X/Y/SP and C/V/I/D; A/N/Z equal selected indexed LDA')


def _dpcm(engine, source, items, *, current):
    """Restore newly live cells using the exact previously adapted kit."""
    old, new = S.dpcm_tables(source, 0x8000), S.dpcm_tables(engine, 0xc000)
    out, bound_aliases = bytearray(engine), set()
    for kind, count in (('n', 126), ('p', 38)):
        assert all(b - a == 2 for a, b in zip(old[kind], new[kind]))
        tables = [bytearray(source[at:at + count]) for at in old[kind]]
        starts = bytes(tables[1])
        tables[1] = bytearray((value + 128) & 255 for value in starts)
        for index in range(count):
            key = tables[3][index], 0xc000 + 64 * starts[index]
            slot = Kit.KIT.index(key) if key in Kit.KIT else ADAPTED_ALIASES.get(key)
            if slot is not None:
                tables[1][index] = (Kit.BASE - 0xc000) // 64 + slot
                tables[2][index] = min(3, tables[2][index])
                tables[3][index] = 253
                if key == (177, 0xd4c0) and current[new[kind][0] + index]:
                    actual = tuple(current[at + index] for at in new[kind])
                    expected = tuple(table[index] for table in tables)
                    assert actual == expected, ('Later adapted D4C0 preimage', kind, index, actual, expected)
                    bound_aliases.add((kind, index))
        for at, data in zip(new[kind], tables):
            out[at:at + count] = data
    assert bound_aliases, 'No live current D4C0 adaptation bound'
    notes, transposes, instruments = set(), {0}, {0}
    for song, item in items.items():
        bank, base = item['bank'], item['base']
        get = lambda pc: bank[pc - 0xa000]
        for blob, boundaries in item['patterns'].values():
            instruments.update(blob[p + 1] for p in boundaries if blob[p] == 0x62)
        pc, seen = get(base + 13) * 256 + get(base + 6), set()
        while pc not in seen:
            seen.add(pc)
            value = get(pc)
            if value == 0x3e:
                break
            if 0x3e < value < 0x80:
                pc = get(pc + 1) * 256 + get(pc + 2)
                continue
            if 0x20 <= value < 0x3e:
                pc += 1
            if get(pc) < 0x80:
                transposes.add((get(pc) - 0x10) & 255)
                pc += 1
            target = get(pc) * 256 + get(pc + 1)
            blob, boundaries = item['patterns'][target]
            assert all(blob[p] != 0x52 for p in boundaries), ('DPCM echo needs wider closure', song)
            notes.update(blob[p] for p in boundaries if blob[p] < 0x50)
            pc += 2
    live = dict(n={0, 42, 84}, p={12, 13})
    for note in {((n + t) & 255) if n < 42 else n for n in notes for t in transposes}:
        if note >= 0x50:
            continue
        if note >= 42:
            index = note - 42
            assert index < 38
            live['p'].add(index)
            if out[new['p'][3] + index] >= 128:
                continue
            carry = 1
        else:
            carry = 0
        for instrument in instruments:
            index = (note + instrument + carry) & 255
            assert index < 126
            live['n'].add(index)
    for kind, count in (('n', 126), ('p', 38)):
        for at in new[kind]:
            for index in range(count):
                if index not in live[kind]:
                    out[at + index] = 0
    changed = [i for i, (a, b) in enumerate(zip(engine, out)) if a != b]
    return bytes(out), dict(table_offsets=new, live_indices={k: sorted(v) for k, v in live.items()},
        changed_offsets=changed, later_D4C0_alias_bound=sorted(bound_aliases), fixed_kit_literal=True,
        proof='Typed DPCM closure with conservative note/transpose/instrument Cartesian domain; newly live operands restored under existing adapted-kit mapping.',
        actual_dependency_qualification_pending=True)


def build(rom, donor, reference, *, flag_address, flag_mask=128, order=DEFAULT_ORDER, select=True):
    """Return ``(banks, receipt, items, maps)`` entirely in memory."""
    rom, donor = bytes(rom), bytes(donor)
    assert H(rom) == I.ROM_SHA256
    original, consumed = P.decode_candidate(rom)
    engine, retirement = I.transform(original[1], donor, reference, rom=rom)
    items = I.authentic_items(donor, reference, SONGS)
    assert set(order) == set(SONGS) and len(order) == len(SONGS)
    for item in items.values():
        controls = S.merge_spans([[item['base'], item['base'] + 14]] + [[a, b] for a, b in item['records'].items()])
        assert not any(max(pc, a) < min(pc + len(blob), b)
                       for pc, (blob, _) in item['patterns'].items() for a, b in controls)
        item['controls'] = controls
    patterns = [(song, pc, blob, bounds) for song, item in items.items()
                for pc, (blob, bounds) in item['patterns'].items()]
    patterns.sort(key=lambda row: (-len(row[2]), SONGS.index(row[0]), row[1]))
    pool, aliases, shared = [], {}, 0
    for song, pc, blob, boundaries in patterns:
        match = next(((index, len(prior) - len(blob))
                      for index, (prior, prior_bounds, _, _) in enumerate(pool)
                      if len(prior) >= len(blob) and len(prior) - len(blob) in prior_bounds
                      and prior.endswith(blob)), None)
        if match is None:
            match = len(pool), 0
            pool.append((blob, boundaries, song, pc))
        else:
            shared += len(blob)
        aliases[song, pc] = match
    units = [('control', song, low, item['bank'][low - 0xa000:high - 0xa000])
             for song, item in items.items() for low, high in item['controls']]
    units.extend(('pattern', index, pc, blob) for index, (blob, _, song, pc) in enumerate(pool))
    units.sort(key=lambda row: (order.index(row[1] if row[0] == 'control' else pool[row[1]][2]), row[2]))
    score, code = bytearray(8192), bytearray(engine)
    child_low, child_high = retirement['proposed_score_child_half_open']
    assert not any(code[child_low - 0xc000:child_high - 0xc000])
    cursors = [0xa000, child_low]
    maps, destinations, placements = {song: {} for song in SONGS}, {}, []
    def write(pc, value):
        if 0xa000 <= pc < 0xc000:
            score[pc - 0xa000] = value
        else:
            assert child_low <= pc < child_high
            code[pc - 0xc000] = value
    for kind, key, pc, blob in units:
        if cursors[0] + len(blob) <= 0xc000:
            target = cursors[0]
            cursors[0] += len(blob)
        else:
            assert cursors[1] + len(blob) <= child_high, ('Core-score child overflow', len(blob), cursors)
            target = cursors[1]
            cursors[1] += len(blob)
        for offset, value in enumerate(blob):
            write(target + offset, value)
        placements.append(dict(kind=kind, owner=key, original=pc, half_open=[target, target + len(blob)]))
        if kind == 'pattern':
            destinations[key] = target
        else:
            maps[key].update((pc + offset, target + offset) for offset in range(len(blob)))
    for song, pc, blob, _ in patterns:
        index, delta = aliases[song, pc]
        target = destinations[index] + delta
        for offset in range(len(blob)):
            old = pc + offset
            if old in maps[song]:
                assert maps[song][old] == target + offset
            maps[song][old] = target + offset
    headers = {song: maps[song][item['base']] for song, item in items.items()}
    for song, item in items.items():
        for high, low, kind in item['fields']:
            old = item['bank'][high - 0xa000] * 256 + item['bank'][low - 0xa000]
            new = maps[song][old]
            write(maps[song][high], new >> 8)
            write(maps[song][low], new & 255)
        target = headers[song]
        for at, value in ((S.TABLE + song, 5), (S.TABLE + 60 + song, target & 255),
                          (S.TABLE + 120 + song, target >> 8)):
            code[at] = value
    core_at = reference['music_core_file_half_open'][0]
    revised, dpcm = _dpcm(bytes(code), donor[core_at:core_at + 8192], items, current=original[1])
    selection = None
    if select:
        revised, selection = selector(revised,flag_address=flag_address,flag_mask=flag_mask)
    banks = [bytes(score), revised]
    packed = [len(encode(bank)) for bank in banks]
    allowed = set()
    for song in SONGS:
        allowed.update((S.TABLE + song, S.TABLE + 60 + song, S.TABLE + 120 + song))
    allowed.update(dpcm['changed_offsets'])
    allowed.update(range(child_low - 0xc000, cursors[1] - 0xc000))
    if select:
        allowed.update(range(0x1b7d, 0x1b80))
        allowed.update(range(SELECTOR - 0xc000, 0x1d00))
    assert all(a == b or index in allowed for index, (a, b) in enumerate(zip(engine, revised)))
    assert revised[0x1ca8:0x1cb6] == bytes(PRIMARY)
    receipt = dict(source_only=True, installed=False, native_qualified=False,
        playback_qualified=False, new_allocation=False, parent_SHA256=H(rom),
        songs=list(SONGS), primary_tracks=list(PRIMARY), Madeline_tracks=list(MADELINE),
        order=list(order), pattern_bytes_literal=True, effect_normalization=False,
        patterns=len(patterns), unique_patterns=len(pool), shared_pattern_bytes=shared,
        score_RAM5_bytes=cursors[0] - 0xa000, score_core_bytes=cursors[1] - child_low,
        score_core_child=[child_low, child_high], score_core_used=[child_low, cursors[1]],
        score_ranges=S.merge_spans([row['half_open'] for row in placements]),
        placements=placements, headers=headers, instrument_retirement=retirement,
        DPCM=dpcm, selector=selection, packed_bytes=packed, archive_bytes=sum(packed),
        archive_capacity=10528, archive_fits=sum(packed) <= 10528,
        original_archive_bytes=consumed, output_bank_SHA256s=list(map(H, banks)),
        blockers=['Actual new-score DPCM qualification', 'Full CPU/ISR/native host qualification',
                  'Root identity/menu integration and final delivery'])
    return banks, receipt, items, maps


class ScoreBus(S.ScoreBus):
    """Admit only placed core-score reads; never execute score data.

    Before a candidate indirect reader may consume core score bytes, its PC
    must have been observed reading the authentic original score in the
    parallel oracle. Core accesses outside this child retain their ordinary
    instruction/instrument-data path. Unplaced child accesses are rejected.
    """
    def __init__(self, donor, symbols, engine, score, allowed, *, child=None, reader_pcs=None):
        super().__init__(donor, symbols, engine, score, allowed)
        self.child = child
        self.reader_pcs = reader_pcs if reader_pcs is not None else set()

    def __getitem__(self, at):
        assert isinstance(at, int)
        if self.child and self.child[0] <= at < self.child[1]:
            assert at in self.allowed, ('Unplaced core-score read', hex(self.pc), hex(at))
            assert self.pc not in self.allowed, ('Score data executed', hex(self.pc))
            assert self.pc in self.reader_pcs, ('Unknown core-score reader', hex(self.pc), hex(at))
            self.score_reads.add(at)
            return self.engine[at - 0xc000]
        if 0xa000 <= at < 0xc000:
            self.reader_pcs.add(self.pc)
        return super().__getitem__(at)


def _source_engine(engine, donor, reference, song, items):
    core_at = reference['music_core_file_half_open'][0]
    source = donor[core_at:core_at + 8192]
    out, _ = _dpcm(engine, source, items, current=engine)
    out = bytearray(out)
    row = reference['songs'][song]
    out[S.TABLE + song] = row['bank_tag']
    out[S.TABLE + 60 + song] = row['header_PC'] & 255
    out[S.TABLE + 120 + song] = row['header_PC'] >> 8
    return bytes(out)


def verify(original_banks, revised, receipt, items, maps, donor, reference,
           *, songs=SONGS, ticks=650, max_ticks=20000, complete_extra=True):
    """Compare exact ordered current-core events and full normalized state.

    A separate unmodified original-core run records actual source samples;
    its dependencies must close over the existing adapted kit. Complete
    repeat/stop cycles are required for extra songs when requested. This does
    not qualify native timing, interrupts, waveforms, or hardware listening.
    """
    rows = []
    for song in songs:
        old_engine = _source_engine(original_banks[1], donor, reference, song, items)
        original = ScoreBus(donor, reference['music_symbols'], old_engine,
                            items[song]['bank'], maps[song])
        candidate = ScoreBus(donor, reference['music_symbols'], revised[1], revised[0],
                             maps[song].values(), child=receipt['score_core_child'],
                             reader_pcs=original.reader_pcs)
        S.initialize(original, song)
        S.initialize(candidate, song)
        installed = None
        if song not in EXTRA:
            installed = S.ScoreBus(donor, reference['music_symbols'], original_banks[1],
                                   original_banks[0], range(0xa000, 0xc000))
            S.initialize(installed, song)
        native = C.Bus(donor, reference['music_symbols'])
        symbols = reference['music_symbols']
        C.invoke(native, symbols['songinit'], 254)
        native.ram[0x7802:0x7808] = bytes((255, 254, 255, 255, 255, 255))
        C.invoke(native, symbols['songinit'], song)
        native.ram[symbols['v_cursong']] = song
        digest, samples, seen, repeat = sha256(), Counter(), {}, None
        bound = max_ticks if complete_extra and song in EXTRA else ticks
        for tick in range(bound):
            C.invoke(original, 0xc124)
            C.invoke(candidate, 0xc124)
            if installed is not None:
                C.invoke(installed, 0xc124)
                assert installed.events == original.events, ('Installed primary events', song, tick)
                unchanged = bytearray(original.state)
                unchanged[0x2b] = 5
                assert unchanged[36:] == installed.state[36:], ('Installed primary nonpointer state', song, tick)
            C.invoke(native, symbols['m_play'])
            samples.update(native.DMC)
            assert original.events == candidate.events, ('Ordered events', song, tick)
            expected = S.normalized_state(original.state, maps[song])
            assert expected == bytes(candidate.state), ('Persistent state', song, tick,
                [(i, a, b) for i, (a, b) in enumerate(zip(expected, candidate.state)) if a != b][:12])
            digest.update(json.dumps(original.events, separators=(',', ':')).encode())
            if complete_extra and song in EXTRA:
                key = H(bytes(candidate.state))
                if key in seen:
                    repeat = [seen[key], tick + 1]
                    break
                seen[key] = tick + 1
        needed = {(bank, pc) for bank, pc, *_ in samples}
        missing = sorted(needed - set(Kit.KIT) - set(ADAPTED_ALIASES))
        completed = song not in EXTRA or not complete_extra or repeat is not None
        rows.append(dict(song=song, ticks=tick + 1, repeat=repeat, completed=completed,
            installed_primary_compared=installed is not None,
            ordered_events_SHA256=digest.hexdigest(), source_score_reads=len(original.score_reads),
            placed_score_reads=len(candidate.score_reads),
            actual_DPCM=[list(key) + [count] for key, count in sorted(samples.items())],
            missing_DPCM_samples=[list(key) for key in missing], DPCM_existing_kit_closed=not missing))
    return dict(source_only=True, event_state_comparison_passed=True,
        passed=all(row['completed'] and row['DPCM_existing_kit_closed'] for row in rows),
        rows=rows, native_qualified=False,
        scope='Exact ordered current-core events/full state modulo score pointers; actual original DPCM dependencies against the previously adapted kit. Primary prefixes, complete extra cycles when requested.')


def verify_selector(engine, *, flag_address, flag_mask=128):
    """Relevant flags/X and typed identity classes, entirely in memory."""
    count = 0
    for flags in range(256):
        for index in range(14):
            for variant, mode, hero, alts in ((4, 0, 0, 0), (4, 0, 0, 128),
                    (4, 8, 1, 0), (4, 8, 66, 128), (0, 8, 1, 128), (4, 2, 1, 128)):
                memory = bytearray(65536)
                memory[0xc000:0xe000] = engine
                memory[0x730a], memory[0x7307] = variant, mode
                memory[0x73c9], memory[flag_address] = hero, flag_mask if alts else 0
                memory[0x1fe:0x200] = bytes((0xff, 0x7e))
                cpu = C.Original.CPU(memory=memory, pc=SELECTOR)
                cpu.a, cpu.x, cpu.y, cpu.sp, cpu.p = 0xa7, index, 0x69, 253, flags
                for _ in range(40):
                    if cpu.pc == 0x7f00:
                        break
                    cpu.step()
                else:
                    raise AssertionError(('Selector did not return', cpu.pc))
                chosen = variant == 4 and (hero == 1 if mode == 8 else bool(alts & 128))
                value = (MADELINE if chosen else PRIMARY)[index]
                assert (cpu.a, cpu.x, cpu.y, cpu.sp) == (value, index, 0x69, 255)
                assert cpu.p & 0x4d == flags & 0x4d, ('Selector C/V/I/D', flags, cpu.p)
                expected_NZ = (0x80 if value & 128 else 0) | (2 if value == 0 else 0)
                assert cpu.p & 0x82 == expected_NZ
                count += 1
    return dict(passed=True, cases=count, helper_bytes=53,
                preserved='A result/NZ, X/Y/SP, C/V/I/D')
