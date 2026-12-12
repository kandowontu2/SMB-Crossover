"""Five original TMNT area streams: typed read closure, not a host grant.

No NSF/ROM output. Count virtual source data separately from relocated code.
Every finite score node is checked against the original CPU parser. Envelopes
retain all256 possible Y offsets, rather than infer absence from a prefix.
Bounded whole-driver prefixes independently check read-set containment.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import traceback

import relocate_tmnt_original_music_1211 as T
import close_tmnt_dmc_descriptors_1211 as D
import propose_tmnt_music_roles_v2_1211 as R

ROOT, H = T.ROOT, T.H
OUT = ROOT / 'build/tmnt-area-space-1212/receipt.json'
T_SHA = '0e041df40d71afb9524888304cce7df8596eab9b96c5e8eda57d17e6b1afba6d'
DMC_SHA = '621b84748e0019837acd41ffe5c17ad93995a72503f3b170c8b5d048e66e1e86'
AREA = ('normal', 'water', 'underground', 'castle', 'bonus')
READ_NAMES = {'LDA', 'LDX', 'LDY', 'ADC', 'SBC', 'AND', 'ORA', 'EOR', 'CMP', 'CPX', 'CPY', 'BIT'}


def byte(data, at):
    assert 0x8000 <= at < 0x8000 + len(data), ('Data extent', hex(at))
    return data[at - 0x8000]


def word(data, at):
    return byte(data, at) | byte(data, at + 1) << 8


def score_step(data, state, kind, channel):
    pc, ret, loop, counter = state
    op = byte(data, pc)
    reads = {pc}
    instrument = pitch = request = None
    if op >= 0xfb:
        sub = op & 15
        if sub == 11:
            nxt = (pc + 1, ret, pc + 1, counter)
        elif sub == 13:
            reads.update((pc + 1, pc + 2))
            nxt = (word(data, pc + 1), pc + 3, loop, counter)
        elif sub == 14:
            reads.add(pc + 1)
            count = byte(data, pc + 1)
            counter = (counter + 1) & 255
            if counter == count:
                nxt = (pc + 2, ret, loop, 0)
            elif ((counter - count) & 255) & 128:
                assert loop, ('Unbound loop', state)
                nxt = (loop, ret, loop, counter)
            else:
                reads.update((pc + 2, pc + 3))
                nxt = (word(data, pc + 2), ret, loop, (counter - 1) & 255)
        else:
            assert sub == 15
            nxt = (ret, 0, loop, counter) if ret else None
    elif kind == 'fx5':
        length = 1
        if 0 < op < 0x10:
            reads.add(pc + 1)
            length = 2 if byte(data, pc + 1) == 0 else 1
        reads.update(range(pc, pc + length))
        nxt = (pc + length, ret, loop, counter)
    else:
        high, sub = op >> 4, op & 15
        if high == 15:
            # F0..FA/FC are one-byte commands. FB/FD/FE/FF above.
            length = 1
        elif kind == 'drum':
            length = 1
            if high < 12:
                request = byte(data, 0x89c1 + high)
        elif high == 13:
            assert channel in (0, 1, 2)
            length = 2 if channel == 2 else 4
            if channel < 2:
                instrument = byte(data, pc + 2)
        elif high == 14:
            assert sub <= 12, ('Reserved original music command', hex(pc), hex(op))
            length = 1 if sub < 6 else 2
            if sub == 7:
                instrument = byte(data, pc + 1)
            if sub == 11 and byte(data, pc + 1):
                length = 3
                pitch = byte(data, pc + 2)
        else:
            length = 1
        reads.update(range(pc, pc + length))
        nxt = (pc + length, ret, loop, counter)
    return nxt, reads, instrument, pitch, request


def envelope_step(data, pointer, state):
    index, loop, counter = state
    at = pointer + index
    op = byte(data, at)
    reads = {at}
    if op < 0xfb:
        nxt = ((index + 1) & 255, loop, counter)
    elif op < 0xfe:
        index = (index + 1) & 255
        nxt = (index, index, counter)
    elif op == 0xfe:
        reads.add(pointer + ((index + 1) & 255))
        count = byte(data, pointer + ((index + 1) & 255))
        counter = (counter + 1) & 255
        nxt = (((index + 2) & 255), 0, 0) if counter == count else (loop, loop, counter)
    else:
        nxt = None
    return nxt, reads


class Bus(T.Memory):
    def __init__(self, data, code):
        super().__init__(data)
        self.code = code
        self.data_reads = set()
        self.by_site = {}
        self.score_reads = set()
        self.env_reads = set()
        self.pending = None
        self.observed = False

    def __getitem__(self, at):
        if isinstance(at, int) and at == self.pending:
            self.observed = True
            self.data_reads.add(at)
            self.by_site.setdefault(self.current_pc, set()).add(at)
            q = self.code[self.current_pc]
            if q['mode'] == 'iny' and q['value'] == 0xe0:
                self.score_reads.add(at)
            if q['mode'] == 'iny' and q['value'] == 0xe2:
                self.env_reads.add(at)
        return super().__getitem__(at)


def step(cpu, bus):
    pc = cpu.pc
    q = bus.code[pc]
    bus.current_pc = pc
    bus.pending = None
    bus.observed = False
    if q['name'] in READ_NAMES:
        v, mode = q['value'], q['mode']
        if mode in ('abs', 'abx', 'aby'):
            at = (v + (cpu.x if mode == 'abx' else cpu.y if mode == 'aby' else 0)) & 65535
            if at >= 0x8000:
                bus.pending = at
        elif mode == 'iny':
            at = ((list.__getitem__(bus, v) | list.__getitem__(bus, (v + 1) & 255) << 8) + cpu.y) & 65535
            assert 0x8000 <= at < 0xc118, ('Typed indirect domain', hex(pc), hex(at))
            bus.pending = at
    cpu.step()
    if bus.pending is not None:
        assert bus.observed, ('Observer did not see operand read', hex(pc), hex(bus.pending))
    bus.pending = None


def fixture(data, code, entry):
    m = Bus(data, code)
    c = T.NesMPU(memory=m, pc=entry)
    c.a, c.x, c.y, c.p, c.sp = 0, 0, 0, 0x24, 0xfd
    list.__setitem__(m, 0x1fe, 0xff)
    list.__setitem__(m, 0x1ff, 0x7e)
    return m, c


def source_score(data, code, state, kind, channel, request, flags):
    pc, ret, loop, counter = state
    head = 0x8951 if kind == 'drum' else 0x89cd if kind == 'fx5' else 0x8925
    m, c = fixture(data, code, head)
    m[0x192], m[0x193] = channel, 12 if channel == 5 else channel * 4
    m[0x10a + channel], m[0x110 + channel] = request, 1
    m[0x116 + channel] = (flags & 0xf6) | (8 if ret else 0) | (1 if kind == 'fx5' else 0)
    m[0x11c + channel] = counter
    for lo, hi, value in ((0x122, 0x128, pc), (0x12e, 0x134, loop), (0x13a, 0x140, ret)):
        m[lo + channel], m[hi + channel] = value & 255, value >> 8
    m[0xe0], m[0xe1] = pc & 255, pc >> 8
    c.x = channel
    reentered = False
    for n in range(20000):
        if c.pc == 0x7f00:
            break
        if n and c.pc == head:
            reentered = True
            break
        step(c, m)
    else:
        raise AssertionError(('Source score transition budget', kind, channel, state, hex(c.pc)))
    assert not m.mapper
    def pair(lo, hi):
        return list.__getitem__(m, lo + channel) | list.__getitem__(m, hi + channel) << 8
    if not list.__getitem__(m, 0x10a + channel):
        nxt = None
    else:
        cursor = ((list.__getitem__(m, 0xe0) | list.__getitem__(m, 0xe1) << 8) + c.y) & 65535 if reentered else pair(0x122, 0x128)
        nxt = (cursor, pair(0x13a, 0x140) if list.__getitem__(m, 0x116 + channel) & 8 else 0,
               pair(0x12e, 0x134), list.__getitem__(m, 0x11c + channel))
    return nxt, m.score_reads


def source_envelope(data, code, instrument, pointer, state, kind):
    index, loop, counter = state
    m, c = fixture(data, code, 0x86f3 if kind == 'volume' else 0x8857)
    m[0x192], m[0x193] = 0, 0
    if kind == 'volume':
        m[0x164], m[0x168], m[0x16c], m[0x16a] = instrument, index, loop, counter
        offsets, head = (0x168, 0x16c, 0x16a), 0x8702
    else:
        m[0x184], m[0x186], m[0x188], m[0x18a] = instrument, index, loop, counter
        m[0x182] = 1
        offsets, head = (0x186, 0x188, 0x18a), 0x8866
    seen = False
    for _ in range(10000):
        if c.pc == 0x7f00:
            break
        if c.pc == head:
            if seen:
                break
            seen = True
        step(c, m)
    else:
        raise AssertionError(('Source envelope budget', kind, instrument, state, hex(c.pc)))
    assert seen
    nxt = None if byte(data, pointer + index) == 0xff else tuple(list.__getitem__(m, at) for at in offsets)
    return nxt, m.env_reads


def finite_score(data, code, root, kind, channel, request):
    state, seen, reads = (root, 0, 0, 0), set(), set()
    instruments, pitches, requests = set(), set(), set()
    cases = 0
    while state is not None and state not in seen:
        assert len(seen) < 12000
        seen.add(state)
        nxt, used, instrument, pitch, drum_request = score_step(data, state, kind, channel)
        for flags in (0, 0xf6):
            actual, actual_reads = source_score(data, code, state, kind, channel, request, flags)
            assert actual == nxt, ('Score control', kind, channel, state, nxt, actual, flags)
            assert actual_reads == used, ('Score reader', kind, channel, state, sorted(used ^ actual_reads), flags)
            cases += 1
        reads.update(used)
        if instrument is not None:
            instruments.add(instrument)
        if pitch is not None:
            pitches.add(pitch)
        if drum_request is not None:
            requests.add(drum_request)
        state = nxt
    return dict(states=len(seen), ending='cycle' if state else 'terminal', native_cases=cases), reads, instruments, pitches, requests


def envelope_window(data, instrument, kind):
    table = 0xbeb0 if kind == 'volume' else 0xbee2
    slot = table + 2 * instrument
    assert (0 <= instrument < 25) if kind == 'volume' else (0 <= instrument < 8)
    pointer = word(data, slot)
    assert 0xbef2 <= pointer < 0xc000
    reads = {slot, slot + 1} | set(range(pointer, pointer + 256))
    assert pointer + 256 <= 0xc118
    return dict(instrument=instrument, pointer=pointer, retained_Y_offsets=256, bytes=len(reads),
                scope='Conservative complete8-bit-Y window; no envelope recurrence/truncation argument.'), reads


def driver_call(m, entry, a):
    c = T.NesMPU(memory=m, pc=entry)
    c.a, c.x, c.y, c.p, c.sp = a, 0, 0, 0x24, 0xfd
    list.__setitem__(m, 0x1fe, 0xff)
    list.__setitem__(m, 0x1ff, 0x7e)
    m.events = []
    low = 0xfd
    for _ in range(100000):
        if c.pc == 0x7f00:
            break
        low = min(low, c.sp)
        step(c, m)
    else:
        raise AssertionError(('Whole-driver call budget', hex(c.pc)))
    assert c.sp == 0xff and low >= 0xd0 and not m.mapper
    return low


def main():
    q = dict(passed=False, source_only=True, ROM_files=0, NSF_files=0, Mesen=False, physical_space_grant=False,
             complete_host_native_or_IRQ_qualification=False)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    def save():
        OUT.write_text(json.dumps(q, separators=(',', ':')) + '\n')
    save()
    try:
        assert H(Path(T.__file__).read_bytes()) == T_SHA
        old = ROOT / 'build/tmnt-dmc-closure-1211/receipt.json'
        assert H(old.read_bytes()) == DMC_SHA
        prior = json.loads(old.read_bytes())
        assert prior['passed'] and prior['source_transition_proof']['all_future_DMC_descriptors'] == [[15, 0, 1, 8]]
        path, raw, data, spec = T.original()
        code, tables, indirect = T.cfg(data)
        headers = {h['song']: h for h in D.roots(data, raw)}
        roles = {role: R.ROLES[role] for role in AREA}
        source_bytes = set(range(0x8000, 0x8000 + len(data)))
        code_bytes = {at for pc, v in code.items() for at in range(pc, pc + v['bytes'])}
        score_reads, header_reads, volume_ids, pitch_ids, fx_requests = set(), set(), {0}, {0}, set()
        songs = []
        for role, song in roles.items():
            h = headers[song]
            header_reads.add(0xc018 + song - 1)
            header_reads.update(range(h['header'], h['header'] + 3 * len(h['channels'])))
            row = dict(role=role, song=song, request=h['request'], channels=[])
            own = set()
            for channel in h['channels']:
                n = channel['channel']
                assert n in (0, 1, 2, 3) and channel['first'] >= 0x30
                graph, used, vol, pit, fx = finite_score(data, code, channel['pointer'], 'drum' if n == 3 else 'music', n, h['request'])
                graph.update(channel=n, root=channel['pointer'])
                row['channels'].append(graph)
                own.update(used)
                volume_ids.update(x for x in vol if x < 0x80)
                pitch_ids.update(pit)
                fx_requests.update(fx)
            row['score_bytes'] = len(own)
            songs.append(row)
            score_reads.update(own)
            q.update(roles=roles, song_graphs=songs)
            save()
            print('TMNT_AREA_GRAPH', role, row['score_bytes'], flush=True)
        assert fx_requests <= {2, 3, 4, 5, 6, 0x8f}
        fx_rows = []
        for request in sorted(fx_requests - {0x8f}):
            at = 0x918b + 3 * request
            assert (byte(data, at) & 0x1f) == 5
            root = word(data, at + 1)
            assert byte(data, root) < 0x30
            header_reads.update(range(at, at + 3))
            graph, used, vol, pit, fx = finite_score(data, code, root, 'fx5', 5, request)
            assert not vol and not pit and not fx
            graph.update(request=request, root=root, bytes=len(used))
            fx_rows.append(graph)
            score_reads.update(used)
        envelope_reads, env_rows = set(), {}
        for kind, ids in (('volume', volume_ids), ('pitch', pitch_ids)):
            env_rows[kind] = []
            for instrument in sorted(ids):
                row, used = envelope_window(data, instrument, kind)
                env_rows[kind].append(row)
                envelope_reads.update(used)
        # Full direct-reader classification; note lookup allows every 8-bit X.
        # Keeping all 256 indexes deliberately overestimates real pitch use.
        direct_sites = {pc for pc, z in code.items() if z['name'] in READ_NAMES and z['mode'] in ('abs', 'abx', 'aby') and z['value'] >= 0x8000}
        classified = {0x86d6, 0x86db, 0x86f8, 0x86fd, 0x885c, 0x8861, 0x893d, 0x8942,
                      0x8981, 0x89a1, 0x89a7, 0x89ad, 0x89b3, 0x8b1a, 0x8b1f, 0x8b8a, 0x8b8f,
                      0x8d82, 0x8d87, 0x8f27, 0x8f2c, 0x90b6, 0x90bb, 0xc012}
        assert direct_sites == classified
        indirect_sites = {(pc, z['value']) for pc, z in code.items() if z['mode'] in ('iny', 'inx')}
        assert len(indirect_sites) == 50 and {z for _, z in indirect_sites} == {0xe0, 0xe2, 0xe6, 0xe8}
        assert {pc for pc, z in indirect_sites if z == 0xe2} == {0x8706, 0x871a, 0x8774, 0x886a, 0x887e, 0x88f8}
        assert {pc for pc, z in indirect_sites if z == 0xe6} == {0x9139}
        assert {pc for pc, z in indirect_sites if z == 0xe8} == {0x90da, 0x90ea, 0x9100, 0x9108}
        assert sorted((pc, z['name']) for pc, z in code.items() if z['name'] in ('JSR', 'JMP') and z['mode'] == 'abs' and z['value'] == 0x9057) == [(0x898b, 'JMP'), (0xc015, 'JMP')]
        direct = set(range(0x8fcc, 0x90e5)) | set(range(0x89c1, 0x89cd)) | {0x9014, 0x9015}
        for base, count in T.TABLES.values():
            direct.update(range(base, base + 2 * count))
        direct.update(range(0xc028, 0xc02c))
        dmc = set(range(0xc040, 0xc0c1))
        # E6 reads the first byte of every installed channel stream; its root is
        # already in score_reads. E8 can only service the finite API+drum requests.
        closure = score_reads | envelope_reads | header_reads | direct | dmc
        assert closure <= source_bytes
        omitted = source_bytes - closure
        q.update(source_SHA256=H(raw), payload_bytes=len(data), original_code_bytes=len(code_bytes), original_instruction_heads=len(code),
                 typed_score_bytes=len(score_reads), header_and_request_bytes=len(header_reads), envelope_bytes=len(envelope_reads),
                 conservative_direct_table_bytes=len(direct), exact_DMC_bytes=len(dmc),
                 conditional_source_data_upper_bound=len(closure), conditional_unreferenced_bytes=len(omitted),
                 conditional_retained_ranges=T.ranges(closure), conditional_unreferenced_ranges=T.ranges(omitted),
                 retained_original_code_as_data=len(closure & code_bytes), autonomous_FX=fx_rows,
                 envelopes=env_rows, volume_ids=sorted(volume_ids), pitch_ids=sorted(pitch_ids),
                 exact_DMC_descriptor=[15, 0, 1, 8], DMC_sample_SHA256=H(bytes(byte(data, a) for a in sorted(dmc))),
                 closure_assumptions=['Fresh zeroed original 188-byte source state; Init only selects the five listed area songs.',
                    'Any subsequent sequence of those five Init requests and Play calls; only their autonomous drum FX requests2..6 and DMC8F.',
                    'No title/intro/star/hurry/death/clear/game-over/external SFX request, corrupted state/score, or legacy host entry.',
                    'Original score byte grammar and original code are unchanged; a future relocated data reader must preserve virtual reads.'],
                 proof_scope='Conditional typed source-data closure; not a compact composer, physical bank/free-space admission, full host lifecycle or IRQ/DMC hardware proof.')
        save()
        # Independent actual whole-driver prefixes. Absence alone grants no space.
        all_reads, trace_rows, minimum = set(), [], 255
        for role, song in roles.items():
            m = Bus(data, code)
            digest, events = sha256(), 0
            minimum = min(minimum, driver_call(m, 0xc000, song - 1))
            checkpoints = []
            for frame in range(1, 4097):
                minimum = min(minimum, driver_call(m, 0x8644, 0))
                for at, value in m.events:
                    digest.update(bytes((at - 0x4000, value)))
                events += len(m.events)
                assert m.data_reads <= closure, ('Whole-driver read outside closure', role, frame, sorted(m.data_reads - closure))
                if frame in (256, 1024, 2048, 4096):
                    checkpoints.append([frame, len(m.data_reads), len(m.data_reads | dmc)])
            trace_rows.append(dict(role=role, song=song, play_calls=4096, CPU_ROM_data_bytes=len(m.data_reads),
                                   CPU_data_plus_exact_DMC_bytes=len(m.data_reads | dmc), checkpoints=checkpoints,
                                   Play_APU_stores=events, Play_APU_SHA256=digest.hexdigest(), DMC_descriptors=sorted(m.descriptors)))
            all_reads.update(m.data_reads)
            q.update(trace_rows=trace_rows)
            save()
            print('TMNT_AREA_TRACE', role, len(m.data_reads), flush=True)
        trace_lower = all_reads | dmc
        # Repeated area transitions are extra containment fixtures, not the
        # argument for future closure; they retain the real source state.
        m = Bus(data, code)
        transition_updates = 0
        for song in [roles[a] for a in AREA] * 2:
            driver_call(m, 0xc000, song - 1)
            for _ in range(96):
                driver_call(m, 0x8644, 0)
                transition_updates += 1
                assert m.data_reads <= closure
        component = json.loads((ROOT / 'docs/qa/tmnt-original-music-component-1211.json').read_bytes())
        assert component['source_NSF_SHA256'] == H(raw) and component['budget']['relocated_core'] == 3903
        q.update(trace_CPU_ROM_data_union=len(all_reads), trace_data_plus_DMC_lower_bound=len(trace_lower),
                 trace_data_plus_DMC_ranges=T.ranges(trace_lower), conservative_closure_excess_over_trace=len(closure - trace_lower),
                 trace_play_calls=5 * 4096, transition_init_calls=10, transition_play_calls=transition_updates, minimum_source_SP=minimum,
                 source_API_only_total_upper_bound=3903 + len(closure),
                 source_API_only_total_trace_lower_estimate=3903 + len(trace_lower),
                 existing_source_API_total_bytes=component['budget']['total'],
                 integration_caveats=['Five areas are not the full required lifecycle roster; other authentic event songs need their own closures and storage.',
                     '3903B is the existing source-only core, not a new banked compact reader/mixer implementation; index/map metadata and host glue are additional.',
                     'Conditional omitted bytes refer only to the supplied NSF payload; zero physical host bytes are retired here.',
                     'No sampled absence, waveform equivalence, native cycle saving, RAM/IRQ or DMC publisher lease is claimed.'])
        bindings = [Path(__file__), Path(T.__file__), Path(D.__file__), Path(R.__file__), path, T.PLAN, old,
                    ROOT / 'docs/qa/tmnt-original-music-component-1211.json']
        q['bindings'] = {p.relative_to(ROOT).as_posix(): H(p.read_bytes()) for p in bindings}
        q['passed'] = True
    except Exception as error:
        q['failure'] = dict(type=type(error).__name__, message=str(error), traceback=traceback.format_exc())
        save()
        raise
    save()
    print('TMNT_AREA_SPACE_PASS', q['conditional_source_data_upper_bound'], q['trace_data_plus_DMC_lower_bound'], H(OUT.read_bytes()), flush=True)


if __name__ == '__main__':
    main()
