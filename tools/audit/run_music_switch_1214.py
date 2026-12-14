"""Exercise the tested two-bank cache via foreground navigation, with no new soundtrack installed."""
from unittest.mock import patch
import json,sys
import compose_music_switch_1214 as C
from run_dk_music_1213 import B,H,Q,G,native
def watch(z,menu=False):
    return """
local hits={cold=0,loaded=0,tags={}}
emu.addMemoryCallback(guarded(function(pc)
 if bankAt(pc)==14 then hits.cold=hits.cold+1 end
end),emu.callbackType.exec,%d)
emu.addMemoryCallback(guarded(function(pc)
 if bankAt(pc)==14 then
  hits.loaded=hits.loaded+1
  hits.tags[#hits.tags+1]=emu.read(0xdff0,emu.memType.nesDebug)
 end
end),emu.callbackType.exec,%d)
"""%(z['Cold'],z['Restore'])
def menu(image,z):
    t=G.Quick.Menu.controller(image)
    t=G.one(t,'local function wait(n)',watch(z,True).replace('bankAt(pc)','bank(pc)')+"""
local masks={}
emu.addMemoryCallback(guarded(function(pc,v)
 if active then
  local s=emu.getState()
  masks[#masks+1]=v..'@'..s['ppu.scanline']..'/'..string.format('%x',s['cpu.pc'])
  if #masks>6 then table.remove(masks,1) end
 end
end),emu.callbackType.write,0x2005)
local function wait(n)""")
    t=G.one(t,'wait(70);press','wait(420);press')
    t=G.one(t,' for i,name in ipairs(heroes)do',""" press('up')
 for i,name in ipairs({'TEST','REPEAT','SUNNY','SUNNY AGAIN'})do
  if i==3 then for j=1,18 do press('up')end end
  local i=i<3 and 61 or 43""")
    t=G.one(t,"active=true;press('a');wait(240)","press('a');wait(180);active=true;wait(275)")
    t=G.one(t,"..name);press('down')","..name);results[#results].cache=hits")
    t=t.replace('local expected=pixels()',"""local expected=pixels()
  local ref=emu.getScreenBuffer()
  local function changes()
   local n,x,y=0,-1,-1
   local diffs={}
   for k,v in ipairs(emu.getScreenBuffer())do
    if ref[k]~=v then n=n+1;x=(k-1)%256;y=(k-1)//256
      local key=string.format('%x>%x',ref[k],v)
      diffs[key]=(diffs[key]or 0)+1
    end
   end
   local a={}
   for k,v in pairs(diffs)do if v>50 then a[#a+1]=k..'='..v end end
   local buf=emu.getScreenBuffer()
   for _,d in ipairs({1,-1,8,-8,256,-256,2048,-2048})do
     local score=0
     for k,v in ipairs(buf)do if v==0xbcbe00 and ref[k+d]==v then score=score+1 end end
     a[#a+1]=d..':'..score
   end
   return n..' vis '..visibleWrites..' '..table.concat(masks,',')
  end""")
    return t.replace("'Static menu flickers during '..name","'Flicker '..name..' frame '..f..' ticks '..ticks..' nmis '..nmis..' cold '..hits.cold..' loaded '..hits.loaded..' max '..maxCycles..' pixels '..changes()")
def main():
    image,z=C.fixture()
    raw=C.ROM.read_bytes()
    if '--baseline' in sys.argv:image=raw
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw and not B.check(B.ROM)['matching_patch_files']
    result=dict(candidate=H(image),parent=H(raw),scope='Private padded data test. Existing music, cache changed on Karnov menu row and CF game entries.')
    try:
        target.write_bytes(image)
        if '--game' not in sys.argv:
            rows=native(script,target,image,menu(image,z))['results']
            print(rows[-1],flush=True)
            if '--baseline' in sys.argv:return
            assert rows[-1]['cache']==dict(cold=2,loaded=4,tags=[67,67,83,83])
            result['menu']=rows
        if '--menu' in sys.argv:return
        # The input planner has no booted WRAM cache. Only Mesen executes the loader.
        roster=Q.R.PREV.roster(raw)
        result['game']={}
        for name in ['BURNS','SMITH','IRON','BEANS','SUNNY','ZELDA II LINK']:
            with patch.object(Q,'WATCH',watch(z).replace('local hits=','qm=').replace('hits.','qm.')):
                t=Q.controller(image,roster[name],0x25)
            hits=native(script,target,image,t)['qm']
            print(name,hits,flush=True)
            assert hits['cold']==(1 if name not in ('SUNNY','ZELDA II LINK') else 0)
            if name!='ZELDA II LINK':assert hits['tags']==([83] if name=='SUNNY' else [67])
            result['game'][name]=hits
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    if 'menu' in result:
        C.OUT.mkdir(exist_ok=True)
        (C.OUT/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
