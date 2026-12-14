"""Run the private Jay area rows from the actual Music Test menu."""
import json
from unittest.mock import patch
from pathlib import Path
import run_mini_music_1214 as M
import silius_dispatch_1214 as D
from silius_dispatch_1214 import S, P, ROOT, package, receipt, T

OUT=ROOT/'build/silius-menu-1214'
WATCH="""
local function fresh()return {calls=0,ticks=0,changes={},reads={},pitch=0}end
local cf=fresh()
local function physical(pc)
 local q=emu.convertAddress(pc)
 return q and q.address//8192 or -1
end
emu.addMemoryCallback(guarded(function()
 if physical(0xe000)==125 and physical(0x8000)==5 and physical(0xa000)==6 then
  cf.calls=cf.calls+1
  cf.song=emu.read(0xdbf0,emu.memType.nesDebug)
 end
end),emu.callbackType.exec,0xbc00)
emu.addMemoryCallback(guarded(function()
 if physical(0xe000)==125 then cf.pitch=cf.pitch+1 end
end),emu.callbackType.write,0x4002)
emu.addMemoryCallback(guarded(function(pc)
 if cf.calls==0 then return end
 local key='b'..physical(pc)
 cf.reads[key]=(cf.reads[key] or 0)+1
end),emu.callbackType.read,0xf6c0,0xf87f)
"""

def menu(raw,image):
    with patch.object(M,'watch',lambda *_:WATCH):
        text=M.menu_controller(image,{},False)
    text=text.replace('66,66,-1','69,69,-1').replace('cue=0,13','cue=0,4').replace('cue<13','cue<4')
    # Jay's player enters $8000 in WRAM5. The gameplay IRQ is PRG126:$8000.
    text=M.G.one(text,'if active then irqCount=irqCount+1',
        'if active and bank(L.IrqScrollSplit)==126 then irqCount=irqCount+1')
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
    for row,song in zip(rows,(7,9,8,10,5),strict=True):
        assert row['calls']>=275 and row['song']==song and row['pitch']
        assert set(row['reads'])=={'b125'}
    return rows

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    raw=S.ROM.read_bytes()
    banks=package(Path('C:/NES/Journey to Silius (USA).nes').read_bytes(),receipt('silius-state'))
    with patch.object(P,'OUT',OUT):
        image,obj,stats=P.pack(raw,{'JAY MCCRAY':banks},silius=True,host=D)
    rows=menu(raw,image)
    (OUT/'proof.json').write_text(json.dumps(dict(parent=S.H(raw),candidate=S.H(image),rows=rows,
        scope='Five area cues only, physical menu playback and stop.'),indent=2)+'\n')
