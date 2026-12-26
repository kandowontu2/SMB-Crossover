"""Compact only the supplied Celeste score bytes in the existing WRAM5 bank.

Pure in-memory API: no installer, ROM writer, assembler, emulator or allocation.
Complete original pattern streams may share identical suffixes at token
boundaries. Sequence records and every pattern byte retain their semantics.
The current engine/host is preserved except for its three song-pointer tables.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re
import random

import component_celeste_native_1212 as C
import plan_celeste_dmc_entry_1225 as P
from component_fast_music_1214 import encode

TABLE = 6649
ENGINE_PIN = '44054fdc30500faf63d12d370de3899096bc2cb8ab4b32afcd2984d94799b448'
CURRENT = (23, 2, 25, 48, 58, 25, 44, 32, 32, 35, 10, 32, 35, 9)
SONGS = (23, 2, 25, 27, 58, 44, 32, 35, 10, 9)
DEFAULT_LAYOUT = 'song:2,10,35,25,9,58,27,32,44,23'
H = lambda b: sha256(b).hexdigest()


def sequence_graph(bank, base, low, high):
    """Typed header/sequence reader closure; pointers are big endian here."""
    def get(pc):
        assert low <= pc < high, ('Sequence outside source', hex(pc))
        return bank[pc - 0xa000]
    fields = [(base + 7 + i, base + i, 'sequence') for i in range(7)]
    pending = [get(h) * 256 + get(l) for h, l, _ in fields]
    records = {}
    patterns = set()
    while pending:
        pc = pending.pop()
        if pc in records:
            continue
        start = pc
        v = get(pc)
        if v == 0x3e:
            pc += 1
        elif 0x3e < v < 0x80:
            target = get(pc + 1) * 256 + get(pc + 2)
            fields.append((pc + 1, pc + 2, 'sequence'))
            pending.append(target)
            pc += 3
        else:
            if 0x20 <= v < 0x3e:
                pc += 1
            if get(pc) < 0x80:
                pc += 1
            assert get(pc) >= 0x80
            target = get(pc) * 256 + get(pc + 1)
            patterns.add(target)
            fields.append((pc, pc + 1, 'pattern'))
            pc += 2
            pending.append(pc)
        for at in range(start, pc):
            get(at)
        records[start] = pc
    return fields, records, patterns


def pattern_stream(bank, pc, low, high):
    """Karmic effect grammar from the supplied core and 6000-7FFF.65s.

    No pattern effect contains an address. Gxx consumes one argument; 3xx
    consumes two; single-channel echo consumes three when enabled, one when
    disabled; the remaining $56..$63 effects consume one. The terminator is
    recognized only at an opcode boundary, never inside an effect argument.
    """
    start = pc
    boundaries = set()
    while True:
        assert low <= pc < high, ('Pattern outside source', hex(start), hex(pc))
        boundaries.add(pc - start)
        v = bank[pc - 0xa000]
        if v == 0x55:
            pc += 1
            break
        if v == 0x54 or 0x56 <= v <= 0x63:
            n = 3 if v == 0x5d else 4 if v == 0x61 and bank[pc + 1 - 0xa000] else 2
        else:
            assert v < 0x54 or v >= 0x6b, ('Unknown pattern opcode', hex(pc), v)
            n = 1
        assert pc + n <= high
        pc += n
    return bank[start - 0xa000:pc - 0xa000], boundaries


def merge_spans(spans):
    out = []
    for low, high in sorted(spans):
        if out and low <= out[-1][1]:
            out[-1][1] = max(high, out[-1][1])
        else:
            out.append([low, high])
    return out


def dpcm_tables(core, origin):
    """Bind the eight data arrays through their actual typed reader opcodes."""
    expression = b'\xbd(..)\x8d\x10\x40\xbd(..)\x8d\x12\x40\xbd(..)\x8d\x13\x40\xbd(..)'
    matches = list(re.finditer(expression, core, re.S))
    assert len(matches) == 2
    tables = {}
    for kind, match, count in (('p', matches[0], 38), ('n', matches[1], 126)):
        tables[kind] = [int.from_bytes(value, 'little') + (42 if kind == 'p' else 0) - origin
                        for value in match.groups()]
        assert all(b - a == count for a, b in zip(tables[kind], tables[kind][1:]))
        assert 0 <= tables[kind][0] < tables[kind][-1] + count < TABLE
    return tables


def retire_dpcm(engine, items):
    """Retire only source-bound data entries outside a conservative closure.

    Every reachable DPCM-channel sequence contributes every note and explicit
    transpose. Every channel contributes every possible dpcmins effect. Their
    Cartesian product is deliberately conservative across tracks, repeats,
    row delays, events and any prior active song. Zero/null entries remain.
    """
    import component_celeste_dmc_1214 as Kit
    _, _, source_core, *_ = C.inputs()
    original = dpcm_tables(source_core, 0x8000)
    current = dpcm_tables(engine, 0xc000)
    # Actual reader operands bind each of the same eight original arrays.
    # The installed three-extra-song revision expanded its kit aliases; its
    # complete input engine is pinned by transform before table relocation.
    # No opcode, instrument program, score vector or adjacent data is retired.
    for kind, count in (('n', 126), ('p', 38)):
        old = [bytearray(source_core[at:at + count]) for at in original[kind]]
        expected = [bytearray(values) for values in old]
        expected[1] = bytearray((v + 128) & 255 for v in old[1])
        for i in range(count):
            key = old[3][i], 0xc000 + 64 * old[1][i]
            slot = Kit.KIT.index(key) if key in Kit.KIT else Kit.ALIASES.get(key)
            if slot is not None:
                expected[1][i] = (Kit.BASE - 0xc000) // 64 + slot
                expected[2][i] = min(3, old[2][i])
                expected[3][i] = 253
        assert all(a - b == 2 for a, b in zip(current[kind], original[kind]))
        assert engine[current[kind][0]:current[kind][0] + count] == bytes(expected[0])

    instruments = {0}
    notes = set()
    transposes = {0}
    for song, item in items.items():
        bank = item['bank']
        for blob, boundaries in item['patterns'].values():
            instruments.update(blob[pos + 1] for pos in boundaries if blob[pos] == 0x62)
        base = item['base']
        pc = bank[base + 13 - 0xa000] * 256 + bank[base + 6 - 0xa000]
        seen = set()
        while pc not in seen:
            seen.add(pc)
            v = bank[pc - 0xa000]
            if v == 0x3e:
                break
            if 0x3e < v < 0x80:
                pc = bank[pc + 1 - 0xa000] * 256 + bank[pc + 2 - 0xa000]
                continue
            if 0x20 <= v < 0x3e:
                pc += 1
            if bank[pc - 0xa000] < 0x80:
                transposes.add((bank[pc - 0xa000] - 0x10) & 255)
                pc += 1
            target = bank[pc - 0xa000] * 256 + bank[pc + 1 - 0xa000]
            blob, boundaries = item['patterns'][target]
            assert all(blob[pos] != 0x52 for pos in boundaries), ('DPCM echo needs a wider closure', song)
            notes.update(blob[pos] for pos in boundaries if blob[pos] < 0x50)
            pc += 2
    actual_notes = {((note + tpose) & 255) if note < 42 else note
                    for note in notes for tpose in transposes}
    live = {'n': {0, 42, 84}, 'p': {12, 13}}
    for note in actual_notes:
        if note >= 0x50:
            continue
        if note >= 42:
            i = note - 42
            assert i < 38
            live['p'].add(i)
            if engine[current['p'][3] + i] >= 128:
                continue
            carry = 1
        else:
            carry = 0
        for instrument in instruments:
            i = (note + instrument + carry) & 255
            assert i < 126, ('DPCM melodic read outside declared tables', i)
            live['n'].add(i)
    code = bytearray(engine)
    changed = []
    for kind, count in (('n', 126), ('p', 38)):
        for base in current[kind]:
            for i in range(count):
                if i not in live[kind]:
                    if code[base + i]:
                        changed.append(base + i)
                    code[base + i] = 0
    return bytes(code), dict(note_opcodes=sorted(notes), transpose_bytes=sorted(transposes),
                             instrument_offsets=sorted(instruments), live_indices={k: sorted(v) for k, v in live.items()},
                             table_offsets=current, changed_data_bytes=len(changed),
                             changed_data_offsets=changed,
                             source_table_offsets=original,
                             input_table_SHA256s={k: [H(engine[at:at + (126 if k == 'n' else 38)]) for at in v] for k, v in current.items()},
                             proof='Complete typed sequence/pattern closure; conservative Cartesian note/transpose/instrument domain. Zero/null slots preserved. Exact installed engine pinned; source-identical table lengths and frequency bytes bound through all eight actual reader operands.')


def transform(banks, donor=None, layout=DEFAULT_LAYOUT):
    """Return [score, engine], receipt, and private relocation maps.

    The caller composes its own separately qualified host and archive. Every
    changed score pointer is derived from the exact current table or the
    authenticated original song27. Retired48 is removed from this producer;
    other table entries remain literal, including the source-only old48 row.
    """
    assert len(banks) == 2 and all(len(b) == 8192 for b in banks)
    score, engine = map(bytes, banks)
    assert H(engine) == ENGINE_PIN
    assert engine[TABLE:TABLE + 60].count(5) >= 10
    assert engine[0x1ca8:0x1cb6] == bytes(CURRENT)
    ref, source, *_ = C.inputs()
    if donor is not None:
        assert donor == source
    original = ref['songs'][27]
    assert (original['bank_tag'], original['header_PC']) == (0xa4, 0xb600)
    sourcebank = source[16 + 36 * 8192:16 + 37 * 8192]
    assert H(sourcebank) == original['score_bank_SHA256']
    starts = {song: engine[TABLE + 60 + song] + 256 * engine[TABLE + 120 + song]
              for song in dict.fromkeys(CURRENT)}
    assert min(starts.values()) == 0xa000
    ends = {base: next((n for n in sorted(starts.values()) if n > base), 0xa000 + 7861)
            for base in starts.values()}
    assert ends[max(starts.values())] == 0xa000 + 7861
    items = {}
    for song in SONGS:
        row = ref['songs'][song]
        at = 16 + (row['bank_tag'] & 127) * 8192
        bank = source[at:at + 8192]
        assert H(bank) == row['score_bank_SHA256']
        base = row['header_PC']
        low, high = 0xa000, 0xc000
        fields, records, patterns = sequence_graph(bank, base, low, high)
        controls = merge_spans([(base, base + 14)] + list(records.items()))
        parsed = {pc: pattern_stream(bank, pc, low, high) for pc in patterns}
        for pc, (blob, _) in parsed.items():
            assert not any(max(pc, a) < min(pc + len(blob), b) for a, b in controls)
        items[song] = dict(bank=bank, base=base, high=high, fields=fields,
                           controls=controls, patterns=parsed)

    all_patterns = [(song, pc, blob, bounds, {i: i for i in range(len(blob))})
                    for song, item in items.items()
                    for pc, (blob, bounds) in item['patterns'].items()]
    # Larger patterns first allow an exact suffix stream to use the same
    # terminal bytes. The destination is also an authenticated token boundary.
    all_patterns.sort(key=lambda row: (-len(row[2]), SONGS.index(row[0]), row[1]))
    pool = []
    aliases = {}
    shared = 0
    for song, pc, blob, bounds, _ in all_patterns:
        match = None
        for index, (prior, prior_bounds, _, _) in enumerate(pool):
            delta = len(prior) - len(blob)
            if delta >= 0 and delta in prior_bounds and prior[delta:] == blob:
                match = (index, delta)
                break
        if match is None:
            match = (len(pool), 0)
            pool.append((blob, bounds, song, pc))
        else:
            shared += len(blob)
        aliases[song, pc] = match

    units = []
    for song, item in items.items():
        for low, high in item['controls']:
            units.append(('control', song, low, item['bank'][low - 0xa000:high - 0xa000]))
    units.extend(('pattern', index, pc, blob) for index, (blob, _, song, pc) in enumerate(pool))
    def order(unit):
        kind, key, pc, blob = unit
        song = key if kind == 'control' else pool[key][2]
        song_order = tuple(int(value) for value in layout[5:].split(',')) if layout.startswith('song:') else SONGS
        assert set(song_order) == set(SONGS) and len(song_order) == len(SONGS)
        natural = (song_order.index(song), pc)
        if layout == 'song' or layout.startswith('song:'):
            return natural
        if layout == 'song-reverse':
            return (-natural[0], natural[1])
        mode, _, how = layout.partition('-')
        priority = int((kind == 'pattern') == (mode == 'controls'))
        pattern_key = natural if how == 'natural' else (blob,) if how == 'lex' else (-len(blob), blob) if how == 'long' else (len(blob), blob)
        return (priority, natural if kind == 'control' else pattern_key)
    units.sort(key=order)
    out = bytearray()
    maps = {song: {} for song in SONGS}
    destinations = {}
    for kind, key, pc, blob in units:
        target = 0xa000 + len(out)
        out.extend(blob)
        if kind == 'pattern':
            destinations[key] = target
        else:
            maps[key].update((pc + offset, target + offset) for offset in range(len(blob)))
    for song, pc, blob, _, address_map in all_patterns:
        index, delta = aliases[song, pc]
        target = destinations[index] + delta
        for offset, new_offset in address_map.items():
            old = pc + offset
            if old in maps[song]:
                # Overlapping original streams must retain one address alias.
                assert maps[song][old] == target + new_offset
            maps[song][old] = target + new_offset
    new_headers = {song: maps[song][item['base']] for song, item in items.items()}

    for song, item in items.items():
        for hi, lo, kind in item['fields']:
            target = item['bank'][hi - 0xa000] * 256 + item['bank'][lo - 0xa000]
            new = maps[song][target]
            out[maps[song][hi] - 0xa000] = new >> 8
            out[maps[song][lo] - 0xa000] = new & 255
    used = len(out)
    assert used <= 8192, ('WRAM5 overflow', used)
    code = bytearray(engine)
    changed = set()
    for song, target in new_headers.items():
        for at, value in ((TABLE + song, 5), (TABLE + 60 + song, target & 255),
                          (TABLE + 120 + song, target >> 8)):
            code[at] = value
            changed.add(at)
    for at in (TABLE + 48, TABLE + 60 + 48, TABLE + 120 + 48):
        code[at] = 0
        changed.add(at)
    # Exactly the authenticated Castle role changes; the other thirteen
    # normal host producer bytes remain literal.
    code[0x1cab] = 27
    changed.add(0x1cab)
    assert all(a == b or i in changed for i, (a, b) in enumerate(zip(engine, code)))
    code, dpcm = retire_dpcm(bytes(code), items)
    allowed_engine_changes = changed | set(dpcm['changed_data_offsets'])
    assert all(a == b or i in allowed_engine_changes for i, (a, b) in enumerate(zip(engine, code)))
    revised = [bytes(out).ljust(8192, b'\0'), code]
    sizes = [len(encode(b)) for b in revised]
    receipt = dict(source_only=True, layout=layout, plain_storage_effect_normalization=False,
                   normalized_pattern_bytes_saved=0,
                   old_score_used=7861, removed_song=48,
                   added_song=27, original_chase_bytes=935, score_used=used,
                   shared_pattern_bytes=shared, patterns=len(all_patterns),
                   unique_patterns=len(pool), packed_bytes=sizes,
                   archive_bytes=sum(sizes), archive_capacity=10528,
                   headers=new_headers, source_SHA256=H(source),
                   DPCM_data_retirement=dpcm,
                   changed_engine_offsets=[i for i, (a, b) in enumerate(zip(engine, code)) if a != b],
                   input_bank_SHA256s=list(map(H, banks)),
                   output_bank_SHA256s=list(map(H, revised)))
    return revised, receipt, items, maps


def compact_banks(banks):
    """Production composition API; exact patterns, fixed qualified layout."""
    revised, receipt, _, _ = transform(banks)
    assert not receipt['plain_storage_effect_normalization']
    return revised, receipt


class ScoreBus(C.Original.Bus):
    """Current core with idle APU status and bounded score-reader closure."""
    def __init__(self, donor, symbols, engine, score, allowed):
        super().__init__(donor, symbols)
        self.engine = engine
        self.score = score
        self.allowed = set(allowed)
        self.state = bytearray(0x300)
        self.score_reads = set()

    def __getitem__(self, at):
        assert isinstance(at, int)
        if 0xdd00 <= at < 0xe000:
            return self.state[at - 0xdd00]
        if 0xc000 <= at < 0xdd00:
            return self.engine[at - 0xc000]
        if 0xa000 <= at < 0xc000:
            assert at in self.allowed, ('Unclosed score read', hex(self.pc), hex(at))
            self.score_reads.add(at)
            return self.score[at - 0xa000]
        return super().__getitem__(at)

    def __setitem__(self, at, value):
        if 0xdd00 <= at < 0xe000:
            self.state[at - 0xdd00] = value & 255
            if 0xdeb0 <= at < 0xdec0:
                self.events.append((at, value & 255))
            return
        return super().__setitem__(at, value)


def initialize(bus, song):
    C.invoke(bus, 0xc6cd, 254)
    bus.state[2:8] = bytes((255, 254, 255, 255, 255, 255))
    C.invoke(bus, 0xc6cd, song)
    bus.state[0x18f] = song


def normalized_state(state, mapping):
    out = bytearray(state)
    for lo, hi in ((8, 15), (22, 29)):
        for channel in range(7):
            old = out[lo + channel] + 256 * out[hi + channel]
            if old:
                assert old in mapping, ('Unclosed persistent pointer', hex(old))
                target = mapping[old]
                out[lo + channel], out[hi + channel] = target & 255, target >> 8
    out[0x2b] = 5
    return bytes(out)


def verify(banks, revised, items, maps, ticks=650, chase_ticks=10800):
    """Compare exact current-core events/state with authentic supplied scores.

    A separate original-core chase run records original DPCM dependencies.
    CPU fixtures remain in memory; only compact aggregate rows are returned.
    No waveform, hardware timing, or final host qualification is implied.
    """
    ref, donor, *_ = C.inputs()
    rows = []
    for song in SONGS:
        old_code = bytearray(banks[1])
        row = ref['songs'][song]
        old_code[TABLE + song] = row['bank_tag']
        old_code[TABLE + 60 + song] = row['header_PC'] & 255
        old_code[TABLE + 120 + song] = row['header_PC'] >> 8
        a = ScoreBus(donor, ref['music_symbols'], bytes(old_code), items[song]['bank'], maps[song])
        b = ScoreBus(donor, ref['music_symbols'], revised[1], revised[0], maps[song].values())
        installed = ScoreBus(donor, ref['music_symbols'], banks[1], banks[0], range(0xa000, 0xc000)) if song != 27 else None
        initialize(a, song)
        initialize(b, song)
        if installed is not None:
            initialize(installed, song)
        digest = sha256()
        actual_ticks = chase_ticks if song == 27 else ticks
        counts = Counter()
        seen = {}
        repeat = None
        for tick in range(actual_ticks):
            C.invoke(a, 0xc124)
            C.invoke(b, 0xc124)
            if installed is not None:
                C.invoke(installed, 0xc124)
                assert installed.events == a.events, ('Installed/source ordered events', song, tick)
                expected_installed = bytearray(a.state)
                expected_installed[0x2b] = 5
                assert expected_installed[36:] == installed.state[36:], ('Installed/source nonpointer state', song, tick)
            assert a.events == b.events, ('Ordered events', song, tick)
            expected = normalized_state(a.state, maps[song])
            assert expected == bytes(b.state), ('Driver state', song, tick,
                [(i, x, y) for i, (x, y) in enumerate(zip(expected, b.state)) if x != y][:12])
            digest.update(json.dumps(a.events, separators=(',', ':')).encode())
            counts.update(at for at, _ in a.events)
            if song == 27:
                key = bytes(b.state)
                if key in seen:
                    repeat = (seen[key], tick + 1)
                    break
                seen[key] = tick + 1
        rows.append(dict(song=song, ticks=tick + 1, repeat=repeat,
                         ordered_events_SHA256=digest.hexdigest(),
                         source_read_bytes=len(a.score_reads),
                         compact_read_bytes=len(b.score_reads), register_writes=dict(counts)))
        print('verified', song, tick + 1, repeat, flush=True)

    import component_celeste_dmc_1214 as Kit
    native = C.Bus(donor, ref['music_symbols'])
    sy = ref['music_symbols']
    C.invoke(native, sy['songinit'], 254)
    native.ram[0x7802:0x7808] = bytes((255, 254, 255, 255, 255, 255))
    C.invoke(native, sy['songinit'], 27)
    native.ram[sy['v_cursong']] = 27
    samples = Counter()
    for _ in range(next(row['ticks'] for row in rows if row['song'] == 27)):
        C.invoke(native, sy['m_play'])
        samples.update(native.DMC)
    needed = {(bank, pc) for bank, pc, *_ in samples}
    supported = set(Kit.KIT) | set(Kit.ALIASES)
    assert needed <= supported, ('Unfunded chase DPCM dependency', sorted(needed - supported))
    return dict(rows=rows, chase_DPCM=[list(key) + [n] for key, n in sorted(samples.items())],
                chase_existing_kit_closed=True,
                scope='Exact current-core ordered events and persistent state modulo relocated score pointers; original chase sample dependencies. Idle DMC status; native host and waveform checks separate.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rom', type=Path, default=Path.home() / 'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--layouts', action='store_true')
    parser.add_argument('--search', type=int, default=0)
    parser.add_argument('--layout', default=DEFAULT_LAYOUT)
    parser.add_argument('--ticks', type=int, default=650)
    parser.add_argument('--chase-ticks', type=int, default=10800)
    args = parser.parse_args()
    raw = args.rom.read_bytes()
    banks, consumed = P.decode_candidate(raw)
    if args.search:
        import component_celeste_trill_1226 as Pulse
        rng = random.Random(1226)
        best = None
        for trial in range(args.search):
            order = list(SONGS)
            rng.shuffle(order)
            layout = 'song:' + ','.join(map(str, order))
            revised, receipt, _, _ = transform(banks, layout=layout)
            final, _ = Pulse.pulse_banks(revised)
            size = sum(len(encode(b)) for b in final)
            if best is None or size < best[0]:
                best = (size, layout)
                print('best', trial, size, layout, flush=True)
        print('selected', best, flush=True)
        return
    if args.layouts:
        import component_celeste_trill_1226 as Pulse
        for layout in ('song', 'song-reverse', 'controls-natural', 'controls-lex',
                       'controls-long', 'controls-short', 'patterns-natural',
                       'patterns-lex', 'patterns-long', 'patterns-short'):
            revised, receipt, _, _ = transform(banks, layout=layout)
            final, _ = Pulse.pulse_banks(revised)
            print(layout, receipt['score_used'], receipt['archive_bytes'],
                  sum(len(encode(b)) for b in final), flush=True)
        return
    revised, receipt, items, maps = transform(banks, layout=args.layout)
    if args.verify:
        receipt['CPU'] = verify(banks, revised, items, maps, args.ticks, args.chase_ticks)
    receipt.update(ROM_SHA256=H(raw), old_archive_bytes=consumed,
                   scope='Static grammar closure and exact suffix sharing; ' + ('source CPU verified; native checks separate.' if args.verify else 'CPU and native checks pending.'))
    import component_celeste_trill_1226 as Pulse
    final, _ = Pulse.pulse_banks(revised)
    receipt['combined_pulse_archive_bytes'] = sum(len(encode(b)) for b in final)
    candidate, packet = Pulse.pack(raw, final)
    receipt.update(combined_candidate_SHA256=H(candidate),
                   combined_bank_SHA256s=list(map(H, final)),
                   exact_archive_inverse=True, archive_remaining=packet['reserved_tail'])
    brief = {k: v for k, v in receipt.items() if k not in ('DPCM_data_retirement', 'CPU', 'changed_engine_offsets')}
    brief['DPCM_live_indices'] = receipt['DPCM_data_retirement']['live_indices']
    if 'CPU' in receipt:
        brief['CPU'] = dict(rows=[{k: v for k, v in row.items() if k != 'register_writes'} for row in receipt['CPU']['rows']],
                            chase_DPCM=receipt['CPU']['chase_DPCM'], chase_existing_kit_closed=True)
    print(json.dumps(brief, separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()
