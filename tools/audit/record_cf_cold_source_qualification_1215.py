"""Bind the CF480 source gates and matched native controls; no installation."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

import compose_cf_cold_source_fast_1215 as Change
import trace_gb_audio_1214 as T

ROOT = Path(__file__).resolve().parents[2]
PARENT = '67fc429e9990498aae489b458688fc39e4aff0b85d0a5ef9c43a153198a3d078'
CANDIDATE = '9e7b32ae8ad8594a15bb86fd3f0ee286144f39e84356c56bb2c9b4a4871cb068'
NAMES = ('BURNS', 'SMITH', 'IRON', 'BEANS', 'MARIO', 'PRINCE PERSIA')
H = lambda b: sha256(b).hexdigest()
D = lambda q: H(json.dumps(q, sort_keys=True, separators=(',', ':')).encode())


def run(output):
    assert output.resolve() == (ROOT / 'build/global-lag-1214').resolve()
    raw = T.B.ROM.read_bytes()
    assert H(raw) == PARENT
    image = Change.compose(raw)
    assert H(image) == CANDIDATE and Change.inverse(image) == raw
    assert Change.compose(image) == image and Change.inverse(raw) == raw
    delta = [i for i, (a, b) in enumerate(zip(raw, image)) if a != b]
    assert delta and all(2006032 <= i < 2006032 + 480 for i in delta)
    assert image[2006032 + 480:] == raw[2006032 + 480:]
    assert len(image) == len(raw) == 2097168
    aggregate = 'build/ff-main-hot-lag-1214/receipt.json'
    outer = json.loads((ROOT / aggregate).read_bytes())
    namespace = 'CF_cold_source_fast_final_1215'
    q = outer[namespace]
    assert q['source_qualified'] and q['private_native_qualified'] and not q['installed']
    assert (q['parent_SHA256'], q['candidate_SHA256']) == (PARENT, CANDIDATE)
    sources = {}
    def source(name, expected=None):
        path = Path(name)
        if not path.is_absolute():
            path = ROOT / ('tools/audit' if len(path.parts) == 1 else '') / path
        path = path.resolve()
        assert path.is_relative_to(ROOT)
        actual = H(path.read_bytes())
        if expected is not None:
            assert actual == expected, ('Frozen source', str(path), expected, actual)
        sources[path.relative_to(ROOT).as_posix()] = actual
    for name, digest in q['sources'].items():
        source(name, digest)
    rows = json.loads((output / 'dispatch.json').read_bytes())['lives_native_foot']
    for key, binding in q['per_gate_receipt_SHA256'].items():
        if key == 'root_native':
            assert binding['receipt'] == 'build/global-lag-1214/dispatch.json'
            assert binding['parent_SHA256'] == PARENT and binding['candidate_SHA256'] == CANDIDATE
            assert binding['names'] == list(NAMES[:4])
            gate = {h: {n: rows[h][n]['receipt'] for n in NAMES[:4]} for h in (PARENT, CANDIDATE)}
        else:
            assert binding['receipt'] == aggregate
            gate = outer
            for part in binding['namespace'].split('.'):
                gate = gate[part]
            assert gate['passed']
        assert D(gate) == binding['SHA256'], ('Changed gate', key)
    for name in ('record_cf_cold_source_qualification_1215.py', 'install_cf_cold_source_nightly_1215.py',
                 'install_verified_nightly_v1.py', 'capture_lives_native_1214.py', 'profile_boot_native_1214.py'):
        source(name)
    def native(image_hash, name):
        record = rows[image_hash][name]
        receipt = record['receipt']; state = receipt['qm']
        assert receipt['passed'] and receipt['native_execution']['ROM_SHA256'] == image_hash
        assert receipt['ROM_SHA256'] == image_hash and receipt['controller_only'] and not receipt['script_RAM_writes']
        assert state['name_matches_canonical_menu'] and state['stage_display_contract']['passed']
        assert len(state['stage_Main_costs']) >= 4 and len(record['images']) == 2
        assert receipt['menu_foot_pixels']['floor_matches_blue'] and receipt['menu_foot_pixels']['bounds'][3] == 199
        return dict(receipt_SHA256=D(receipt), native_execution=receipt['native_execution'],
            launch_context=receipt['launch_context'], images_SHA256=[im['SHA256'] for im in record['images']],
            confirm_to_lives_frames=state['confirm_to_lives_frames'], lives_to_stage_frames=state['lives_to_stage_frames'],
            stage_Main_costs=state['stage_Main_costs'], canonical_menu_lives_HUD_and_bottom199_passed=True)
    controls = {name: dict(candidate=native(CANDIDATE, name)) for name in NAMES}
    for name in NAMES[:4]:
        before, after = native(PARENT, name), controls[name]['candidate']
        assert (before['confirm_to_lives_frames'], after['confirm_to_lives_frames']) == (198, 192)
        assert before['lives_to_stage_frames'] == after['lives_to_stage_frames']
        a, b = before['stage_Main_costs'], after['stage_Main_costs']
        assert len(a) == len(b) and all(abs(x - y) <= 4 for x, y in zip(a, b))
        controls[name].update(parent=before, frames_saved=6,
            raw_stage_cycle_deltas=[y - x for x, y in zip(a, b)],
            stage_cycle_scope='Raw inclusive native timings retained exactly; differences are bounded to4cycles. No exact stage-cycle-array equality claim.')
    prior_path = ROOT / 'docs/qa/loading-followup-delivery-1215.json'
    prior = json.loads(prior_path.read_bytes())
    assert prior['passed'] and prior['installed_SHA256'] == PARENT
    result = dict(schema='cf-cold-source-qualification-1215/v1', qualified=True, installed=False,
        public_tester_updated=False, parent_SHA256=PARENT, image_SHA256=CANDIDATE,
        sources=[dict(path=p, SHA256=h) for p, h in sorted(sources.items())],
        source_evidence=dict(aggregate=aggregate, namespace=namespace, evidence_SHA256=D(q),
            per_gate_receipt_SHA256=q['per_gate_receipt_SHA256'], scope=q['scope']),
        private_native_controls=controls,
        closure=dict(physical_CHR=935, prefix_bytes=512, code_bytes_before_after=[476, 480],
            changed_bytes=len(delta), fixed_A1E0_footer_and_all_other_bytes_literal=True,
            exact_inverse_to_verified_67fc=True, new_ROM_CHR_RAM_allocations=0,
            compressed_data_art_music_cookies_and_mount_sizes_literal=True),
        inherited_delivery=dict(path=str(prior_path.relative_to(ROOT)), SHA256=H(prior_path.read_bytes()),
            observed_image_SHA256=PARENT,
            scope='Prior101 UI tests and prior19 integrated starts retain their exact hashes. This change affects only the temporary CF cold-kernel code, restored to FF before publication. New four-CF and Mario/Prince native starts are separately bound; no new101 replay.'),
        remaining=['Actual Downloads launch/guards and same-file Drive update are separate delivery steps.',
            'Cold loading remains visible; no zero-loading/zero-gameplay-lag or complete1-1 claim.'],
        Mesen_invoked_here=False, ROM_files=0)
    assert T.B.ROM.read_bytes() == raw
    (output / 'cf-cold-source-qualification-1215.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(qualified=True, image_SHA256=CANDIDATE, source_files=len(sources),
        native_owners=len(controls), changed_bytes=len(delta))), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    run(parser.parse_args().output)
