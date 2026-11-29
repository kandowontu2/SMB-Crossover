"""Combine the independently checked Prince packet and shared native renderer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import compose_shared_metasprite_ingress_1129 as Render

H = lambda data: sha256(data).hexdigest()
PRINCE = Path('build/prince-brick-climb-combined-1130')
PRINCE_SHA = '1e780b1f2d79c99a58481a397f687431c59cc95624694ee69ff9893de04d916f'
BASE = Path('build/prince-ground-bank-grab-1129/candidate.nes')
NIGHTLY = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')


def compose():
    base = BASE.read_bytes()
    assert H(base) == Render.PARENT
    prince = (PRINCE / 'candidate.nes').read_bytes()
    receipt = json.loads((PRINCE / 'receipt.json').read_text())
    assert H(prince) == receipt['candidate_SHA256'] == PRINCE_SHA
    assert receipt['inverse_exact']
    renderer = Render.compose(base)
    assert len(base) == len(prince) == len(renderer)
    merged = bytearray(prince)
    changed = []
    for offset, (old, new) in enumerate(zip(base, renderer)):
        if old == new:
            continue
        assert prince[offset] == old, ('Overlapping component edits', offset)
        merged[offset] = new
        changed.append(offset)
    image = bytes(merged)
    assert NIGHTLY.read_bytes() in (renderer, image)
    assert changed and all(16 + 4 * 8192 <= offset < 16 + 5 * 8192
                           for offset in changed)
    restored = bytearray(image)
    for offset in changed:
        restored[offset] = base[offset]
    assert bytes(restored) == prince
    return image, {
        'passed': True,
        'verification_scope': 'Independent component composition and exact inverse',
        'candidate_SHA256': H(image),
        'Prince_component_SHA256': H(prince),
        'renderer_component_SHA256': H(renderer),
        'Prince_receipt_SHA256': H((PRINCE / 'receipt.json').read_bytes()),
        'renderer_native_bytes': len(changed),
        'components_have_disjoint_edits': True,
        'source_packet_bytes_unchanged_from_Prince_component': True,
        'native_Mesen_pending': True,
        'installed': False,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    image, proof = compose()
    proof['source_SHA256'] = H(Path(__file__).read_bytes())
    args.output.mkdir(exist_ok=True)
    (args.output / 'candidate.nes').write_bytes(image)
    (args.output / 'receipt.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps(proof), flush=True)
