"""Root-only native observer adapter: actual idle OAM changes, then lives/stage.

It reuses the two existing screenshots, produces no capture forest, writes no
emulated RAM, and leaves the shared Mesen queue to root. Import controller as
a replacement for capture_lives_native_1214.controller in root's runner.
"""
import capture_lives_native_1214 as Native

BASE=Native.controller


def controller(raw,row,diagnostic=False,transition=False,settled=False):
    text=BASE(raw,row,diagnostic,transition,settled)
    marker=' qm.menu_name_tiles={}\n'
    assert text.count(marker)==1
    observer='''
 local function walkHash()
  local h=2166136261
  for slot=0,63 do
   local y=emu.read(slot*4,emu.memType.nesSpriteRam)
   if y<239 then
    for j=0,3 do h=((h~emu.read(slot*4+j,emu.memType.nesSpriteRam))*16777619)&0xffffffff end
   end
  end
  return h
 end
 local function backgroundHash()
  local h=2166136261
  for at=0x2000,0x23ff do h=((h~emu.read(at,emu.memType.nesPpuDebug))*16777619)&0xffffffff end
  return h
 end
 frames(8)
 qm.menu_walk={idle_frames=48,OAM_samples={},background_samples={},FrameCounter_samples={}}
 local unique,backgrounds={},{}
 for i=1,48 do
  frames(1)
  local o,b=walkHash(),backgroundHash()
  unique[tostring(o)]=true;backgrounds[tostring(b)]=true
  qm.menu_walk.OAM_samples[#qm.menu_walk.OAM_samples+1]=o
  qm.menu_walk.background_samples[#qm.menu_walk.background_samples+1]=b
  qm.menu_walk.FrameCounter_samples[#qm.menu_walk.FrameCounter_samples+1]=r(0x0e)
 end
 qm.menu_walk.distinct_visible_OAM=0;for _ in pairs(unique)do qm.menu_walk.distinct_visible_OAM=qm.menu_walk.distinct_visible_OAM+1 end
 qm.menu_walk.distinct_background_nametables=0;for _ in pairs(backgrounds)do qm.menu_walk.distinct_background_nametables=qm.menu_walk.distinct_background_nametables+1 end
 assert(qm.menu_walk.distinct_background_nametables==1,'Static menu background changed during idle walk')
'''
    return text.replace(marker,observer+marker,1)
