"""Bounded cold-reset/title timing; aggregate samples only, no frame dumps."""
import json
import importlib
import sys
from pathlib import Path
import trace_gb_audio_1214 as T


def controller(raw):
    template=T.Q.controller(raw,T.Q.R.PREV.roster(raw)['MARIO'],0x25)
    begin=template.index('local function json(v)')
    end=template.index('local audio=',begin)
    codec=template[begin:end]
    return "local pin='"+T.H(raw)+"';assert(os.getenv('SMB_STDOUT_ROM_SHA')==pin)\n"+codec+'''
local frame,done,mask=0,false,0
local result={points={},sampled_regions={},first_visible=-1,first_title_flag=-1}
local function r(a)return emu.read(a,emu.memType.nesDebug)end
local function finish(ok,why)
 if done then return end;done=true
 result.physical_frames=frame
 print('SMB_NATIVE_RECEIPT '..json({passed=ok,reason=why,ROM_SHA256=pin,
 controller_only=true,script_RAM_writes=false,output_files=0,boot=result}))
 emu.stop(ok and 0 or 1)
end
local function guarded(fn)return function(...)
 if done then return end;local ok,why=pcall(fn,...);if not ok then finish(false,tostring(why))end
end end
emu.addMemoryCallback(guarded(function(a,v)
 mask=v
 if v&24~=0 and result.first_visible<0 then result.first_visible=frame end
end),emu.callbackType.write,0x2001)
for _,pc in ipairs({0xd900,0xa154,0xa0d3,0xc43d,0xcd17})do
 emu.addMemoryCallback(guarded(function(a)
  local p=emu.convertAddress(a);if not p then return end
  local key=tostring(p.memType)..':'..tostring(p.address)..':'..string.format('%04X',a)
  local q=result.points[key]
  if not q then q={first_frame=frame,first_cycle=emu.getState()['cpu.cycleCount'],calls=0};result.points[key]=q end
  q.calls=q.calls+1;q.last_frame=frame
 end),emu.callbackType.exec,pc)
end
emu.addEventCallback(guarded(function()
 emu.setInput({},0)
end),emu.eventType.inputPolled)
emu.addEventCallback(guarded(function()
 frame=frame+1
 local s=emu.getState();local pc=s['cpu.pc'];local p=emu.convertAddress(pc)
 local key=p and(tostring(p.memType)..':'..tostring(p.address//32))or string.format('%04X',pc)
 result.sampled_regions[key]=(result.sampled_regions[key]or 0)+1
 if r(0x6004)==1 and r(0x775)==0 and result.first_title_flag<0 then result.first_title_flag=frame end
 if result.first_title_flag>=0 and mask&24~=0 then
  result.title_ready=frame;result.title_cycle=s['cpu.cycleCount'];finish(true,'Cold title visible');return
 end
 assert(frame<900,'Cold boot frame bound')
end),emu.eventType.endFrame)
'''


def main(module_name=None,installed=False):
    raw=T.B.ROM.read_bytes();image=raw
    if module_name:
        layer=importlib.import_module(module_name)
        image=layer.compose(raw)
        assert layer.inverse(image)==raw
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        target.write_bytes(image)
        receipt=T.native(script,T.B.ROM if installed else target,image,controller(image))
        path=Path('build/global-lag-1214/dispatch.json');q=json.loads(path.read_bytes())
        q.setdefault('native_boot_profile',{})[T.H(image)]=receipt
        if installed:q['native_boot_Downloads_verified']=dict(image=T.H(image),receipt=receipt)
        path.write_text(json.dumps(q))
        print(json.dumps(receipt),flush=True)
    finally:
        script.write_bytes(idle);target.write_bytes(raw)


if __name__=='__main__':
    args=[a for a in sys.argv[1:]if a!='--downloads']
    main(args[0]if args else None,'--downloads'in sys.argv)
