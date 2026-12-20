"""Installed controller-only cache events across three Contra Force lives."""
import sys
import runpy
from unittest.mock import patch
import study_lives_map_init_1215 as audit
from qualify_cf_history_cursor_1215 import adapt

HOOK = '''
local cfCache={cold=0,retire=0,events={}}
qm.cf_cache=cfCache
local function cfEvent(kind,value)
 qm.cf_cache=cfCache
 if #cfCache.events<32 then
  table.insert(cfCache.events,{kind=kind,value=value,frame=frame,lives=r(0x75f),pc=emu.getState()['cpu.pc']})
 end
end
emu.addMemoryCallback(guarded(function(a)
 if r(0x6002)~=31 then return end
 local p=emu.convertAddress(a)
 if p and p.memType==emu.memType.nesWorkRam and p.address==2*8192 then
  cfCache.cold=cfCache.cold+1
  cfEvent('cold',cfCache.cold)
 end
end),emu.callbackType.exec,0xa000)
emu.addMemoryCallback(guarded(function(a)
 if r(0x6002)~=31 then return end
 local p=emu.convertAddress(a)
 if p and p.memType==emu.memType.nesPrgRom and p.address==69*8192+0x1fbd then
  cfCache.retire=cfCache.retire+1
  cfEvent('retire',cfCache.retire)
 end
end),emu.callbackType.exec,0xbfbd)
emu.addMemoryCallback(guarded(function(a,value)
 if r(0x6002)~=31 then return end
 local p=emu.convertAddress(a)
 if p and p.memType==emu.memType.nesWorkRam and p.address==2*8192+0x1fe0 then
  cfEvent('header',value)
 end
end),emu.callbackType.write,0x6000,0xffff)
'''


if __name__ == '__main__':
    run = adapt(audit, audit.run, [
        (r"mark+'\n'+HOOK", r"mark+'\n'+audit.HOOK"),
        ("group[name]=dict(maps=maps,phases=q['controller_frame_phases'],script=result['script_SHA256'])",
         "group[name]=dict(maps=maps,phases=q['controller_frame_phases'],script=result['script_SHA256'],cf_cache=q['cf_cache'])")])
    run.__globals__['audit'] = audit
    with (patch.object(audit, 'HOOK', audit.HOOK+HOOK), patch.object(audit, 'run', run),
          patch.object(sys, 'argv', [__file__, '--installed-control', 'BURNS'])):
        runpy.run_module('study_lives_phase_cost_1215', run_name='__main__')
