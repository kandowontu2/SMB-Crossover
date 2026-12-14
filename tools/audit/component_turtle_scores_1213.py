"""Granted TMNT 9/12/15 score bytes and source/read-boundary qualification.

The component writes the three allocated physical A107 intervals and root's
conditional44B header/envelope-pointer supplement.  All
fixtures and candidate bytes stay in memory; the only output is one receipt.
It does not qualify the roster selector, host lifecycle, IRQ or native audio.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import traceback

import audit_tmnt_full_space_1212 as Graph
import compose_tmnt_packed_1212 as Packed
import optimize_tmnt_reader_1212 as Fast
import recover_music_playlist_followup_parent_1212 as Current
import check_tmnt_kirby_holes_1212 as Holes

A, T, D = Graph.A, Graph.T, Graph.D
ROOT, H, off = T.ROOT, T.H, Packed.off
OUT = ROOT / 'build/turtle-scores-1213/receipt.json'
SONGS = (9, 12, 15)
SPANS = ((107, 0xb01b, 0xb3a0), (107, 0xb6d2, 0xb959), (107, 0xbabb, 0xbdee),
    (104, 0x98d8, 0x98e4), (104, 0x98fc, 0x9908), (104, 0x9920, 0x992c),
    (107, 0xbeb2, 0xbeb6), (107, 0xbec8, 0xbeca), (107, 0xbedc, 0xbede))
SOURCE_SPANS = ((0xb01b, 0xb3a0), (0xb6d2, 0xb959), (0xbabb, 0xbdee),
    (0x92d8, 0x92e4), (0x92fc, 0x9308), (0x9320, 0x932c),
    (0xbeb2, 0xbeb6), (0xbec8, 0xbeca), (0xbedc, 0xbede))
PREIMAGES = (
    '2cdbc5b04ac120a7b6e968d8ae78379b2a3a7b9837f6623a03028c3c14181291',
    'f0aec57f6b6194bb641797fb72fdfe2d06f336c5a6a7635f3db907421d5100f9',
    '6a4276878e27ac5c6dd9b48823cba4d75a08b16463703f0b8a5bad0968002525',
)
LEASE = ROOT / 'docs/qa/tmnt-extra-lease-review-1212.json'
GRANT = ROOT / 'docs/qa/tmnt-extra-music-allocation-1212.md'
LEASE_SHA = '5ec37ec880fc3365798d816e93dc30c0b73d92e967daa450338b878d53030fd1'


def apply(raw):
    """Return only the allocated score spans plus root's conditional44B grant.

    The conditional supplement was granted in the December13 session after
    complete graph discovery: header36B and envelope-pointer8B.  Root owns the
    current registration exclusion and complete Kirby recurrence qualification.
    """
    assert len(raw) == 2097168 and raw[:4] == b'NES\x1a'
    assert H(LEASE.read_bytes()) == LEASE_SHA and GRANT.is_file()
    data = T.original()[2]
    result = bytearray(raw)
    retained = set(Packed.plan()[1])
    kirby = Holes.C.Kirby.V1.source()[0][128:]
    supplemental = set()
    for index, ((bank, lo, hi), (virtual, end)) in enumerate(zip(SPANS, SOURCE_SPANS)):
        start = off(bank, lo)
        payload = data[virtual - 0x8000:end - 0x8000]
        assert len(payload) == hi - lo and Packed.translate(virtual) == lo and Packed.translate(end - 1) == hi - 1
        if index < 3:
            assert H(raw[start:start + hi - lo]) == PREIMAGES[index], ('A107 score preimage', hex(lo), hex(hi))
        else:
            assert all(Holes.proposed(bank, v) for v in range(lo, hi))
            assert not set(range(lo, hi)).intersection(retained | supplemental)
            original = kirby[(bank - 104) * 8192 + (lo & 8191):(bank - 104) * 8192 + (lo & 8191) + hi - lo]
            assert raw[start:start + hi - lo] == original, ('Supplement no longer original Kirby bytes', bank, hex(lo))
            supplemental.update(range(lo, hi))
        result[start:start + hi - lo] = payload
    assert len(supplemental) == 44
    return bytes(result)


def score_graph(data):
    code = T.cfg(data)[0]
    headers = {v['song']: v for v in D.roots(data, T.original()[1])}
    closure, volume_ids, pitch_ids, requests = set(), {0}, {0}, set()
    rows = []
    for song in SONGS:
        header = headers[song]
        own = {0xc018 + song - 1} | set(range(header['header'], header['header'] + 3 * len(header['channels'])))
        row = dict(song=song, request=header['request'], header=header['header'], channels=[])
        for channel in header['channels']:
            n = channel['channel']
            assert n in (0, 1, 2, 3) and channel['first'] >= 0x30
            graph, used, vol, pitch, fx = Graph.finite_score(data, code, channel['pointer'],
                'drum' if n == 3 else 'music', n, header['request'])
            graph.update(channel=n, root=channel['pointer'], read_ranges=T.ranges(used))
            row['channels'].append(graph)
            own.update(used)
            volume_ids.update(v for v in vol if v < 128)
            pitch_ids.update(pitch)
            requests.update(fx)
        row['score_and_header_bytes'] = len(own)
        closure.update(own)
        rows.append(row)
        print('TURTLE_SCORE_GRAPH', song, len(own), flush=True)
    assert requests <= {2, 3, 4, 5, 6, 0x8f}
    autonomous = []
    for request in sorted(requests - {0x8f}):
        at = 0x918b + 3 * request
        assert A.byte(data, at) & 31 == 5
        root = A.word(data, at + 1)
        graph, used, vol, pitch, fx = Graph.finite_score(data, code, root, 'fx5', 5, request)
        assert not vol and not pitch and not fx
        closure.update(range(at, at + 3))
        closure.update(used)
        autonomous.append(dict(graph, request=request, root=root, bytes=len(used)))
    env = {}
    for kind, ids in (('volume', volume_ids), ('pitch', pitch_ids)):
        env[kind] = []
        for value in sorted(ids):
            row, used = A.envelope_window(data, value, kind)
            env[kind].append(row)
            closure.update(used)
    closure.update(Graph.direct_bounds(code))
    closure.update(range(0xc040, 0xc0c1))
    retained = Packed.plan()[0]
    granted = {v for lo, hi in SOURCE_SPANS for v in range(lo, hi)}
    extra = closure - retained
    assert extra <= granted, ('Extra score data outside grant', T.ranges(extra - granted))
    assert not granted.intersection(retained)
    return closure, dict(songs=rows, autonomous_FX=autonomous, envelopes=env,
        volume_ids=sorted(volume_ids), pitch_ids=sorted(pitch_ids), requests=sorted(requests),
        complete_finite_parser_cases=sum(c['native_cases'] for row in rows for c in row['channels']) +
            sum(row['native_cases'] for row in autonomous),
        conditional_source_data_bytes=len(closure), extra_source_bytes=len(extra),
        extra_source_ranges=T.ranges(extra), granted_payload_bytes=len(granted),
        copied_padding_bytes=len(granted - extra),
        all_future_typed_ROM_read_bytes_covered=True)


@lru_cache(None)
def program(raw):
    # Reassemble the exact current player without asking a historical parent
    # composer to treat today's nightly as its old input ROM.
    base = Packed.M.program(Packed.TAGS)
    body, fixed = Fast.reader(base, base['source'])
    def assemble(text):
        return T.assemble(Packed.M.Joint.declarations(base['fields']) + text, Packed.SLOTS)
    p = assemble(body)
    gap = 0xddc5 - p['symbols']['TnNativeInit']
    assert 0 <= gap < 128
    if gap:
        body = Packed.M.one(body, 'TnNativeInit:',
            ' .byte ' + ','.join('$ea' for _ in range(gap)) + '\nTnNativeInit:')
        p = assemble(body)
    gap = 0xdf57 - p['symbols']['TnNativePoll']
    assert 0 <= gap <= 16
    if gap:
        body = Packed.M.one(body, 'TnNativePoll:',
            ' .byte ' + ','.join('$ea' for _ in range(gap)) + '\nTnNativePoll:')
        p = assemble(body)
    p = dict({**base, **p}, fixed=fixed, source=body,
        APIs={name: p['symbols']['TnNative' + name] for name in ('Init', 'Play', 'Poll')})
    assert p['APIs'] == dict(Init=0xddc5, Play=0xde80, Poll=0xdf57)
    # Bind the fixture to the actual current executable and constant table
    # bytes, including every byte the relocation assembler emitted.
    for name, image in p['images'].items():
        pc = Packed.SLOTS[name][0]
        assert raw[off(Packed.C, pc):off(Packed.C, pc) + len(image)] == bytes(image), ('Current C50 differs', name)
    p = dict(p, raw_images=tuple(raw[off(bank, pc):off(bank, pc) + 8192]
        for bank, pc in ((Packed.LOW, 0x8000), (Packed.A, 0xa000))),
        view=raw[off(Packed.C, 0xc000):off(Packed.C, 0xc000) + 8192])
    return p


class Guarded(Packed.M.Memory):
    def __init__(self, data, p, allowed):
        super().__init__(data, p)
        list.__setitem__(self, slice(0xc000, 0xe000), p['view'])
        self.allowed = {Packed.translate(v) for v in allowed}
        for name, image in p['images'].items():
            if name != 'TN_TAIL':
                self.allowed.update(range(Packed.SLOTS[name][0], Packed.SLOTS[name][0] + len(image)))
        self.ROM_reads = set()

    def __getitem__(self, at):
        if isinstance(at, int) and at >= 0x8000:
            assert at in self.allowed, ('Undeclared current score/code read', hex(at), hex(self.current_pc))
            self.ROM_reads.add(at)
            if at >= 0xc000:
                self.reads.add(at)
                return list.__getitem__(self, at)
        return super().__getitem__(at)


def source_call(m, entry, value):
    c = T.NesMPU(memory=m, pc=entry)
    c.a, c.x, c.y, c.p, c.sp = value, 0, 0, 0x24, 0xfd
    list.__setitem__(m, 0x1fe, 0xff)
    list.__setitem__(m, 0x1ff, 0x7e)
    m.events = []
    low = 0xfd
    for _ in range(100000):
        if c.pc == 0x7f00:
            break
        low = min(low, c.sp)
        A.step(c, m)
    else:
        raise AssertionError(('Original source call budget', hex(c.pc)))
    assert c.sp == 255 and low >= 0xd0 and not m.mapper
    return c


def paired(data, raw, closure, calls=8192):
    p = program(raw)
    result, stores, pairs = [], 0, 0
    for song in SONGS:
        old = A.Bus(data, T.cfg(data)[0])
        new = Guarded(data, p, closure | Packed.plan()[0])
        new[3], new[4] = 0xa7, 0x59
        digest, done = sha256(), None
        for tick in range(calls + 1):
            list.__setitem__(new, p['fields']['GuestMixMask'], (0, 8, 15, 255)[tick & 3])
            a = source_call(old, 0xc000 if not tick else 0x8644, song - 1 if not tick else 0)
            b, _, _ = T.call(new, p['APIs']['Play' if tick else 'Init'], 0 if tick else song - 1)
            assert (a.a, a.x, a.y, a.p & 0xcf, a.sp) == (b.a, b.x, b.y, b.p & 0xcf, b.sp), ('Source AXYP/SP', song, tick)
            assert T.projected(old) == T.projected(new), ('All188 source RAM', song, tick)
            assert old.events == new.events and old.apu == new.apu, ('Ordered logical APU', song, tick)
            assert old.data_reads <= closure, ('Source read outside typed closure', song, tick, T.ranges(old.data_reads - closure))
            assert (new[3], new[4]) == (0xa7, 0x59) and new.low == 126
            assert b.sp == 255
            if done is None and not any(list.__getitem__(old, 0x10a + i) for i in range(6)):
                done = tick
            for at, value in old.events:
                digest.update(bytes((at - 0x4000, value)))
            stores += len(old.events)
            pairs += 1
        result.append(dict(song=song, play_calls=calls, first_all_channels_done=done,
            ordered_APU_SHA256=digest.hexdigest(), source_CPU_ROM_data_bytes=len(old.data_reads),
            current_CPU_ROM_data_and_fetch_bytes=len(new.ROM_reads),
            all188_source_RAM_and_ordered_logical_APU_exact=True, borrowed03_04_restored=True))
        print('TURTLE_SCORE_PLAYBACK', song, calls, done, flush=True)
    return dict(passed=True, pairs=pairs, ordered_APU_stores=stores, rows=result)


def boundaries(data, raw, closure):
    p = program(raw)
    m = Guarded(data, p, closure | Packed.plan()[0])
    m.low = p['tags'][0] & 127
    extra = closure - Packed.plan()[0]
    seams = set()
    for lo, hi in SOURCE_SPANS:
        seams.update((lo, hi - 1))
        seams.update(v for v in range(lo, hi) if v & 255 in (0, 255))
    # Padding endpoints are explicitly retained too: test every copied byte,
    # then exercise all 256 flags and Y=0/255 at every lease/page boundary.
    granted = {v for lo, hi in SOURCE_SPANS for v in range(lo, hi)}
    m.allowed.update(Packed.translate(v) for v in granted)
    cases = 0
    for ptr in p['pointers']:
        z = Packed.M.ZP[ptr]
        fixtures = [(v, (v * 207 + ptr) & 255, (v + ptr) & 255) for v in sorted(granted)]
        fixtures += [(v, y, flags) for v in sorted(seams) for y in (0, 255) for flags in range(256)]
        for target, y, flags in fixtures:
            base = target - y
            m[z], m[z + 1] = base & 255, base >> 8
            c = Packed.M.fragment(m, p, p['symbols'][f'TnRead{ptr:02X}'], (0xa7, 0x59, y, flags))
            value = data[target - 0x8000]
            assert (c.a, c.x, c.y, c.p & 0xcf, c.sp) == (value, 0x59, y,
                (flags & 0x4d) | (value & 128) | (2 if not value else 0), 255)
            assert (m[z], m[z + 1]) == (base & 255, base >> 8)
            cases += 1
    return dict(passed=True, cases=cases, copied_bytes=len(granted), needed_extra_bytes=len(extra),
        all256_flags_at_lease_and_page_boundaries=sorted(seams), virtual_pointer_and_X_Y_preserved=True)


def main():
    q = dict(passed=False, source_only=True, ROM_files=0, Mesen=False,
        selector_host_IRQ_native_qualified=False)
    def save():
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(q, separators=(',', ':')) + '\n')
    try:
        raw = Current.ROM.read_bytes()
        assert H(raw) == Current.CURRENT
        data = T.original()[2]
        image = apply(raw)
        q.update(parent_SHA256=H(raw), candidate_SHA256=H(image), spans=SPANS,
            source_NSF_SHA256=H(T.original()[1]),
            changed_bytes=sum(a != b for a, b in zip(raw, image)))
        assert all(a == b or any(off(bank, lo) <= i < off(bank, hi) for bank, lo, hi in SPANS)
            for i, (a, b) in enumerate(zip(raw, image)))
        closure, q['graph'] = score_graph(data)
        save()
        q['playback'] = paired(data, image, closure)
        save()
        q['boundaries'] = boundaries(data, image, closure)
        q.update(passed=True,
            scope='Three allocated A107 score spans plus root conditional44B supplement; complete finite source graphs plus bounded whole-driver replay and actual-current reader boundary fixtures. '
                'No roster selection, host lifecycle, mapper IRQ, physical DMC or native/emulator qualification.',
            bindings={str(p.relative_to(ROOT)): H(p.read_bytes()) for p in (
                Path(__file__), Path(Graph.__file__), Path(A.__file__), Path(T.__file__), Path(D.__file__),
                Path(Packed.__file__), Path(Fast.__file__), LEASE, GRANT, Packed.FULL, T.original()[0])})
    except BaseException as error:
        q['failure'] = dict(error=repr(error), traceback=traceback.format_exc())
        raise
    finally:
        q['writer_stopped'] = True
        save()
        print('TURTLE_SCORES_RECEIPT', q.get('passed'), H(OUT.read_bytes()), flush=True)


if __name__ == '__main__':
    main()
