"""Run scoped metadata regressions and retain one durable aggregate journal.

Each complete native result is appended and flushed before starting another
case. An interrupted final line is not evidence. The original Lua assertions,
shared two-file Mesen slot, patch guards and cleanup remain in their owners.
Run this producer through the bounded runner with this journal's exact root.
"""
import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

import run_metadata_openings_1202 as Opening
import run_sonic_metadata_routes_1202 as Sonic
import run_shared_tail_prince_current_1130 as Prince
import run_stdout_mesen_1110 as Native

G, C = Opening.G, Opening.C
ROOT = Path(__file__).resolve().parents[2]
JOURNAL = ROOT/'build/collision-metadata-native-1202/progress.ndjson'


def append(kind, **data):
    assert JOURNAL.parent.resolve() == (ROOT/'build/collision-metadata-native-1202').resolve()
    JOURNAL.parent.mkdir(exist_ok=True)
    value = dict(kind=kind, UTC=datetime.now(timezone.utc).isoformat(), **data)
    with JOURNAL.open('ab', buffering=0) as stream:
        stream.write((json.dumps(value, separators=(',', ':'))+'\n').encode())
        os.fsync(stream.fileno())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kind', choices=('openings', 'sonic', 'prince', 'occupied'), required=True)
    parser.add_argument('--baseline', action='store_true')
    parser.add_argument('--proof', type=Path)
    parser.add_argument('--downloads', action='store_true')
    parser.add_argument('characters', nargs='*', type=str.upper)
    args = parser.parse_args()
    if args.baseline:
        assert not (args.proof or args.downloads)
        raw = G.Current.Cadence.Previous.Timing.ROM.read_bytes()
        assert G.H(raw) == C.CURRENT_PARENT
        image = raw
    else:
        assert args.proof
        raw, image = G.prepare(C.__name__, args.proof, args.downloads)
    if args.kind in ('openings', 'occupied'):
        assert args.characters
    else:
        assert not args.characters
    append('begin', phase=args.kind, baseline=args.baseline, Downloads=args.downloads,
        parent_SHA256=G.H(raw), image_SHA256=G.H(image), characters=args.characters,
        proof=str(args.proof) if args.proof else None,
        proof_SHA256=G.H(args.proof.read_bytes()) if args.proof else None,
        sources={str(Path(m.__file__).resolve().relative_to(ROOT)).replace('\\', '/'):
            G.H(Path(m.__file__).read_bytes()) for m in (sys.modules[__name__], Opening, Sonic, C)},
        reused_Prince_tests=list(Prince.TESTS) if args.kind == 'prince' else None)
    original_run, count = Native.run, 0
    def observed_run(*a, **k):
        nonlocal count
        result = original_run(*a, **k)
        count += 1
        append('native_result', phase=args.kind, index=count, ROM_SHA256=a[3],
            launch_path=str(a[1]), passed=result['passed'],
            receipt_SHA256=result['receipt_SHA256'], script_SHA256=result['script_SHA256'],
            outputs_written=result['outputs_written'], images=len(result['images']),
            receipt=result['receipt'])
        return result
    # Frozen adapters import the same native runner under several module aliases.
    aliases = [m for m in tuple(sys.modules.values())
        if m is not None and getattr(m, 'run', None) is original_run]
    def quiet_print(*values, **kwargs):
        line = values[0] if values else ''
        for prefix in ('SONIC EPOCH ROUTE ', 'PRINCE_TERRAIN ', 'OCCUPIED SPRITES '):
            if isinstance(line, str) and line.startswith(prefix):
                row = json.loads(line[len(prefix):])
                print(json.dumps(dict(phase=args.kind, case=row.get('test', row.get('form', row.get('character'))),
                    ROM=row.get('ROM', row.get('ROM_sha256')),
                    receipt_SHA256=row['receipt_SHA256'])), flush=True)
                return
        print(*values, **kwargs)
    try:
        with ExitStack() as context:
            for module in aliases:
                context.enter_context(patch.object(module, 'run', observed_run))
            context.enter_context(patch.object(G.Compare.Cadence, 'controller', Opening.controller))
            context.enter_context(patch.object(Sonic.Prior, 'controller', Sonic.controller))
            for module in (Sonic.Prior, Prince, G.Runtime):
                context.enter_context(patch.object(module, 'print', quiet_print, create=True))
            actual = args.baseline or args.downloads
            if args.kind == 'openings':
                if actual:
                    Opening.installed(raw, args.characters)
                else:
                    G.Compare.native(raw, image, args.characters,
                        observer_reference=G.Current.current_observer_image, include_baseline=False)
            elif args.kind == 'sonic':
                reference = C.inverse(raw, C.CURRENT_PARENT) if args.downloads else raw
                Sonic.Prior.native(reference, raw, image, downloads=actual, route='full', trial_only=not actual)
            elif args.kind == 'prince':
                Prince.native(raw, image, Prince.TESTS, walk_completed=True)
            else:
                G.Runtime.occupied(raw, image, args.characters, downloads=actual)
        assert count > 0, 'Native runner interception must retain actual results'
        append('end', phase=args.kind, passed=True, native_results=count)
    except BaseException as error:
        append('end', phase=args.kind, passed=False, native_results=count, error=repr(error))
        raise


if __name__ == '__main__':
    main()
