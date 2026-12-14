
"""Mesen test for CV3 music routing. No image or audio captures."""
from run_mini_music_1214 import B,Q,G,H,native
from compose_cv3_music_1214 import ROOT,ROM,build,cues,GROUPS,NAMES
import sys,json
OUT=ROOT/'build/cv3-play-1214'
WATCH="""
local function fresh()return {mount=0,starts={},ticks=0,pitch=0,hash=2166136261,samples=0}end
local cv=fresh()
emu.addMemoryCallback(guarded(function(pc)
 if BANK(pc)==5 then cv.mount=cv.mount+1 end
end),emu.callbackType.exec,0xbf50)
emu.addMemoryCallback(guarded(function(pc)
 if BANK(pc)==5 then
   cv.starts[#cv.starts+1]=emu.getState()['cpu.a']
 end
end),emu.callbackType.exec,0xaed0)
emu.addMemoryCallback(guarded(function(pc)
 if BANK(pc)==5 then cv.ticks=cv.ticks+1 end
end),emu.callbackType.exec,0xaeff)
emu.addMemoryCallback(guarded(function(pc,v)
 if cv.mount==0 then return end
 if pc==0x4012 then cv.samples=cv.samples+1 end
 if pc%4==2 and pc<0x4010 and v>0 then
  cv.pitch=cv.pitch+1
  cv.hash=((cv.hash~((pc<<8)|v))*16777619)&0xffffffff
 end
end),emu.callbackType.write,0x4000,0x4013)
"""
def menu(image,short):
    t=G.one(G.Quick.Menu.controller(image),'frame<16000','frame<21000')
    t=G.one(t,'local function wait(n)',WATCH.replace('BANK(','bank(')+'\nlocal function wait(n)')
    t=G.one(t,'wait(70);press','wait(420);press')
    t=G.one(t,' for i,name in ipairs(heroes)do',""" for j=1,10 do press('down')end
 for i=11,13 do
 for cue=0,%d do
  cv=fresh()
  local name='CV3 '..i..' '..cue
  assert(emu.read(0x73cb,emu.memType.nesDebug)==cue,'Cue index')"""%(0 if short else 13))
    t=G.one(t,"active=true;press('a');wait(240)","press('a');wait(50);active=true;wait(240)")
    t=t.replace("print('PASS sustained sound menu '..name)","print('CV3 row '..i)")
    return G.one(t,"..name);press('down')","""..name)
  results[#results].cv=cv
  if cue<%d then press('right');wait(15)end
 end
 press('down')"""%(0 if short else 13))
def run(image,short=False):
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    raw=ROM.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw and not B.check(ROM)['matching_patch_files']
    try:
        target.write_bytes(image)
        rows=native(script,target,image,menu(image,short))['results']
        count=1 if short else 14
        assert len(rows)==3*count
        for i,row in enumerate(rows):
            cv=row['cv']
            expected=cues(GROUPS[i//count]['cues'])[i%count]
            print(i,expected,cv,flush=True)
            assert cv['ticks']>=235 and cv['starts'][-1]==expected and cv['pitch']
        return rows
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
if __name__=='__main__':
    image,z=build(ROM.read_bytes())
    short='--brief' in sys.argv
    rows=run(image,short)
    if not short:
        OUT.mkdir(exist_ok=True)
        (OUT/'menu.json').write_text(json.dumps(dict(candidate=H(image),rows=rows))+'\n')
