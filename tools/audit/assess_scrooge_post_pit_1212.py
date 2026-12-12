"""Numeric post-Pit collision and next-funding review of frozen Scrooge proof.

No second core, asset data, binary output, admission or mounted-image claim.
"""
from hashlib import sha256
from pathlib import Path
import json
import sys

import study_scrooge_native_1212 as N
import compose_pit_core_1212 as Pit
import relocate_darkwing_original_music_1211 as Dw

ROOT, OUT, H = N.ROOT, N.OUT, N.H
CORE_RECEIPT_SHA = 'bf8504c8ce66463115b842f541c957bf7aa81a7d765796d0734b02a0db4fe272'


def run(refresh=False):
    raw = OUT.read_bytes()
    q = json.loads(raw)
    if refresh:
        # Reuse the already qualified, expensive five-song result. Discard
        # only subsequent annotations, then authenticate the entire original
        # component receipt, exactly as on a clean run.
        q.pop('post_pit')
        q.pop('phase_independent_identity')
        for key in ('placement_admitted', 'placement_epoch', 'pit_core_collision'):
            q['component'].pop(key)
        q['component']['production_pending'].pop(0)
        for name in ('assess_scrooge_post_pit_1212.py', 'check_scrooge_distinct_1212.py'):
            q['bindings'].pop(str(Path('tools/audit') / name))
        raw = (json.dumps(q, indent=2) + '\n').replace('\n', '\r\n').encode()
    assert H(raw) == CORE_RECEIPT_SHA
    assert q['passed'] and q['component']['passed']
    for path, digest in q['bindings'].items():
        assert H((ROOT / path).read_bytes()) == digest
    receipt = ROOT / 'docs/qa/pit-music-core-1212.json'
    pit_raw = receipt.read_bytes()
    pit = json.loads(pit_raw)
    sizes = pit['bytes_by_section']
    assert pit['passed'] and sizes == dict(PI_TABLES=213, PI_PLAYER=2541)
    claimed = []
    for name, size in sizes.items():
        lo = Pit.SLOTS[name][0]
        claimed.append(dict(bank=46, CPU=[lo, lo + size], bytes=size))
    base = 5101 - sum(sizes.values())
    captures = 1819
    component = q['component']
    component['placement_admitted'] = False
    component['placement_epoch'] = 'Conditional ae2-only arena; superseded by Pit C46 ownership'
    component['pit_core_collision'] = True
    component['production_pending'].insert(0, 'Relocate core and scores after Pit funding; existing placement is inadmissible')
    # Static original DW CFG and inline-table counts, not a runtime data closure.
    source, original, payload, spec = Dw.original()
    cfg, tables = Dw.cfg(payload)
    inline = [(t['start'], t['stop']) for t in tables.values()]
    prefix_lo, prefix_hi = 0x8044, 0x8915
    inline_bytes = sum(hi - lo for lo, hi in inline)
    assert inline_bytes == 88 and all(prefix_lo <= lo < hi <= prefix_hi for lo, hi in inline)
    direct_inside = []
    for pc, r in cfg.items():
        if r['mode'] in ('abs', 'abx', 'aby') and r['value'] is not None and prefix_lo <= r['value'] < prefix_hi:
            if r['name'] not in ('JMP', 'JSR'):
                direct_inside.append([pc, r['value']])
    helper_spans = [(42, 0xbcb9, 0xbd7a), (51, 0xb400, 0xb54c), (103, 0xb812, 0xb958)]
    helpers = sum(hi - lo for bank, lo, hi in helper_spans) - 3
    q['post_pit'] = dict(
        placement_admitted=False, additional_core_implemented=False,
        pit_receipt_SHA256=H(pit_raw), pit_claims=claimed,
        ae2_free_pool=5101, after_pit_free_pool=base,
        Scrooge_live_capture_conditional_bytes=captures,
        current_conditional_budget=base + captures,
        qualified_component_bytes=component['total_bytes'],
        deficit=component['total_bytes'] - base - captures,
        old_Scrooge_prefix_excluded_bytes=172,
        optional_old_Parodius_helpers=dict(
            gross_bytes=helpers + 3, already_counted_bytes=3, net_new_bytes=helpers,
            CPU_spans=[dict(bank=bank, CPU=[lo, hi]) for bank, lo, hi in helper_spans],
            requires='Fresh complete helper ownership/entry retirement on exact Pit target'),
        old_Pit_capture_not_free=dict(
            record_ids=[0, 38], bytes=1146,
            reason='Still shared with Scrooge Star and old Pit/GB Pit intro/Star fallback; all aliases must move first'),
        recommended_funding=dict(
            source_SHA256=H(original), source_bytes=len(original),
            original_executable_separately_relocated_to_C51=True,
            retained_payload_bytes=len(payload), data_banks=[49, 50],
            preserve_original_IRQ_clone=dict(bank=49, CPU=[0x8000, 0x8044], bytes=68),
            candidate_virtual=[prefix_lo, prefix_hi],
            candidate_bank=49, candidate_A_CPU=[0xa044, 0xa915],
            candidate_C_CPU=[0xc044, 0xc915],
            candidate_file=[16 + 49 * 8192 + 68, 16 + 49 * 8192 + 0x915],
            gross_candidate_bytes=prefix_hi - prefix_lo,
            original_inline_tables=inline, inline_bytes=inline_bytes,
            static_direct_data_operands_inside_prefix=direct_inside,
            ownership_proved=False, retirement_granted=False,
            steps=['Profile every currently admitted DW cue and complete recurrence',
                   'Prove all source-read producers into the prefix, including displaced head and inline vectors',
                   'Move required inline vectors to C51 and qualify a typed reader adjustment',
                   'Retain the physical49 IRQ clone and all source pitch/instrument/score data',
                   'Recompute contiguous core and trimmed-block allocation on exact final image',
                   'Repeat DW controls and Scrooge full-source, IRQ, SFX/pause and native lag qualification']),
        other_paths=[
            'A7 alone is too short: current contiguous loop1778B, original envelope1991B, core2235B.',
            'Retiring only the original172B prefix cannot close the2173B deficit.',
            'Old Parodius helpers alone yield848B, leaving1325B still unfunded.',
            'A compressed WRAM player would need a separately proved contiguous music-RAM lease; none is granted.',
            'Do not overlap Pit, borrow live music bytes, or claim the conditional source arena as a mount.'])
    q['bindings'][str(Path(__file__).relative_to(ROOT))] = H(Path(__file__).read_bytes())
    q['post_pit']['read_bindings'] = {
        str(Path(Pit.__file__).relative_to(ROOT)): H(Path(Pit.__file__).read_bytes()),
        str(Path(Dw.__file__).relative_to(ROOT)): H(Path(Dw.__file__).read_bytes())}
    refine(q)
    OUT.write_text(json.dumps(q, indent=2) + '\n', encoding='utf-8')
    print('SCROOGE_POST_PIT ' + json.dumps(dict(
        admitted=False, budget=base + captures, deficit=q['post_pit']['deficit'],
        candidate_reclaim=prefix_hi - prefix_lo, required_inline_bytes=inline_bytes,
        receipt_SHA256=H(OUT.read_bytes())), separators=(',', ':')), flush=True)


