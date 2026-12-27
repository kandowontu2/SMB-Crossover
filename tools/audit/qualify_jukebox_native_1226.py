"""Controller-only jukebox test, with one compact receipt and no media."""
from pathlib import Path
import json
import component_jukebox_1226 as J
import component_madeline_art_1226 as Art
import run_sound_menu_current_1130 as Menu
import wait_for_native_title_1214 as Title
import capture_lives_native_1214 as Lives


def controller(image, transitions=3):
    text = Menu.controller(image)
    text = text.replace('local results={}', 'local results={}\nlocal jq={events={},ticks=0,hook_calls=0,max_hook_frame_gap=0,blank_frames=0,visible_ppu_writes=0}', 1)
    text = text.replace('characters=#results,results=results,', 'characters=#results,results=results,jukebox=jq,', 1)
    text = text.replace("scope='Controller-only37 overworld Sound Test selections, one audio tick per NMI,30 static pixel checks each. No all-track waveform or gameplay claim.'",
                        "scope='Controller-only jukebox timing, controls, playback and rendering. No media or emulated-state writes.'", 1)
    text = text.replace("local function r(n)return emu.read(assert(L[n],n),emu.memType.nesDebug)end",
                        "local function r(n)local a=assert(L[n],n);return emu.read(a>=0x6000 and a<0x8000 and a&8191 or a,a>=0x6000 and a<0x8000 and emu.memType.nesWorkRam or emu.memType.nesDebug)end", 1)
    begin = text.index('local task=coroutine.create(function()')
    end = text.index('\nemu.addEventCallback(guarded(function()\n frame=', begin)
    task = r'''
local function rd(a)
 return emu.read(a>=0x6000 and a<0x8000 and a&8191 or a,a>=0x6000 and a<0x8000 and emu.memType.nesWorkRam or emu.memType.nesDebug)
end
local observed,lastHook,mask=false,nil,0
local diagnostics={}
emu.addMemoryCallback(guarded(function(a)
 if not observed then return end
 jq.guard_calls=jq.guard_calls or {}
 if #jq.guard_calls>=16 then return end
 local s=emu.getState();local stack={}
 for i=1,16 do stack[i]=rd(0x100+((s['cpu.sp']+i)&255))end
 local code={};for i=0,8 do code[#code+1]=rd(a+i)end
 jq.guard_calls[#jq.guard_calls+1]={pc=a,physical=emu.convertAddress(a),code=code,sp=s['cpu.sp'],stack=stack,frame=frame,a=s['cpu.a'],x=s['cpu.x'],y=s['cpu.y']}
end),emu.callbackType.exec,0xe4d7,0xe4e0)
emu.addMemoryCallback(guarded(function()
 if observed and #diagnostics<24 then
  local s=emu.getState()
  diagnostics[#diagnostics+1]={frame=frame,bank=s['cpu.a'],low=rd(0x016c),high=rd(0x016d),sp=s['cpu.sp']}
 end
end),emu.callbackType.exec,0x015a)
emu.addMemoryCallback(guarded(function(a,v)mask=v end),emu.callbackType.write,0x2001)
emu.addMemoryCallback(guarded(function(a)
 if observed and bank(a)==5 and rd(0x7307)==8 then jq.ticks=jq.ticks+1 end
end),emu.callbackType.exec,0xb7b0)
emu.addMemoryCallback(guarded(function(a)
 if not observed or bank(a)~=98 then return end
 jq.hook_calls=jq.hook_calls+1
 if lastHook then jq.max_hook_frame_gap=math.max(jq.max_hook_frame_gap,frame-lastHook)end
 lastHook=frame
end),emu.callbackType.exec,0xbaa2)
emu.addMemoryCallback(guarded(function(a)
 if not observed or bank(a)~=14 or rd(0x7308)&0x80==0 then return end
 local event={frame=frame,ticks=jq.ticks,hero=rd(0x73c9),track=rd(0x73cb),kind=rd(0x73ca)}
 assert(#jq.events<5,'Bounded automatic transitions')
 jq.events[#jq.events+1]=event
end),emu.callbackType.exec,0xa2ec)
emu.addMemoryCallback(guarded(function()
 if observed then
  local line=emu.getState()['ppu.scanline']
  if line>=0 and line<240 then jq.visible_ppu_writes=jq.visible_ppu_writes+1 end
 end
end),emu.callbackType.write,0x2005,0x2007)
emu.addEventCallback(guarded(function()
 if observed and mask&24==0 then jq.blank_frames=jq.blank_frames+1 end
 if observed and frame==1500 and jq.hook_calls<10 then
  local s=emu.getState();jq.stall={pc=s['cpu.pc'],sp=s['cpu.sp'],mode=rd(0x7307),nmiDisable=rd(0x0139),bankA=rd(0x0145),bankC=rd(0x7da1),queueOffset=rd(0x4ae),queueHead=rd(0x4af),flags=rd(0x73be),initialized=rd(0x73c1),clock=rd(0x73ba),farCalls=diagnostics}
  finish(false,'Main stalled after first jukebox request')
 end
end),emu.eventType.endFrame)
local function chord()
 buttons={a=true,select=true};wait(2);buttons={};wait(8)
end
local task=coroutine.create(function()
 wait(420);press('down');press('start');for i=1,3 do press('down')end;press('a')
 assert(r('CrossoverMenuState')==8,'Real BGM opens')
 wait(8)
 assert(rd(0x73c1)==1 and rd(0x73be)&1==0,'Jukebox initially off')
 observed=true;chord()
 assert(rd(0x73be)&1==1,'Chord enables jukebox')
 while #jq.events<TRANSITIONS do wait(1)end
 wait(60)
 assert(r('SoundTestPlaying')==1 and r('SoundTestCommand')==0,'Automatic music starts')
 assert(#jq.events==TRANSITIONS,'Exactly expected transitions')
 for i=2,#jq.events do
  local gap=jq.events[i].ticks-jq.events[i-1].ticks
  assert(gap>=7200 and gap<7260,'Two-minute admitted tick interval '..gap)
  local physical=jq.events[i].frame-jq.events[i-1].frame
  assert(physical>=7200 and physical<7450,'Two-minute physical-frame interval '..physical)
 end
 local count=#jq.events
 chord();assert(rd(0x73be)&1==0,'Chord disables jukebox')
 wait(80);assert(#jq.events==count,'Disabled jukebox does not advance')
 press('select');assert(r('SoundTestKind')==1,'Select alone still switches SFX')
 press('select');assert(r('SoundTestKind')==0,'Select alone returns to BGM')
 press('start');assert(r('SoundTestPlaying')==0,'Stop remains responsive')
 observed=false
 press('b');assert(r('CrossoverMenuState')==4,'Exit returns to options')
 assert(jq.blank_frames==0,'No blank screen while jukebox runs')
 assert(jq.visible_ppu_writes==0,'No visible PPU writes')
 finish(true,'Jukebox timing and controls passed')
end)
'''.replace('TRANSITIONS', str(transitions))
    text = text[:begin] + task + text[end:]
    text = text.replace("assert(frame<16000,'Bounded sustained playback test')",
                        "assert(frame<25000,'Bounded jukebox test')")
    for name in ('Clock', 'Last', 'TimerLo', 'TimerHi', 'Flags', 'Random', 'Delta', 'Initialized'):
        old = 0x73ba + ('Clock', 'Last', 'TimerLo', 'TimerHi', 'Flags', 'Random', 'Delta', 'Initialized').index(name)
        text = text.replace('0x%04x' % old, 'JQ_' + name)
    for name in ('Clock', 'Last', 'TimerLo', 'TimerHi', 'Flags', 'Random', 'Delta', 'Initialized'):
        text = text.replace('JQ_' + name, '0x%04x' % J.RAM[name])
    return Title.apply(text)


