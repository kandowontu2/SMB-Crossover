"""Bind Prince's faster transport to current loader, validator and native checks."""
import json
import sys
from pathlib import Path
from unittest.mock import patch
import install_verified_nightly_v1 as install
import check_prince_verify_read_1215 as gate
import check_prince_verify_recovery_1215 as recovery
import check_prince_verify_repeat_1215 as repeat
import bind_prince_stage_pages_1215 as previous
import study_lives_map_init_1215 as maps

build = gate.build
OUT = gate.OUT.parent
PROOF = 'prince-verify-read-qualification-1215.json'


def qualify(build=build, namespace='prince_verify_read_1215', proof_name=PROOF,
            expected_parent='9412b7048459c4cfaeb09302df98e5158126049bc5c9d8506bf920fb8547e5c4',
            expected_child='9dbd3b4c6968f0922933134790a90776eaded443bb9ccff2a4f1d3666fcd9983',
            cuts=226, saved=6, extra_sources=()):
    raw = install.T.B.ROM.read_bytes()
    image = build.compose(raw)
    parent, child = map(install.H, (raw, image))
    assert parent == expected_parent and child == expected_child
    assert build.inverse(image) == raw
    with patch.object(previous, 'build', build):
        auth = previous.validate(raw, image)
    data = json.loads(gate.OUT.read_bytes())
    q = data[namespace]
    assert q['parent'] == parent and q['image'] == child
    assert q['source'] == install.H(Path(build.__file__).read_bytes())
    assert q['test'] == install.H(Path(gate.__file__).read_bytes())
    assert q['cuts'] == cuts and q['minimum_sp'] >= 170
    assert q['native'][0]['delay']-q['native'][1]['delay'] == saved
    assert q['bytes_each_pass'] == [6417, 5620, 1268, 2629, 254]
    for name in ('lifetime', 'mount', 'faults'):
        r = q[name]
        assert r['passed'] and r['candidate_SHA256'] == child and r['parent_SHA256'] == parent
        assert r['source_SHA256'] == install.H(Path(getattr(recovery.old, name).__file__).read_bytes())
        assert r['composer_source_SHA256'] == q['source']
    assert q['lifetime']['no_retired_helper_execution'] and q['lifetime']['remount_bytes'] == 254
    assert q['lifetime']['restored_actor_instructions_and_operands_exact']
    assert len(q['mount']['rows']) == 6 and all(r['events']['no_decoder_execution_after_fault'] for r in q['mount']['rows'])
    f = q['faults']
    assert len(f['faults']) == 6 and len(f['transitions']) == len(f['warm']) == 2
    assert f['legacy_private_stream_read_fault']['unchanged']
    controls = {}
    for name in ('PRINCE PERSIA', 'MARIO', 'BURNS'):
        a, b = [gate.native.read(data['lives_native_foot'][h][name], h) for h in (parent, child)]
        assert a['images'] == b['images']
        assert all(x <= y for x, y in zip(b['frames'], a['frames'], strict=True))
        row = data['lives_native_foot'][child][name]['receipt']
        state = row['qm']
        controls[name] = dict(candidate=dict(native_execution=row['native_execution'],
            canonical_menu_lives_HUD_and_bottom199_passed=True,
            confirm_to_lives_frames=state['confirm_to_lives_frames'],
            lives_to_stage_frames=state['lives_to_stage_frames'], stage_Main_costs=state['stage_Main_costs']))
    r = data['lives_init_repeat'][child]['PRINCE PERSIA']
    assert [m['lives'] for m in r['maps']] == [2, 1, 0] and r['maps'][-1]['play'] == 120
    assert all(m.get('dead', 0) > 0 for m in r['maps'][:2])
    codec = build.parent.codec if hasattr(build.parent, 'codec') else build.parent.parent.codec
    modules = (install, install.Lives, build, build.parent, codec,
               codec.Build, build.I, gate, gate.native, recovery, repeat,
               recovery.old, recovery.old.lifetime, recovery.old.mount, recovery.old.faults,
               previous, previous.validator, maps)
    paths = [Path(__file__), install.ROOT/'docs/qa/allocations/prince-byte-codec-1215.json',
             *(Path(m.__file__) for m in modules), *map(Path, extra_sources)]
    proof = dict(qualified=True, installed=False, parent_SHA256=parent, image_SHA256=child,
        sources=[dict(path=p.resolve().relative_to(install.ROOT).as_posix(),
                      SHA256=install.H(p.read_bytes())) for p in paths],
        private_native_controls=controls, checks=q, validator=auth,
        repeat_lives=dict(script=r['script'], cards=[m['card'] for m in r['maps']]),
        scope=f'{saved} fewer native pre-card frames for Prince. {cuts} reached interrupt boundaries, 2560 validator cases, exact actor/source lifetime and 254-byte remount, six mount failures/retries, six general failure/retry pairs, warm and foreign-owner checks, three controller lives and two other character controls. Remaining loading and gameplay lag is open.')
    (OUT/proof_name).write_text(json.dumps(proof, indent=2)+'\n')
    print('Qualified', child, flush=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['--install']:
        install.install(install.ROOT/'docs/qa'/PROOF, build, OUT, 'prince-verify-read-delivery-1215.json')
    else:
        qualify()