def refine(q):
    report = q['post_pit']
    source, original, payload, spec = Dw.original()
    cfg, tables = Dw.cfg(payload)
    code_end = max(pc + row['bytes'] for pc, row in cfg.items())
    assert code_end == 0x8915
    funding = report['recommended_funding']
    funding.update(candidate_virtual=[0x8044, code_end],
        candidate_A_CPU=[0xa044, code_end + 0x2000],
        candidate_C_CPU=[0xc044, code_end + 0x4000],
        candidate_file=[16 + 49 * 8192 + 68, 16 + 49 * 8192 + code_end - 0x8000],
        gross_candidate_bytes=code_end - 0x8044,
        preserve_pitch_control_and_directory_virtual=[code_end, 0x8ac3],
        static_direct_data_operands_inside_prefix=[],
        broader_table_containing_prefix_not_free=[0x8915, 0x8a40],
        source_CFG_end=code_end,
        warning='Executable-only2257B candidate; do not reclaim pitch/control tables from8915 onward.')
    assert all(not 0x8044 <= row['value'] < code_end
               for row in cfg.values() if row['mode'] in ('abs', 'abx', 'aby')
               and row['value'] is not None and row['name'] not in ('JMP', 'JSR'))
    spans = [(42, 0xbcb9, 0xbd7a), (51, 0xb400, 0xb54c), (103, 0xb812, 0xb958)]
    helpers = report['optional_old_Parodius_helpers']
    gross = sum(hi - lo for bank, lo, hi in spans)
    helpers.update(gross_bytes=gross, already_counted_bytes=3, net_new_bytes=gross - 3,
        CPU_spans=[dict(bank=bank, CPU=[lo, hi]) for bank, lo, hi in spans],
        live_record60_excluded=dict(bank=42, CPU=[0xbd7a, 0xbd7a + 621], bytes=621),
        recorder_guard_bytes_admitted=0)
    assert helpers['net_new_bytes'] == 848
    report['other_paths'][2] = 'Old Parodius helpers alone yield848B, leaving1325B still unfunded.'
    report['conditional_projection'] = dict(
        ownership_proved=False, admission_granted=False,
        current_budget=4166, executable_candidate=2257,
        inline_table_relocation_reservation=88,
        separately_qualified_helper_candidate=848,
        budget_before_new_reader_and_bridge=4166 + 2257 - 88 + 848,
        measured_Scrooge_component=6339,
        margin_before_new_reader_bridge_and_geometry=844,
        core_contiguous_slack=2257 - 2235,
        first_action='Profile/prove DW executable-head read closure and helper ownership, then re-layout. No current C46 admission.')
    report['component_receipt_SHA256'] = CORE_RECEIPT_SHA


if __name__ == '__main__':
    assert sys.argv[1:] in ([], ['--refresh'])
    run(refresh=bool(sys.argv[1:]))
