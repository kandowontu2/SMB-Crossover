"""Root-only native opening comparisons for the source-qualified mask selector.

Use the existing two-file Mesen queue and one flushed journal. No captures,
videos, backup ROMs, release assets, or additional emulator queue.
"""
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
import json
import os
import sys

import compose_shared_metroid_mask_selector_v2_1203 as C
import run_metadata_native_journal_1202 as Runner

JOURNAL = Runner.ROOT / 'build/metroid-mask-selector-native-1203/progress.ndjson'


def append(kind, **data):
    assert JOURNAL.parent.resolve() == (Runner.ROOT / 'build/metroid-mask-selector-native-1203').resolve()
    JOURNAL.parent.mkdir(exist_ok=True)
    row = dict(kind=kind, UTC=datetime.now(timezone.utc).isoformat(), **data)
    with JOURNAL.open('ab', buffering=0) as stream:
        stream.write((json.dumps(row, separators=(',', ':')) + '\n').encode())
        os.fsync(stream.fileno())


if __name__ == '__main__':
    assert '--kind' in sys.argv and sys.argv[sys.argv.index('--kind') + 1] == 'openings'
    with patch.object(Runner, 'C', C), patch.object(Runner, 'JOURNAL', JOURNAL), \
            patch.object(Runner, 'append', append):
        append('adapter', adapter=Path(__file__).name,
               adapter_SHA256=Runner.G.H(Path(__file__).read_bytes()),
               component_SHA256=Runner.G.H(Path(C.__file__).read_bytes()))
        Runner.main()
