"""Validate Jay's actual WRAM payload through the incremental menu loader."""
import json
from pathlib import Path
from unittest.mock import patch
import pack_ready_music_1214 as P
from silius_package_1214 import package, receipt, ROOT, S

OUT=ROOT/'build/silius-stage-1214'


def stage(raw):
    source=Path('C:/NES/Journey to Silius (USA).nes').read_bytes()
    banks=package(source,receipt('silius-state'))
    with patch.object(P,'OUT',OUT):
        image,obj,stats=P.pack(raw,{'JAY MCCRAY':banks},silius=True)
    loaded=P.I.run(P.I.machine(image,obj),8)
    assert loaded['banks'][5:7]==list(map(S.H,banks))
    rows=P.A.P.M.read_rows(image)
    assert P.A.P.label(rows[-1])=='JAY MCCRAY'
    stats.update(parent=S.H(raw),image=S.H(image),row=len(rows),cycles=loaded['cycles'],
                 scope='Private menu and loader only. No live playback dispatch.')
    return image,stats


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    _,stats=stage(S.ROM.read_bytes())
    print(stats)
    (OUT/'proof.json').write_text(json.dumps(stats,indent=2)+'\n')
