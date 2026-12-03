"""Root-only shared-parser comparisons using the existing durable native runner.

Preserve the established opening/occupied Lua and two-file Mesen queue.
The selected component, parent pin and sole journal root change explicitly.
No candidate executes without Generic.prepare's completed source proof.
"""
from contextlib import ExitStack
from pathlib import Path
from datetime import datetime, timezone
import json
import os
import sys
from unittest.mock import patch

import compose_shared_parser_current_1203 as C
import run_metadata_native_journal_1202 as Runner

JOURNAL = Runner.ROOT/'build/shared-parser-native-1203/progress.ndjson'


def append(kind, **data):
    assert JOURNAL.parent.resolve() == (Runner.ROOT/'build/shared-parser-native-1203').resolve()
    JOURNAL.parent.mkdir(exist_ok=True)
    row = dict(kind=kind, UTC=datetime.now(timezone.utc).isoformat(), **data)
    with JOURNAL.open('ab', buffering=0) as stream:
        stream.write((json.dumps(row,separators=(',',':'))+'\n').encode())
        os.fsync(stream.fileno())


if __name__ == '__main__':
    assert '--kind' in sys.argv
    kind = sys.argv[sys.argv.index('--kind')+1]
    assert kind in ('openings','occupied'), 'This adapter admits only the declared shared-parser regressions'
    with ExitStack() as scopes, patch.object(Runner,'C',C),patch.object(Runner,'JOURNAL',JOURNAL), \
         patch.object(Runner,'append',append), \
         patch.object(C,'CURRENT_PARENT',C.PARENT,create=True):
        if kind == 'occupied':
            scopes.enter_context(patch.object(Runner.G.Compare.Cadence,'LONG_WALK',set()))
        Runner.append('adapter',adapter=Path(__file__).name,
            adapter_SHA256=Runner.G.H(Path(__file__).read_bytes()),
            component_SHA256=Runner.G.H(Path(C.__file__).read_bytes()))
        Runner.main()
