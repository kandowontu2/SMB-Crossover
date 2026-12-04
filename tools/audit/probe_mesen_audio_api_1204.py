"""Read current Mesen audio/DMA observation APIs using the existing native queue.

No emulated writes, ROM changes, screenshots, or output files. The existing
controller is restored byte-for-byte. This is API discovery, not music QA.
"""
from hashlib import sha256
from pathlib import Path
import json

import run_stdout_mesen_1110 as Native
from nightly_patch_guard_v1 import check

ROOT = Path(__file__).resolve().parents[2]
ROM = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
SHARED = ROOT / 'build/smb2-flag-native-1113'
PIN = 'b278486be532090feee6920b094e021a90a78b06692aff19e1d443d375f01cd8'
H = lambda raw: sha256(raw).hexdigest()
LUA = r'''
local pin=assert(os.getenv('SMB_STDOUT_ROM_SHA'))
local frame=0
local function json(v)
 if type(v)=='string'then return string.format('%q',v)end
 if type(v)~='table'then return tostring(v)end
 local out={}
 for k,a in pairs(v)do out[#out+1]=json(tostring(k))..':'..json(a)end
 table.sort(out);return '{'..table.concat(out,',')..'}'
end
local function enums(v)
 local out={}
 for k,a in pairs(v or {})do
  if type(a)=='number'or type(a)=='string'then out[k]=a end
 end
 return out
end
emu.addEventCallback(function()
 frame=frame+1;if frame~=10 then return end
 local found={}
 local function walk(v,path,depth)
  if depth>4 then return end
  for k,a in pairs(v)do
   local name=path==''and tostring(k)or path..'.'..tostring(k)
   if type(a)=='table'then walk(a,name,depth+1)
   elseif (name:lower():find('dmc')or name:lower():find('dma'))and
     (type(a)=='number'or type(a)=='boolean'or type(a)=='string')then found[name]=a end
  end
 end
 walk(emu.getState(),'',0)
 print('SMB_NATIVE_RECEIPT '..json({passed=true,ROM_SHA256=pin,
  scope='Read-only Mesen API introspection; no candidate audio or gameplay qualification.',
  frame=frame,callbackType=enums(emu.callbackType),counterType=enums(emu.counterType),
  dmc_dma_state_fields=found,outputs_written=0,captures=0}))
 emu.stop(0)
end,emu.eventType.startFrame)
'''


if __name__ == '__main__':
    target, script = SHARED / 'candidate.nes', SHARED / 'controller.lua'
    raw = ROM.read_bytes()
    assert H(raw) == PIN and target.read_bytes() == raw
    assert set(SHARED.iterdir()) == {target, script}
    guard = check(ROM)
    assert not guard['matching_patch_files']
    previous = script.read_bytes()
    try:
        script.write_bytes(LUA.encode())
        result = Native.run(script, ROM, SHARED / 'capture', PIN, 30, long_no_capture=True)
        assert result['passed'] and not result['images'] and not result['outputs_written']
        print(json.dumps(dict(passed=True,receipt=result['receipt'],
            receipt_SHA256=result['receipt_SHA256'],script_SHA256=result['script_SHA256'],
            emulator_SHA256=result['emulator_SHA256'],source_SHA256=H(Path(__file__).read_bytes()))), flush=True)
    finally:
        script.write_bytes(previous)
        assert ROM.read_bytes() == target.read_bytes() == raw
        assert set(SHARED.iterdir()) == {target, script} and check(ROM) == guard
