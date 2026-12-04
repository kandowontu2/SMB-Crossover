"""Observe the actual current WWF palette paint range, without runtime edits."""
from pathlib import Path
from hashlib import sha256
import json
from unittest.mock import patch

import check_shared_empty_sfx_mix_1202 as T

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/wwf-paint-window-study-1204/receipt.json'
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PIN='b060ef3c145e2be9dcf6d22207c846c21a21f2945e531cb5dfce6c70540f46a9'
H=lambda b:sha256(b).hexdigest()
ROWS=[]


class Capture(T.AuditCPU):
    def step(self):
        m=self.memory
        if T.point(self)==(2,0xdf20):
            first=m[0x6c08];used=m[0x6c0a]
            marks=[dict(offset=i,Y=m[0x200+i],attr=m[0x202+i])for i in range(0,256,4)if m[0x202+i]&0x18]
            ROWS.append(dict(first=first,used=used,marks=marks,
                outside=[r for r in marks if not first<=r['offset']<first+used],
                epoch=m[0xdeb4],PC=self.pc,SP=self.sp))
        return super().step()


if __name__=='__main__':
    raw=ROM.read_bytes();assert H(raw)==PIN
    with T.context(),patch.object(T.N,'NesMPU',Capture),patch.object(T.Q.P.O.UI.F,'NesMPU',Capture):
        m=T.Q.P.start(raw,'HULK HOGAN')
        ROWS.clear()
        for _ in range(16):T.B.main_step(m,0,T.Trace())
    q=dict(passed=True,scope='Read-only current actual cold/menu/Start+16 idle Main; marks at real WfP1LateCore entry, not range-safety proof.',
        input_SHA256=PIN,rows=ROWS,source_SHA256=H(Path(__file__).read_bytes()),Mesen=False,ROM_files=0)
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('WWF_PAINT_WINDOW '+json.dumps(dict(calls=len(ROWS),rows=ROWS[-2:],SHA256=H(OUT.read_bytes()))),flush=True)
