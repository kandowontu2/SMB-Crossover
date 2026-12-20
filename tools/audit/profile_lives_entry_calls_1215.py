"""Measure genuine frame and bank calls through ten ordinary gameplay updates."""
import sys
from unittest.mock import patch
import study_lives_confirm_delay_1215 as probe
import compose_gimmick_refill_only_1215 as cache

original=probe.capture.controller

def instrument(*args,**kwargs):
    lua=original(*args,**kwargs)
    start='local stageStart=nil'
    finish='  stageStart=nil'
    assert lua.count(start)==lua.count(finish)==1
    return lua.replace('#qm.stage_Main_costs>=4','#qm.stage_Main_costs>=10').replace(start,start+'''
local calls,distinct,repeatCount,cycles={},0,0,0
-- Count fixed instruction costs, excluding DMA and interrupt time that
-- can fall between two callbacks. Some callers tail-enter at $0161.
local cost={[0x15a]=4,[0x15d]=4,[0x160]=3,[0x161]=2,[0x163]=4,[0x166]=4,
 [0x169]=2,[0x16b]=6,[0x16e]=4,[0x171]=4,[0x172]=4,[0x175]=4,[0x178]=2,[0x17a]=6}
emu.addMemoryCallback(guarded(function(a)
 if not stageStart then return end
 local s=emu.getState()
 if a==0x15a then
  local key=string.format('%02x:%04x',s['cpu.a'],r(0x16c)+256*r(0x16d))
  if not calls[key] then distinct=distinct+1 end
  calls[key]=(calls[key] or 0)+1
  if s['cpu.a']==r(0x145) then repeatCount=repeatCount+1 end
 end
 cycles=cycles+assert(cost[a])
end),emu.callbackType.exec,0x15a,0x17a)
''').replace(finish,'''
  local top,total={},0
  for k,v in pairs(calls) do
   total=total+v
   if v>1 then top[#top+1]=k..'x'..v end
  end
  table.sort(top)
  table.insert(qm.palette_trace,string.format('%d cycles, %d calls (%d unique, %d same bank), %d switch cycles %s',
    qm.stage_Main_costs[#qm.stage_Main_costs],total,distinct,repeatCount,cycles,table.concat(top,' ')))
  calls,distinct,repeatCount,cycles={},0,0,0
''' +finish)

if __name__=='__main__':
    with patch.object(probe.capture,'controller',instrument),patch.object(probe,'TRACE','qm.palette_trace={}'),patch.dict(sys.modules,scheduled=cache.Scheduled):
        probe.run(sys.argv[1:],True,'scheduled')
