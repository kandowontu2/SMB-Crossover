"""Bounded real-callback runner for the corrected private ordered source map."""
from pathlib import Path
import json
from unittest.mock import patch

import compose_shared_parodius_music_v4_1204 as C
import check_shared_parodius_music_v3_1204 as Q


def main():
    try:
        with patch.object(Q,'C',C):Q.main()
    finally:
        if Q.OUT.exists():
            q=json.loads(Q.OUT.read_bytes())
            for p in(Path(__file__),Path(C.__file__),Path(C.V3.__file__)):
                q.setdefault('source_SHA256',{})[p.relative_to(C.ROOT).as_posix()]=C.H(p.read_bytes())
            Q.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
            print('PARODIUS_V4_RECEIPT '+C.H(Q.OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
