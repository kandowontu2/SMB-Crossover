"""Trace Sunny's real APU writer PCs under controller-only Mesen execution.

Root-owned queue job. Installs only the exact user-supplied Sunny ROM in the
existing shared candidate slot, sends three legal Start pulses, and aggregates
CPU writer PCs/banks/stack return pairs in memory. The shared candidate and
Lua controller are restored in finally; Mesen is never launched by this file
unless root explicitly runs it through the existing bounded queue workflow.
"""
from hashlib import sha256
import json
from pathlib import Path

import run_tmnt_baseline_1212 as Baseline

B = Baseline.B
ROOT = B.ROOT
ROM = Path(r'C:\Users\kando\Downloads\sunny_rc_1_0_2026_04_26.nes')
PIN = 'b9487289afa9a2f2023886f1e5ffb9b5a32d4fe786eeca3b77350c87ac3622d2'
OUT = ROOT / 'build/sunny-music-source-1212/receipt.json'
SHARED = B.SHARED
MAX_FRAMES = 360
MAX_SITES = 150

LUA = r'''-- Exact-SHA Sunny audio writer discovery; controller input and reads only.
local EXPECTED='@@PIN@@'
local MAX_FRAMES=360
local MAX_SITES=150
local frame=0
local totalWrites=0
local addressWrites={}
local bankWrites={}
local sites={}
local siteCount=0
local overflowed=false

local function hex(v)return string.format('%04x',v&0xffff)end
local function json(v)
 if type(v)=='table'then
  local q={}
  if #v>0 then for _,x in ipairs(v)do q[#q+1]=json(x)end;return '['..table.concat(q,',')..']'end
  for k,x in pairs(v)do q[#q+1]=string.format('%q',tostring(k))..':'..json(x)end
  table.sort(q);return '{'..table.concat(q,',')..'}'
 elseif type(v)=='string'then return string.format('%q',v)
 elseif type(v)=='boolean'or type(v)=='number'then return tostring(v)
 else return 'null'end
end
local function read(a)return emu.read(a,emu.memType.nesDebug)end
local function physical(pc)
 local q=emu.convertAddress(pc)
 if not q then return -1,tostring(nil)end
 if q.memType==emu.memType.nesPrgRom then return q.address//8192,'PRG'end
 return -1,tostring(q.memType)
end
local function stackCaller(s)
 local sp=s['cpu.sp']
 local lo=read(0x100+((sp+1)&0xff))
 local hi=read(0x100+((sp+2)&0xff))
 local pc=((hi*256+lo+1)&0xffff)
 local bank,kind=physical(pc)
 return pc,bank,kind,lo,hi
end
local function audioWrite(address,value)
 if frame==0 or frame>MAX_FRAMES then return end
 totalWrites=totalWrites+1
 addressWrites[address]=(addressWrites[address]or 0)+1
 local s=emu.getState()
 local pc=s['cpu.pc']
 local bank,kind=physical(pc)
 local caller,callerBank,callerKind,lo,hi=stackCaller(s)
 local key=table.concat({bank,pc},':')
 local row=sites[key]
 if not row then
  if siteCount>=MAX_SITES then
   overflowed=true
   return
  end
  row={bank=bank,bank_kind=kind,pc=pc,pc_hex=hex(pc),
       caller_return_pc=caller,caller_return_hex=hex(caller),caller_bank=callerBank,
       caller_kind=callerKind,caller_stack_bytes={lo,hi},address=address,
       first_frame=frame,last_frame=frame,count=0,registers={}}
  sites[key]=row
  siteCount=siteCount+1
 end
 row.count=row.count+1
 row.registers[address]=(row.registers[address]or 0)+1
 row.last_frame=frame
 bankWrites[bank]=(bankWrites[bank]or 0)+1
end

for a=0x4000,0x4017 do
 emu.addMemoryCallback(audioWrite,emu.callbackType.write,a)
end
emu.addEventCallback(function()
 local pulse=(frame>=70 and frame<76)or(frame>=120 and frame<126)or(frame>=180 and frame<186)
 emu.setInput({start=pulse},0)
end,emu.eventType.inputPolled)
local function report(ok,reason)
 local rows={};for _,row in pairs(sites)do rows[#rows+1]=row end
 table.sort(rows,function(a,b)
  if a.bank~=b.bank then return a.bank<b.bank end
  if a.pc~=b.pc then return a.pc<b.pc end
  if a.address~=b.address then return a.address<b.address end
  return a.caller_return_pc<b.caller_return_pc
 end)
 print('\nSMB_NATIVE_RECEIPT '..json({passed=ok,reason=reason,ROM_SHA256=EXPECTED,
  controller_only=true,runtime_state_writes=0,captures=0,physical_frames=frame,
  start_pulses={{70,75},{120,125},{180,185}},
  total_APU_writes=totalWrites,writes_by_register=addressWrites,writes_by_physical_bank=bankWrites,
  distinct_writer_sites=#rows,site_limit=MAX_SITES,sites=rows,
  overflowed=overflowed,scope='Exact supplied Sunny ROM; first 360 frames with three controller Start pulses. APU $4000-$4017 CPU write callbacks aggregate writer PC, converted physical PRG bank, registers, and a representative top-of-stack return pair; no stage or track-mapping claim.'}))
 emu.stop(ok and 0 or 1)
end
emu.addEventCallback(function()
 frame=frame+1
 if frame>=MAX_FRAMES then report(true,nil);return end
end,emu.eventType.endFrame)
'''


