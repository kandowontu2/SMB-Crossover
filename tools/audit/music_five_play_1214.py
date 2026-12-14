"""Check Pit's two variants alongside all four new native routes."""
from music_four_play_1214 import T,S,F,ROOT,WATCH,patch,json

OUT=ROOT/'build/music-five-play-1214'
WATCH+="""
emu.addMemoryCallback(guarded(function()
 if bankAt(0xa000)==14 and bankAt(0xe000)==110 and emu.read(0xdf2b,emu.memType.nesDebug)==171 then
  qm.calls=qm.calls+1
  local key='gb'..emu.read(0xdf12,emu.memType.nesDebug)
  qm.tracks[key]=(qm.tracks[key] or 0)+1
 end
end),emu.callbackType.exec,0x9a0c)
"""

if __name__=='__main__':
    with patch.object(F,'OUT',OUT):
        image,report=F.build(S.ROM.read_bytes(),gb=True)
    rows=T.inspect(image,WATCH,('GB PIT','PIT')+F.NAMES)
    for name,song in zip(F.NAMES,(116,1,7,1)):
        assert rows[name]['tracks'].get('s'+str(song),0)>=60 and rows[name]['writes'],name
    assert rows['GB PIT']['tracks'].get('gb0',0)>=60 and rows['GB PIT']['writes']
    assert not rows['PIT']['calls']
    (OUT/'proof.json').write_text(json.dumps(dict(image=report['image'],rows=rows,
        scope='Physical selection and 1-1 opening only.'),indent=2)+'\n')
