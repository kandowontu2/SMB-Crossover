"""Install only the source/native-qualified Mike stack-return correction."""
import json
from pathlib import Path

import compose_mike_draw_return_1130 as C
from nightly_patch_guard_v1 import check
from mesen_session_guard_v1 import require_free_workspace
from run_sonic_current_empty_cadence_1122 import SHARED

ROM = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PROOF = Path('docs/qa/mike-draw-return-source-1130.json')
PROOF_SHA256 = 'e28c21c5fcb8d22dbd960e0b7a5ce515dd822dbdb6361e5236c28f2f575da05d'
QA = Path('docs/qa/mike-draw-return-native-1130.json')


def evidence():
    assert C.H(PROOF.read_bytes()) == PROOF_SHA256
    proof = json.loads(PROOF.read_text())
    assert proof['passed'] and proof['source_CPU_only'] and not proof['Mesen']
    assert proof['parent_SHA256'] == C.PARENT and proof['candidate_SHA256'] == C.CANDIDATE
    for filename, digest in proof['bindings'].items():
        assert C.H(Path(filename).read_bytes()) == digest, filename
    return proof


def install():
    evidence()
    raw = ROM.read_bytes()
    assert C.H(raw) == C.PARENT
    image = C.compose(raw)
    assert C.H(image) == C.CANDIDATE and C.inverse(image) == raw
    qa = json.loads(QA.read_text())
    assert qa['private_qualification_complete'] and qa['candidate_SHA256'] == C.CANDIDATE
    assert qa['installer_SHA256'] == C.H(Path(__file__).read_bytes())
    guard = check(ROM)
    assert not guard['matching_patch_files']
    target, script = SHARED/'candidate.nes', SHARED/'controller.lua'
    assert set(SHARED.iterdir()) == {target, script} and target.read_bytes() == raw
    require_free_workspace(Path.cwd(), ROM, allow_interactive=True)
    try:
        ROM.write_bytes(image)
        target.write_bytes(image)
        assert ROM.read_bytes() == target.read_bytes() == image
        assert check(ROM)['ROM_sha256'] == C.CANDIDATE and not check(ROM)['matching_patch_files']
    except BaseException:
        ROM.write_bytes(raw)
        target.write_bytes(raw)
        raise
    return dict(passed=True, parent_SHA256=C.PARENT, candidate_SHA256=C.CANDIDATE,
        installed=True, changed_bytes=1, backups=0, new_ROM_files=0, releases=0)


if __name__ == '__main__':
    print(json.dumps(install()), flush=True)
