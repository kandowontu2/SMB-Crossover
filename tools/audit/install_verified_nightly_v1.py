"""Shared exact-manifest installer for the fixed Downloads nightly.

The caller supplies a frozen local composer and its qualification manifest.
Only the existing Downloads ROM and root's existing shared candidate change.
Rollback uses memory; public file upload is a separate operation.
"""
import json
from hashlib import sha256
from pathlib import Path

import capture_budget as Budget
import capture_lives_native_1214 as Lives
import nightly_patch_guard_v1 as Guard
import profile_boot_native_1214 as Boot
import trace_gb_audio_1214 as T

ROOT = Path(__file__).resolve().parents[2]
H = lambda b: sha256(b).hexdigest()


def install(proof_path, component, output, receipt_name):
    output, proof_path = Path(output).resolve(), Path(proof_path).resolve()
    assert output == (ROOT / 'build/global-lag-1214').resolve()
    assert proof_path.is_relative_to(ROOT / 'docs/qa')
    assert Path(receipt_name).name == receipt_name and receipt_name.endswith('.json')
    proof = json.loads(proof_path.read_bytes())
    assert proof['qualified'] and not proof['installed']
    names = list(proof['private_native_controls'])
    assert names, 'At least one qualified native control is required'
    bound = {}
    for source in proof['sources']:
        path = (ROOT / source['path']).resolve()
        assert path.is_relative_to(ROOT) and H(path.read_bytes()) == source['SHA256'], source
        bound[path] = source['SHA256']
    assert Path(component.__file__).resolve() in bound, 'Composer must be source-bound'
    assert Path(__file__).resolve() in bound, 'Installer must be source-bound'
    path = T.B.ROM
    before = path.read_bytes()
    assert H(before) == proof['parent_SHA256']
    image = component.compose(before)
    assert H(image) == proof['image_SHA256'] and component.inverse(image) == before
    roster = T.Q.R.PREV.roster(before)
    expected_controls = {}
    for name in names:
        assert name in roster, ('Unknown native control', name)
        expected = proof['private_native_controls'][name]['candidate']
        assert expected['native_execution']['ROM_SHA256'] == H(image)
        assert expected['canonical_menu_lives_HUD_and_bottom199_passed'] is True
        for key in ('confirm_to_lives_frames', 'lives_to_stage_frames'):
            assert type(expected[key]) is int and expected[key] >= 0, (name, key)
        costs = expected['stage_Main_costs']
        assert isinstance(costs, list) and len(costs) >= 4
        assert all(type(cost) is int and cost > 0 for cost in costs)
        expected_controls[name] = expected
    script, target = T.B.SHARED / 'controller.lua', T.B.SHARED / 'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == before
    receipt = dict(passed=False, installed=False, path=str(path), parent_SHA256=H(before),
        image_SHA256=H(image), proof_SHA256=H(proof_path.read_bytes()), backup_files_created=0,
        patch_or_release_created=False, public_tester_updated=False)
    receipt['patch_guard_before'] = Guard.check(path)
    changed = False
    try:
        with Budget.capture_lease():
            T.B.Native.require_free_workspace(ROOT, path, allow_interactive=True)
            assert path.read_bytes() == before, 'Downloads changed before install'
            assert target.read_bytes() == before and script.read_bytes() == idle, 'Native queue changed'
            changed = True
            path.write_bytes(image)
            assert path.read_bytes() == image
            target.write_bytes(image)
            receipt['patch_guard_after'] = Guard.check(path)
        Boot.main(installed=True)
        Lives.main(['--downloads', '--canonical', '--transition', '--settled', '--foot', *names])
        records = json.loads((output / 'dispatch.json').read_bytes())
        boot = records['native_boot_Downloads_verified']
        assert boot['image'] == H(image)
        observed = {}
        for name in names:
            r = records['lives_native_foot'][H(image)][name]['receipt']
            state = r['qm']; expected = expected_controls[name]
            assert r['passed'] and r['launch_context'] == 'Downloads'
            assert r['native_execution']['ROM_SHA256'] == H(image)
            assert r['controller_only'] and not r['script_RAM_writes']
            assert state['name_matches_canonical_menu'] and state['stage_display_contract']['passed']
            assert len(state['stage_Main_costs']) >= 4 and r['menu_foot_pixels']['bounds'][3] == 199
            assert r['menu_foot_pixels']['floor_matches_blue']
            assert state['confirm_to_lives_frames'] == expected['confirm_to_lives_frames']
            assert state['lives_to_stage_frames'] == expected['lives_to_stage_frames']
            observed[name] = dict(confirm_to_lives_frames=state['confirm_to_lives_frames'],
                lives_to_stage_frames=state['lives_to_stage_frames'], stage_Main_costs=state['stage_Main_costs'],
                native_execution=r['native_execution'], canonical_menu_lives_HUD_and_bottom199_passed=True)
        assert path.read_bytes() == target.read_bytes() == image and script.read_bytes() == idle
        receipt.update(passed=True, installed=True, installed_SHA256=H(path.read_bytes()), boot=boot,
            actual_Downloads_characters=observed, final_patch_guard=Guard.check(path),
            verification_scope=f'Fresh actual Downloads boot plus{len(names)} source-bound controller starts: canonical menu/lives/HUD names, floor removed/bottom199, at least4 ordinary stage Main completions. No full-stage traversal or zero-lag claim.')
    except BaseException as exc:
        receipt['failure'] = repr(exc)[:500]
        if changed:
            path.write_bytes(before)
            target.write_bytes(before)
            script.write_bytes(idle)
        receipt['rolled_back'] = path.read_bytes() == before
        raise
    finally:
        (output / receipt_name).write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({key: receipt[key] for key in ('passed', 'installed', 'installed_SHA256', 'path')}), flush=True)