def digest(data):
    return sha256(data).hexdigest()


def main():
    raw = ROM.read_bytes()
    assert digest(raw) == PIN, 'Sunny source ROM SHA mismatch'
    target, script = SHARED / 'candidate.nes', SHARED / 'controller.lua'
    assert set(SHARED.iterdir()) == {target, script}, 'Shared Mesen slot has unexpected files'
    installed = B.ROM.read_bytes()
    staged = target.read_bytes()
    assert staged == installed, 'Shared candidate must begin as exact Downloads bytes'
    original_script = script.read_bytes()
    guard = B.check(B.ROM)
    assert not guard['matching_patch_files'], 'Current Downloads patch guard is not clear'
    bindings = {Path(path).name: digest(Path(path).read_bytes()) for path in
                (__file__, Baseline.__file__, B.Native.__file__)}
    data = dict(passed=False, ROM_SHA256=PIN, controller_only=True,
                source='Downloads/sunny_rc_1_0_2026_04_26.nes',
                physical_frames_requested=MAX_FRAMES, distinct_site_cap=MAX_SITES,
                captures=0, bindings=bindings)

    def save():
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(data, separators=(',', ':')) + '\n', encoding='utf-8')

    try:
        target.write_bytes(raw)
        script.write_text(LUA.replace('@@PIN@@', PIN), encoding='utf-8', newline='\n')
        result = B.Native.run(script, target, SHARED / 'capture', PIN, 120,
                              long_no_capture=True)
        observation = result.pop('receipt')
        data.update(result=result, observation=observation)
        assert result['passed'] and not result['images'] and not result['outputs_written']
        data['passed'] = True
        print('SUNNY_MUSIC_TRACE ' + json.dumps({
            'frames': observation['physical_frames'],
            'apu_writes': observation['total_APU_writes'],
            'writer_sites': observation['distinct_writer_sites'],
            'banks': sorted(map(int, observation['writes_by_physical_bank'].keys())),
        }, separators=(',', ':')), flush=True)
    except BaseException as error:
        data['failure'] = repr(error)[:800]
        raise
    finally:
        script.write_bytes(original_script)
        target.write_bytes(installed)
        data['restoration'] = dict(candidate_SHA256=digest(target.read_bytes()),
                                   restored_downloads_SHA256=digest(installed),
                                   original_shared_script_SHA256=digest(original_script),
                                   Downloads_SHA256=digest(B.ROM.read_bytes()),
                                   downloads_unchanged=B.ROM.read_bytes() == installed,
                                   patch_guard_unchanged=B.check(B.ROM) == guard)
        assert target.read_bytes() == installed and script.read_bytes() == original_script
        assert B.ROM.read_bytes() == installed and B.check(B.ROM) == guard
        assert set(SHARED.iterdir()) == {target, script}
        save()


if __name__ == '__main__':
    main()
