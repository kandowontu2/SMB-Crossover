"""Trap access to two prospective bank 14 music ranges. No installation."""
import json
from unittest.mock import patch
import run_rcr_music_1213 as R
from audit_rcr_score_gaps_1214 import OUT,ROM,off,C
WATCH=R.watch
SPANS=((0xa2ec,0xa77b),(0xa9b1,0xb07e))

def watch(symbols,menu):
    bank='bank' if menu else 'bankAt'
    return WATCH(symbols,menu)+''.join(f"""
emu.addMemoryCallback(guarded(function(pc)
 assert({bank}(pc)~=14,'RCR registered range used '..pc)
end),emu.callbackType.{mode},{start},{end-1})
""" for start,end in SPANS for mode in ('read','exec'))

def main():
    raw=ROM.read_bytes()
    report=json.loads((OUT/'report.json').read_bytes())
    assert C.H(raw)==report['sha']
    data=bytearray(raw)
    for start,end in SPANS:
        assert any(g['bank']==14 and int(g['start'],16)<=start and end<=int(g['start'],16)+g['size'] for g in report['gaps'])
        a=off(14,start)
        data[a:a+end-start]=bytes([0x02])*(end-start)
    with patch.object(R,'watch',watch):
        trial=R.run(bytes(data),C.component()['symbols'])
    assert raw==ROM.read_bytes()
    trial.update(parent=C.H(raw),spans=SPANS,scope='Sentinel ROM with read/execute traps. Five openings each and 28 menu selections only.')
    (OUT/'native.json').write_text(json.dumps(trial,indent=2)+'\n')
if __name__=='__main__':main()
