"""Read-only late-lives/area-setup CPU profile through real controller starts.

One aggregate receipt per actor, no screenshots or instruction/state dumps.
"""
import argparse
import json
from pathlib import Path

import capture_lives_native_1214 as Lives

T, Menu = Lives.T, Lives.Menu
ROOT = Path(__file__).resolve().parents[2]


def controller(raw, row):
    text = Lives.controller(raw, row, transition=True, settled=True)
    assert text.count("print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))") == 2
    text = text.replace("print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))", '-- profile has no images')
    bundle = Menu.E.W.Symbols.bundle()
    entries = []
    for name in ('SecondaryGameSetup', 'GetAreaMusic', 'AreaParserTaskControl', 'GetPlayerColors'):
        symbol = bundle['syms'][name]; segment = bundle['segs'][symbol['seg']]
        pc = int(symbol['val'], 0)
        at = int(segment['ooffs']) + pc - int(segment['start'], 0)
        entries.append(dict(name=name, pc=pc, bank=(at - 16) // 8192))
    observer = '''
local exitProfile={armed=false,regions={},phase_regions={},functions={},events={},open={},
 music_host_calls={},decode_pages={},NMI_suppression={}}
qm.exit_profile=exitProfile
local previous=nil
local function mapped(pc)
 local p=emu.convertAddress(pc)
 if not p then return 'unmapped' end
 return tostring(p.memType)..':'..tostring(p.address//8192)..':'..tostring(pc&0xff00)
end
local function addCost(cycle)
 if previous then
  local delta=cycle-previous.cycle
  assert(delta>=0,'Monotonic native CPU clock')
  local old=exitProfile.regions[previous.region]or{cycles=0,instructions=0}
  old.cycles=old.cycles+delta;old.instructions=old.instructions+1
  exitProfile.regions[previous.region]=old
  local key=previous.phase..'|'..previous.region
  local phaseOld=exitProfile.phase_regions[key]or{cycles=0,instructions=0}
  phaseOld.cycles=phaseOld.cycles+delta;phaseOld.instructions=phaseOld.instructions+1
  exitProfile.phase_regions[key]=phaseOld
 end
end
emu.addMemoryCallback(guarded(function(a)
 if not exitProfile.armed then return end
 local s=emu.getState();local cycle=s['cpu.cycleCount'];addCost(cycle)
 previous={cycle=cycle,region=mapped(a),phase=tostring(r(0x773))..':'..tostring(r(0x73f))}
 for i=#exitProfile.open,1,-1 do
  local call=exitProfile.open[i]
  if a==call.ret and s['cpu.sp']==call.stop_sp then
   exitProfile.functions[#exitProfile.functions+1]={name=call.name,cycles=cycle-call.start,
    entry_mode=call.mode,entry_screen=call.screen,ret=a,frame=frame}
   table.remove(exitProfile.open,i)
  end
 end
 local phase=tostring(r(0x773))..':'..tostring(r(0x73f))
 if phase~=exitProfile.last_phase then
  exitProfile.events[#exitProfile.events+1]={phase=phase,cycle=cycle,frame=frame}
  exitProfile.last_phase=phase
 end
end),emu.callbackType.exec,0,0xffff)
emu.addMemoryCallback(guarded(function(a)
 if exitProfile.armed or not qm.lives_captured then return end
 if r(0x771)==1 and r(0x773)==1 and r(0x73f)==7 and r(0x79d)<=1 then
  exitProfile.armed=true;exitProfile.start_cycle=emu.getState()['cpu.cycleCount'];exitProfile.start_frame=frame
 end
end),emu.callbackType.exec,0x82d9)
local musicHost=nil
local suppression=nil
local function musicBank(a)
 local p=emu.convertAddress(a)
 return p and p.memType==emu.memType.nesWorkRam and p.address//8192==6
end
emu.addMemoryCallback(guarded(function(a)
 if not exitProfile.armed or not musicBank(a)then return end
 local s=emu.getState()
 if a==0xdf00 then
  musicHost={start=s['cpu.cycleCount'],frame=frame,mode=r(0x773),screen=r(0x73f),tags={}}
  for i=0,7 do musicHost.tags[#musicHost.tags+1]=r(0xde40+i)end
 elseif a==0xdf56 and musicHost then
  musicHost.cycles_before_return=s['cpu.cycleCount']-musicHost.start
  exitProfile.music_host_calls[#exitProfile.music_host_calls+1]=musicHost;musicHost=nil
 elseif a==0xd684 then
  local sp=s['cpu.sp'];local ret=(r(0x100+((sp+1)&255))+256*r(0x100+((sp+2)&255))+1)&65535
  exitProfile.open[#exitProfile.open+1]={name='GimmickDecodePage:'..tostring(r(0xde51)),
   start=s['cpu.cycleCount'],ret=ret,stop_sp=(sp+2)&255,mode=r(0x773),screen=r(0x73f)}
  exitProfile.decode_pages[#exitProfile.decode_pages+1]={page=r(0xde51),slot=r(0xde52),frame=frame,mode=r(0x773)}
 end
end),emu.callbackType.exec,0xd600,0xdf5c)
emu.addMemoryCallback(guarded(function(a,v)
 if not exitProfile.armed then return end
 local s=emu.getState();local pc=s['cpu.pc']
 if v&128==0 and musicBank(pc)then
  assert(not suppression,'One active music NMI suppression span')
  suppression={start=s['cpu.cycleCount'],producer_PC=pc,frame=frame,mode=r(0x773)}
 elseif v&128~=0 and suppression then
  suppression.cycles=s['cpu.cycleCount']-suppression.start
  suppression.end_frame=frame;exitProfile.NMI_suppression[#exitProfile.NMI_suppression+1]=suppression
  suppression=nil
 end
end),emu.callbackType.write,0x2000)
ENTRIES
'''
    hooks = []
    for entry in entries:
        hooks.append('''
emu.addMemoryCallback(guarded(function(a)
 if not exitProfile.armed then return end
 local p=emu.convertAddress(a)
 if not p or p.memType~=emu.memType.nesPrgRom or p.address//8192~=BANK then return end
 local s=emu.getState();local sp=s['cpu.sp']
 local ret=(r(0x100+((sp+1)&255))+256*r(0x100+((sp+2)&255))+1)&65535
 exitProfile.open[#exitProfile.open+1]={name='NAME',start=s['cpu.cycleCount'],ret=ret,
  stop_sp=(sp+2)&255,mode=r(0x773),screen=r(0x73f)}
end),emu.callbackType.exec,PC)
'''.replace('BANK', str(entry['bank'])).replace('NAME', entry['name']).replace('PC', str(entry['pc'])))
    observer = observer.replace('ENTRIES', '\n'.join(hooks))
    marker = 'local task=coroutine.create(function()'
    assert text.count(marker) == 1
    return text.replace(marker, observer + '\n' + marker, 1)


def run(names):
    raw = T.B.ROM.read_bytes(); sha = T.H(raw)
    script, target = T.B.SHARED / 'controller.lua', T.B.SHARED / 'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == raw
    path = ROOT / 'build/global-lag-1214/dispatch.json'
    aggregate = json.loads(path.read_bytes())
    group = aggregate.setdefault('Lives_exit_CPU_profile_1215', {}).setdefault(sha, {})
    roster = T.Q.R.PREV.roster(raw)
    try:
        for name in names:
            script.write_text(controller(raw, roster[name]), encoding='utf8')
            observed = T.B.Native.run(script, T.B.ROM, T.B.SHARED / 'capture', sha, 180)
            assert observed['passed'] and not observed['images'], observed['receipt']
            state = observed['receipt']['qm']; profile = state['exit_profile']
            assert profile['armed'] and len(state['stage_Main_costs']) >= 4
            assert not profile['open'], 'All captured call frames must return, including nativeRAM016E FarCall tails'
            group[name] = dict(passed=True, source_SHA256=T.H(Path(__file__).read_bytes()),
                native_execution={k: observed[k] for k in ('ROM_SHA256', 'script_SHA256', 'emulator_SHA256', 'seconds', 'returncode')},
                profile=profile, stage_Main_costs=state['stage_Main_costs'],
                controller_frame_phases=state['controller_frame_phases'],
                scope='Actual Downloads controller-only start; aggregate late-lives through first>=4 stage Main. Hardware CPU clock deltas include interrupts/DMA. No stage traversal, ROM mutation or script memory writes.')
            path.write_text(json.dumps(aggregate))
            print(name, json.dumps(dict(functions=profile['functions'], events=profile['events'],
                top_regions=sorted(profile['regions'].items(), key=lambda item: item[1]['cycles'], reverse=True)[:12],
                controller_phases=state['controller_frame_phases'])), flush=True)
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('names', nargs='+')
    run(parser.parse_args().names)
