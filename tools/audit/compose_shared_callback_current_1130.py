"""Combine four shared callback optimizations over the repaired nightly.

Mount/inverse are private byte-local composition checks. Installation also
requires frozen component source proofs and the root's native qualification.
No cartridge or capture is written by default.
"""
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path

import compose_shared_e0_ready_exit_1130 as E0
import compose_shared_fc_key_lookup_1130 as FC
import compose_shared_c1_frame_unroll_1130 as C1
import compose_shared_d5_epoch_inline_1130 as D5
import compose_shared_renderer_current_1130 as Previous
import compose_mike_draw_return_1130 as Repair

PARENT = Repair.CANDIDATE
CANDIDATE = '5430f6c5c9e50e5fe0b3d26789430d4c6632a72024c779a814103d93d67ef12b'
ROM = Previous.ROM
QA = Path('docs/qa/shared-callback-current-native-1130.json')
COMPONENTS = (E0, FC, C1, D5)
PROOFS = {
    Path('docs/qa/shared-e0-ready-exit-source-1130.json'):
        ('bbd918de9cf33ce2781f155066649042f7c44647e6577a394dc95e5b0e2f1140',
         E0.PARENT, E0.CANDIDATE),
    Path('docs/qa/shared-fc-key-lookup-source-1130.json'):
        ('b46665453a2df8d9f2ca123c2ed3f14e3b606b815f0e421db8aef7641d692c1a',
         FC.PARENT, FC.CANDIDATE),
    Path('docs/qa/shared-c1-frame-unroll-source-1130.json'):
        ('8b1df8d36f042ee0b8ba8ad9de035a92bcd3d919fba1bb3296eaaa90ff842d87',
         Previous.CANDIDATE, 'd8b2c856ec1ca939c63ea91ec9ff7682e51d08e4b33478e412a9ef52038e9c6c'),
    Path('docs/qa/shared-d5-epoch-inline-source-1130.json'):
        ('aa6b87e58a01dff0936dcc2f99d6de5a49c0d4c1cfd8230cc1c5cd141fb1ea76',
         D5.PARENT, D5.CANDIDATE),
}
H = lambda raw: sha256(raw).hexdigest()


def evidence():
    result = []
    for path, (digest, parent, candidate) in PROOFS.items():
        assert digest and H(path.read_bytes()) == digest, ('Frozen component proof', path)
        proof = json.loads(path.read_text())
        assert proof['passed'] and not proof['Mesen']
        if 'source_CPU_only' in proof:
            assert proof['source_CPU_only']
        else:
            assert proof['scope'].startswith('Source CPU') and proof['no_ROM_copy']
        assert proof['parent_SHA256'] == parent and proof['candidate_SHA256'] == candidate
        for filename, expected in proof.get('bindings', proof.get('source_SHA256')).items():
            assert H(Path(filename).read_bytes()) == expected, filename
        result.append(proof)
    return result


def mount(raw):
    assert H(raw) == PARENT
    Previous.inverse(Repair.inverse(raw))
    extents = (E0.static_extents(), FC.static_extents(), C1.edits(), D5.static_extents())
    owned = [{i for at, old, new in rows for i in range(at, at+len(old))}
             for rows in extents]
    assert all(not a.intersection(b) for a, b in permutations(owned, 2))
    images = []
    for order in permutations(COMPONENTS):
        image = raw
        for component in order:
            image = component.compose(image)
        restored = image
        for component in reversed(order):
            restored = component.inverse(restored)
        assert restored == raw
        images.append(image)
    assert all(image == images[0] for image in images)
    image = images[0]
    assert len(raw) == len(image) and raw[:16] == image[:16]
    allowed = set().union(*owned)
    assert all(a == b or i in allowed for i, (a, b) in enumerate(zip(raw, image)))
    assert raw[1048592:] == image[1048592:], 'All CHR bytes retained'
    if CANDIDATE:
        assert H(image) == CANDIDATE
    return image


def compose(raw):
    evidence()
    return mount(raw)


def inverse(image):
    raw = image
    for component in reversed(COMPONENTS):
        raw = component.inverse(raw)
    assert H(raw) == PARENT and mount(raw) == image
    return raw


def install(raw, image):
    from nightly_patch_guard_v1 import check
    from mesen_session_guard_v1 import require_free_workspace
    from run_sonic_current_empty_cadence_1122 import SHARED
    assert compose(raw) == image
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
        inverse_exact=inverse(image) == raw, installed=args.install,
        captures=0, backups=0, new_ROM_files=0, releases=0)), flush=True)
