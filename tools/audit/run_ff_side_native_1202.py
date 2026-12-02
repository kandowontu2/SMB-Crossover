"""Root-only FF-side comparisons using the existing durable native runner.

Preserve the established opening/occupied Lua and two-file Mesen queue.
The selected component, parent pin and sole journal root change explicitly.
No candidate executes without Generic.prepare's completed source proof.
"""
from pathlib import Path
from datetime import datetime, timezone
import json
import os
import sys
from unittest.mock import patch

import compose_shared_ff_side_transport_1202 as C
import run_metadata_native_journal_1202 as Runner

JOURNAL = Runner.ROOT/'build/ff-side-native-1202/progress.ndjson'


def append(kind, **data):
    assert JOURNAL.parent.resolve() == (Runner.ROOT/'build/ff-side-native-1202').resolve()
    JOURNAL.parent.mkdir(exist_ok=True)
    row = dict(kind=kind, UTC=datetime.now(timezone.utc).isoformat(), **data)
    with JOURNAL.open('ab', buffering=0) as stream:
        stream.write((json.dumps(row,separators=(',',':'))+'\n').encode())
        os.fsync(stream.fileno())


if __name__ == '__main__':
    assert '--kind' in sys.argv
    kind = sys.argv[sys.argv.index('--kind')+1]
    assert kind in ('openings','occupied'), 'This adapter admits only the declared FF-side regressions'
    with patch.object(Runner,'C',C),patch.object(Runner,'JOURNAL',JOURNAL), \
         patch.object(Runner,'append',append), \
         patch.object(C,'CURRENT_PARENT',C.PARENT,create=True):
        Runner.append('adapter',adapter=Path(__file__).name,
            adapter_SHA256=Runner.G.H(Path(__file__).read_bytes()),
            component_SHA256=Runner.G.H(Path(C.__file__).read_bytes()))
        Runner.main()
