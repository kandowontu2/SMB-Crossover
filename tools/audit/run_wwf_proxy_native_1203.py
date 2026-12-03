"""Root-only opening and occupied controls for the empty-proxy component.

Reuse the frozen controller/runner and original two-file Mesen queue. The
new image cannot execute until Generic.prepare validates its source proof.
"""
from contextlib import ExitStack
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

import compose_shared_wwf_proxy_current_1203 as C
import run_metadata_native_journal_1202 as Runner

JOURNAL = Runner.ROOT/'build/wwf-proxy-native-1203/progress.ndjson'


def append(kind, **data):
    assert JOURNAL.parent.resolve() == (Runner.ROOT/'build/wwf-proxy-native-1203').resolve()
    JOURNAL.parent.mkdir(exist_ok=True)
    row = dict(kind=kind, UTC=datetime.now(timezone.utc).isoformat(), **data)
    with JOURNAL.open('ab', buffering=0) as stream:
        stream.write((json.dumps(row, separators=(',', ':'))+'\n').encode())
        os.fsync(stream.fileno())


if __name__ == '__main__':
    assert '--kind' in sys.argv
    kind = sys.argv[sys.argv.index('--kind')+1]
    assert kind in ('openings', 'occupied')
    assert '--baseline' not in sys.argv, 'Use the verified c128 Downloads receipts as the parent baseline'
    with ExitStack() as scopes, patch.object(Runner, 'C', C), \
         patch.object(Runner, 'JOURNAL', JOURNAL), patch.object(Runner, 'append', append), \
         patch.object(C, 'CURRENT_PARENT', C.PARENT, create=True):
        if kind == 'occupied':
            scopes.enter_context(patch.object(Runner.G.Compare.Cadence, 'LONG_WALK', set()))
        append('adapter', adapter=Path(__file__).name,
            adapter_SHA256=Runner.G.H(Path(__file__).read_bytes()),
            component_SHA256=Runner.G.H(Path(C.__file__).read_bytes()))
        Runner.main()
