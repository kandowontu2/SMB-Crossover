"""Authenticated virtual data ranges for all12 corrected TMNT music roles.

Reuse the frozen area observer, never its output writer. No host ROM, compact
payload, private candidate, or native bank/IRQ admission is produced here.
"""
from hashlib import sha256
from pathlib import Path
import json
import traceback

import audit_tmnt_area_space_1212 as A

T, D, R = A.T, A.D, A.R
ROOT, H = T.ROOT, T.H
OUT = ROOT / 'build/tmnt-full-space-1212/receipt.json'
AREA_SOURCE_SHA = '2ff1f3072808d196e6556e8eeeeaf247a48d3b502302744483cdbb6c22a64277'
AREA_RECEIPT_SHA = '591b85884a1e4412f1e4f18b8887069e22dc7445ab67854cf10fa8150d5480ec'
COMPONENT_SHA = 'c40af77fc4d9875ca09a5464f468e95ea4ae925d981b14b3c36cca5a53e057d3'
ROLE_SHA = '6a3ccebbb6df918622d9d1cc48b82eb8535febb5b18b706c0f67b7ce18c394cf'


def authenticated_receipt(build_name, archive_name, digest):
    paths = (ROOT / 'build' / build_name / 'receipt.json', ROOT / 'docs/qa' / archive_name)
    present = [p for p in paths if p.is_file()]
    assert present, ('Required retained receipt', archive_name)
    for path in present:
        assert H(path.read_bytes()) == digest, ('Receipt binding', str(path))
    q = json.loads(present[0].read_bytes())
    assert q['passed']
    return present[0], q


def score_step(data, state, kind, channel):
    # FC is another one-byte F0..FC parameter command. It was absent from the
    # five-area streams; do not extend the frozen script to support it.
    if A.byte(data, state[0]) == 0xfc:
        pc, ret, loop, counter = state
        return (pc + 1, ret, loop, counter), {pc}, None, None, None
    return A.score_step(data, state, kind, channel)


def finite_score(data, code, root, kind, channel, request):
    state, seen, used = (root, 0, 0, 0), set(), set()
    instruments, pitches, requests = set(), set(), set()
    cases = 0
    while state is not None and state not in seen:
        assert len(seen) < 20000, ('Finite score node budget', kind, channel, hex(root))
        seen.add(state)
        nxt, reads, instrument, pitch, drum_request = score_step(data, state, kind, channel)
        for flags in (0, 0xf6):
            actual, actual_reads = A.source_score(data, code, state, kind, channel, request, flags)
            assert actual == nxt, ('Score control', kind, channel, state, flags, nxt, actual)
            assert actual_reads == reads, ('Score read bytes', kind, channel, state, sorted(reads ^ actual_reads))
            cases += 1
        used.update(reads)
        if instrument is not None:
            instruments.add(instrument)
        if pitch is not None:
            pitches.add(pitch)
        if drum_request is not None:
            requests.add(drum_request)
        state = nxt
    return dict(states=len(seen), ending='cycle' if state else 'terminal', native_cases=cases), used, instruments, pitches, requests


