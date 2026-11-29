"""Mount the qualified early-Up packet onto the delivered shared-engine ROM."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import prince_brick_up_inline_1130 as Up

H = lambda value: sha256(value).hexdigest()
BASE = Path('build/shared-engine-costs-1130/candidate.nes')
PARENT = 'f099c547ff4701dd7a3b77664f8a342457ba2944f3d48b1cff09033c1f4ac611'
COMPONENT = Path('build/prince-brick-up-reuse-1129')


def compose(raw):
    native_parent = raw
    if H(raw) == 'e019c3f1a241a5f39b803f167b410713e0ab68e738930be0ff7cf1bef5829d8a':
        import compose_shinobi_shared_epoch_1130 as Epoch
        import compose_inventory_supported_dispatch_1130 as Inventory
        native_parent = Inventory.inverse(Epoch.transform(raw, True)[0])
    if H(native_parent) != PARENT:
        import compose_legacy_ui_weapon_dispatch_1130 as Local
        assert H(Local.inverse(native_parent)) == PARENT
    proof_path = COMPONENT / 'receipt.json'
    proof = json.loads(proof_path.read_text())
    component = (COMPONENT / 'candidate.nes').read_bytes()
    assert Up.CANDIDATE and H(component) == proof['candidate_SHA256'] == Up.CANDIDATE
    assert proof['CPU']['passed'] and proof['inverse_exact']
    assert proof['source_SHA256'] == H(Path(Up.__file__).read_bytes())
    parts, changes = Up.components(raw)
    original = Up.Loader.extract(raw)[0]
    assert parts[:3] == original[:3]
    assert parts == Up.Loader.extract(component)[0]
    image = Up.repack(raw, parts)
    assert Up.Loader.extract(image)[0] == parts
    restored_parts = Up.components(image, reverse=True)[0]
    restored = Up.Loader.repack(image, restored_parts, Up.Loader.extract(image)[1])
    assert restored == raw
    cookie = Up.Loader.Pipe.Packet.COOKIE
    native_diffs = [i for i, (a, b) in enumerate(zip(raw[:16+128*8192],
                                                   image[:16+128*8192])) if a != b]
    assert all(cookie <= i < cookie+16 for i in native_diffs)
    return image, dict(
        passed=True, candidate_SHA256=H(image), parent_SHA256=H(raw),
        component_SHA256=H(component), component_receipt_SHA256=H(proof_path.read_bytes()),
        component_source_SHA256=proof['source_SHA256'],
        CPU=proof['CPU'], inverse_exact=True,
        other_three_decoded_streams_unchanged=True,
        existing_native_shared_changes_preserved=True,
        native_diffs_only_Prince_cookie=native_diffs,
        component_changes=changes, packet_bytes=Up.Loader.extract(image)[3],
        native_Mesen_pending=True, installed=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--parent', type=Path, default=BASE)
    args = parser.parse_args()
    image, proof = compose(args.parent.read_bytes())
    proof['source_SHA256'] = H(Path(__file__).read_bytes())
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof, indent=2)+'\n')
    print(json.dumps({k:v for k,v in proof.items()
                      if k not in ('CPU','component_changes')}), flush=True)
