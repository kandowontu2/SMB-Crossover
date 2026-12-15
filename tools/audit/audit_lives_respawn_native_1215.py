"""Natural Mario deaths/respawns/Game Over; no cheats, captures or RAM writes."""
import argparse,importlib,json
from pathlib import Path
import trace_gb_audio_1214 as T


def controller(raw):
    row=T.Q.R.PREV.roster(raw)['MARIO'];template=T.Q.controller(raw,row,0x25)
    config=template.splitlines()[0]
    a=template.index('local function json(v)');b=template.index('local audio=',a)
    codec=template[a:b]
    return config+'\n'+codec+'''
local pin=assert(os.getenv('SMB_STDOUT_ROM_SHA'));assert(pin==C.sha)
local frame,pad,done,mask=0,0,false,0
local entered,visibleGameOver=false,0
local life=nil;local lives={};local stages={};local main=nil
local function r(a)return emu.read(a,emu.memType.nesDebug)end
local function bank(pc)
 local p=emu.convertAddress(pc)
 return p and p.memType==emu.memType.nesPrgRom and p.address//8192 or -1
end
local function trim(data)
 while #data>0 and data[1]==36 do table.remove(data,1)end
 while #data>0 and data[#data]==36 do table.remove(data)end
 return data
end
local function same(a,b)
 if #a~=#b then return false end
 for i=1,#a do if a[i]~=b[i]then return false end end
 return true
end
local function ppu(a,n)
 local data={};for i=0,n-1 do data[#data+1]=emu.read(a+i,emu.memType.nesPpuDebug)end;return data
end
local function finish(ok,why)
 if done then return end;done=true;pad=0
 print('SMB_NATIVE_RECEIPT '..json({passed=ok,reason=why,ROM_SHA256=pin,controller_only=true,
  script_RAM_writes=false,captures=0,output_files=0,physical_frames=frame,
  lives=lives,stages=stages,game_over_frames=visibleGameOver,
  scope='Natural Mario holds Right without jumping, dies three times and reaches visible Game Over. Exact live names, visible portrait, first render phase and ordinary stage Main returns recorded for all three lives.'}))
 emu.stop(ok and 0 or 1)
end
local function guarded(fn)return function(...)
 if done then return end;local ok,why=pcall(fn,...);if not ok then finish(false,tostring(why))end
end end
local canonical=nil
emu.addMemoryCallback(guarded(function(a,v)
 mask=v
 if life and not life.first_mask and v&24~=0 then life.first_mask={frame=frame,scanline=emu.getState()['ppu.scanline']}end
end),emu.callbackType.write,0x2001)
emu.addMemoryCallback(guarded(function()
 if not entered or bank(0xb3f0)~=3 or r(0x771)~=1 or r(0x73f)~=6 then return end
 assert(not life,'One pending lives display')
 life={entry_frame=frame,lives_counter=r(0x75f),stage_returns=0}
end),emu.callbackType.exec,0xb3f0)
emu.addMemoryCallback(guarded(function()
 if not entered or bank(0x82d9)~=126 then return end
 assert(not main,'Synchronous actual Main')
 local s=emu.getState();local sp=s['cpu.sp']
 local ret=(r(0x100+((sp+1)&255))+256*r(0x100+((sp+2)&255))+1)&65535
 assert(ret==0x82be or ret==0x82d0,'Actual IdleLoop caller')
 main={stop_sp=(sp+2)&255,ret=ret,cycle=s['cpu.cycleCount'],stage=r(0x771)==1 and r(0x773)==3 and r(15)==8}
end),emu.callbackType.exec,0x82d9)
for _,pc in ipairs({0x82be,0x82d0})do
 emu.addMemoryCallback(guarded(function()
  if bank(pc)~=126 or not main then return end
  local s=emu.getState();if pc~=main.ret or s['cpu.sp']~=main.stop_sp then return end
  local observed=main;main=nil
  if not observed.stage then return end
  local stage=stages[#stages]
  if not stage or stage.counter~=r(0x75f)then
   assert(life and life.visible_frame,'Stage follows a visibly published lives screen')
   assert(life.name_matches,'Canonical lives name')
   stage={counter=r(0x75f),entry_frame=frame,Main_returns=0,maximum_Main_cycles=0}
   stages[#stages+1]=stage;lives[#lives+1]=life;life=nil
  end
  stage.Main_returns=stage.Main_returns+1
  stage.maximum_Main_cycles=math.max(stage.maximum_Main_cycles,s['cpu.cycleCount']-observed.cycle)
 end),emu.callbackType.exec,pc)
end
local function frames(n)for _=1,n do coroutine.yield()end end
local function press(b)pad=b;frames(4);pad=0;frames(8)end
local function ready(fn)for _=1,1000 do if fn()then return end;coroutine.yield()end;error('Natural menu timeout')end
local task=coroutine.create(function()
 ready(function()return frame>=70 and r(0x6004)==1 and r(0x775)==0 end)
 press(16);ready(function()return r(0x7307)==2 and r(0x775)==0 end)
 assert(r(0x7309)==0 and r(0x6002)==0,'Natural Mario selection')
 canonical=trim(ppu(0x2328,16));assert(#canonical>0,'Visible menu name')
 entered=true;press(16);pad=1
 assert(r(0x7ffc)==0 and r(0x7ffb)==0 and r(0x7fe1)==0,'No gameplay cheats')
 while true do coroutine.yield()end
end)
emu.addEventCallback(guarded(function()
 emu.setInput({right=pad&1~=0,start=pad&16~=0},0)
end),emu.eventType.inputPolled)
emu.addEventCallback(guarded(function()
 frame=frame+1;assert(frame<4000,'Bounded natural three-death route')
 if life and not life.visible_frame and r(0x73f)==7 and mask&24~=0 and same(ppu(0x214b,5),{32,24,27,21,13})then
  life.visible_frame=frame;life.name=trim(ppu(0x2040,18));life.name_matches=same(life.name,canonical)
  life.visible_sprites=0;for i=0,63 do if emu.read(4*i,emu.memType.nesSpriteRam)<239 then life.visible_sprites=life.visible_sprites+1 end end
  assert(life.visible_sprites>0,'Lives portrait must appear')
 end
 if entered and r(0x771)==3 and mask&24~=0 and same(ppu(0x220b,9),{16,10,22,14,36,24,31,14,27})then
  visibleGameOver=visibleGameOver+1
  if visibleGameOver>=8 then
   assert(#lives==3 and #stages==3,'Three natural lives')
   for i,v in ipairs(lives)do
    assert(v.lives_counter==3-i and v.first_mask,'Expected lives countdown and rendering')
    assert(stages[i].Main_returns>=4,'Four actual stage Main returns per life')
   end
   finish(true,'Three naturally lost Mario lives, published portraits/names and visible Game Over');return
  end
 end
 local ok,why=coroutine.resume(task);assert(ok,why)
end),emu.eventType.endFrame)
'''


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--component',required=True);a=ap.parse_args()
    raw=T.B.ROM.read_bytes();component=importlib.import_module(a.component);image=component.compose(raw)
    assert component.inverse(image)==raw
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    path=Path('build/global-lag-1214/dispatch.json');q=json.loads(path.read_bytes())
    try:
        target.write_bytes(image);script.write_text(controller(image),encoding='utf8')
        result=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),240)
        q.setdefault('lives_respawn_native_1215',{})[T.H(image)]=result;path.write_text(json.dumps(q))
        assert result['passed'],result['receipt']['reason']
        print('NATURAL_MARIO_THREE_LIVES',T.H(image),result['receipt']['physical_frames'],flush=True)
    finally:script.write_bytes(idle);target.write_bytes(raw)


if __name__=='__main__':main()
