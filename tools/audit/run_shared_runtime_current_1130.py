"""Use the single Mesen queue for exact current shared-runtime comparisons.

Run through run_bounded_build_v1 on build/smb2-flag-native-1113, max-files2.
All evidence is stdout; no screenshots, recordings or per-frame files.
"""
import argparse
import json
from unittest.mock import patch

import compose_shared_runtime_current_1130 as C
import check_shared_result_copy_1123 as Compare
import run_global_opening_lag_1129 as Current
import run_sparse_sprite_occupied_1123 as Occupied


def controller(reference, row, digest, layout):
    script = Occupied.controller(reference, row, digest)
    pc = layout['actor_loop_exit']
    if pc != 0xa1c6:
        assert script.count('0xa1c6') == 2 and script.count('0x1c6') == 1
        script = script.replace('0xa1c6', hex(pc)).replace('0x1c6', hex(pc & 8191))
    script += ('\n-- Actor-loop exit witness bound to image: '+digest+' PC '+hex(pc)
               +' bytes '+layout['exit_preimage']+'\n')
    Occupied.Previous.LuaRuntime().compile(script)
    return script


def occupied(raw, image, names, downloads=False):
    base, timing = Occupied.Previous, Occupied.Timing
    work = timing.SHARED
    target, script = work/'candidate.nes', work/'controller.lua'
    assert set(work.iterdir()) == {target, script} and target.read_bytes() == raw
    guard = base.check(timing.ROM)
    assert guard['ROM_sha256'] == C.H(raw) and not guard['matching_patch_files']
    base.require_free_workspace(timing.R, timing.ROM, allow_interactive=True)
    rows = base.roster(raw)
    assert all(name in rows for name in names)
    reference = Current.current_observer_image(raw)
    original = script.read_bytes()
    launches = (('installed', raw, timing.ROM),)
    if not downloads:
        launches += (('trial', image, target),)
    try:
        for label, cartridge, path in launches:
            if path == target:
                target.write_bytes(cartridge)
            digest = C.H(cartridge)
            assert base.check(path)['ROM_sha256'] == digest
            layout = C.Draw.observer_layout(cartridge)
            for name in names:
                script.write_bytes(controller(reference, rows[name], digest, layout).encode())
                result = base.run(script, path, work/'capture', digest, 80)
                assert result['passed'], result['receipt']['reason']
                assert not result['images'] and result['outputs_written'] == 0
                data = result['receipt']
                fields = ('passed', 'reason', 'character', 'phases', 'terminal', 'draw_returns',
                          'measured_Main', 'inclusive_video_frames', 'Main_return_histogram',
                          'native_lag_NMI', 'inclusive_Main_costs', 'no_controller_read_frames')
                record = {key: data[key] for key in fields if key in data}
                record.update(version=label, ROM=digest, receipt_SHA256=result['receipt_SHA256'])
                print('OCCUPIED SPRITES '+json.dumps(record, separators=(',', ':')), flush=True)
    finally:
        target.write_bytes(raw)
        script.write_bytes(original)
        assert target.read_bytes() == timing.ROM.read_bytes() == raw
        assert set(work.iterdir()) == {target, script} and base.check(timing.ROM) == guard


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--downloads', action='store_true', help='Test only the already installed final bytes')
    ap.add_argument('--baseline', action='store_true', help='Repeat unchanged opening baselines when needed')
    ap.add_argument('--occupied', action='store_true')
    ap.add_argument('characters', nargs='+', type=str.upper)
    args = ap.parse_args()
    raw = Current.Cadence.Previous.Timing.ROM.read_bytes()
    if args.downloads:
        assert C.H(raw) == C.CANDIDATE
        image = raw
    else:
        image = C.compose(raw)
    if args.occupied:
        occupied(raw, image, args.characters, args.downloads)
    else:
        Compare.native(raw, image, args.characters,
                       observer_reference=Current.current_observer_image,
                       include_baseline=args.baseline and not args.downloads)


if __name__ == '__main__':
    main()
