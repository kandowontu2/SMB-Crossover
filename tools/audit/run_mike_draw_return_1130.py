"""Root-only native queue for the one-byte Mike return repair; zero captures."""
import argparse

import compose_mike_draw_return_1130 as C
import check_shared_result_copy_1123 as Compare
import run_global_opening_lag_1129 as Current
from run_wwf_pose_current_1130 import installed
from install_mike_draw_return_1130 import evidence, ROM

NAMES = ('MIKE JONES', 'JAY MCCRAY', 'STEVE HERMANN')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--downloads', action='store_true')
    args = parser.parse_args()
    evidence()
    raw = ROM.read_bytes()
    if args.downloads:
        assert C.H(raw) == C.CANDIDATE and C.H(C.inverse(raw)) == C.PARENT
        installed(raw, NAMES)
    else:
        assert C.H(raw) == C.PARENT
        image = C.compose(raw)
        # The old Mike entry jams; its explicit failing receipt is retained.
        Compare.native(raw, image, NAMES[:1],
            observer_reference=Current.current_observer_image, include_baseline=False)
        Compare.native(raw, image, NAMES[1:],
            observer_reference=Current.current_observer_image)
