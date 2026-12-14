"""Mesen physical menu and start probes for the WRAM Contra Force player."""
import sys,json
from unittest.mock import patch
from run_dk_music_1213 import B,H,Q,G,native
import compose_cf_music_1214 as C
def watch(z,menu):
    return """
local function cfBank(pc)
 local q=emu.convertAddress(pc)
 return q and q.address//8192 or -1
end
local function fresh()return {ticks=0,pitch=0,requests={},reads=0,hash=2166136261,starts=0,peak=0}end
local cf=fresh()
local began=nil
local address,length=nil,nil
emu.addMemoryCallback(guarded(function(pc)
 if cfBank(pc)~=6 then return end
 assert(cfBank(0xa000)==5 and cfBank(0xe000)==110,'CF bank mismatch')
 cf.ticks=cf.ticks+1
 began=emu.getState()['cpu.cycleCount']
end),emu.callbackType.exec,%d)
emu.addMemoryCallback(guarded(function(pc)
 if cfBank(pc)~=6 then return end
 cf.requests[#cf.requests+1]=emu.getState()['cpu.a']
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
emu.addMemoryCallback(guarded(function(pc,v)
 if cfBank(0xc000)~=6 then return end
 if pc==0x4012 then address=v end
 if pc==0x4013 then length=v end
 if pc==0x4015 and (v&16)>0 then
  local sizes={[0xe5]=1,[0xe6]=15,[0xea]=2,[0xeb]=14,[0xed]=6,[0xef]=1,[0xf0]=4}
  assert((sizes[address] and length==sizes[address])or(address==0xe6 and length==1),'CF descriptor '..tostring(address)..'/'..tostring(length))
  cf.starts=cf.starts+1
 end
end),emu.callbackType.write,0x4010,0x4015)
emu.addMemoryCallback(guarded(function(pc,v)
 if cf.ticks==0 then return end
 assert(cfBank(pc)==110,'CF sample bank '..cfBank(pc))
 cf.reads=cf.reads+1
end),emu.callbackType.read,0xf940,0xfc7f)
"""%(z['CfMusicTick'],z['CfMusicCue'])
def menu_controller(image,z,brief):
    t=G.Quick.Menu.controller(image)
    t=G.one(t,'local function wait(n)',watch(z,True)+'\nlocal function wait(n)')
    t=G.one(t,'wait(70);press','wait(420);press')
    t=G.one(t,'frame<16000','frame<26000')
    t=G.one(t,"print('PASS sustained sound menu '..name)","print('PASS CF row '..i)")
    t=G.one(t,' for i,name in ipairs(heroes)do',""" for i=65,62,-1 do
 press('up')
 for cue=0,%d do
  cf=fresh()
  local name='CF '..i..' '..cue
  assert(emu.read(0x73cb,emu.memType.nesDebug)==cue,'CF cue index')"""%(0 if brief else 13))
    t=G.one(t,"active=true;press('a');wait(240)","press('a');wait(45);active=true;wait(275)")
    t=G.one(t,"..name);press('down')","""..name);results[#results].driver=cf
  if cue<%d then press('right')end
 end"""%(0 if brief else 13))
    return t.replace("'Audio advances once per physical frame '..name","'CF cadence '..name..' '..ticks..'/'..nmis..' max '..maxCycles")
def run(image,z,brief=False,installed=False,game_only=False,*,sets=None):
    raw=B.ROM.read_bytes()
    shared,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and shared.read_bytes()==raw and not B.check(B.ROM)['matching_patch_files']
    target=B.ROM if installed else shared
    result=dict(candidate=H(image),rooms=[],installed=installed)
    try:
        if not installed:target.write_bytes(image)
        if not game_only:
            text=menu_controller(image,z,brief)
            if sets:
                text=G.one(text,'for i=65,62,-1 do',"for j=1,3 do press('up')end\n for i=65,62,-1 do")
                text=text.replace("if cue<13 then press('right')end","if cue<13 then press('right');wait(15)end")
                text=text.replace('frame<26000','frame<36000')
            rows=native(script,target,image,text)['results']
            assert len(rows)==(4 if brief else 56)
            for i,row in enumerate(rows):
                d=row['driver'];print(row['character'],d,flush=True)
                tracks=sets[3-i//(1 if brief else 14)] if sets else C.TRACKS
                assert d['requests'][-1]==tracks[0 if brief else i%14] and d['ticks'] and d['pitch']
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
                tracks=sets[C.NAMES.index(name)] if sets else C.TRACKS
                assert d['ticks']>=64 and d['requests'][0]==tracks[role] and d['pitch']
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
