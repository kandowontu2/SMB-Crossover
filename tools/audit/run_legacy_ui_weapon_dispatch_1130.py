"""Compare shared UI/weapon routing with identical menu-selected inputs."""
import argparse
from contextlib import nullcontext
from unittest.mock import patch

import check_shared_result_copy_1123 as Compare
import compose_legacy_ui_weapon_dispatch_1130 as Local
import run_global_opening_lag_1129 as Current

ORIGINAL_CONTROLLER = Current.Cadence.controller


def short_controller(raw, row):
    """Finish the autoscrolling ship's sample before the first enemy appears."""
    text = ORIGINAL_CONTROLLER(raw, row)
    for before, after in (('ticks<64','ticks<32'),('ticks==64','ticks==32'),
                          ('ticks>=64','ticks>=32'),('ticks<48','ticks<24'),
                          ('ticks==48','ticks==24')):
        assert text.count(before) == (2 if before == 'ticks==64' else 1), before
        text = text.replace(before, after)
    for before, after in (('64 actual Main completions','32 actual Main completions'),
                          ('idle48','idle24'),('Right16','Right8'),
                          ('empty64-Main','empty32-Main')):
        assert before in text, before
        text = text.replace(before, after)
    text = text.replace('then Right16','then Right8')
    Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--short', action='store_true')
    parser.add_argument('characters', nargs='+', type=str.upper)
    args = parser.parse_args()
    raw = Current.Cadence.Previous.Timing.ROM.read_bytes()
    image = Local.compose(raw)
    assert Local.inverse(image) == raw
    with patch.object(Compare.Cadence, 'controller', short_controller) if args.short else nullcontext():
        Compare.native(raw, image, args.characters,
                       observer_reference=Current.current_observer_image)
