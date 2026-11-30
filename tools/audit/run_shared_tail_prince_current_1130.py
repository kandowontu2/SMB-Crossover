"""Compact current Prince terrain diagnostics; existing assertions stay intact.

Uses the single shared two-file Mesen queue. No captures or recordings. The
legacy stage factory is deliberately excluded because it needs old inverses.
"""
import argparse
from hashlib import sha256
import json
from contextlib import ExitStack

import check_prince_ledge_landing_1124 as Prince
import compose_prince_floor_current_1130 as Floor
import compose_shared_naked_tail_1130 as Tail
import compose_shared_nmi_admission_1130 as Nmi

TESTS = ('walk-only-both', 'fourth-unarmed', 'floating-brick-right', 'floating-brick-left')


def native(raw, image, tests, walk_readpoint=False, walk_recovery=False, walk_completed=False):
    original = Prince.replay
    def replay(script, path, payload, test, parent):
        # The short-pipe/brick factories derive from Walk.controller and then
        # replace its policy. Attaching a walk-only observer before that rewrite
        # can leave a suppressed tick with no replacement callback.
        if test in ('walk-only', 'walk-only-both', 'walk-trace') and (
                walk_readpoint or walk_recovery or walk_completed):
            import run_prince_pipe_walk_only_1126 as Walk
            import prince_walk_readpoint_1130 as Readpoint
            original_controller = Walk.controller
            attach = (Readpoint.attach_recovery if walk_recovery else
                      Readpoint.attach_completed if walk_completed else Readpoint.attach)
            with patch.object(Walk, 'controller', lambda raw, *a, **k:
                    attach(original_controller(raw, *a, **k), raw)):
                result = original(script, path, payload, test, parent)
        else:
            result = original(script, path, payload, test, parent)
        receipt = result['receipt']
        short = receipt.get('later_route', {}).get('short_pipe', {})
        walk = receipt.get('later_route', {}).get('walk_only', {})
        selected = {key: {field: value[field] for field in (
            'start', 'best', 'stop', 'updates', 'stable_commits', 'gap_native', 'close')
            if field in value} for key, value in walk.items()
            if key in ('left_face', 'right_face')}
        print('PRINCE_TERRAIN '+json.dumps(dict(test=test,
            ROM_sha256=sha256(payload).hexdigest(), passed=result['passed'],
            reason=receipt['reason'], terminal=receipt['terminal'],
            initial=receipt.get('initial'), walk=selected,
            walk_readpoint=receipt.get('later_route', {}).get('walk_readpoint'),
            completed_Main=short.get('completed_Main'),
            receipt_SHA256=result['receipt_SHA256']), separators=(',', ':')), flush=True)
        return result
    from unittest.mock import patch
    with ExitStack() as stack:
        stack.enter_context(patch.object(Prince, 'replay', replay))
        stack.enter_context(patch.object(Prince, 'print', lambda *a, **k: None, create=True))
        stack.enter_context(Floor.legacy_observer())
        Prince.native(image, raw, None, tests)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--baseline', action='store_true')
    mode.add_argument('--downloads', action='store_true')
    mode.add_argument('--paired', action='store_true')
    observer = parser.add_mutually_exclusive_group()
    observer.add_argument('--walk-readpoint', action='store_true')
    observer.add_argument('--walk-recovery', action='store_true')
    observer.add_argument('--walk-completed', action='store_true')
    parser.add_argument('tests', nargs='+', choices=TESTS)
    args = parser.parse_args()
    raw = Prince.Pipes.Replay.ROM.read_bytes()
    image = raw if args.baseline or args.downloads else Nmi.compose(Tail.compose(raw))
    if not args.baseline:
        assert sha256(image).hexdigest() == '61357f1e5ba59f6ec2fe34ebb1e4d0e59d774bd4966971826104bd562a6d9dab'
    if args.paired:
        native(raw, raw, args.tests, args.walk_readpoint, args.walk_recovery, args.walk_completed)
    native(raw, image, args.tests, args.walk_readpoint, args.walk_recovery, args.walk_completed)
