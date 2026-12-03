"""Record the installed701c baseline for the next side-route comparison.

Uses the completed parser composer's candidate as the exact baseline pin.
This adapter admits no candidate/proof/install path and creates one journal.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

import compose_shared_parser_current_1203 as C
import run_metadata_native_journal_1202 as Runner

PARENT = '701c113fd0238b54e9607d5da9fa7aae7a9f29cb8b9f8aafc82115cd8e58b94f'
JOURNAL = Runner.ROOT/'build/wwf-side-native-1203/progress.ndjson'


def append(kind, **data):
    assert JOURNAL.parent.resolve() == (Runner.ROOT/'build/wwf-side-native-1203').resolve()
    JOURNAL.parent.mkdir(exist_ok=True)
    with JOURNAL.open('ab', buffering=0) as stream:
        stream.write((json.dumps(dict(kind=kind, UTC=datetime.now(timezone.utc).isoformat(), **data),
            separators=(',', ':'))+'\n').encode())
        os.fsync(stream.fileno())


if __name__ == '__main__':
    assert '--baseline' in sys.argv and '--proof' not in sys.argv and '--downloads' not in sys.argv
    assert '--kind' in sys.argv and sys.argv[sys.argv.index('--kind')+1] == 'openings'
    assert C.CANDIDATE == PARENT
    with patch.object(Runner, 'C', C), patch.object(Runner, 'JOURNAL', JOURNAL), \
        patch.object(Runner, 'append', append), patch.object(C, 'CURRENT_PARENT', PARENT, create=True):
        append('adapter', adapter=Path(__file__).name,
            adapter_SHA256=Runner.G.H(Path(__file__).read_bytes()),
            component_SHA256=Runner.G.H(Path(C.__file__).read_bytes()),
            scope='Completed parser candidate is the exact unchanged installed baseline; no new candidate executes.')
        Runner.main()
