"""Controller-only SFX-menu batches with register traces and no captures.

The 37 identities currently exposed by Audio Test have 422 menu cues. Use
batches (0,9), (9,9), (18,9), (27,10); each stays below 16,000 video frames.
Baseline tests use only the installed ROM. Candidate tests require a completed
source proof through the existing shared-candidate gate.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from unittest.mock import patch

import run_shared_source_candidate_1202 as Generic
import run_sound_menu_current_1130 as Sound

R = Path(__file__).resolve().parents[2]
ROM = Sound.Current.Cadence.Previous.Timing.ROM
SHARED = Sound.Current.Cadence.Previous.Timing.SHARED
H = lambda value: sha256(value).hexdigest()

LUA = r'''
local L,B=C.labels,C.banks
local frame,waiting,buttons=0,0,{}
local done,active=false,false
local results={}
local nmis,ticks,irq,visible,apu,trace,maxCycles=0,0,0,0,0,2166136261,0
local nmiStart=nil
local function json(v)
 local k=type(v)
 if k=='nil'then return 'null'end
 if k=='boolean'or k=='number'then return tostring(v)end
 if k=='string'then return '"'..v:gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n')..'"'end
 local arr,n=true,#v
 for key in pairs(v)do if type(key)~='number'or key<1 or key>n or key%1~=0 then arr=false;break end end
 local out={}
 if arr then for i=1,n do out[#out+1]=json(v[i])end;return '['..table.concat(out,',')..']'end
 local keys={};for key in pairs(v)do keys[#keys+1]=key end;table.sort(keys)
 for _,key in ipairs(keys)do out[#out+1]=json(key)..':'..json(v[key])end
 return '{'..table.concat(out,',')..'}'
end
local function finish(ok,why)
 if done then return end;done=true
 print('SMB_NATIVE_RECEIPT '..json({passed=ok,reason=tostring(why),ROM_SHA256=C.sha,
  first=C.first,characters=C.count,cues=#results,physical_frames=frame,results=results,
  captures=0,files_written=0,controller_only=true,
  scope='Audio Test menu cue dispatch, register trace, physical-NMI cadence and static pixels for exposed identities; no audibility or full-waveform claim.'}))
 emu.stop(ok and 0 or 1)
end
local function guarded(fn)
 return function(...)
  if done then return end
  local ok,why=pcall(fn,...);if not ok then finish(false,why)end
 end
end
local function r(name)return emu.read(assert(L[name],name),emu.memType.nesDebug)end
local function bank(pc)return emu.convertAddress(pc).address//8192 end
local function pixels()
 local h=2166136261;local p=emu.getScreenBuffer();assert(#p==256*240)
 for _,v in ipairs(p)do h=((h~v)*16777619)&0xffffffff end
 return h
end
emu.addEventCallback(guarded(function()emu.setInput(buttons,0)end),emu.eventType.inputPolled)
emu.addMemoryCallback(guarded(function()
 if active then nmis=nmis+1;nmiStart=emu.getState()['cpu.cycleCount']end
end),emu.callbackType.exec,L.NonMaskableInterrupt)
emu.addMemoryCallback(guarded(function()
 if nmiStart then maxCycles=math.max(maxCycles,emu.getState()['cpu.cycleCount']-nmiStart);nmiStart=nil end
end),emu.callbackType.exec,L.NonMaskableInterrupt_RTI)
emu.addMemoryCallback(guarded(function()
 if active and bank(L.SoundTestAudioTick)==B.SoundTestAudioTick then ticks=ticks+1 end
end),emu.callbackType.exec,L.SoundTestAudioTick)
emu.addMemoryCallback(guarded(function()if active then irq=irq+1 end end),emu.callbackType.exec,L.IrqScrollSplit)
emu.addMemoryCallback(guarded(function()
 if active then local line=emu.getState()['ppu.scanline'];if line>=0 and line<240 then visible=visible+1 end end
end),emu.callbackType.write,0x2005,0x2006)
local function audioWrite(address,value)
 if not active or address==0x4014 or address==0x4016 then return end
 assert(type(address)=='number'and type(value)=='number'and value>=0 and value<=255,'Native register callback values')
 apu=apu+1
 trace=((trace~((address<<8)|value))*16777619)&0xffffffff
end
emu.addMemoryCallback(guarded(audioWrite),emu.callbackType.write,0x4000,0x4017)
emu.addMemoryCallback(guarded(audioWrite),emu.callbackType.write,0x5000,0x5015)
local function wait(n)assert(n>=1);coroutine.yield(n-1)end
local function press(key)buttons={[key]=true};wait(2);buttons={};wait(8)end
local task=coroutine.create(function()
 wait(70);press('down');press('start');for i=1,3 do press('down')end;press('a')
 assert(r('CrossoverMenuState')==8,'Real Audio Test opens')
 press('select');assert(r('SoundTestKind')==1,'Real SFX category selected')
 for i=1,C.first do press('down')end
 for hero=C.first,C.first+C.count-1 do
  local name=C.heroes[hero+1]
  assert(r('SoundTestHero')==hero and r('SoundTestIndex')==0,'Selected hero '..name)
  for cue=0,C.counts[hero+1]-1 do
   assert(r('SoundTestHero')==hero and r('SoundTestKind')==1 and r('SoundTestIndex')==cue,'Selected cue '..name..' '..cue)
   nmis,ticks,irq,visible,apu,trace,maxCycles=0,0,0,0,0,2166136261,0
   nmiStart=nil;active=true;press('a');wait(80)
   assert(r('SoundTestPlaying')==1 and r('SoundTestCommand')==0,'Cue acknowledged '..name..' '..cue)
   local expected=pixels()
   for sample=1,3 do wait(1);assert(pixels()==expected,'Static SFX menu flicker '..name..' '..cue)end
   assert(ticks==nmis and nmis>=90,'One audio tick per physical NMI '..name..' '..cue)
   assert(irq==0 and visible==0,'No gameplay split in SFX menu')
   assert(maxCycles<29780,'SFX NMI fits a frame '..name..' '..cue)
   results[#results+1]={character=name,index=cue,kind=r('SoundTestCueKind'),value=r('SoundTestCueValue'),
    nmis=nmis,ticks=ticks,APU_writes=apu,APU_trace=trace,max_NMI_cycles=maxCycles,
    IRQ_calls=irq,visible_scroll_writes=visible,static_checks=3,pixel_hash=expected}
   active=false;nmiStart=nil;press('start')
   assert(r('SoundTestPlaying')==0 and r('SoundTestCommand')==0,'Stop acknowledged')
   if cue+1<C.counts[hero+1]then press('right')end
  end
  if hero+1<C.first+C.count then press('down')end
 end
 press('b');assert(r('CrossoverMenuState')==4,'Return to Options')
 finish(true,'SFX batch completed')
end)
emu.addEventCallback(guarded(function()
 frame=frame+1;assert(frame<16000,'Bounded SFX batch')
 if waiting>0 then waiting=waiting-1;return end
 if coroutine.status(task)=='dead'then return end
 local ok,n=coroutine.resume(task);assert(ok,n);waiting=n or 0
end),emu.eventType.endFrame)
'''


def config(raw, first, count):
    assert 0 <= first < 37 and 1 <= count <= 10 and first + count <= 37
    W = Sound.E.W
    bundle = W.Symbols.bundle()
    names = ('SoundTestHero', 'SoundTestKind', 'SoundTestIndex', 'SoundTestPlaying',
             'SoundTestCommand', 'SoundTestCueKind', 'SoundTestCueValue',
             'CrossoverMenuState', 'NonMaskableInterrupt', 'SoundTestAudioTick', 'IrqScrollSplit')
    labels = {name:W.address(bundle,name) for name in names}
    from py65.devices.mpu6502 import MPU
    from py65.disassembler import Disassembler
    memory = bytearray(65536)
    memory[0xe000:] = raw[16+127*8192:16+128*8192]
    decoder, pc = Disassembler(MPU(memory=memory)), W.address(bundle, 'ExitNMI')
    for _ in range(24):
        length, _ = decoder.instruction_at(pc)
        if memory[pc] == 0x40:
            labels['NonMaskableInterrupt_RTI'] = pc
            break
        pc += length
    else:
        raise AssertionError('Actual NMI exit reaches RTI')
    source = (R/'src/sound_test_tables.inc').read_text()
    counts = [int(x) for x in re.search(r'^SoundTestSfxCounts: \.byte ([0-9,]+)', source, re.M)[1].split(',')]
    assert len(counts) == 37 and sum(counts) == 422
    at = W.location(bundle, 'SoundTestSfxCounts')
    assert raw[at:at+37] == bytes(counts), 'Actual compiled cue counts'
    heroes = re.findall(r"'([^']+)'", Sound.BASE.read_text().split('local frame,',1)[0])
    assert len(heroes) == 37
    assert sum(counts[first:first+count])*113 + first*10 + 200 < 16000, 'Batch frame reservation'
    return dict(sha=H(raw), labels=labels,
        banks={'SoundTestAudioTick':(W.location(bundle,'SoundTestAudioTick')-16)//8192},
        first=first, count=count, counts=counts, heroes=heroes)


def controller(raw, first, count):
    q = config(raw, first, count)
    text = 'local C=' + Sound.Current.Cadence.Previous.Timing.value(q) + '\n' + LUA
    Sound.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def native(raw, image=None, *, downloads=False, trial_only=False, first=0, count=9):
    base = Sound.Current.Cadence.Previous
    target, script = SHARED/'candidate.nes', SHARED/'controller.lua'
    assert set(SHARED.iterdir()) == {target,script} and target.read_bytes() == ROM.read_bytes() == raw
    guard = base.check(ROM)
    assert not guard['matching_patch_files'] and guard['ROM_sha256'] == H(raw)
    base.require_free_workspace(R, ROM, allow_interactive=True)
    launches = [] if trial_only else [('Downloads' if downloads else 'baseline',raw,ROM)]
    if image is not None and not downloads:
        launches.append(('trial',image,target))
    assert launches
    original = script.read_bytes()
    try:
        for label, code, path in launches:
            if path == target:
                target.write_bytes(code)
            script.write_bytes(controller(code, first, count).encode())
            result = base.run(script, path, SHARED/'capture', H(code), 240,
                extra_env={'SMB_STDOUT_IMAGES':'0'}, long_no_capture=True)
            print('SFX MENU '+json.dumps(dict(version=label,ROM=H(code),first=first,count=count,
                adapter_SHA256=H(Path(__file__).read_bytes()),script_SHA256=result['script_SHA256'],
                receipt_SHA256=result['receipt_SHA256'],receipt=result['receipt']),separators=(',',':')),flush=True)
            assert result['passed'] and result['outputs_written'] == 0 and not result['images'], result['receipt']
    finally:
        script.write_bytes(original)
        target.write_bytes(raw)
        assert target.read_bytes() == ROM.read_bytes() == raw and base.check(ROM) == guard
        assert set(SHARED.iterdir()) == {target,script}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--first',type=int,default=0)
    parser.add_argument('--count',type=int,default=9)
    parser.add_argument('--baseline',action='store_true')
    parser.add_argument('--component')
    parser.add_argument('--proof',type=Path)
    parser.add_argument('--downloads',action='store_true')
    parser.add_argument('--trial-only',action='store_true')
    parser.add_argument('--check-only',action='store_true')
    args = parser.parse_args()
    if args.baseline:
        assert not (args.component or args.proof or args.downloads or args.trial_only)
        raw, image = ROM.read_bytes(), None
    else:
        assert args.component and args.proof
        raw, image = Generic.prepare(args.component,args.proof,args.downloads)
    def deny(*a,**k):
        raise AssertionError('Controller compile attempted output/process')
    with patch.object(Path,'write_bytes',deny),patch.object(Path,'write_text',deny),patch('subprocess.Popen',deny):
        for code in dict.fromkeys((raw, image or raw)):
            text = controller(code,args.first,args.count)
            assert 'io.' not in text and 'takeScreenshot' not in text
    if args.check_only:
        print(json.dumps(dict(passed=True,source_compile_only=True,Mesen=False,outputs=0,
            first=args.first,count=args.count,script_SHA256=H(text.encode()),
            adapter_SHA256=H(Path(__file__).read_bytes()))),flush=True)
        return
    native(raw,image,downloads=args.downloads,trial_only=args.trial_only,first=args.first,count=args.count)


if __name__ == '__main__':
    main()
