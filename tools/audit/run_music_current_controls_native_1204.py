"""Unchanged native opening controller plus music trace for sibling/foreign controls."""
import json
from pathlib import Path
from unittest.mock import patch

import run_music_current_native_1204 as Base

NAMES = ('MARIO', 'MINI MARIO', 'SAMUS ARAN', 'SONIC', 'SUPER SONIC',
         'FF FIGHTER', 'FF WHITE MAGE', 'FF BLACK MAGE', 'FF THIEF')


if __name__ == '__main__':
    try:
        with patch.object(Base, 'NAMES', NAMES):
            Base.main()
    finally:
        if Base.OUT.exists():
            data = json.loads(Base.OUT.read_bytes())
            data['control_adapter_SHA256'] = Base.C.H(Path(__file__).read_bytes())
            Base.OUT.write_text(json.dumps(data, separators=(',', ':'))+'\n')
            print('MUSIC_NATIVE_CONTROLS_RECEIPT '+Base.C.H(Base.OUT.read_bytes()), flush=True)