def baseline_controller(image, hero=27):
    text = controller(image)
    begin = text.index('local task=coroutine.create(function()')
    end = text.index('\nemu.addEventCallback(guarded(function()\n frame=', begin)
    task = f'''
local task=coroutine.create(function()
 wait(420);press('down');press('start');for i=1,3 do press('down')end;press('a')
 assert(r('CrossoverMenuState')==8,'Real BGM opens')
 for i=1,128 do if r('SoundTestHero')=={hero} then break end;press('down')end
 assert(r('SoundTestHero')=={hero},'Manual target identity')
 observed=true;press('a');wait(120)
 assert(r('SoundTestPlaying')==1 and r('SoundTestCommand')==0,'Manual playback completed')
 observed=false;finish(true,'Manual baseline playback passed')
end)
'''
    return Title.apply(text[:begin]+task+text[end:])


def verify(image, receipt_name='jukebox-native-1226.json', transitions=3, baseline=False):
    B = Lives.T.B
    target, script = B.SHARED/'candidate.nes', B.SHARED/'controller.lua'
    baseline_bytes, idle = target.read_bytes(), script.read_bytes()
    assert baseline_bytes == B.ROM.read_bytes() and idle.startswith(b'-- Shared Mesen queue idle.')
    try:
        target.write_bytes(image)
        script.write_text(baseline_controller(image) if baseline else controller(image, transitions), encoding='utf-8')
        result = B.Native.run(script, target, Path('build/madeline-1226/capture'), J.H(image), 300,
                              long_no_capture=True)
    finally:
        script.write_bytes(idle)
        target.write_bytes(baseline_bytes)
    record = dict(candidate_SHA256=J.H(image), passed=result['passed'], receipt=result['receipt'],
                  script_SHA256=result['script_SHA256'], emulator_SHA256=result['emulator_SHA256'])
    Path('docs/qa', receipt_name).write_text(json.dumps(record, separators=(',', ':'))+'\n')
    assert result['passed'] and not result['images'], result['receipt'].get('reason')
    print('JUKEBOX_NATIVE', J.H(image), result['receipt']['jukebox'], flush=True)
    return record


if __name__ == '__main__':
    import sys
    raw = Path.home().joinpath('Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    if '--baseline' in sys.argv:
        verify(raw, 'jukebox-manual-baseline-1226.json', baseline=True)
    else:
        image, _ = Art.build(raw)
        records, _ = J.plan(raw)
        verify(J.apply(image, records))
