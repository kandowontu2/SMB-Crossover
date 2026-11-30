"""Single-queue native comparison of the frozen WWF pose-reuse component.

Uses only the two existing shared native files; no captures or recordings.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import compose_wwf_pose_reuse_1130 as Component
import check_shared_result_copy_1123 as Compare
import run_global_opening_lag_1129 as Current

RECEIPT = Path('build/shared-wwf-pose-1130/receipt.json')
H = lambda raw: sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--downloads', action='store_true')
    parser.add_argument('characters', nargs='+', type=str.upper)
    args = parser.parse_args()
    proof = json.loads(RECEIPT.read_text())
    assert proof['passed'] and proof['source_CPU_only'] and not proof['Mesen']
    assert proof['parent_SHA256'] == Component.BASE_SHA256
    for filename, digest in proof['bindings'].items():
        assert H(Path(filename).read_bytes()) == digest, ('Source binding', filename)
    raw = Current.Cadence.Previous.Timing.ROM.read_bytes()
    if args.downloads:
        assert H(raw) == proof['candidate_SHA256']
        image = raw
        assert H(Component.inverse(raw)) == proof['parent_SHA256']
    else:
        assert H(raw) == proof['parent_SHA256']
        image = Component.compose(raw)
        assert H(image) == proof['candidate_SHA256'] and Component.inverse(image) == raw
    Compare.native(raw, image, args.characters,
        observer_reference=Current.current_observer_image,
        include_baseline=not args.downloads)


if __name__ == '__main__':
    main()
