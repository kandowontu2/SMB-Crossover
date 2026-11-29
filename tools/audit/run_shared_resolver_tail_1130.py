"""Measure the shared service tail with the normal-menu cadence observer."""
import argparse

import check_shared_result_copy_1123 as Compare
import compose_shared_resolver_tail_1130 as Resolver
import run_global_opening_lag_1129 as Current


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bt-neutral', action='store_true')
    parser.add_argument('characters', nargs='+', type=str.upper)
    args = parser.parse_args()
    raw = Current.Cadence.Previous.Timing.ROM.read_bytes()
    image = Resolver.compose(raw, bt_neutral=args.bt_neutral)
    Compare.native(raw, image, args.characters,
                   observer_reference=Current.current_observer_image)
