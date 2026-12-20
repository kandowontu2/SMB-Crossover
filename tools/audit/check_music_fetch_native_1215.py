"""Record actual blanking and interrupt state around the generic music load."""
import sys
from unittest.mock import patch
import capture_lives_native_1214 as lives

WATCH = '''
local ctrl,mask,active=nil,nil,nil
local loads={}
emu.addMemoryCallback(guarded(function(a,v)
 if a==0x2000 then ctrl=v else mask=v end
 if active then assert(ctrl<128 and mask&24==0,'Rendering enabled during fetch')end
end),emu.callbackType.write,0x2000,0x2001)
for _,pc in ipairs({0xa42c,0xda85,0xa42f})do
 emu.addMemoryCallback(guarded(function(a)
  local p=emu.convertAddress(a)
  if a==0xda85 then
   if not active or p.memType~=emu.memType.nesWorkRam or p.address//8192~=4 then return end
   active.calls=active.calls+1
   if emu.getState()['cpu.ps']&4==0 then active.irqOpen=active.irqOpen+1 end
   return
  end
  if not p or p.memType~=emu.memType.nesPrgRom or p.address//8192~=14 then return end
  local s=emu.getState()
  if a==0xa42c then
   assert(not active and ctrl<128 and mask&24==0)
   active={tag=s['cpu.a'],calls=0,irqOpen=0,start=s['cpu.cycleCount'],control=ctrl,mask=mask}
  else
   active.duration=s['cpu.cycleCount']-active.start
   table.insert(loads,active)
   active=nil
  end
 end),emu.callbackType.exec,pc)
end
'''
original=lives.controller


def controller(*args):
    lua=original(*args)
    anchor='local controllerRead=false'
    assert lua.count(anchor)==1
    return lua.replace(anchor,anchor+WATCH+'qm.musicLoads=loads\n')


if __name__=='__main__':
    with patch.object(lives,'controller',controller):
        lives.main(['--canonical','--transition','--settled','--foot',*sys.argv[1:]])
