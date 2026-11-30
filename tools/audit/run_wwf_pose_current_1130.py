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


def installed(raw, names):
    base = Current.Cadence.Previous
    timing = base.Timing
    work = timing.SHARED
    target, script = work/'candidate.nes', work/'controller.lua'
    assert set(work.iterdir()) == {target, script} and target.read_bytes() == raw
    guard = base.check(timing.ROM)
    digest = H(raw)
    assert guard['ROM_sha256'] == digest and not guard['matching_patch_files']
    base.require_free_workspace(timing.R, timing.ROM, allow_interactive=True)
    reference, rows = Current.current_observer_image(raw), base.roster(raw)
    original = script.read_bytes()
    try:
        for name in names:
            text = Compare.Cadence.controller(reference, rows[name])
            assert text.count(timing.PIN) == 1
            script.write_bytes(text.replace(timing.PIN, digest, 1).encode())
            result = base.run(script, timing.ROM, work/'capture', digest, 100,
                              long_no_capture=True)
            assert result['passed'], result['receipt']['reason']
            assert not result['images'] and result['outputs_written'] == 0
            keys = ('inclusive_video_frames', 'measured_Main', 'Main_return_histogram',
                    'no_controller_read_frames', 'native_lag_NMI', 'inclusive_Main_costs')
            print(json.dumps(dict(character=name, ROM=digest,
                receipt_SHA256=result['receipt_SHA256'], launch='actual Downloads',
                cadence={key: result['receipt'][key] for key in keys}),
                separators=(',', ':')), flush=True)
    finally:
        script.write_bytes(original)
        assert target.read_bytes() == timing.ROM.read_bytes() == raw
        assert set(work.iterdir()) == {target, script} and base.check(timing.ROM) == guard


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
    if args.downloads:
        return installed(raw, args.characters)
    Compare.native(raw, image, args.characters,
        observer_reference=Current.current_observer_image,
        include_baseline=not args.downloads)


if __name__ == '__main__':
    main()