def direct_bounds(code):
    # Exhaustive source-ROM read-site list, not instruction-fetch coverage.
    sites = {pc for pc, z in code.items() if z['name'] in A.READ_NAMES and z['mode'] in ('abs', 'abx', 'aby') and z['value'] >= 0x8000}
    assert sites == {0x86d6, 0x86db, 0x86f8, 0x86fd, 0x885c, 0x8861, 0x893d, 0x8942,
                     0x8981, 0x89a1, 0x89a7, 0x89ad, 0x89b3, 0x8b1a, 0x8b1f, 0x8b8a, 0x8b8f,
                     0x8d82, 0x8d87, 0x8f27, 0x8f2c, 0x90b6, 0x90bb, 0xc012}
    indirect = {(pc, z['value']) for pc, z in code.items() if z['mode'] in ('iny', 'inx')}
    assert len(indirect) == 50 and {z for _, z in indirect} == {0xe0, 0xe2, 0xe6, 0xe8}
    assert {pc for pc, z in indirect if z == 0xe2} == {0x8706, 0x871a, 0x8774, 0x886a, 0x887e, 0x88f8}
    assert {pc for pc, z in indirect if z == 0xe6} == {0x9139}
    assert {pc for pc, z in indirect if z == 0xe8} == {0x90da, 0x90ea, 0x9100, 0x9108}
    assert sorted((pc, z['name']) for pc, z in code.items() if z['name'] in ('JSR', 'JMP') and z['mode'] == 'abs' and z['value'] == 0x9057) == [(0x898b, 'JMP'), (0xc015, 'JMP')]
    used = set(range(0x8fcc, 0x90e5)) | set(range(0x89c1, 0x89cd)) | {0x9014, 0x9015}
    for base, count in T.TABLES.values():
        used.update(range(base, base + count * 2))
    used.update(range(0xc028, 0xc02c))
    return used


def condense(ranges, maximum):
    rows = [r[:] for r in ranges]
    bridges = []
    while len(rows) > maximum:
        gap, index = min((rows[i + 1][0] - rows[i][1], i) for i in range(len(rows) - 1))
        bridges.append([rows[index][1], rows[index + 1][0]])
        rows[index:index + 2] = [[rows[index][0], rows[index + 1][1]]]
    return rows, bridges


def ranges_bytes(rows):
    return {a for lo, hi in rows for a in range(lo, hi)}


