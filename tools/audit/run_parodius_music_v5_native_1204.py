"""Natural three-hero opening/pause checks for the corrected final core."""
from pathlib import Path
import json
from unittest.mock import patch

import compose_shared_parodius_music_v5_1204 as C
import run_parodius_music_pause_native_1204 as Pause

B=Pause.Base
PIN='b060ef3c145e2be9dcf6d22207c846c21a21f2945e531cb5dfce6c70540f46a9'
PROOF=B.ROOT/'docs/qa/parodius-music-v5-mapped-replay-1204.json'


if __name__=='__main__':
    try:
        with patch.object(B,'C',C),patch.object(B,'PIN',PIN),patch.object(B,'PROOF',PROOF),patch.object(B,'controller',Pause.controller):
            B.main()
    finally:
        if B.OUT.exists():
            q=json.loads(B.OUT.read_bytes())
            q['v5_adapter_SHA256']=B.H(Path(__file__).read_bytes())
            q['pause_adapter_SHA256']=B.H(Path(Pause.__file__).read_bytes())
            q['scope']='Corrected V5: natural opening, original ordered events, actual Start pause/resume, cursor/DAC hold and native DMC sample reads. Other scenes covered separately.'
            B.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
            print('PARODIUS_V5_NATIVE_RECEIPT '+B.H(B.OUT.read_bytes()),flush=True)
