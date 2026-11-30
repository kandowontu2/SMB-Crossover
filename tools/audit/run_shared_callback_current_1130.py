"""Root's single two-file native queue for four shared callback stages.

Tests the repaired installed parent against the private combination, or the
actual Downloads path after installation. No captures or ROM backups.
"""
import argparse

import compose_shared_callback_current_1130 as C
import check_shared_result_copy_1123 as Compare
import run_global_opening_lag_1129 as Current
import run_shared_runtime_current_1130 as Runtime
from run_wwf_pose_current_1130 import installed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--downloads', action='store_true')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--occupied', action='store_true')
    mode.add_argument('--prince', action='store_true')
    mode.add_argument('--sound-menu', action='store_true')
    parser.add_argument('characters', nargs='*', type=str.upper)
    args = parser.parse_args()
    raw = C.ROM.read_bytes()
    if args.downloads:
        C.evidence()
        C.inverse(raw)
        image = raw
    else:
        image = C.compose(raw)
    if args.occupied:
        assert args.characters
        return Runtime.occupied(raw, image, args.characters, args.downloads)
    if args.prince:
        import run_shared_tail_prince_current_1130 as Prince
        return Prince.native(raw, image, Prince.TESTS, walk_completed=True)
    if args.sound_menu:
        import run_sound_menu_current_1130 as Sound
        return Sound.native(raw, image, args.downloads)
    assert args.characters
    if args.downloads:
        return installed(raw, args.characters)
    return Compare.native(raw, image, args.characters,
        observer_reference=Current.current_observer_image)


if __name__ == '__main__':
    main()