def main():
    q = dict(passed=False, source_only=True, ROM_files=0, NSF_files=0, Mesen=False,
             physical_space_grant=False, compact_reader_implemented=False, host_or_IRQ_DMC_hardware_qualified=False)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    def save():
        OUT.write_text(json.dumps(q, separators=(',', ':')) + '\n')
    save()
    try:
        assert H(Path(A.__file__).read_bytes()) == AREA_SOURCE_SHA
        assert H(Path(T.__file__).read_bytes()) == A.T_SHA
        area_path, area = authenticated_receipt('tmnt-area-space-1212', 'tmnt-area-space-1212.json', AREA_RECEIPT_SHA)
        for module in (A, T, D, R):
            original_path = Path(module.__file__)
            key = original_path.relative_to(ROOT).as_posix()
            assert area['bindings'][key] == H(original_path.read_bytes()), ('Frozen area source authority', key)
        drum_path, drum = authenticated_receipt('tmnt-dmc-closure-1211', 'tmnt-dmc-closure-1211.json', A.DMC_SHA)
        role_path, role_proof = authenticated_receipt('tmnt-music-roles-v2-1211', 'tmnt-music-roles-v2-1211.json', ROLE_SHA)
        component_path = ROOT / 'docs/qa/tmnt-original-music-component-1211.json'
        assert H(component_path.read_bytes()) == COMPONENT_SHA
        component = json.loads(component_path.read_bytes())
        assert component['passed'] and component['budget']['relocated_core'] == 3903
        assert drum['source_transition_proof']['all_future_DMC_descriptors'] == [[15, 0, 1, 8]]
        path, raw, data, spec = T.original()
        code, _, _ = T.cfg(data)
        headers = {h['song']: h for h in D.roots(data, raw)}
        roles = dict(R.ROLES)
        assert len(roles) == 12 and len(set(roles.values())) == 12
        score_reads, header_reads, vol_ids, pitch_ids, requests = set(), set(), {0}, {0}, set()
        graphs = []
        for role, song in roles.items():
            h = headers[song]
            header_reads.add(0xc018 + song - 1)
            header_reads.update(range(h['header'], h['header'] + len(h['channels']) * 3))
            row, own = dict(role=role, song=song, request=h['request'], channels=[]), set()
            for channel in h['channels']:
                n = channel['channel']
                assert n in (0, 1, 2, 3) and channel['first'] >= 0x30
                g, used, vol, pitch, fx = finite_score(data, code, channel['pointer'], 'drum' if n == 3 else 'music', n, h['request'])
                g.update(channel=n, root=channel['pointer'])
                row['channels'].append(g)
                own.update(used)
                vol_ids.update(x for x in vol if x < 0x80)
                pitch_ids.update(pitch)
                requests.update(fx)
            row['score_bytes'] = len(own)
            score_reads.update(own)
            graphs.append(row)
            q.update(roles=roles, song_graphs=graphs)
            save()
            print('TMNT_FULL_GRAPH', role, len(own), flush=True)
        assert requests <= {2, 3, 4, 5, 6, 0x8f}
        fx_graphs = []
        for request in sorted(requests - {0x8f}):
            at = 0x918b + request * 3
            assert (A.byte(data, at) & 0x1f) == 5
            root = A.word(data, at + 1)
            assert A.byte(data, root) < 0x30
            header_reads.update(range(at, at + 3))
            g, used, vol, pitch, fx = finite_score(data, code, root, 'fx5', 5, request)
            assert not vol and not pitch and not fx
            g.update(request=request, root=root, bytes=len(used))
            fx_graphs.append(g)
            score_reads.update(used)
        envelopes, env_reads = {}, set()
        for kind, ids in (('volume', vol_ids), ('pitch', pitch_ids)):
            envelopes[kind] = []
            for instrument in sorted(ids):
                row, used = A.envelope_window(data, instrument, kind)
                envelopes[kind].append(row)
                env_reads.update(used)
        direct = direct_bounds(code)
        dmc = set(range(0xc040, 0xc0c1))
        pieces = dict(score_and_autonomous_FX=score_reads, header_and_Init_request=header_reads,
                      envelope_tables_and_all256_Y_windows=env_reads, direct_table_bounds=direct, DMC_sample=dmc)
        closure = set().union(*pieces.values())
        assert closure <= set(range(0x8000, 0xc118))
        exact_ranges = T.ranges(closure)
        compact_ranges, padding_ranges = condense(exact_ranges, 29)
        compact = ranges_bytes(compact_ranges)
        assert closure <= compact and compact - closure == ranges_bytes(padding_ranges)
        original_code = {a for pc, z in code.items() for a in range(pc, pc + z['bytes'])}
        q.update(source_NSF_SHA256=H(raw), payload_bytes=len(data), exact_conditional_virtual_ranges=exact_ranges,
                 exact_conditional_virtual_range_count=len(exact_ranges), conditional_data_upper_bound=len(closure),
                 compact_virtual_ranges=compact_ranges, compact_virtual_range_count=len(compact_ranges),
                 compact_data_upper_bound=len(compact), deliberate_padding_ranges=padding_ranges, deliberate_padding_bytes=len(compact - closure),
                 conditional_unreferenced_source_bytes=len(data) - len(closure), retained_source_code_as_data=len(closure & original_code),
                 pieces={name: dict(bytes=len(used), ranges=T.ranges(used)) for name, used in pieces.items()},
                 envelopes=envelopes, volume_ids=sorted(vol_ids), pitch_ids=sorted(pitch_ids), autonomous_FX=fx_graphs,
                 DMC_descriptor=[15, 0, 1, 8], DMC_sample_SHA256=H(data[0x4040:0x40c1]),
                 native_parser_cases=sum(c['native_cases'] for g in graphs for c in g['channels']) + sum(g['native_cases'] for g in fx_graphs),
                 finite_score_nodes=sum(c['states'] for g in graphs for c in g['channels']) + sum(g['states'] for g in fx_graphs),
                 source_API_core_bytes=3903, source_API_core_plus_data=3903 + len(closure), source_API_core_plus_compact_data=3903 + len(compact),
                 compact_range_metadata_bytes_if_three_uint16_fields=6 * len(compact_ranges),
                 safe_physical_host_bytes_retired=0,
                 assumptions=['Fresh zeroed original188-byte source state, followed by any sequence of the listed12 Init requests and Play calls.',
                     'Includes every score-controlled drum FX request2..6 and DMC8F reached by those roles; no arbitrary external original SFX API.',
                     'Original code/score semantics and virtual data addresses remain unchanged; instruction fetches use the authenticated relocated code.',
                     'Every source ROM data instruction is classified: exact finite E0 command paths, finite E6/E8 headers, complete8-bit-Y E2 envelope windows, conservative direct table bounds.'],
                 limits=['Ranges are a conservative conditional read cover, not a claim of the smallest possible score encoding.',
                     'Index/map metadata, compact read implementation, banked host glue, mixer/RAM funding, and timing are additional.',
                     'No host lifecycle, IRQ, E publisher, DMC status/DAC/fetch timing or hardware lease is qualified.',
                     'Trace-only absence cannot remove bytes; no physical ROM spans are retired by this receipt.'])
        save()
        print('TMNT_FULL_RANGES', len(closure), len(exact_ranges), len(compact), len(compact_ranges), flush=True)
        all_reads, trace_rows, minimum = set(), [], 255
        for role, song in roles.items():
            m = A.Bus(data, code)
            digest, events, done = sha256(), 0, None
            minimum = min(minimum, A.driver_call(m, 0xc000, song - 1))
            checkpoints = []
            for frame in range(1, 4097):
                minimum = min(minimum, A.driver_call(m, 0x8644, 0))
                for at, value in m.events:
                    digest.update(bytes((at - 0x4000, value)))
                events += len(m.events)
                assert m.data_reads <= closure, ('Full-driver closure', role, frame, sorted(m.data_reads - closure))
                if done is None and not any(list.__getitem__(m, 0x10a + i) for i in range(6)):
                    done = frame
                if frame in (256, 1024, 2048, 4096):
                    checkpoints.append([frame, len(m.data_reads), len(m.data_reads | dmc)])
            all_reads.update(m.data_reads)
            trace_rows.append(dict(role=role, song=song, Play_calls=4096, first_all_channels_done=done,
                                   CPU_ROM_data_bytes=len(m.data_reads), CPU_data_plus_DMC_bytes=len(m.data_reads | dmc),
                                   checkpoints=checkpoints, Play_APU_stores=events, Play_APU_SHA256=digest.hexdigest(), DMC_descriptors=sorted(m.descriptors)))
            q.update(trace_rows=trace_rows)
            save()
            print('TMNT_FULL_TRACE', role, len(m.data_reads), done, flush=True)
        m = A.Bus(data, code)
        transition_updates = 0
        for song in list(roles.values()) * 2:
            A.driver_call(m, 0xc000, song - 1)
            for _ in range(96):
                A.driver_call(m, 0x8644, 0)
                assert m.data_reads <= closure
                transition_updates += 1
        q.update(trace_CPU_ROM_data_union=len(all_reads), trace_data_plus_DMC_lower_bound=len(all_reads | dmc),
                 trace_data_plus_DMC_ranges=T.ranges(all_reads | dmc), conservative_excess_over_trace=len(closure - (all_reads | dmc)),
                 trace_Play_calls=12 * 4096, transition_Init_calls=24, transition_Play_calls=transition_updates, minimum_source_SP=minimum)
        bindings = [Path(__file__), Path(A.__file__), Path(T.__file__), Path(D.__file__), Path(R.__file__), path, T.PLAN,
                    area_path, drum_path, role_path, component_path]
        q['bindings'] = {p.relative_to(ROOT).as_posix(): H(p.read_bytes()) for p in bindings}
        q['passed'] = True
    except Exception as error:
        q['failure'] = dict(type=type(error).__name__, message=str(error), traceback=traceback.format_exc())
        save()
        raise
    save()
    print('TMNT_FULL_SPACE_PASS', q['conditional_data_upper_bound'], q['compact_data_upper_bound'], H(OUT.read_bytes()), flush=True)


if __name__ == '__main__':
    main()
