"""Root-only bounded Sonic query comparison in the existing Mesen queue.

Diagnostic until independent source gates are sealed. No installation API,
captures, extra queue or backup ROMs; Downloads mode verifies installed bytes.
"""
from pathlib import Path
import argparse
import json

import compose_shared_sonic_point_read_1204 as C
import run_metadata_openings_1202 as O
import run_stdout_mesen_1110 as Native
from nightly_patch_guard_v1 import check

ROOT = Path(__file__).resolve().parents[2]
SHARED = ROOT / 'build/smb2-flag-native-1113'
OUT = SHARED / 'sonic-point-native.json'
NAMES = ('SONIC', 'SUPER SONIC', 'MARIO', 'SAMUS ARAN', 'MINI MARIO')


def controller(raw, row, pin):
    text = O.controller(O.G.Current.current_observer_image(raw), row)
    previous = O.G.Current.Cadence.Previous.Timing.PIN
    assert text.count(previous) == 1
    return text.replace(previous, pin, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('parent', 'candidate', 'downloads'), required=True)
    args = parser.parse_args()
    installed = C.ROM.read_bytes()
    if args.mode == 'downloads':
        assert C.H(installed) == C.CANDIDATE
        raw, image = C.inverse(installed), installed
    else:
        raw = installed
        assert C.H(raw) == C.PARENT
        image = raw if args.mode == 'parent' else C.compose(raw)
    target, script = SHARED / 'candidate.nes', SHARED / 'controller.lua'
    assert target.read_bytes() == installed
    assert set(SHARED.iterdir()) in ({target}, {target, script})
    guard = check(C.ROM)
    assert not guard['matching_patch_files']
    previous = script.read_bytes() if script.exists() else None
    roster = O.G.Current.Cadence.Previous.roster(raw)
    data = dict(passed=False, diagnostic_only=True, delivery_qualified=False,
        mode=args.mode, parent_SHA256=C.PARENT, candidate_SHA256=C.H(image),
        cases=[], captures=0, source_SHA256=C.H(Path(__file__).read_bytes()))
    def save():
        OUT.write_text(json.dumps(data, separators=(',', ':')) + '\n')
    save()
    try:
        target.write_bytes(image)
        for name in NAMES:
            script.write_bytes(controller(raw, roster[name], C.H(image)).encode())
            path = C.ROM if args.mode == 'downloads' else target
            result = Native.run(script, path, SHARED / 'capture', C.H(image),
                                100, long_no_capture=True)
            data['cases'].append(dict(name=name, result=result))
            save()
            assert result['passed'] and not result['images'] and not result['outputs_written']
            print('SONIC_POINT_NATIVE ' + json.dumps(dict(name=name, mode=args.mode,
                lag=result['receipt']['native_lag_NMI'],
                frames=result['receipt']['inclusive_video_frames'],
                receipt_SHA256=result['receipt_SHA256']), separators=(',', ':')), flush=True)
        data['passed'] = True
    except BaseException as error:
        data['failure'] = repr(error)
        raise
    finally:
        save()
        if previous is None:
            script.unlink(missing_ok=True)
        else:
            script.write_bytes(previous)
        target.write_bytes(installed)
        assert C.ROM.read_bytes() == target.read_bytes() == installed
        assert check(C.ROM) == guard
        assert set(SHARED.iterdir()) == ({target, OUT} if previous is None else {target, script, OUT})
        print('SONIC_POINT_NATIVE_RECEIPT ' + C.H(OUT.read_bytes()), flush=True)


if __name__ == '__main__':
    main()
