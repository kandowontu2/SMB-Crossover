"""Measure shared frame pacing with the current ROM's real main-loop callers."""
from unittest.mock import patch
import sys

import run_roster_empty_cadence_current_1123 as Cadence


def dispatch_controller(raw,row):
    text = Cadence.controller(raw,row)
    text = text.replace('local function finish(ok,why)', """
local dispatch={calls=0,same_bank=0,targets={}}
local function dispatchReport()
 local ordered={}
 for target,hits in pairs(dispatch.targets)do ordered[#ordered+1]={target=target,hits=hits}end
 table.sort(ordered,function(a,b)return a.hits>b.hits or (a.hits==b.hits and a.target<b.target)end)
 while #ordered>16 do table.remove(ordered) end
 return {calls=dispatch.calls,same_bank=dispatch.same_bank,top_targets=ordered}
end
local function finish(ok,why)""",1)
    marker='local function frames(n)'
    assert text.count(marker)==1
    text=text.replace(marker,"""
emu.addMemoryCallback(guarded(function()
 if not started or not live or not live.observe or done then return end
 local dest=emu.getState()['cpu.a']
 local target=r(0x16c)+256*r(0x16d)
 dispatch.calls=dispatch.calls+1
 if dest==r(0x145) then dispatch.same_bank=dispatch.same_bank+1 end
 local key=string.format('%02X:%04X',dest,target)
 dispatch.targets[key]=(dispatch.targets[key]or 0)+1
end),emu.callbackType.exec,0x15a)
"""+marker,1)
    text=text.replace('inclusive_Main_costs=costs,','shared_dispatch=dispatchReport(),inclusive_Main_costs=costs,',1)
    Cadence.Previous.LuaRuntime().compile(text)
    return text


def current_observer_image(raw):
    # Bank 126 contains both calls in IdleLoop. Verify the JSRs themselves
    # and their return sites. The Lua observer also checks mapping and the
    # actual stacked return address on every observed invocation.
    start = 16 + 126 * 8192
    def code(pc, length):
        offset = start + (pc & 8191)
        return raw[offset:offset + length]
    for ret in (0x82BE, 0x82D0):
        assert code(ret - 3, 3) == bytes.fromhex('20 d9 82')
    assert code(0x82D9, 5) == bytes.fromhex('a9 ff 8d 39 01')
    assert code(0x82BE, 4) == bytes.fromhex('68 cd 3a 01')
    assert code(0x82D0, 6) == bytes.fromhex('68 a9 00 8d 3b 01')
    return raw


if __name__ == '__main__':
    profile='--dispatch' in sys.argv
    if profile:
        sys.argv.remove('--dispatch')
    with patch.multiple(Cadence.Previous, cadence_reference=current_observer_image,
                        controller=dispatch_controller if profile else Cadence.controller):
        Cadence.Previous.main()
