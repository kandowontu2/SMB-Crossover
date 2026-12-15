"""Root-only fresh-title -> documented NES reset -> warm-title observation.

Mesen2 documents emu.reset() in its LuaDocumentation.json; LuaApi::Reset
requires a registered callback and dispatches SystemActionManager::Reset.
NesConsole::Reset calls Reset(true), the NES soft-reset path. Sources:
https://github.com/SourMesen/Mesen2/blob/master/UI/Debugger/Documentation/LuaDocumentation.json
https://github.com/SourMesen/Mesen2/blob/master/Core/Debugger/LuaApi.cpp
https://github.com/SourMesen/Mesen2/blob/master/Core/NES/NesConsole.cpp

--check is source-only. Root owns --run, the single Mesen queue and twoPNG
allowance. No emulatedRAM/PPU/state writes; only normal reset/setInput APIs.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import profile_boot_native_1214 as Boot
import visible_boot_splash_native_1214 as Splash

H=lambda b:sha256(b).hexdigest()

def controller(image):
    template=Boot.controller(image);prefix=template[:template.index('local frame,done,mask=')]
    donor=Path('tools/playthroughs/ff_full_stage_stdout_1110_v5.lua').read_text();at=donor.index("local alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    base64=donor[at:donor.index("guarded('setup'",at)]
    text=prefix+base64+r'''
assert(type(emu.reset)=='function'and emu.eventType.reset~=nil,'Documented reset API/event required')
local frame,done,mask,phase=0,false,0,'cold'
local result={cold={A62_entries=0,D900_entries=0,first_visible=-1,first_title_flag=-1},
 warm={A62_entries=0,D900_entries=0,first_visible=-1,first_title_flag=-1},reset_events=0,captures=0}
local function r(a)return emu.read(a,emu.memType.nesDebug)end
local function current()return phase=='cold'and result.cold or result.warm end
local function elapsed()return phase=='warm'and frame-result.reset_event_frame or frame end
local function cookie()
 local out={};for i=0,3 do out[#out+1]=emu.read(4*8192+0x1ff0+i,emu.memType.nesWorkRam)end
 return out
end
local function hashes()
 local out={}
 for bank=4,7 do
  local h=2166136261
  for i=0,8191 do h=((h~emu.read(bank*8192+i,emu.memType.nesWorkRam))*16777619)&0xffffffff end
  out[#out+1]=h
 end
 return out
end
local function finish(ok,why)
 if done then return end;done=true
 result.physical_frames=frame
 print('SMB_NATIVE_RECEIPT '..json({passed=ok,reason=tostring(why),ROM_SHA256=pin,
  script_RAM_writes=false,script_console_reset=true,output_files=0,warmreset=result}))
 emu.stop(ok and 0 or 1)
end
local function guarded(fn)return function(...)
 if done then return end;local ok,why=pcall(fn,...);if not ok then finish(false,tostring(why))end
end end
local function shot()
 result.captures=result.captures+1;assert(result.captures<=2,'TwoPNGcap')
 print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))
end
emu.addMemoryCallback(guarded(function(a,v)
 mask=v
 if phase~='await-reset'and v&24~=0 and current().first_visible<0 then current().first_visible=elapsed()end
end),emu.callbackType.write,0x2001)
emu.addMemoryCallback(guarded(function(pc)
 if phase=='await-reset'then return end
 local p=emu.convertAddress(pc)
 if p and p.memType==emu.memType.nesPrgRom and p.address//8192==62 then
  local q=current();q.A62_entries=q.A62_entries+1;q.cookie_at_A62=cookie()
 end
end),emu.callbackType.exec,0xa154)
emu.addMemoryCallback(guarded(function(pc)
 if phase=='await-reset'then return end
 local p=emu.convertAddress(pc)
 if p and p.memType==emu.memType.nesWorkRam and p.address//8192==4 then current().D900_entries=current().D900_entries+1 end
end),emu.callbackType.exec,0xd900)
emu.addEventCallback(guarded(function()
 result.reset_events=result.reset_events+1
 if phase=='await-reset'then
  phase='warm';result.reset_event_frame=frame;mask=0
 end
end),emu.eventType.reset)
emu.addEventCallback(guarded(function()emu.setInput({},0)end),emu.eventType.inputPolled)
emu.addEventCallback(guarded(function()
 frame=frame+1;assert(frame<1200,'Boundedcoldpluswarmreset')
 if phase=='await-reset'then return end
 local q=current();local elapsedFrame=elapsed()
 if mask&24==0 then q.blank_frames=(q.blank_frames or 0)+1 end
 if q.A62_entries>0 and mask&24~=0 and r(0x6004)==1 and r(0x775)==0 and q.first_title_flag<0 then q.first_title_flag=elapsedFrame end
 if q.first_title_flag>=0 and elapsedFrame>=q.first_title_flag+8 and mask&24~=0 then
  q.settled_title=elapsedFrame;q.cookie=cookie();q.RAM4_7_hashes=hashes();shot()
  assert(q.cookie[1]==0x53 and q.cookie[2]==0x59 and q.cookie[3]==11 and q.cookie[4]==3,'Fullactualcachecookie')
  if phase=='cold'then
   assert(q.D900_entries==1,'Actualfreshfullcoldconstructor')
   assert(r(0x7c4)==0xa5,'ActualwarmbootmarkerbeforeReset')
   phase='await-reset';result.reset_request_frame=frame
   emu.reset() -- documented console reset from this registered callback
  else
   assert(result.reset_events>=1,'Actualreseteventobserved')
   assert(q.A62_entries==1 and q.D900_entries==0,'Warmcache skipsfullcoldkernel')
   for i=1,4 do assert(q.RAM4_7_hashes[i]==result.cold.RAM4_7_hashes[i],'Physicalmusicbankretained '..(i+3))end
   assert(q.settled_title<180,'Boundedwarmtitle')
   finish(true,'Freshsettledtitle, documentedNESsoftreset, warmcache and settledtitle; twoPNGsonly')
  end
 end
end),emu.eventType.endFrame)
'''
    Boot.T.Q.R.PREV.LuaRuntime().compile(text)if hasattr(Boot.T.Q.R.PREV,'LuaRuntime')else Boot.T.Q.R.PREV.Previous.LuaRuntime().compile(text)
    return text

def check(output):
    raw=Boot.T.B.ROM.read_bytes();image=Splash.compose(raw);assert Splash.inverse(image)==raw
    text=controller(image);path=output/'receipt.json';q=json.loads(path.read_bytes())
    q['Visible_splash_warmreset_recipe_1214']=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,
        candidate_SHA256=H(image),Lua_bytes=len(text),Lua_SHA256=H(text.encode()),source_SHA256=H(Path(__file__).read_bytes()),
        reset_API_documented=True,reset_called_only_from_registered_callback=True,emulated_RAM_writes=False,max_PNG=2,native_pending=True)
    path.write_text(json.dumps(q,separators=(',',':'))+'\n');print('WARMRESET_RECIPE',H(image),len(text),flush=True)

def run():
    # Root-only queue ownership, deliberately separatefrom source --check.
    T=Boot.T;raw=T.B.ROM.read_bytes();image=Splash.compose(raw)
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        target.write_bytes(image);script.write_text(controller(image),encoding='utf8')
        response=T.B.Native.run(script,target,T.B.SHARED/'capture',H(image),180)
        path=Path('build/global-lag-1214/dispatch.json');q=json.loads(path.read_bytes())
        q.setdefault('native_visible_splash_warmreset',{})[H(image)]=response;path.write_text(json.dumps(q))
        assert response['passed']and len(response['images'])==2,response['receipt']['reason']
        print(json.dumps(response['receipt']['warmreset'],separators=(',',':')),flush=True)
    finally:script.write_bytes(idle);target.write_bytes(raw)

if __name__=='__main__':
    ap=argparse.ArgumentParser();g=ap.add_mutually_exclusive_group(required=True);g.add_argument('--check',action='store_true');g.add_argument('--run',action='store_true');ap.add_argument('--output',type=Path);a=ap.parse_args()
    if a.check:assert a.output;check(a.output)
    else:run()
