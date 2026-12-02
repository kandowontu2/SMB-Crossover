"""Root-only native comparisons for a frozen source-qualified shared change.

Uses the existing two-file queue, controller input and stdout receipts. No
captures, backup ROMs, state injection or per-case evidence files are created.
The candidate must match a retained source proof and its frozen dependencies.
"""
import argparse
from hashlib import sha256
import importlib
import json
from pathlib import Path

import check_shared_result_copy_1123 as Compare
import run_global_opening_lag_1129 as Current
import run_shared_runtime_current_1130 as Runtime
from run_wwf_pose_current_1130 import installed

H = lambda data: sha256(data).hexdigest()


def prepare(module, proof_path, downloads):
    proof = json.loads(proof_path.read_text(encoding='utf-8'))
    assert proof['passed'] and not proof['Mesen'], 'Completed source-only proof required'
    assert proof.get('source_CPU_only') or proof.get('scope', '').startswith('Source CPU')
    bindings = proof.get('bindings', proof.get('source_SHA256'))
    assert bindings, 'Frozen source/dependency hashes required'
    for name, digest in bindings.items():
        assert H(Path(name).read_bytes()) == digest, ('Source binding', name)
    component = importlib.import_module(module)
    assert module.startswith('compose_shared_')
    assert H(Path(component.__file__).read_bytes()) in bindings.values(), 'Composer must be bound'
    raw = Current.Cadence.Previous.Timing.ROM.read_bytes()
    parent, candidate = proof['parent_SHA256'], proof['candidate_SHA256']
    if downloads:
        assert H(raw) == candidate
        assert H(component.inverse(raw)) == parent
        image = raw
    else:
        assert H(raw) == parent
        image = component.compose(raw)
        assert H(image) == candidate and component.inverse(image) == raw
    return raw, image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--component', required=True)
    parser.add_argument('--proof', required=True, type=Path)
    parser.add_argument('--downloads', action='store_true')
    parser.add_argument('--trial-only', action='store_true')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--occupied', action='store_true')
    modes.add_argument('--prince', action='store_true')
    modes.add_argument('--prince-walk', action='store_true')
    modes.add_argument('--sound-menu', action='store_true')
    parser.add_argument('characters', nargs='*', type=str.upper)
    args = parser.parse_args()
    raw, image = prepare(args.component, args.proof, args.downloads)
    if args.occupied:
        assert args.characters and not args.trial_only
        return Runtime.occupied(raw, image, args.characters, args.downloads)
    if args.prince or args.prince_walk:
        assert not args.trial_only
        import run_shared_tail_prince_current_1130 as Prince
        tests = ('walk-only-both',) if args.prince_walk else Prince.TESTS
        return Prince.native(raw, image, tests, walk_completed=True)
    if args.sound_menu:
        import run_sound_menu_current_1130 as Sound
        return Sound.native(raw, image, args.downloads, include_baseline=not args.trial_only)
    assert args.characters
    if args.downloads:
        return installed(raw, args.characters)
    return Compare.native(raw, image, args.characters,
        observer_reference=Current.current_observer_image,
        include_baseline=not args.trial_only)


if __name__ == '__main__':
    main()
