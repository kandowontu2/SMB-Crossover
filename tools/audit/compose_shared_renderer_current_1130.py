"""Apply the qualified native4 renderer to the delivered admission nightly.

No cartridge is written by default. The source proof and byte-local inverse
bind the two components; root owns all native verification and installation.
"""
from hashlib import sha256
import json
from pathlib import Path

import compose_shared_admission_current_1130 as Admission
import compose_shared_pointer_delta_1130 as Render

PARENT = Admission.CANDIDATE
CANDIDATE = 'f74de388801d1f29021dfac1b99780ea2569e1eb20683ea70cc1d6bca2dfec17'
SOURCE_PARENT = Render.PARENT
ROM = Admission.ROM
PROOF = Path('build/shared-pointer-delta-1130/receipt.json')
QA = Path('docs/qa/shared-renderer-current-native-1130.json')
PROOF_SHA256 = '2cdf9d0e82f4966c5a9ed572a0646daefef94b6ec118bf7c45d22b6d75ad6519'
H = lambda raw: sha256(raw).hexdigest()


def evidence():
    assert PROOF_SHA256 and H(PROOF.read_bytes()) == PROOF_SHA256
    proof = json.loads(PROOF.read_text())
    assert proof['passed'] and proof['source_CPU_only'] and not proof['Mesen']
    assert proof['parent_SHA256'] == SOURCE_PARENT
    assert proof['candidate_SHA256'] == Render.FAST_CANDIDATE
    for filename, digest in proof['bindings'].items():
        assert H(Path(filename).read_bytes()) == digest, filename
    Admission.evidence()
    return proof


def compose(raw):
    assert H(raw) == PARENT
    evidence()
    old = Admission.inverse(raw)
    renderer = Render.compose(old, fast=True)
    image = Render.compose(raw, fast=True)
    assert image == Admission.D9.transform(Admission.A1.transform(renderer))
    assert H(image) == CANDIDATE
    assert Render.inverse(image) == raw
    assert Admission.D9.transform(Admission.A1.transform(image, reverse=True), reverse=True) == renderer
    assert len(raw) == len(image) and raw[:16] == image[:16]
    return image


def inverse(image):
    raw = Render.inverse(image)
    assert H(raw) == PARENT and compose(raw) == image
    return raw


def install(raw, image):
    from nightly_patch_guard_v1 import check
    from mesen_session_guard_v1 import require_free_workspace
    from run_sonic_current_empty_cadence_1122 import SHARED
    qa = json.loads(QA.read_text())
    assert qa['private_qualification_complete'] and qa['candidate_SHA256'] == H(image)
    assert qa['composer_SHA256'] == H(Path(__file__).read_bytes())
    assert not check(ROM)['matching_patch_files'] and ROM.read_bytes() == raw
    target, script = SHARED/'candidate.nes', SHARED/'controller.lua'
    assert set(SHARED.iterdir()) == {target, script} and target.read_bytes() == raw
    require_free_workspace(Path.cwd(), ROM, allow_interactive=True)
    try:
        ROM.write_bytes(image)
        target.write_bytes(image)
        assert ROM.read_bytes() == target.read_bytes() == image
        assert check(ROM)['ROM_sha256'] == H(image) and not check(ROM)['matching_patch_files']
    except BaseException:
        ROM.write_bytes(raw)
        target.write_bytes(raw)
        raise


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install', action='store_true')
    args = parser.parse_args()
    raw = ROM.read_bytes()
    image = compose(raw)
    if args.install:
        install(raw, image)
    print(json.dumps(dict(passed=True, parent_SHA256=H(raw), candidate_SHA256=H(image),
        inverse_exact=inverse(image) == raw, installed=args.install, captures=0,
        new_ROM_files=0, backups=0, releases=0)), flush=True)
