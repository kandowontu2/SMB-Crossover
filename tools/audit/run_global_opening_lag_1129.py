"""Measure shared frame pacing with the current ROM's real main-loop callers."""
from unittest.mock import patch
import sys

import run_roster_empty_cadence_current_1123 as Cadence


def dispatch_controller(raw,row, *, costs=False):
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
    if costs:
        # Public dispatchers can preload NextBank and enter at Common+3.
        # Observe that shared entry to include those calls once, together
        # with ordinary calls that fall through after writing NextBank.
        text = text.replace(
            "local dest=emu.getState()['cpu.a']", "local dest=r(0x162)", 1)
        text = text.replace(
            'emu.callbackType.exec,0x15a)', 'emu.callbackType.exec,0x15d)', 1)
        text = text.replace(
            'local dispatch={calls=0,same_bank=0,targets={}}',
            'local dispatch={calls=0,same_bank=0,targets={},costs={}}\n'
            'local spans,returnHooks={},{}', 1)
        text = text.replace(
            'return {calls=dispatch.calls,same_bank=dispatch.same_bank,top_targets=ordered}',
            """assert(#spans==0,'All observed far calls returned')
 local timed={}
 for target,row in pairs(dispatch.costs)do
  timed[#timed+1]={target=target,calls=row.calls,cycles=row.cycles,maximum=row.maximum}
 end
 table.sort(timed,function(a,b)return a.cycles>b.cycles end)
 while #timed>20 do table.remove(timed)end
 return {entry=0x15d,calls=dispatch.calls,same_bank=dispatch.same_bank,
  top_targets=ordered,inclusive_costs=timed}""", 1)
        text = text.replace(
            'dispatch.targets[key]=(dispatch.targets[key]or 0)+1',
            """dispatch.targets[key]=(dispatch.targets[key]or 0)+1
 local s=emu.getState();local sp=s['cpu.sp']
 local ret=(r(0x100+((sp+1)&255))+256*r(0x100+((sp+2)&255))+1)&65535
 local q=assert(emu.convertAddress(ret),'Mapped far-call return')
 local site=string.format('%s:%X:%04X',q.memType,q.address,ret)
 local name=key..' from '..site
 spans[#spans+1]={ret=ret,sp=(sp+2)&255,kind=q.memType,address=q.address,
  begin=s['cpu.cycleCount'],name=name}
 if not returnHooks[ret]then
  returnHooks[ret]=true
  emu.addMemoryCallback(guarded(function()
   local top=spans[#spans]
   if not top or top.ret~=ret then return end
   local c=emu.getState();if c['cpu.sp']~=top.sp then return end
   local mapped=emu.convertAddress(ret)
   assert(mapped and mapped.memType==top.kind and mapped.address==top.address,
    'Far-call return mapping')
   local elapsed=c['cpu.cycleCount']-top.begin
   local row=dispatch.costs[top.name]or{calls=0,cycles=0,maximum=0}
   row.calls=row.calls+1;row.cycles=row.cycles+elapsed
   row.maximum=math.max(row.maximum,elapsed);dispatch.costs[top.name]=row
   spans[#spans]=nil
  end),emu.callbackType.exec,ret)
 end""", 1)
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
    assert raw[8208:8241] == bytes.fromhex(
        '8d6201ad450148a9428d45018d1551a94220defa'
        '8d7901688d45018d1551a94260')
    assert code(0x82D9, 5) == bytes.fromhex('a9 ff 8d 39 01')
    assert code(0x82BE, 4) == bytes.fromhex('68 cd 3a 01')
    assert code(0x82D0, 6) == bytes.fromhex('68 a9 00 8d 3b 01')
    return raw


if __name__ == '__main__':
    profile='--dispatch' in sys.argv
    costs='--costs' in sys.argv
    if costs:
        sys.argv.remove('--costs')
        profile=True
    if '--dispatch' in sys.argv:
        sys.argv.remove('--dispatch')
    with patch.multiple(Cadence.Previous, cadence_reference=current_observer_image,
                        controller=(lambda raw,row: dispatch_controller(raw,row,costs=costs))
                        if profile else Cadence.controller):
        Cadence.Previous.main()
