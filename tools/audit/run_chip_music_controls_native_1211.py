"""Unchanged controller/audio comparisons for the new Chip dispatch seam."""
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import compose_shared_chip_host_1211 as Chip
import run_music_current_native_1204 as Base

OUT=Base.SHARED/'music-current-native.json'
NAMES=('MARIO','MINI MARIO','SAMUS ARAN','BASS','PIT','RYGAR','RYU HAYABUSA',
       'SOPHIA III','SCROOGE MCDUCK','KIRBY','META KNIGHT','MIKE JONES',
       'LITTLE MAC','VIC VIPER','PENTAROU')


def construction(raw):
    return Chip.compose(raw),Chip.describe(raw)


if __name__=='__main__':
    proxy=SimpleNamespace(PARENT=Chip.PARENT,CANDIDATE=Chip.CANDIDATE,H=Chip.H,Music=Chip.Old.Current.Music,
                          construction=construction)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    try:
        with patch.object(Base,'C',proxy),patch.object(Base,'OUT',OUT),patch.object(Base,'NAMES',NAMES):
            Base.main()
    finally:
        if OUT.exists():
            q=json.loads(OUT.read_bytes())
            q['adapter_SHA256']=Chip.H(Path(__file__).read_bytes())
            q['chip_composer_SHA256']=Chip.H(Path(Chip.__file__).read_bytes())
            OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
            print('CHIP_CONTROLS_NATIVE_RECEIPT '+Chip.H(OUT.read_bytes()),flush=True)
