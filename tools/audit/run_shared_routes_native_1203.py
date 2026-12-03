"""Root-only joint movement/draw native journal using the existing Mesen slot.

Candidate runs require a complete source proof through the frozen runner.
No capture, extra ROM, release, or nightly-install operation is provided.
"""
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
import json
import os
import sys

import compose_shared_routes_current_1203 as C
import run_metadata_native_journal_1202 as Runner

JOURNAL = Runner.ROOT / 'build/shared-routes-native-1203/progress.ndjson'


def append(kind, **data):
    assert JOURNAL.parent.resolve() == (Runner.ROOT / 'build/shared-routes-native-1203').resolve()
    JOURNAL.parent.mkdir(exist_ok=True)
    row = dict(kind=kind, UTC=datetime.now(timezone.utc).isoformat(), **data)
    with JOURNAL.open('ab', buffering=0) as stream:
        stream.write((json.dumps(row, separators=(',', ':')) + '\n').encode())
        os.fsync(stream.fileno())


if __name__ == '__main__':
    assert '--kind' in sys.argv
    kind = sys.argv[sys.argv.index('--kind') + 1]
    assert kind in ('openings', 'occupied')
    with ExitStack() as scopes, patch.object(Runner, 'C', C), \
         patch.object(Runner, 'JOURNAL', JOURNAL), patch.object(Runner, 'append', append), \
         patch.object(C, 'CURRENT_PARENT', C.PARENT, create=True):
        if kind == 'occupied':
            scopes.enter_context(patch.object(Runner.G.Compare.Cadence, 'LONG_WALK', set()))
        append('adapter', adapter=Path(__file__).name,
               adapter_SHA256=Runner.G.H(Path(__file__).read_bytes()),
               component_SHA256=Runner.G.H(Path(C.__file__).read_bytes()))
        Runner.main()
