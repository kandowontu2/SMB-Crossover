"""Attribute the first four gameplay Main costs to physical code pages."""
import sys
import study_lives_confirm_delay_1215 as probe


def profile(*args, **kwargs):
    lua = original(*args, **kwargs)
    marker = 'local stageStart=nil'
    end = '  stageStart=nil'
    assert lua.count(marker) == lua.count(end) == 1
    return lua.replace(marker, marker + """
local counts,last,prev={},nil,nil
local function charge(now)
 if last then counts[prev]=(counts[prev] or 0)+now-last end
end
emu.addMemoryCallback(guarded(function(a)
 if not stageStart then return end
 local now=emu.getState()['cpu.cycleCount']
 charge(now)
 local p=emu.convertAddress(a)
 prev=p and string.format('%s%d:%02x',p.memType==emu.memType.nesPrgRom and 'P' or 'R',p.address//8192,a//256) or 'unknown'
 last=now
 if DETAIL and p and p.memType==emu.memType.nesWorkRam and p.address//8192==3 and (a//256==0xae or a//256==0xb0) then
  local key=string.format('%04x',a)
  if not DETAIL[key] then
   DETAIL[key]=true
   local line=key
   for i=0,2 do line=line..string.format(' %02x',r(a+i)) end
   table.insert(qm.palette_trace,line)
  end
 end
end),emu.callbackType.exec,0x6000,0xffff)
""").replace(end, """
  charge(emu.getState()['cpu.cycleCount'])
  local rows={}
  for key,v in pairs(counts) do rows[#rows+1]={key,v} end
  table.sort(rows,function(x,y) return x[2]>y[2] end)
  local line=tostring(qm.stage_Main_costs[#qm.stage_Main_costs])
  for i=1,math.min(8,#rows) do line=line..' '..rows[i][1]..'='..rows[i][2] end
  table.insert(qm.palette_trace,line)
  last=nil;counts={}
""" + end)


if __name__ == '__main__':
    original = probe.capture.controller
    probe.capture.controller = profile
    probe.TRACE = 'qm.palette_trace={};local DETAIL=nil'
    if '--detail' in sys.argv:
        sys.argv.remove('--detail')
        probe.TRACE += ';DETAIL={}'
    probe.run(sys.argv[1:], True, 'study_lives_mirror_palette_1215')
