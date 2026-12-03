"""WWF natural-Goomba tests using the original 64-update template.

The occupied controller replaces that template with its 48-update encounter
window. Suppress only the unrelated long empty-opening extension in this
process; all encounter, identity, distance and renderer assertions remain.
"""
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

import compose_shared_wwf_oam_tag_current_1203 as C
import run_metadata_native_journal_1202 as Runner

JOURNAL=Runner.ROOT/'build/wwf-oam-native-1203/progress.ndjson'


def append(kind,**data):
    assert JOURNAL.parent.resolve()==(Runner.ROOT/'build/wwf-oam-native-1203').resolve()
    JOURNAL.parent.mkdir(exist_ok=True)
    with JOURNAL.open('ab',buffering=0)as stream:
        stream.write((json.dumps(dict(kind=kind,UTC=datetime.now(timezone.utc).isoformat(),**data),separators=(',',':'))+'\n').encode())
        os.fsync(stream.fileno())


if __name__=='__main__':
    assert '--kind'in sys.argv and sys.argv[sys.argv.index('--kind')+1]=='occupied'
    with patch.object(Runner,'C',C),patch.object(Runner,'JOURNAL',JOURNAL), \
         patch.object(Runner,'append',append),patch.object(C,'CURRENT_PARENT',C.PARENT,create=True), \
         patch.object(Runner.G.Compare.Cadence,'LONG_WALK',set()):
        append('adapter',adapter=Path(__file__).name,adapter_SHA256=Runner.G.H(Path(__file__).read_bytes()),
            component_SHA256=Runner.G.H(Path(C.__file__).read_bytes()))
        Runner.main()


