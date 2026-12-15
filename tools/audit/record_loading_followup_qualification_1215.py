"""Bind Jay, WWF and common-copy source gates to their combined native image."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

import compose_cold_speed_bundle_1215 as Previous
import compose_loading_followup_bundle_1215 as Change

ROOT = Path(__file__).resolve().parents[2]
PARENT = 'b27a46ed9d378f2d48e7b42f559d6546bda590f59937874c21f1082287147b61'
REFERENCE = '0a43ee36a366b47ce9e2b7e0da851873ce557224488c59397b00e8b3ed297301'
NAMES = ('JAY MCCRAY', 'STEVE HERMANN', 'HULK HOGAN', 'TED DIBIASE', 'BAM BAM BIGELOW',
    'HONKY TONK MAN', 'RANDY SAVAGE', 'ANDRE THE GIANT', 'BUB', 'EXCITEBIKE',
    'DONKEY KONG JR', 'PRINCE PERSIA', 'GETSU FUMA', 'MEGA GIANT MARIO',
    'MINI MARIO', 'SONIC', 'BURNS', 'MARIO', 'FF BLACK MAGE')
WWF_NAMES = NAMES[2:8]
COMMON_NAMES = NAMES[8:16] + NAMES[:2]
H = lambda b: sha256(b).hexdigest()
D = lambda q: H(json.dumps(q, sort_keys=True, separators=(',', ':')).encode())


def run(output):
    assert output.resolve() == (ROOT / 'build/global-lag-1214').resolve()
    import trace_gb_audio_1214 as T
    raw = T.B.ROM.read_bytes()
    assert H(raw) == PARENT, 'Qualification precedes Downloads replacement'
    reference = Previous.inverse(raw)
    assert H(reference) == REFERENCE
    image = Change.compose(raw)
    assert Change.inverse(image) == raw and Change.compose(image) == image and Change.inverse(raw) == raw
    sources, evidence, footprints, singles = {}, [], [], {}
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

    children = (
        ('Jay', Change.Jay, 'build/metal-warm-header-1214/receipt.json', 'Jay_Steve_byte_group_final_1215'),
        ('WWF', Change.WWF, 'build/ff-main-hot-lag-1214/receipt.json', 'WWF_cold_pair_copy_final_1215'),
        ('Common', Change.Common, 'build/shared-attribute-render-1214/receipt.json', 'Common_cold_verify_pair_final_1215'),
    )
    for label, module, aggregate, namespace in children:
        outer = json.loads((ROOT / aggregate).read_bytes())
        q = outer[namespace]
        assert q['source_qualified'] and q['private_native_qualified'] and not q['installed']
        base = raw if q['parent_SHA256'] == PARENT else reference
        assert q['parent_SHA256'] == H(base) and q['candidate_SHA256'] == H(module.compose(base))
        local = module.compose(raw)
        assert module.inverse(local) == raw and module.compose(local) == local
        singles[label] = H(local)
        delta = {i for i, (a, b) in enumerate(zip(raw, local)) if a != b}
        assert delta and all(not delta & other for other in footprints)
        footprints.append(delta)
        for name, digest in q.get('sources', q.get('bindings', {})).items():
            source(name, digest)
        gates = {}
        for key, digest in q.get('gate_receipt_SHA256', {}).items():
            assert D(outer[key]) == digest, ('Changed gate', key)
            gates[key] = digest
        if label == 'WWF':
            import finalize_wwf_cold_pair_copy_1215 as Final
            gate = outer[q['source_namespace']]
            # The frozen stage ledger retains its experimental metadata
            # flag. The SHA-bound finalizer is the qualification authority;
            # independently recheck every current active stage function.
            assert gate['passed']
            for stage in Final.FUNCTIONS:
                assert gate['stages'][stage]['passed']
                assert gate['stages'][stage]['active_function_SHA256'] == Final.function_binding(stage)
            gates[q['source_namespace']] = D(gate)
        evidence.append(dict(component=label, aggregate=aggregate, namespace=namespace,
            evidence_SHA256=D(q), observed_parent_SHA256=q['parent_SHA256'],
            observed_candidate_SHA256=q['candidate_SHA256'], local_parent_SHA256=PARENT,
            local_candidate_SHA256=H(local), source_gate_receipt_SHA256=gates,
            scope=q.get('scope') or q['coverage_limit'],
            component_contracts={key: q[key] for key in ('cookie_scope', 'retired_kernel_scope',
                'original_mapper_handoff_scope', 'private_dead_stack_scope') if key in q}))
    combined_delta = {i for i, (a, b) in enumerate(zip(raw, image)) if a != b}
    assert combined_delta == set.union(*footprints)
    assert len(image) == len(raw) == 2097168
    assert Change.Jay.compose(Change.Common.compose(Change.WWF.compose(raw))) == image
    assert Change.WWF.compose(Change.Jay.compose(Change.Common.compose(raw))) == image
    for name in ('compose_loading_followup_bundle_1215.py', 'record_loading_followup_qualification_1215.py',
            'install_loading_followup_nightly_1215.py', 'capture_lives_native_1214.py',
            'profile_boot_native_1214.py', 'run_jay_byte_native_1215.py'):
        source(name)

    records = json.loads((output / 'dispatch.json').read_bytes())['lives_native_foot']
    def native(image_hash, name):
        row = records[image_hash][name]
        r = row['receipt']; state = r['qm']
        assert r['passed'] and r['ROM_SHA256'] == r['native_execution']['ROM_SHA256'] == image_hash
        assert r['controller_only'] and not r['script_RAM_writes']
        assert state['name_matches_canonical_menu'] and state['stage_display_contract']['passed']
        assert len(state['stage_Main_costs']) >= 4 and len(row['images']) == 2
        assert r['menu_foot_pixels']['floor_matches_blue'] and r['menu_foot_pixels']['bounds'][3] == 199
        return dict(receipt_SHA256=D(r), native_execution=r['native_execution'], launch_context=r['launch_context'],
            images_SHA256=[im['SHA256'] for im in row['images']],
            confirm_to_lives_frames=state['confirm_to_lives_frames'], lives_to_stage_frames=state['lives_to_stage_frames'],
            stage_Main_costs=state['stage_Main_costs'], canonical_menu_lives_HUD_and_bottom199_passed=True)
    controls = {name: dict(combined=native(H(image), name)) for name in NAMES}
    for label, names in (('Jay', NAMES[:2]), ('WWF', WWF_NAMES), ('Common', COMMON_NAMES)):
        for name in names:
            controls[name].setdefault('single_children', {})[label] = native(singles[label], name)
    for name in NAMES[:8]:
        old = native(PARENT, name)
        single = controls[name]['single_children']['Jay' if name in NAMES[:2] else 'WWF']
        assert old['stage_Main_costs'] == single['stage_Main_costs']
        assert old['lives_to_stage_frames'] == single['lives_to_stage_frames']
        assert old['confirm_to_lives_frames'] - single['confirm_to_lives_frames'] == (134 if name in NAMES[:2] else 2)
        controls[name]['parent'] = old
        controls[name]['combined_frames_saved'] = old['confirm_to_lives_frames'] - controls[name]['combined']['confirm_to_lives_frames']
    prior_path = ROOT / 'docs/qa/cold-speed-delivery-1215.json'
    prior = json.loads(prior_path.read_bytes())
    assert prior['passed'] and prior['installed'] and prior['installed_SHA256'] == PARENT
    result = dict(schema='loading-followup-qualification-1215/v1', qualified=True, installed=False,
        public_tester_updated=False, parent_SHA256=PARENT, image_SHA256=H(image),
        sources=[dict(path=p, SHA256=h) for p, h in sorted(sources.items())],
        source_evidence=evidence, private_native_controls=controls,
        closure=dict(pairwise_disjoint_footprints=True, child_changed_bytes=dict(zip(singles, map(len, footprints))),
            total_changed_bytes=len(combined_delta), all_other_bytes_literal=True,
            composition_commutes=True, inverse_exact_to_verified_b27=True, new_ROM_CHR_RAM_allocations=0),
        inherited_delivery=dict(path=str(prior_path.relative_to(ROOT)), SHA256=H(prior_path.read_bytes()),
            observed_image_SHA256=PARENT, scope='Prior UI and Prince/CF qualifications retain their own image hashes. New source gates establish equivalent common-copy behavior for its typed current callers; new native controls cover all16 observed changed routes plus Burns/Mario/BlackMage. This is not a fresh101-actor replay.'),
        remaining=['Actual Downloads launch and patch guards are separate delivery steps.',
            'Drive upload is blocked until browser startup recovers; do not call the shared tester file current.',
            'Cold loading remains visible for some actors; no zero-loading/zero-gameplay-lag claim.',
            'Sound Test WWF catalog rows and optional highlighted walking remain separate.'],
        Mesen_invoked_here=False, ROM_files=0)
    assert T.B.ROM.read_bytes() == raw
    (output / 'loading-followup-qualification-1215.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(qualified=True, image_SHA256=H(image), source_files=len(sources),
        source_components=len(evidence), native_combined_owners=len(controls), changed_bytes=len(combined_delta))), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    run(parser.parse_args().output)
