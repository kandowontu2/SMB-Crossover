"""Combine qualified shared callback and inventory changes without new storage."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import compose_shinobi_shared_epoch_1130 as Epoch
import compose_inventory_supported_dispatch_1130 as Inventory

H = lambda data: sha256(data).hexdigest()
BASE = Path('build/shared-legacy-local-1130/candidate.nes')
PARENT = 'cfa01f5a79e937d1337891c685104707724933876a20a6bfbeb676cdd0739332'


def compose(raw):
    assert H(raw) == PARENT
    epoch = Epoch.transform(raw)[0]
    inventory = Inventory.compose(raw)
    image = Inventory.compose(epoch)
    assert Epoch.transform(inventory)[0] == image
    assert Inventory.inverse(Epoch.transform(image, True)[0]) == raw
    changes = []
    evidence = {}
    for name, component, folder in (
        ('epoch', epoch, 'build/shared-epoch-current-1130'),
        ('inventory', inventory, 'build/shared-support-current-1130'),
    ):
        root = Path(folder)
        receipt = root/'receipt.json'
        proof = json.loads(receipt.read_text())
        assert proof['passed'] and proof['parent_SHA256'] == H(raw)
        assert proof['candidate_SHA256'] == H(component)
        assert (root/'candidate.nes').read_bytes() == component
        changes.append({i for i,(a,b) in enumerate(zip(raw,component)) if a != b})
        evidence[name] = dict(candidate_SHA256=H(component),
                              receipt_SHA256=H(receipt.read_bytes()))
    assert changes[0].isdisjoint(changes[1])
    assert {i for i,(a,b) in enumerate(zip(raw,image)) if a != b} == set.union(*changes)
    assert image[16+128*8192:] == raw[16+128*8192:]
    return image, dict(passed=True, parent_SHA256=H(raw), candidate_SHA256=H(image),
        component_evidence=evidence, native_edits_disjoint=True,
        CHR_and_Prince_packet_unchanged=True, inverse_exact=True,
        native_Mesen_pending=True, installed=False,
        verification_scope='Qualified component composition, commutation and exact inverse')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    image, proof = compose(BASE.read_bytes())
    proof['source_SHA256'] = H(Path(__file__).read_bytes())
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(proof), flush=True)
