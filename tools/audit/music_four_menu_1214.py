"""Exercise all music requests through the normal sound menu."""
import json
from unittest.mock import patch
from silius_menu_1214 import ROOT,T,M,S
import music_four_1214 as F

OUT=ROOT/'build/music-four-menu-1214'
WATCH="""
local function fresh()return {calls=0,ticks=0,changes={},stores=0,songs={}}end
local cf=fresh()
emu.addMemoryCallback(guarded(function(pc)
 local q=emu.convertAddress(pc)
 if q and (q.address//8192==5 or q.address//8192==6) then
  cf.calls=cf.calls+1
  local s=emu.read(0xdbf0,emu.memType.nesDebug)
  if s~=0 then cf.songs['s'..s]=(cf.songs['s'..s] or 0)+1 end
 end
end),emu.callbackType.exec,0xdb00)
emu.addMemoryCallback(guarded(function()
 if cf.calls>0 then cf.stores=cf.stores+1 end
end),emu.callbackType.write,0x4000,0x4013)
"""


def menu(image,index,count=72):
    with patch.object(M,'watch',lambda *_:WATCH):
        text=M.menu_controller(image,{},False)
    text=M.G.one(text,"for i=66,66,-1 do\n press('up')",
        f"for i={index},{index},-1 do\n for j=1,{count+1-index} do press('up') end")
    text=M.G.one(text,'if active then irqCount=irqCount+1',
        'if active and bank(L.IrqScrollSplit)==126 then irqCount=irqCount+1')
    text=M.G.one(text,"press('a');wait(45);active=true;wait(275)",
        "press('a');wait(cue==13 and 5 or 45);active=true;wait(275)")
    text=text.replace("'Native audio fits one frame '..name","'Audio budget '..name..' '..apuWrites..' writes '..maxCycles..' cycles'")
    text=text.replace("'Mini cue index'","'Cue index'").replace("'Mini '..i","'Music '..i")
    target,script=T.B.SHARED/'candidate.nes',T.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    raw=S.ROM.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    try:
        target.write_bytes(image)
        result=T.native(script,target,image,text)['results']
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    rows=[r['driver'] for r in result]
    return rows


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    with patch.object(F,'OUT',OUT):
        image,report=F.build(S.ROM.read_bytes())
    path=OUT/'proof.json'
    q=json.loads(path.read_bytes()) if path.exists() else dict(image=report['image'],rows={})
    assert q['image']==report['image']
    for i in (71,72,70,69):
        name=F.NAMES[i-69]
        if name in q['rows']:continue
        rows=menu(image,i)
        for cue,(r,song) in enumerate(zip(rows,F.Host.TRACKS.get(name,F.Events.TRACKS),strict=True)):
            assert r['songs'].get('s'+str(song),0)>=275 and r['stores'],(name,cue,r)
        print(name,len(rows),flush=True)
        q['rows'][name]=rows
        path.write_text(json.dumps(q,indent=2)+'\n')
