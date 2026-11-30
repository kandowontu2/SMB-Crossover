"""Install the qualified shared lag update directly, without backups/releases.

Run under the bounded runner using the existing two-file native output root.
Actual Downloads launch checks follow installation and are recorded separately.
"""
from hashlib import sha256
import json
from pathlib import Path

import compose_shared_tail_audio_current_1130 as Component
from nightly_patch_guard_v1 import check
from run_sonic_current_empty_cadence_1122 import SHARED
from mesen_session_guard_v1 import require_free_workspace

H = lambda raw: sha256(raw).hexdigest()
ROM = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
QA = Path('docs/qa/shared-tail-audio-current-native-1130.json')


def main():
    proof = json.loads(Component.OUTPUT.read_text())
    qa = json.loads(QA.read_text())
    assert proof['passed'] and qa['private_qualification_complete']
    assert H(Component.OUTPUT.read_bytes()) == qa['source_receipt_SHA256']
    assert proof['candidate_SHA256'] == qa['candidate_SHA256']
    for filename, digest in proof['bindings'].items():
        assert H(Path(filename).read_bytes()) == digest, filename
    before = check(ROM)
    assert not before['matching_patch_files']
    raw = ROM.read_bytes()
    assert H(raw) == proof['parent_SHA256']
    image = Component.compose(raw)
    assert H(image) == proof['candidate_SHA256'] and Component.inverse(image) == raw
    target, controller = SHARED/'candidate.nes', SHARED/'controller.lua'
    assert set(SHARED.iterdir()) == {target, controller} and target.read_bytes() == raw
    require_free_workspace(Path.cwd(), ROM, allow_interactive=True)
    try:
        ROM.write_bytes(image)
        target.write_bytes(image)
        after = check(ROM)
        assert not after['matching_patch_files']
        assert after['ROM_sha256'] == H(image)
        assert ROM.read_bytes() == target.read_bytes() == image
    except BaseException:
        ROM.write_bytes(raw)
        target.write_bytes(raw)
        raise
    print(json.dumps(dict(installed=True, path=str(ROM), SHA256=H(image),
        verified_installed_bytes=True, patch_guard_clear=True, backups=0,
        releases=0, captures=0, actual_Downloads_launch_validation='pending')),
        flush=True)


if __name__ == '__main__':
    main()
