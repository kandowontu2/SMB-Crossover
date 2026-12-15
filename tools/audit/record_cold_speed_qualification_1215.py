"""Bind the two disjoint cold-loader children and their real native tests.

No emulator or ROM files are created here. Original UI observations retain
their original image hashes; this records the exact scope of their reuse.
"""
import argparse
import json
from hashlib import sha256
from pathlib import Path

import compose_cold_speed_bundle_1215 as Change

ROOT = Path(__file__).resolve().parents[2]
PARENT = '0a43ee36a366b47ce9e2b7e0da851873ce557224488c59397b00e8b3ed297301'
PRINCE = '97ad1c20383ea47fba4cf57cdbf592d27f575e741f83e482a18b63e152a999bb'
CF = '5576b0f28737583731b8ada55d3c7a7b197fc7018f3688cc255cc2f046cf9a2b'
COMBINED = 'b27a46ed9d378f2d48e7b42f559d6546bda590f59937874c21f1082287147b61'
OWNERS = ('PRINCE PERSIA', 'BURNS', 'SMITH', 'IRON', 'BEANS')
H = lambda b: sha256(b).hexdigest()
D = lambda q: H(json.dumps(q, sort_keys=True, separators=(',', ':')).encode())


def run(output):
    assert output.resolve() == (ROOT / 'build/global-lag-1214').resolve()
    # Use the existing shared native harness's authoritative Downloads path.
    import trace_gb_audio_1214 as T
    installed = T.B.ROM
    raw = installed.read_bytes()
    assert H(raw) == PARENT, 'Record qualification before installing the child'
    prince, cf = Change.Prince.compose(raw), Change.CF.compose(raw)
    image = Change.compose(raw)
    assert (H(prince), H(cf), H(image)) == (PRINCE, CF, COMBINED)
    assert Change.inverse(image) == raw
    assert Change.compose(image) == image and Change.inverse(raw) == raw
    assert Change.Prince.compose(cf) == Change.CF.compose(prince) == image
    pdelta = {i for i, (a, b) in enumerate(zip(raw, prince)) if a != b}
    cdelta = {i for i, (a, b) in enumerate(zip(raw, cf)) if a != b}
    delta = {i for i, (a, b) in enumerate(zip(raw, image)) if a != b}
    assert pdelta and cdelta and not pdelta & cdelta and delta == pdelta | cdelta
    P = Change.Prince.P
    assert all(P.COOKIE <= i < P.COOKIE + 16 or (i - P.CHR) // 1024 in P.PAGES for i in pdelta)
    assert all(Change.CF.AT <= i < Change.CF.AT + 480 for i in cdelta)
    assert len(image) == len(raw) == 2097168

    sources = {}
    def source(name, expected=None):
        path = Path(name)
        if not path.is_absolute():
            path = ROOT / ('tools/audit' if len(path.parts) == 1 else '') / path
        assert path.resolve().is_relative_to(ROOT)
        actual = H(path.read_bytes())
        if expected is not None:
            assert actual == expected, ('Frozen source', str(path), expected, actual)
        sources[path.relative_to(ROOT).as_posix()] = actual

    children = []
    for aggregate, namespace, expected in (
        ('build/shared-attribute-render-1214/receipt.json', 'Prince_byte_restore_final_1215', PRINCE),
        ('build/ff-main-hot-lag-1214/receipt.json', 'CF_cold_batch_final_1215', CF),
    ):
        outer = json.loads((ROOT / aggregate).read_bytes())
        q = outer[namespace]
        assert q['source_qualified'] and q['private_native_qualified'] and not q['installed']
        assert q['parent_SHA256'] == PARENT and q['candidate_SHA256'] == expected
        for name, digest in q['sources'].items():
            source(name, digest)
        for key, digest in q['gate_receipt_SHA256'].items():
            assert D(outer[key]) == digest, ('Altered source gate', key)
        external_gates = q.get('external_gate_receipts', [])
        for gate in external_gates:
            external_path = (ROOT / gate['aggregate']).resolve()
            assert external_path.is_relative_to(ROOT)
            external = json.loads(external_path.read_bytes())[gate['namespace']]
            assert external['passed'] and D(external) == gate['evidence_SHA256'], gate
            source(gate['source_path'], gate['source_SHA256'])
        children.append(dict(aggregate=aggregate, namespace=namespace, evidence_SHA256=D(q),
            observed_parent_SHA256=PARENT, observed_candidate_SHA256=expected,
            source_qualified=True, private_native_qualified=True,
            source_CPU=q['source_CPU'], interrupts=q.get('interrupts'), scope=q['scope'],
            external_gate_receipts=external_gates))
    for name, digest in Change.Prince.SOURCES.items():
        source(name, digest)
    for name in ('compose_cold_speed_bundle_1215.py', 'record_cold_speed_qualification_1215.py',
                 'install_cold_speed_nightly_1215.py', 'capture_lives_native_1214.py',
                 'profile_boot_native_1214.py'):
        source(name)

    ui_path = ROOT / 'docs/qa/ui-nightly-qualification-1215.json'
    ui = json.loads(ui_path.read_bytes())
    assert ui['qualified'] and ui['image_SHA256'] == PARENT
    delivery_path = ROOT / 'docs/qa/ui-nightly-delivery-1215.json'
    delivery = json.loads(delivery_path.read_bytes())
    assert delivery['passed'] and delivery['installed'] and delivery['installed_SHA256'] == PARENT
    records = json.loads((output / 'dispatch.json').read_bytes())
    bucket = records['lives_native_foot']

    def native(image_hash, name):
        record = bucket[image_hash][name]
        r = record['receipt']; state = r['qm']; execution = r['native_execution']
        assert r['passed'] and r['ROM_SHA256'] == execution['ROM_SHA256'] == image_hash
        assert r['controller_only'] and not r['script_RAM_writes']
        assert state['name_matches_canonical_menu'] and state['stage_display_contract']['passed']
        assert len(state['stage_Main_costs']) == 4 and len(record['images']) == 2
        assert r['menu_foot_pixels']['floor_matches_blue'] and r['menu_foot_pixels']['bounds'][3] == 199
        return dict(receipt_SHA256=D(r), native_execution=execution,
            launch_context=r['launch_context'], confirm_to_lives_frames=state['confirm_to_lives_frames'],
            lives_to_stage_frames=state['lives_to_stage_frames'], stage_Main_costs=state['stage_Main_costs'],
            images_SHA256=[im['SHA256'] for im in record['images']],
            canonical_menu_lives_stage_HUD_and_bottom199_passed=True)

    controls = {}
    for name in OWNERS:
        old = native(PARENT, name)
        single = native(PRINCE if name == OWNERS[0] else CF, name)
        together = native(COMBINED, name)
        saving = 121 if name == OWNERS[0] else 8
        assert old['confirm_to_lives_frames'] - together['confirm_to_lives_frames'] == saving
        assert single['confirm_to_lives_frames'] == together['confirm_to_lives_frames']
        assert old['lives_to_stage_frames'] == single['lives_to_stage_frames'] == together['lives_to_stage_frames']
        controls[name] = dict(parent=old, single_child=single, combined=together, frames_saved=saving)
    controls['MARIO'] = dict(combined=native(COMBINED, 'MARIO'), unchanged_parent_code_and_assets=True)
    result = dict(schema='cold-speed-qualification-1215/v1', qualified=True, installed=False,
        public_tester_updated=False, parent_SHA256=PARENT, image_SHA256=COMBINED,
        sources=[dict(path=p, SHA256=h) for p, h in sorted(sources.items())],
        source_evidence=children, private_native_controls=controls,
        parent_UI=dict(qualification_path=str(ui_path.relative_to(ROOT)),
            qualification_SHA256=H(ui_path.read_bytes()), delivery_path=str(delivery_path.relative_to(ROOT)),
            delivery_SHA256=H(delivery_path.read_bytes()), observed_image_SHA256=PARENT,
            reuse_scope='Prior qualified101 menu/lives names and portraits, frame alignment, navigation, Zelda music and splash keep their original evidence hashes. These two cold-loader children change only existing owned packet/prefix bytes and the Prince full16 cookie; decoded runtime, metadata, art and public state stay exact. Fresh combined controls cover the five changed actors and Mario. This is not a new101 native replay.'),
        closure=dict(Prince_changed_bytes=len(pdelta), CF_changed_bytes=len(cdelta), total_changed_bytes=len(delta),
            Prince_carrier_pages=list(P.PAGES), Prince_cookie_file_offset=P.COOKIE,
            CF_owned_code_prefix_file_offset=Change.CF.AT, CF_owned_code_prefix_size=480,
            disjoint_footprints=True, composition_commutes=True, all_other_bytes_literal=True,
            inverse_exact_to_verified_UI_parent=True, extra_ROM_CHR_RAM_allocations=0,
            audio_scores_and_timing_not_removed=True),
        remaining=['Cold loading is faster, but still takes visible time, especially Prince, Jay and Steve. No zero-loading or zero-gameplay-lag claim.',
            'Root must verify the actual Downloads launch and patch guards before reporting this child delivered.',
            'Same-file Drive upload and anonymous byte verification are separate. GitHub releases must remain empty.',
            'Highlighted walking and full101 Sound Test catalog expansion remain outside this child.'],
        Mesen_invoked_here=False, ROM_files=0)
    assert installed.read_bytes() == raw
    target = output / 'cold-speed-qualification-1215.json'
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(qualified=True, image_SHA256=COMBINED, source_files=len(sources),
        private_native_characters=len(controls), changed_bytes=len(delta))), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    run(parser.parse_args().output)
