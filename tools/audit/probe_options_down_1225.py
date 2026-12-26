"""Root controller-only Options Down NMI/rendering diagnostic."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import run_sound_menu_current_1130 as Menu
import wait_for_native_title_1214 as Title
import capture_lives_native_1214 as C

H=lambda b:sha256(b).hexdigest()
PIN='eb8c67e81a75412708f2d881d117e370692ee0efd7f50ed32e1e84769e233aa0'


def controller(raw):
    text=Menu.controller(raw)
    text=text.replace('local results={}',"local results={}\nlocal diag={armed=false,NMIs={},mask_writes={},inputs={},visible_mask_enables=0,visible_mask_disables=0}",1)
    text=text.replace('characters=#results,results=results,','characters=#results,results=results,diagnostic=diag,',1)
    text=text.replace("scope='Controller-only37 overworld Sound Test selections, one audio tick per NMI,30 static pixel checks each. No all-track waveform or gameplay claim.'",
        "scope='Actual Options Down transitions: queued bytes, normal NMI and rendering-enable beam position. No emulated state writes or image files.'",1)
    start=text.index('local task=coroutine.create(function()');end=text.index('\nemu.addEventCallback(guarded(function()\n frame=',start)
    task='''
local currentNmi=nil
local function d(a)return emu.read(a,emu.memType.nesDebug)end
local function focus()return emu.read(0x1eb9,emu.memType.nesWorkRam)end
emu.addMemoryCallback(guarded(function()
 if not diag.armed then return end
 local s=emu.getState();local q={frame=frame,cycle=s['cpu.cycleCount'],line=s['ppu.scanline'],
  busy=d(0x139),mode=emu.read(L.CrossoverMenuState&8191,emu.memType.nesWorkRam),
  queue_offset=d(0x4ae),queue_control=d(0x774),queue_first=d(0x4af),focus=focus(),mask_enables={}}
 diag.NMIs[#diag.NMIs+1]=q;currentNmi=q
end),emu.callbackType.exec,L.NonMaskableInterrupt)
emu.addMemoryCallback(guarded(function(a,v)
 if not diag.armed then return end
 local s=emu.getState();local p=emu.convertAddress(s['cpu.pc']);local line=s['ppu.scanline']
 local row={frame=frame,cycle=s['cpu.cycleCount'],line=line,value=v,PC=s['cpu.pc'],
  physical_type=p and p.memType,physical_address=p and p.address}
 assert(#diag.mask_writes<512,'Bounded mask events');diag.mask_writes[#diag.mask_writes+1]=row
 if line>=0 and line<240 then
  if v&24==0 then diag.visible_mask_disables=diag.visible_mask_disables+1
  else diag.visible_mask_enables=diag.visible_mask_enables+1 end
 end
 if v&24~=0 and currentNmi then currentNmi.mask_enables[#currentNmi.mask_enables+1]=row end
end),emu.callbackType.write,0x2001)
local task=coroutine.create(function()
 wait(420);press('down');press('start')
 assert(emu.read(L.CrossoverMenuState&8191,emu.memType.nesWorkRam)==4,'Actual Options opens')
 wait(12);diag.armed=true
 for i=1,8 do
  diag.inputs[#diag.inputs+1]={frame=frame,focus_before=focus()};press('down')
  diag.inputs[#diag.inputs].focus_after=focus();wait(2)
 end
 wait(4);diag.armed=false;finish(true,'Eight actual Options Down transitions');return
end)
'''
    return Title.apply(text[:start]+task+text[end:])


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
        script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'])
    path=a.output/'receipt.json';temp=path.with_suffix('.tmp');temp.write_text(json.dumps(q,separators=(',',':'))+'\n');temp.replace(path)
    assert r['passed'],r['receipt'].get('reason')
    d=r['receipt']['diagnostic'];print('OPTIONS_DOWN',len(d['inputs']),d['visible_mask_enables'],d['visible_mask_disables'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
