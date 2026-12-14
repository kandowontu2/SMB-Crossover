"""Exercise the last two Music Test rows and physical 1-1 selectors."""
import json
from unittest.mock import patch
import music_dual_1214 as D
from silius_menu_1214 import M, T, S, ROOT, WATCH

OUT=ROOT/'build/music-dual-play-1214'
WATCH=WATCH.replace('physical(0xe000)==110 and ','').replace(
    'if physical(0xe000)==110 then','if physical(0x8000)==5 then').replace(
    'end),emu.callbackType.exec,0xbc00)',"""end),emu.callbackType.exec,0xbc00)
emu.addMemoryCallback(guarded(function()
 if physical(0x8000)==5 and physical(0xa000)==6 then
  cf.calls=cf.calls+1
  cf.song=emu.read(0xdbf0,emu.memType.nesDebug)
 end
end),emu.callbackType.exec,0xbf00)""")


def menu(raw,image):
    with patch.object(M,'watch',lambda *_:WATCH):
        text=M.menu_controller(image,{},False)
    text=M.G.one(text,'66,66,-1','70,69,-1')
    # Cue 95 ends on tick 37. Include its attack in the measured window.
    text=M.G.one(text,"press('a');wait(45);active=true;wait(275)",
        "press('a');wait(cue==13 and 5 or 45);active=true;wait(275)")
    text=text.replace("'Native audio fits one frame '..name","'Audio budget '..name..' '..apuWrites..' writes '..maxCycles..' cycles'")
    text=M.G.one(text,'if active then irqCount=irqCount+1',
        'if active and bank(L.IrqScrollSplit)==126 then irqCount=irqCount+1')
    text=M.G.one(text,'for cue=0,13 do',"""local last=i==70 and 4 or 13
 for cue=0,last do""")
    text=M.G.one(text,"if cue<13 then press('right');wait(15)end",
        "if cue<last then press('right');wait(15) else for k=1,last do press('left') end end")
    target,script=T.B.SHARED/'candidate.nes',T.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    try:
        target.write_bytes(image)
        result=T.native(script,target,image,text)['results']
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    rows=[r['driver'] for r in result]
    print(rows,flush=True)
    for i,(row,song) in enumerate(zip(rows,(7,9,8,10,5)+D.Host.TRACKS['GETSU FUMA'],strict=True)):
        assert row['calls']>=275 and row['song']==song
        if i<5:assert set(row['reads'])=={'b110'}
    return rows


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    raw=S.ROM.read_bytes()
    with patch.object(D,'OUT',OUT):
        image,report=D.build(raw)
    assert S.H(image)==D.Jay.receipt('music-dual')['image']
    rows=menu(raw,image)
    watch=WATCH.replace('local cf=fresh()','qm=fresh()').replace('cf.','qm.')
    openings=T.inspect(image,watch,('GETSU FUMA','JAY MCCRAY','MIKE JONES','STEVE HERMANN'))
    for name,song in zip(D.NAMES,(116,7)):
        assert openings[name]['calls']>=64 and openings[name]['song']==song
    for name in ('MIKE JONES','STEVE HERMANN'):assert openings[name]['calls']==0
    (OUT/'proof.json').write_text(json.dumps(dict(parent=S.H(raw),candidate=S.H(image),
        menu=rows,openings=openings,scope='14 Getsu and five Jay selections, start/stop and 1-1 openings.'),indent=2)+'\n')
