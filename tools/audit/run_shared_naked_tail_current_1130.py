"""Native opening/occupied checks for the frozen shared far-tail component.

Root owns this single queue. Only the existing candidate/controller are used;
all evidence is stdout and no captures or recordings are created.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import check_shared_result_copy_1123 as Compare
import run_global_opening_lag_1129 as Current
import run_shared_runtime_current_1130 as Runtime
from run_wwf_pose_current_1130 import installed

RECEIPT = Path('build/shared-naked-tail-1130/receipt.json')
H = lambda raw: sha256(raw).hexdigest()


def prepared(downloads=False, combined=False):
    if combined:
        import compose_shared_tail_audio_current_1130 as Component
        receipt = Component.OUTPUT
    else:
        import compose_shared_naked_tail_1130 as Component
        receipt = RECEIPT
    proof = json.loads(receipt.read_text())
    assert proof['passed'] and proof['source_CPU_only'] and not proof['Mesen']
    assert any(Path(filename).resolve() == Path(Component.__file__).resolve()
               for filename in proof['bindings'])
    for filename, digest in proof['bindings'].items():
        assert H(Path(filename).read_bytes()) == digest, ('Source binding', filename)
    raw = Current.Cadence.Previous.Timing.ROM.read_bytes()
    if downloads:
        assert H(raw) == proof['candidate_SHA256']
        assert H(Component.inverse(raw)) == proof['parent_SHA256']
        image = raw
    else:
        assert H(raw) == proof['parent_SHA256']
        image = Component.compose(raw)
        assert H(image) == proof['candidate_SHA256']
        assert Component.inverse(image) == raw
    return raw, image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--downloads', action='store_true')
    parser.add_argument('--occupied', action='store_true')
    parser.add_argument('--combined', action='store_true')
    parser.add_argument('--sound-menu', action='store_true')
    parser.add_argument('characters', nargs='+', type=str.upper)
    args = parser.parse_args()
    raw, image = prepared(args.downloads, args.combined)
    if args.sound_menu:
        import run_sound_menu_current_1130 as Sound
        return Sound.native(raw, image, args.downloads)
    if args.occupied:
        return Runtime.occupied(raw, image, args.characters, args.downloads)
    if args.downloads:
        return installed(raw, args.characters)
    Compare.native(raw, image, args.characters,
                   observer_reference=Current.current_observer_image)


if __name__ == '__main__':
    main()
