"""Check live ownership of the shared four-driver hook."""
import json
from unittest.mock import patch
import music_four_1214 as F
from silius_menu_1214 import T,S,ROOT

OUT=ROOT/'build/music-four-play-1214'
WATCH="""
qm={calls=0,tracks={},writes=0}
emu.addMemoryCallback(guarded(function(pc)
 local q=emu.convertAddress(pc)
 if q and (q.address//8192==5 or q.address//8192==6) then
  qm.calls=qm.calls+1
  local song=emu.read(0xdbf0,emu.memType.nesDebug)
  qm.tracks['s'..song]=(qm.tracks['s'..song] or 0)+1
 end
end),emu.callbackType.exec,0xdb00)
emu.addMemoryCallback(guarded(function()
 if qm.calls>0 then qm.writes=qm.writes+1 end
end),emu.callbackType.write,0x4000,0x4013)
"""

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    with patch.object(F,'OUT',OUT):
        image,report=F.build(S.ROM.read_bytes())
    names=F.NAMES+('MIKE JONES','RYU HAYABUSA','QUICK MAN','ROLL')
    rows=T.inspect(image,WATCH,names)
    for name,song in zip(F.NAMES,(116,1,7,1)):
        assert rows[name]['tracks'].get('s'+str(song),0)>=60 and rows[name]['writes'],name
    assert all(not rows[name]['calls'] for name in names[4:])
    (OUT/'proof.json').write_text(json.dumps(dict(image=report['image'],rows=rows,
        scope='Physical selection and 1-1 opening only.'),indent=2)+'\n')
