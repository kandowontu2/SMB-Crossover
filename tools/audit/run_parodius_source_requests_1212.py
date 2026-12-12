"""Original Parodius controller-only source request census; no media."""
from unittest.mock import patch
import json
import run_sunny_music_source_1212 as Runner
import mike_parodius_rom_probe as Source

LUA=r'''
local frame=0
local finished=false
local rows={}
local function r(a)return emu.read(a,emu.memType.nesDebug)end
local function json(x)
 if type(x)=='table'then
  local a={}
  if #x>0 then for _,v in ipairs(x)do a[#a+1]=json(v)end;return '['..table.concat(a,',')..']'end
  for k,v in pairs(x)do a[#a+1]=string.format('%q',tostring(k))..':'..json(v)end
  table.sort(a);return '{'..table.concat(a,',')..'}'
 elseif type(x)=='string'then return string.format('%q',x)
 elseif type(x)=='boolean'or type(x)=='number'then return tostring(x)
 else return 'null'end
end
emu.addMemoryCallback(function()
 local p=emu.convertAddress(0xc58d)
 if not p or p.memType~=emu.memType.nesPrgRom or p.address//8192~=14 then return end
 local s=emu.getState();local sp=s['cpu.sp']
 local ret=r(0x100+((sp+1)&255))+256*r(0x100+((sp+2)&255))+1
 local caller=r(0x100+((sp+3)&255))+256*r(0x100+((sp+4)&255))+1
 assert(#rows<256,'Request census bound')
 rows[#rows+1]={frame=frame,request=s['cpu.a'],return_pc=ret,caller_pc=caller,stage=r(0x81),hero=r(0x8f),
  mode=r(0x21),submode=r(0x22),state80=r(0x80)}
end,emu.callbackType.exec,0xc58d)
emu.addEventCallback(function()
 local start=(frame>=90 and frame<96)or(frame>=300 and frame<306)or(frame>=450 and frame<456)or(frame>=600 and frame<606)
 local a=(frame>=360 and frame<366)or(frame>=520 and frame<526)or(frame>=700 and frame<1420 and frame%120<6)
 emu.setInput({start=start,a=a},0)
end,emu.eventType.inputPolled)
emu.addEventCallback(function()
 if finished then return end
 frame=frame+1
 if frame>=8000 then
  finished=true
  print('\nSMB_NATIVE_RECEIPT '..json({passed=true,ROM_SHA256='@@PIN@@',requests=rows,
   physical_frames=frame,script_RAM_writes=0,captures=0,controller_only=true}))
  emu.stop(0)
 end
end,emu.eventType.endFrame)
'''


def main():
    b=Runner.B;source=Source.SOURCE.read_bytes();assert Runner.digest(source)==Source.EXPECTED
    out=Runner.ROOT/'build/parodius-source-requests-1212/receipt.json'
    target,script=b.SHARED/'candidate.nes',b.SHARED/'controller.lua'
    raw=b.ROM.read_bytes();idle=script.read_bytes();guard=b.check(b.ROM)
    assert target.read_bytes()==raw and set(b.SHARED.iterdir())=={target,script}
    q=dict(passed=False,source_ROM_SHA256=Source.EXPECTED,captures=0)
    try:
        target.write_bytes(source);script.write_text(LUA.replace('@@PIN@@',Source.EXPECTED),encoding='utf8')
        result=b.Native.run(script,target,b.SHARED/'capture',Source.EXPECTED,120,long_no_capture=True)
        obs=result.pop('receipt');q.update(result=result,observation=obs)
        assert result['passed']and not result['images']and not result['outputs_written']
        q['passed']=True;print('Original Parodius requests',obs['requests'],flush=True)
    except BaseException as e:q['failure']=repr(e)[:600];raise
    finally:
        target.write_bytes(raw);script.write_bytes(idle)
        assert b.ROM.read_bytes()==target.read_bytes()==raw and script.read_bytes()==idle and b.check(b.ROM)==guard
        q['queue_restored']=True;out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
