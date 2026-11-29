"""Compare the shared renderer change using identical normal-menu inputs."""
import argparse

import check_shared_result_copy_1123 as Compare
import compose_shared_metasprite_loop_1129 as Renderer
import run_global_opening_lag_1129 as Current


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('characters', nargs='+', type=str.upper)
    args = parser.parse_args()
    raw = Current.Cadence.Previous.Timing.ROM.read_bytes()
    image = Renderer.compose(raw)
    Compare.native(raw, image, args.characters,
                   observer_reference=Current.current_observer_image)
