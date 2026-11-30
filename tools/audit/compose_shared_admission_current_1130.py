"""Combine independently qualified A1/D9 admission edits; no ROM output by default."""
import ast
from hashlib import sha256
import json
from pathlib import Path

import compose_shared_a1_admission_1130 as A1
import compose_shared_d9_side_admission_1130 as D9

PARENT = A1.PARENT
CANDIDATE = 'b96c8832f0565e52fb11c137d6ff07072ffca289979ce8a599ca1ac3f22f091f'
ROM = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
QA = Path('docs/qa/shared-admission-current-native-1130.json')
JOINT = Path('docs/qa/shared-admission-joint-isr-1130.json')
PROOFS = {
    Path('build/shared-a1-admission-1130/receipt.json'):
        'fc3ce82d7c474572768a745f0e0ae7adba363558b8c538c7da13e65a0a9f6684',
    Path('build/shared-d9-side-admission-1130/receipt.json'):
        'e59893d6f35504efc50a5851a5b9c5274a5f41bedfa52512088843ec3e7bab07',
}
H = lambda data: sha256(data).hexdigest()


def evidence():
    proofs = []
    for path, digest in PROOFS.items():
        assert H(path.read_bytes()) == digest, ('Frozen component receipt', path)
        proof = json.loads(path.read_text())
        assert proof['passed'] and proof['parent_SHA256'] == PARENT
        for filename, expected in proof.get('bindings', proof.get('source_SHA256')).items():
            assert H(Path(filename).read_bytes()) == expected, filename
        proofs.append(proof)
    joint = json.loads(JOINT.read_text())
    # The executed Python aggregate represented these averages as floats.
    for row in joint['profiles']['cohorts']:
        row['saved_per_Main'] = float(row['saved_per_Main'])
    canonical = json.dumps(joint, sort_keys=True, separators=(',', ':')).encode()
    assert H(canonical) == '46109f4beafc395c80ceff0c37212706ad38b2a0a2a06d4574d36d8a40ae26b4'
    assert joint['passed'] and joint['joint_SHA256'] == CANDIDATE
    for filename, expected in joint['source_SHA256'].items():
        assert H(Path(filename).read_bytes()) == expected, filename
    protocol = Path('tools/audit/check_shared_admission_joint_1130.py')
    assert H(protocol.read_bytes()) == 'b51a22602a6c0ad97fe75f7dc23cad889b6ab412a95893730b3c2ebf17a7fa72'
    tree = ast.dump(ast.parse(protocol.read_text()), include_attributes=False)
    assert H(tree.encode()) == 'a4154185f1f4ca56c9889c1a5e8fd417db792dd133b3d460226109dfc09f4854'
    assert proofs[1]['composition']['combined_SHA256'] == CANDIDATE
    return proofs, joint


def compose(raw):
    assert H(raw) == PARENT
    evidence()
    a1, d9 = A1.compose(raw), D9.compose(raw)
    left = {i for at, old, _ in A1.static_extents() for i in range(at, at+len(old))}
    right = {i for at, old, _ in D9.static_extents() for i in range(at, at+len(old))}
    assert not left.intersection(right)
    image = D9.transform(a1)
    assert image == A1.transform(d9) and H(image) == CANDIDATE
    assert A1.inverse(D9.inverse(image), expected_parent=PARENT) == raw
    assert D9.inverse(A1.inverse(image, expected_parent=H(d9)), expected_parent=raw) == raw
    return image


def inverse(image):
    assert H(image) == CANDIDATE
    raw = A1.inverse(D9.inverse(image), expected_parent=PARENT)
    assert compose(raw) == image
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
        assert check(ROM)['ROM_sha256'] == CANDIDATE
        assert not check(ROM)['matching_patch_files']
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
        inverse_exact=inverse(image) == raw, installed=args.install, backups=0,
        captures=0, new_ROM_files=0, releases=0)), flush=True)
