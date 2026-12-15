"""Replace the Downloads nightly with the qualified cold-loader child.

Root owns the native queue. Rollback bytes live only in memory; no backup,
patch, release or public Drive mutation is created by this installer.
"""
import argparse
import json
from hashlib import sha256
from pathlib import Path

import capture_budget as Budget
import capture_lives_native_1214 as Lives
import compose_cold_speed_bundle_1215 as Build
import nightly_patch_guard_v1 as Guard
import profile_boot_native_1214 as Boot
import trace_gb_audio_1214 as T

ROOT = Path(__file__).resolve().parents[2]
PROOF = ROOT / 'docs/qa/cold-speed-qualification-1215.json'
NAMES = ('PRINCE PERSIA', 'BURNS', 'SMITH', 'IRON', 'BEANS', 'MARIO', 'FF BLACK MAGE')
H = lambda b: sha256(b).hexdigest()


def main(output):
    assert output.resolve() == (ROOT / 'build/global-lag-1214').resolve()
    proof = json.loads(PROOF.read_bytes())
    assert proof['qualified'] and not proof['installed']
    for binding in proof['sources']:
        path = (ROOT / binding['path']).resolve()
        assert path.is_relative_to(ROOT) and H(path.read_bytes()) == binding['SHA256'], binding
    path = T.B.ROM
    before = path.read_bytes()
    assert H(before) == proof['parent_SHA256']
    image = Build.compose(before)
    assert H(image) == proof['image_SHA256'] and Build.inverse(image) == before
    script, target = T.B.SHARED / 'controller.lua', T.B.SHARED / 'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == before
    receipt = dict(passed=False, installed=False, path=str(path), parent_SHA256=H(before),
        image_SHA256=H(image), proof_SHA256=H(PROOF.read_bytes()), backup_files_created=0,
        patch_or_release_created=False, public_tester_updated=False)
    receipt['patch_guard_before'] = Guard.check(path)
    changed = False
    try:
        with Budget.capture_lease():
            T.B.Native.require_free_workspace(ROOT, path, allow_interactive=True)
            assert path.read_bytes() == before, 'Downloads changed before installation'
            assert target.read_bytes() == before and script.read_bytes() == idle, 'Native queue changed'
            changed = True
            path.write_bytes(image)
            assert path.read_bytes() == image
            target.write_bytes(image)
            receipt['patch_guard_after'] = Guard.check(path)
        Boot.main(installed=True)
        Lives.main(['--downloads', '--canonical', '--transition', '--settled', '--foot', *NAMES])
        records = json.loads((output / 'dispatch.json').read_bytes())
        boot = records['native_boot_Downloads_verified']
        assert boot['image'] == H(image)
        observed = {}
        for name in NAMES:
            r = records['lives_native_foot'][H(image)][name]['receipt']
            state = r['qm']
            assert r['passed'] and r['launch_context'] == 'Downloads'
            assert r['native_execution']['ROM_SHA256'] == H(image)
            assert r['controller_only'] and not r['script_RAM_writes']
            assert state['name_matches_canonical_menu'] and state['stage_display_contract']['passed']
            assert len(state['stage_Main_costs']) == 4 and r['menu_foot_pixels']['bounds'][3] == 199
            if name in proof['private_native_controls']:
                expected = proof['private_native_controls'][name]['combined']
                assert state['confirm_to_lives_frames'] == expected['confirm_to_lives_frames']
                assert state['lives_to_stage_frames'] == expected['lives_to_stage_frames']
            observed[name] = dict(confirm_to_lives_frames=state['confirm_to_lives_frames'],
                lives_to_stage_frames=state['lives_to_stage_frames'],
                stage_Main_costs=state['stage_Main_costs'], native_execution=r['native_execution'],
                canonical_menu_lives_stage_HUD_and_bottom199_passed=True)
        assert path.read_bytes() == target.read_bytes() == image and script.read_bytes() == idle
        receipt.update(passed=True, installed=True, installed_SHA256=H(path.read_bytes()), boot=boot,
            actual_Downloads_characters=observed,
            verification_scope='Fresh actual Downloads boot plus all five changed actors, Mario and Black Mage: canonical names, bottom-aligned menu preview, visible lives and first four ordinary stage Main completions. Not full-stage traversal or zero lag.',
            final_patch_guard=Guard.check(path))
    except BaseException as exc:
        receipt['failure'] = repr(exc)[:500]
        if changed:
            path.write_bytes(before)
            target.write_bytes(before)
            script.write_bytes(idle)
        receipt['rolled_back'] = path.read_bytes() == before
        raise
    finally:
        (output / 'cold-speed-delivery-1215.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({key: receipt[key] for key in ('passed', 'installed', 'installed_SHA256', 'path')}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    main(parser.parse_args().output)
