"""Use the normal Music Test menu to select GB Pit's fourteen cues."""
from music_four_menu_1214 import ROOT,S,F,json,patch
import music_four_menu_1214 as Menu

OUT=ROOT/'build/music-five-menu-1214'
WATCH="""
local function fresh()return {calls=0,ticks=0,changes={},stores=0,songs={}}end
local cf=fresh()
emu.addMemoryCallback(guarded(function()
 if bank(0xa000)==14 and bank(0xe000)==110 and emu.read(0xdf2b,emu.memType.nesDebug)==171 then
  cf.calls=cf.calls+1
  local key='s'..emu.read(0xdf12,emu.memType.nesDebug)
  cf.songs[key]=(cf.songs[key] or 0)+1
 end
end),emu.callbackType.exec,0x9a0c)
emu.addMemoryCallback(guarded(function()
 cf.stores=cf.stores+1
end),emu.callbackType.write,0x4000,0x4013)
"""

if __name__=='__main__':
    with patch.object(F,'OUT',OUT):
        image,report=F.build(S.ROM.read_bytes(),gb=True)
    with patch.object(Menu,'WATCH',WATCH):
        rows=Menu.menu(image,42)
    assert len(rows)==14
    for cue,r in enumerate(rows):
        assert r['songs'].get('s'+str(cue),0)>=275 and r['stores'],(cue,r)
    (OUT/'proof.json').write_text(json.dumps(dict(image=report['image'],rows=rows),indent=2)+'\n')
