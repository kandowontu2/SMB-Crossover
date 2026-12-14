"""Mesen physical menu and start probes for the Mini Mario player."""
import sys,json
from unittest.mock import patch
from run_dk_music_1213 import B,H,Q,G,native
import compose_mini_music_1214 as C
def watch(z,menu):
    return """
local function cfBank(pc)
 local q=emu.convertAddress(pc)
 return q and q.address//8192 or -1
end
local function fresh()return {ticks=0,pitch=0,requests={},calls=0,changes={},hash=2166136261,starts=0,peak=0}end
local cf=fresh()
local began=nil
emu.addMemoryCallback(guarded(function()
 if cfBank(0xa000)==14 then cf.calls=cf.calls+1 end
end),emu.callbackType.exec,0xa690)
for _,a in ipairs({0x73cc,0x7308}) do
 emu.addMemoryCallback(guarded(function(pc,v)
  if #cf.changes<10 and v>0 then
   local loc=emu.getState()['cpu.pc']
   cf.changes[#cf.changes+1]=string.format('%%d:%%04x %%04x=%%02x',cfBank(loc),loc,pc,v)
  end
 end),emu.callbackType.write,a)
end
emu.addMemoryCallback(guarded(function(pc)
 if cfBank(pc)~=5 then return end
 assert(cfBank(0xa000)==14 and cfBank(0xe000)==110,'Mini bank mismatch')
 cf.ticks=cf.ticks+1
 began=emu.getState()['cpu.cycleCount']
end),emu.callbackType.exec,%d)
emu.addMemoryCallback(guarded(function(pc)
 if cfBank(pc)~=5 then return end
 cf.requests[#cf.requests+1]=emu.getState()['cpu.x']
end),emu.callbackType.exec,%d)
emu.addMemoryCallback(guarded(function(pc)
 if began then
  cf.peak=math.max(cf.peak,emu.getState()['cpu.cycleCount']-began)
  began=nil
 end
end),emu.callbackType.exec,0x9a0c)
emu.addMemoryCallback(guarded(function(pc,v)
 if not began then return end
 if pc%%4==2 then cf.pitch=cf.pitch+1 end
 cf.hash=((cf.hash~((pc<<8)|v))*16777619)&0xffffffff
end),emu.callbackType.write,0x7282,0x7291)
"""%(z['Frame'],z['Init'])
def menu_controller(image,z,brief):
    t=G.Quick.Menu.controller(image)
    t=G.one(t,'local function wait(n)',watch(z,True)+'\nlocal function wait(n)')
    t=G.one(t,'wait(70);press','wait(420);press')
    t=G.one(t,'frame<16000','frame<26000')
    t=G.one(t,"print('PASS sustained sound menu '..name)","print('PASS CF row '..i)")
    t=G.one(t,' for i,name in ipairs(heroes)do',""" for i=66,66,-1 do
 press('up')
 for cue=0,%d do
  cf=fresh()
  local name='Mini '..i..' '..cue
  assert(emu.read(0x73cb,emu.memType.nesDebug)==cue,'Mini cue index')"""%(0 if brief else 13))
    t=G.one(t,"active=true;press('a');wait(240)","press('a');wait(45);active=true;wait(275)")
    t=G.one(t,"..name);press('down')","""..name);results[#results].driver=cf
  if cue<%d then press('right');wait(15)end
 end"""%(0 if brief else 13))
    t=t.replace("'Playback remains active '..name","'Mini active '..name..' '..r('SoundTestPlaying')..'/'..r('SoundTestCommand')..' pc='..emu.getState()['cpu.pc']..' mode='..r('CrossoverMenuState')..' hero='..r('SoundTestHero')..' calls='..cf.calls..' ticks='..cf.ticks..' '..table.concat(cf.changes,',')")
    return t.replace("'Audio advances once per physical frame '..name","'Mini cadence '..name..' '..ticks..'/'..nmis..' max '..maxCycles")
def run(image,z,brief=False,installed=False,game_only=False):
    raw=B.ROM.read_bytes()
    shared,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and shared.read_bytes()==raw and not B.check(B.ROM)['matching_patch_files']
    target=B.ROM if installed else shared
    result=dict(candidate=H(image),rooms=[],installed=installed)
    try:
        if not installed:target.write_bytes(image)
        if not game_only:
            rows=native(script,target,image,menu_controller(image,z,brief))['results']
            assert len(rows)==(1 if brief else 14)
            for i,row in enumerate(rows):
                d=row['driver'];print(row['character'],d,flush=True)
                assert d['ticks']>=275 and d['requests'] and d['requests'][-1]==C.TRACKS[0 if brief else i%14] and d['ticks'] and d['pitch']
            result['menu']=rows
        roster=Q.R.PREV.roster(raw)
        for name in C.NAMES:
            for role in range(1 if brief or installed else 5):
                scene,room=Q.R.scene(image,role)
                if installed:assert scene==raw
                else:target.write_bytes(scene)
                setup,callbacks=watch(z,False).split('emu.addMemoryCallback',1)
                with patch.object(Q,'OBS',Q.OBS+setup),patch.object(Q,'WATCH','emu.addMemoryCallback'+callbacks):
                    text=Q.controller(scene,roster[name],room)
                if role:text=G.one(text,"ticks==64 and phases[2].after.x>phases[2].before.x,'Right moves through the empty opening'","ticks==64,'Complete alternate room sample'")
                d=native(script,target,scene,G.one(text,'qm=qm,audio=audio','qm=cf,audio=audio'))['qm']
                print(name,role,d,flush=True)
                assert d['ticks']>=64 and d['requests'][0]==C.TRACKS[role] and d['pitch']
                result['rooms'].append(dict(name=name,role=role,driver=d))
    finally:
        if not installed:target.write_bytes(raw)
        script.write_bytes(idle)
    return result
if __name__=='__main__':
    image,z=C.build(C.ROM.read_bytes())
    print(H(image),flush=True)
    result=run(image,z,'--brief' in sys.argv,game_only='--game' in sys.argv)
    if len(sys.argv)==1:
        C.OUT.mkdir(exist_ok=True)
        (C.OUT/'candidate.json').write_text(json.dumps(result)+'\n')
