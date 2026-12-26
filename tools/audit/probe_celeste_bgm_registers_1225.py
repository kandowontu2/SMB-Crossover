"""Root full-context Celeste BGM register trace, not a standalone host model."""
from pathlib import Path
from hashlib import sha256
import argparse,base64,json
import run_sound_menu_current_1130 as Menu
import wait_for_native_title_1214 as Title
import capture_lives_native_1214 as C

H=lambda b:sha256(b).hexdigest()
PIN='eb8c67e81a75412708f2d881d117e370692ee0efd7f50ed32e1e84769e233aa0'

WATCH=r'''
local watched={ [0x4010]=true,[0x4011]=true,[0x4012]=true,[0x4013]=true,[0x4015]=true,[0x4017]=true,
 [0x5000]=true,[0x5002]=true,[0x5003]=true,[0x5004]=true,[0x5006]=true,[0x5007]=true,
 [0x5010]=true,[0x5011]=true,[0x5015]=true }
local traceNmi,traceMask=0,0
local function point(a,v,kind)
 local s=emu.getState();local p=emu.convertAddress(s['cpu.pc'])
 return {kind=kind,frame=frame,NMI=traceNmi,address=a,value=v,PC=s['cpu.pc'],
  physical_type=p and p.memType,physical_address=p and p.address,cycle=s['cpu.cycleCount']}
end
emu.addMemoryCallback(guarded(function()traceNmi=traceNmi+1 end),emu.callbackType.exec,L.NonMaskableInterrupt)
emu.addMemoryCallback(guarded(function(a,v)
 traceMask=v
 if diag.armed then diag.mask_writes[#diag.mask_writes+1]=point(a,v,'mask')end
end),emu.callbackType.write,0x2001)
emu.addMemoryCallback(guarded(function(a,v)
 if diag.armed and watched[a]then
  assert(#diag.registers<4096,'Bounded register transcript')
  diag.registers[#diag.registers+1]=point(a,v,'write')
 end
end),emu.callbackType.write,0x4000,0x5015)
emu.addMemoryCallback(guarded(function(a,v)
 if diag.armed then diag.registers[#diag.registers+1]=point(a,v,'read')end
end),emu.callbackType.read,0x5015)
emu.addMemoryCallback(guarded(function(a)
 if not diag.armed then return end
 local p=emu.convertAddress(a)
 if p and p.memType==emu.memType.nesWorkRam and p.address==6*8192+0x1b00 then
  diag.host_calls[#diag.host_calls+1]=point(a,emu.getState()['cpu.a'],'host')
 end
end),emu.callbackType.exec,0xdb00)
emu.addEventCallback(guarded(function()
 if diag.armed then
  diag.frames=diag.frames+1
  if traceMask&24==0 then diag.render_disabled_frames=diag.render_disabled_frames+1 end
 end
end),emu.eventType.endFrame)
'''


def controller(raw):
    text=Menu.controller(raw)
    text=text.replace('local results={}',"local results={}\nlocal diag={armed=false,registers={},host_calls={},mask_writes={},frames=0,render_disabled_frames=0}",1)
    text=text.replace('characters=#results,results=results,','characters=#results,results=results,diagnostic=diag,',1)
    text=text.replace("scope='Controller-only37 overworld Sound Test selections, one audio tick per NMI,30 static pixel checks each. No all-track waveform or gameplay claim.'",
        "scope='Actual Celeste BGM cold start and64 physical frames: full target registers including reads5015, host entry and rendering. No audio-equivalence or hardware-cause assertion.'",1)
    old="local function r(n)return emu.read(assert(L[n],n),emu.memType.nesDebug)end"
    new="local function r(n)local a=assert(L[n],n);return emu.read(a>=0x6000 and a<0x8000 and a&8191 or a,a>=0x6000 and a<0x8000 and emu.memType.nesWorkRam or emu.memType.nesDebug)end"
    assert text.count(old)==1;text=text.replace(old,new,1)
    start=text.index('local task=coroutine.create(function()')
    end=text.index('\nemu.addEventCallback(guarded(function()\n frame=',start)
    task=WATCH+'''
local task=coroutine.create(function()
 wait(420);press('down');press('start');for i=1,3 do press('down')end;press('a')
 assert(r('CrossoverMenuState')==8,'Real BGM opens')
 for i=1,128 do if r('SoundTestHero')==66 then break end;press('down')end
 assert(r('SoundTestHero')==66 and r('SoundTestKind')==0,'Celeste music identity')
 wait(6);diag.armed=true;diag.before_A_frame=frame;press('a')
 for i=1,600 do
  if r('SoundTestPlaying')==1 and r('SoundTestCommand')==0 and traceMask&24~=0 then break end
  wait(1)
 end
 assert(r('SoundTestPlaying')==1 and r('SoundTestCommand')==0 and traceMask&24~=0,'Cold music request completed')
 diag.settled_frame=frame;wait(64);diag.armed=false;diag.end_frame=frame
 finish(true,'Actual Celeste BGM context transcript,64 settled frames');return
end)
'''
    text=text[:start]+task+text[end:]
    return Title.apply(text)


def main(a):
    a.output.mkdir(parents=True,exist_ok=True)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    script=C.T.B.SHARED/'controller.lua';target=C.T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        script.write_text(controller(raw),encoding='utf-8')
        r=C.T.B.Native.run(script,target,a.output/'capture',PIN,180)
    finally:script.write_bytes(idle)
    q=dict(source_SHA256=H(Path(__file__).read_bytes()),ROM_SHA256=PIN,passed=r['passed'],receipt=r['receipt'],
        script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],
        scope='Native observations only; intended registers/physical ownership must be compared with source. No ROM modification, stored images/audio/video or hardware simulation.')
    path=a.output/'receipt.json';temp=path.with_suffix('.tmp');temp.write_text(json.dumps(q,separators=(',',':'))+'\n');temp.replace(path)
    assert r['passed'],r['receipt'].get('reason')
    d=r['receipt']['diagnostic'];assert d['host_calls']and d['end_frame']-d['settled_frame']>=64
    print('CELESTE_FULL_BGM_TRACE',len(d['registers']),len(d['host_calls']),d['render_disabled_frames'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
