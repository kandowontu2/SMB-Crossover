"""Current DW payload reader closure and conditional holes; no lease/patch.

Unions the current host's admitted score graph, every direct indexed ROM
read with all256 register values, and all256 instrument records. The old
executable head and Scrooge/IRQ/owned tails are excluded before sizing.
Only one small numeric receipt is retained.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import sys

import compose_scrooge_fast_1212 as Current
import compose_scrooge_dw_1212 as Dw
import check_scrooge_dw_1212 as Proof
import component_darkwing_proven_read_mixer_1211 as Proven

ROOT, H, off = Dw.ROOT, Dw.H, Dw.off
ROM = Current.ROM
OUT = ROOT / 'build/dw-space-1212/receipt.json'
ROLES = ('normal','water','underground','castle','bonus','intro','star','die','game_over','win','win_castle','hurry')
READS = {'LDA','LDX','LDY','ADC','SBC','AND','ORA','EOR','CMP','CPX','CPY','BIT'}


def ranges(values):
    result = []
    for at in sorted(values):
        if result and result[-1][1] == at:
            result[-1][1] += 1
        else:
            result.append([at, at + 1])
    return result


def capture_graph(p, prefixes):
    holder = {}
    code = Proof.score_graph.__code__
    def trace(frame, event, arg):
        if event == 'call' and frame.f_code is code:
            frame.f_trace_lines = False
            return trace
        if event == 'return' and frame.f_code is code:
            holder['read'] = set(frame.f_locals['read'])
            holder['nodes'] = dict(frame.f_locals['nodes'])
        return None
    with patch.object(Proof.C, 'program', lambda: dict(old=p)):
        previous = sys.gettrace()
        try:
            sys.settrace(trace)
            result = Proof.score_graph(prefixes)
        finally:
            sys.settrace(previous)
    assert len(holder['read']) == result['score_data_bytes']
    return result, holder['read']


def physical(at):
    assert 0x8000 <= at < 0xbf80
    return off(49 if at < 0xa000 else 50, at)


def span(lo, hi):
    assert lo < hi and (lo < 0xa000) == (hi <= 0xa000)
    bank = 49 if lo < 0xa000 else 50
    a = 0xa000 + ((lo - 0x8000) & 8191)
    c = 0xc000 + ((lo - 0x8000) & 8191)
    return dict(bank=bank, virtual=[lo, hi], bytes=hi - lo,
                A=[a, a + hi - lo], C=[c, c + hi - lo],
                file=[physical(lo), physical(hi - 1) + 1])


def run():
    raw = ROM.read_bytes()
    paths = (Path(__file__), Path(Current.__file__), Path(Dw.__file__), Path(Proof.__file__), Path(Proven.__file__))
    bindings = {str(p.resolve().relative_to(ROOT)): H(p.read_bytes()) for p in paths}
    host = Current.program()
    old_dw = Dw.program()
    old = old_dw['old']
    native = old_dw['native']
    payload = old['source_payload']
    assert len(payload) == 16256
    # Current A102 and C51 must be byte-exact to the supplied constructors.
    host_sections = []
    for name, data in host['a']['images'].items():
        pc = Current.Host.SLOTS[name][0]
        at = off(102, pc)
        assert raw[at:at + len(data)] == data, ('Current A102 changed', name)
        host_sections.append([pc, pc + len(data)])
    assert raw[off(51, 0xc000):off(51, 0xc000) + len(native['images']['DW_CORE'])] == native['images']['DW_CORE']
    dispatcher = native['APIs']['Dispatch']
    data = native['images']['DW_DISPATCH']
    assert raw[off(51, dispatcher):off(51, dispatcher) + len(data)] == data
    table = host['symbols']['JDwTracks']
    requests = list(raw[off(102, table):off(102, table) + 12])
    roles = {name: value + 1 for name, value in zip(ROLES, requests, strict=True)}
    assert roles == dict(normal=5, water=7, underground=10, castle=8, bonus=12,
                         intro=2, star=16, die=13, game_over=13, win=3, win_castle=3, hurry=16)
    evidence_path = ROOT / 'docs/qa/scrooge-dw-1212.json'
    evidence_data = evidence_path.read_bytes()
    evidence = json.loads(evidence_data)
    assert evidence['passed'] and all(evidence['stages'][name]['passed'] for name in ('reader_domain','typed_score_graph','structure'))
    prefixes = evidence['stages']['native_prefixes']
    old_graph, old_read = capture_graph(old, prefixes)
    live = dict(old, role_plan=roles)
    current_graph, score_read = capture_graph(live, prefixes)
    assert old_read <= score_read
    closure = Proven.producer_closure(old)
    assert closure['passed'] and old['pointers'] == [0xc1, 0xc5]
    direct = set()
    direct_sites = []
    for pc, r in sorted(old['original_code'].items()):
        value, mode, name = r['value'], r['mode'], r['name']
        if mode not in ('abs','abx','aby') or value is None or value < 0x8000 or name in ('JMP','JSR'):
            continue
        if name == 'STA':
            assert value in (0x8000, 0x8001)
            continue
        assert name in READS and 0x8915 <= value < 0xbf80, (pc, r)
        limit = value + (256 if mode in ('abx','aby') else 1)
        direct.update(range(value, limit))
        direct_sites.append(dict(PC=pc, base=value, mode=mode, protected=[value, limit]))
    instrument_lo, instrument_last = closure['instrument_effective_range']
    assert (instrument_lo, instrument_last + 1) == (0x8ac3, 0x92c3)
    instrument = set(range(instrument_lo, instrument_last + 1))
    protected = score_read | direct | instrument
    assert min(protected) >= 0x8915 and max(protected) < 0xbf80
    # These are original immutable data bytes in the current image, not
    # lower-bank padding, a presumed free PRG bank or synthetic zero space.
    first = off(49, 0xc915)
    assert raw[first:first + 0x2000 - 0x915] == payload[0x915:0x2000]
    assert raw[off(50, 0xa000):off(50, 0xbf80)] == payload[0x2000:]
    owned = set(range(0x8915, 0xbf80))
    possible = owned - protected
    holes = []
    for lo, hi in ranges(possible):
        if lo < 0xa000 < hi:
            holes.extend((span(lo, 0xa000), span(0xa000, hi)))
        else:
            holes.append(span(lo, hi))
    # Confirm no already mounted code or score owns a proposed physical byte.
    scrooge = Current.program()['sc']
    occupied = [(r['offset'], r['offset'] + len(r['data'])) for r in scrooge['fragments']]
    dw_code = [(off(51, 0xc000), off(51, 0xc000) + len(native['images']['DW_CORE'])),
               (off(51, dispatcher), off(51, dispatcher) + len(data))]
    for row in holes:
        a, z = row['file']
        assert all(max(a, lo) >= min(z, hi) for lo, hi in occupied + dw_code)
        assert raw[a:z] == payload[row['virtual'][0] - 0x8000:row['virtual'][1] - 0x8000]
    fixed = set(range(0x8000, 0x8044))
    assert not possible & fixed and not possible & set(range(0x8044, 0x8915))
    assert raw[off(49, 0x8000):off(49, 0x8044)] == old['fixed_irq']
    result = dict(passed=True, source_only=True, ROM_files=0, Mesen=False,
        lease_granted=False, patch_implemented=False,
        current_SHA256=H(raw), source_NSF_SHA256=H(old['source_NSF']), payload_bytes=len(payload),
        bindings=bindings, score_proof_SHA256=H(evidence_data),
        current_A102_sections=host_sections, current_DW_table=table,
        current_one_based_roles=roles,
        stale_graph_one_based_roles=old['role_plan'],
        stale_graph_bytes=old_graph['score_data_bytes'], current_graph_bytes=current_graph['score_data_bytes'],
        newly_protected_score_bytes=len(score_read - old_read),
        current_graph_states=current_graph['typed_nodes'],
        current_graph_both_repeat_outcomes=current_graph['both_repeat_outcomes'],
        direct_reader_sites=direct_sites, direct_index_domain=[0, 256],
        instrument_records=256, instrument_record_bytes=8,
        protected_instrument=[instrument_lo, instrument_last + 1],
        C1_and_C5_all_reader_classes_accounted=True,
        C1_old_dispatch_readers_unreachable=True,
        direct_score_instrument_union_bytes=len(protected),
        retained_original_data_domain=[0x8915, 0xbf80],
        conditional_candidate_bytes=len(possible), candidate_spans=holes,
        candidate_spans_at_least256=[r for r in holes if r['bytes'] >= 256],
        largest_contiguous_bytes=max(r['bytes'] for r in holes),
        preserved=dict(physical49_IRQ_clone=68, already_reclaimed_C49=[0xc044,0xc915],
                       physical50_BF80_to_C000='Outside original16256B payload; retained/owned by other components',
                       C51_core_vectors_and_dispatch=True, all_current_role_score_data=True),
        scope='Registered initialized DW twelve-role music/effect requests, all256 instrument bytes, all256 direct index registers; no arbitrary detached Init/corrupt pointer/savestate promise.',
        before_any_lease=['Root must confirm no additional public/native Init request outside the current12-role table.',
            'Fresh integration journal must exclude all current named payload owners and restore byte-exact source preimages.',
            'Poison/read-fetch traps, whole control/NMI/IRQ/other-family regression and actual native proof remain required.'],
        TMNT=dict(raw_prototype_before_host_bytes=21047,
            compact_track_data_and_read_closure_still_needed=True,
            full_raw_prototype_fits_these_candidates=False))
    for path, digest in bindings.items():
        assert H((ROOT / path).read_bytes()) == digest, path
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('DW_SPACE_DONE ' + json.dumps(dict(current_graph=current_graph['score_data_bytes'],
        candidate_bytes=len(possible), largest=result['largest_contiguous_bytes'],
        receipt_SHA256=H(OUT.read_bytes())), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    run()
