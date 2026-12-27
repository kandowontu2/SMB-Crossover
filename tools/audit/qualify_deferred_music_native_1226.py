"""Root-owned controller checks for a complete on-demand music candidate.

The caller supplies exact candidate bytes after source first-consumer review.
No reset-only fixture is manufactured or installed here. Two existing shared
queue files are reused; Lua writes no files, media or emulator state.
"""
from hashlib import sha256
from pathlib import Path
import json
from unittest.mock import patch
import run_sound_menu_current_1130 as Menu
import capture_lives_native_1214 as Lives

H = lambda data: sha256(data).hexdigest()


def controller(image, cases, *, prefix_boot=True):
    text = Menu.controller(image)
    text = text.replace('local results={}',
        'local results={}\nlocal lazy={loads={},blank_frames=0,visible_writes=0,NMI_entries=0,NMI_returns=0,max_NMI_depth=0,D900_entries=0}', 1)
    text = text.replace('characters=#results,results=results,',
        'characters=#results,results=results,deferred_music=lazy,', 1)
    text = text.replace("scope='Controller-only37 overworld Sound Test selections, one audio tick per NMI,30 static pixel checks each. No all-track waveform or gameplay claim.'",
        "scope='Controller-only fresh boot and requested BGM/SFX first-use, cache switching and stable rendering. No physical-console audio or campaign claim.'", 1)
    text = text.replace('assert(frame<16000', 'assert(frame<24000', 1)
    begin = text.index('local task=coroutine.create(function()')
    end = text.index('\nemu.addEventCallback(guarded(function()\n frame=', begin)
    task = r'''
local function rd(a)
 return emu.read(a>=0x6000 and a<0x8000 and a&8191 or a,a>=0x6000 and a<0x8000 and emu.memType.nesWorkRam or emu.memType.nesDebug)
end
local function header()
 local v={};for i=0,3 do v[#v+1]=emu.read(4*8192+0x1ff0+i,emu.memType.nesWorkRam)end;return v
end
local observed,mask,depth=false,0,0
local writes=0
emu.addMemoryCallback(guarded(function(a,v)mask=v end),emu.callbackType.write,0x2001)
emu.addMemoryCallback(guarded(function()
 depth=depth+1
 if observed then
  lazy.NMI_entries=lazy.NMI_entries+1
  lazy.max_NMI_depth=math.max(lazy.max_NMI_depth,depth)
  if depth>1 then
   lazy.deep_NMI_events=lazy.deep_NMI_events or {}
   if #lazy.deep_NMI_events<8 then
    local s=emu.getState()
    lazy.deep_NMI_events[#lazy.deep_NMI_events+1]={frame=frame,depth=depth,hero=rd(0x73c9),
     kind=rd(0x73ca),command=rd(0x73cd),nmi_disable=rd(0x139),sp=s['cpu.sp']}
   end
  end
 end
end),emu.callbackType.exec,L.NonMaskableInterrupt)
emu.addMemoryCallback(guarded(function()
 if observed then lazy.NMI_returns=lazy.NMI_returns+1 end
 depth=depth-1;assert(depth>=0,'NMI nesting returns')
end),emu.callbackType.exec,L.NonMaskableInterrupt_RTI)
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if p.address//8192==4 then lazy.D900_entries=lazy.D900_entries+1 end
end),emu.callbackType.exec,0xd900)
emu.addMemoryCallback(guarded(function(a,v)
 if not observed then return end
 local line=emu.getState()['ppu.scanline']
 if line>=0 and line<240 then
  lazy.visible_writes=lazy.visible_writes+1
  lazy.visible_events=lazy.visible_events or {}
  if #lazy.visible_events<16 then
   local s=emu.getState();local p=emu.convertAddress(s['cpu.pc'])
   lazy.visible_events[#lazy.visible_events+1]={frame=frame,scanline=line,address=a,value=v,
    PC=s['cpu.pc'],physical=p and p.address,memType=p and p.memType,
    hero=rd(0x73c9),kind=rd(0x73ca),command=rd(0x73cd),nmi_disable=rd(0x139)}
  end
 end
end),emu.callbackType.write,0x2005,0x2007)
emu.addMemoryCallback(guarded(function()if observed then writes=writes+1 end end),emu.callbackType.write,0x4000,0x4013)
emu.addMemoryCallback(guarded(function()if observed then writes=writes+1 end end),emu.callbackType.write,0x5000,0x5007)
emu.addEventCallback(guarded(function()
 if not lazy.first_visible_frame and mask&24~=0 then
  lazy.first_visible_frame=frame
 end
 if not lazy.title_ready_frame and rd(0x6004)==1 and rd(0x775)==0 and rd(0x7307)==0 then
  lazy.title_ready_frame=frame;lazy.title_header=header();lazy.boot_D900_entries=lazy.D900_entries
 end
 if observed and mask&24==0 then lazy.blank_frames=lazy.blank_frames+1 end
end),emu.eventType.endFrame)
local function choose(hero)
 for i=1,76 do
  if rd(0x73c9)==hero then return end
  press('down')
 end
 error('Unable to select actual BGM row '..hero)
end
local task=coroutine.create(function()
 for i=1,900 do if lazy.title_ready_frame then break end;wait(1)end
 assert(lazy.title_ready_frame,'Actual title initialization completed')
 if PREFIX_BOOT then
  assert(lazy.title_ready_frame<100,'On-demand title should not eagerly unpack scores')
  assert(lazy.title_header[1]==0 and lazy.title_header[2]==0x59 and lazy.title_header[3]==0x0b and lazy.title_header[4]==0x80,'Prefix-only cold boot header')
  assert(lazy.boot_D900_entries==0,'Reset must not enter full owner producer')
 end
 wait(16);press('down');press('start');for i=1,3 do press('down')end;press('a');wait(16)
 assert(rd(0x7307)==8,'Actual Audio Test opens')
 observed=true
 for _,case in ipairs(CASES)do
  if rd(0x73ca)~=case.kind then press('select')end
  assert(rd(0x73ca)==case.kind,'Actual BGM/SFX kind')
  choose(case.hero)
  -- Hero/Kind changes reset the index. Each case moves from the real current index.
  for i=1,32 do if rd(0x73cb)==case.cue then break end;press('right')end
  assert(rd(0x73cb)==case.cue,'Actual cue index')
  wait(16)
  local before=header();local started=frame;local oldWrites=writes;local oldD900=lazy.D900_entries
  press('a')
  for i=1,2400 do
   if rd(0x73cc)==1 and rd(0x73cd)==0 then break end
   wait(1)
  end
  assert(rd(0x73cc)==1 and rd(0x73cd)==0,'First-use request returns and starts playback')
  local settled=frame;wait(160)
  local ready=header()
  if case.owner_bit then assert(ready[4]&case.owner_bit~=0,'Complete owner group before playback')end
  assert(ready[2]==0x59 and ready[3]==0x0b,'Archive identity survives first use')
  assert(writes>oldWrites,'Native audio registers are used')
  local expected=pixels()
  for i=1,24 do wait(1);assert(pixels()==expected,'Settled Audio Test picture remains stable')end
  lazy.loads[#lazy.loads+1]={hero=case.hero,kind=case.kind,cue=case.cue,header_before=before,header_after=ready,
   request_frame=started,settled_frame=settled,request_frames=settled-started,audio_writes=writes-oldWrites,
   D900_entries=lazy.D900_entries-oldD900,stable_frame_hash=expected}
  press('start');assert(rd(0x73cc)==0,'Stop works after owner load');wait(8)
 end
 observed=false
 assert(lazy.blank_frames==0,'No blank Audio Test frames during first use/navigation/playback')
 assert(lazy.visible_writes==0,'No visible-time PPU writes during first use/navigation/playback')
 assert(lazy.max_NMI_depth==1,'No nested audio NMI')
 assert(lazy.NMI_entries==lazy.NMI_returns,'Balanced Audio Test NMIs')
 press('b');assert(rd(0x7307)==4,'Exit returns to Options')
 finish(true,'Fresh title and on-demand first-use checks passed')
end)
'''
    task = task.replace('PREFIX_BOOT', 'true' if prefix_boot else 'false')
    task = task.replace('CASES', Menu.Current.Cadence.Previous.Timing.value(list(cases)))
    text = text[:begin] + task + text[end:]
    Menu.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def verify(image, cases, *, receipt_name='deferred-music-native-1226.json', downloads=False,
           prefix_boot=True):
    B = Lives.T.B
    installed = B.ROM.read_bytes()
    target, script = B.SHARED / 'candidate.nes', B.SHARED / 'controller.lua'
    idle = script.read_bytes()
    assert target.read_bytes() == installed and idle.startswith(b'-- Shared Mesen queue idle.')
    if downloads:
        assert image == installed
    text = controller(image, cases, prefix_boot=prefix_boot)
    report = dict(candidate_SHA256=H(image), installed_SHA256=H(installed), passed=False,
        launch_context='Downloads' if downloads else 'Private candidate', cases=list(cases),
        source_SHA256=H(Path(__file__).read_bytes()), captures=0)
    try:
        target.write_bytes(image)
        script.write_text(text, encoding='utf-8')
        result = B.Native.run(script, B.ROM if downloads else target,
            Path('build/madeline-1226/capture'), H(image), 240)
        report.update(receipt=result['receipt'], script_SHA256=result['script_SHA256'],
            emulator_SHA256=result['emulator_SHA256'], passed=result['passed'])
        Path('docs/qa', receipt_name).write_text(json.dumps(report, separators=(',', ':')) + '\n')
        assert result['passed'] and not result['images'], result['receipt'].get('reason')
        print('DEFERRED_NATIVE', H(image), result['receipt']['deferred_music'], flush=True)
    finally:
        script.write_bytes(idle)
        target.write_bytes(installed)
        assert target.read_bytes() == B.ROM.read_bytes() == installed
    return report


def verify_game(image, names=('SUNNY', 'ZELDA II LINK'), *, downloads=False,
                receipt_name='deferred-game-native-1226.json', roster_source=None):
    """Reuse actual selection/lives/stage observer with unchanged roster routes."""
    import qualify_madeline_native_1226 as Native
    installed = Native.Lives.T.B.ROM.read_bytes()
    rows = Native.R.roster(installed if roster_source is None else roster_source)
    with patch.object(Native, 'candidate', lambda: (installed, image, {}, [])), \
         patch.object(Native.R, 'roster', lambda unused: rows):
        return Native.verify(names, downloads=downloads, receipt_name=receipt_name)
