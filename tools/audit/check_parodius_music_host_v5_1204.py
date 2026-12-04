"""Fresh v5 host lifecycle, reusing the frozen genuine-controller fixture."""
import json
from pathlib import Path
from unittest.mock import patch

import compose_shared_parodius_music_v5_1204 as C
import check_parodius_music_host_lifecycle_1204 as Host

CANDIDATE='b060ef3c145e2be9dcf6d22207c846c21a21f2945e531cb5dfce6c70540f46a9'
REPLAY=C.ROOT/'docs/qa/parodius-music-v5-mapped-replay-1204.json'


def main():
    replay=json.loads(REPLAY.read_bytes())
    assert replay['passed']and replay['candidate_SHA256']==CANDIDATE
    try:
        with patch.object(Host,'C',C),patch.object(Host,'CANDIDATE',CANDIDATE):Host.main()
    finally:
        if Host.OUT.exists():
            q=json.loads(Host.OUT.read_bytes())
            q['fresh_v5_host_callbacks']=True
            q['v4_smoke_reference_is_historical_not_current_candidate']=True
            q['mapped_replay']=dict(path=REPLAY.relative_to(C.ROOT).as_posix(),SHA256=C.H(REPLAY.read_bytes()))
            for p in(Path(__file__),Path(C.__file__),Path(C.V4.__file__),Path(Host.__file__)):
                q.setdefault('source_SHA256',{})[p.relative_to(C.ROOT).as_posix()]=C.H(p.read_bytes())
            Host.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
            print('PARODIUS_HOST_V5_RECEIPT '+C.H(Host.OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
