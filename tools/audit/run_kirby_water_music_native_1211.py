"""Root-only water-theme timing stress through the genuine Music Test UI.

One aggregate records full native NMI cost, DMC reads and recursive-NMI
rejection over a complete source musical cycle. No per-frame state dumps,
captures, ROM installation or change to any existing emulator process.
"""
import argparse
import importlib
import json
from pathlib import Path
import re

import run_music_current_native_1204 as Base
import run_sound_menu_current_1130 as Menu
from run_kirby_smb3_music_native_1211 import once

ROOT=Base.ROOT
OUT=ROOT/'build/kirby-water-music-native-1211/receipt.json'


def controller(image,C):
    p=C.program();s=p['symbols'];bundle=Menu.E.W.Symbols.bundle()
    labels={name:Menu.E.W.address(bundle,name) for name in ('SoundTestIndex','SelectedCharacter')}
    sample=p['sample_layout']['Kirby']
    cfg=dict(init=s['KCallInit'],play=s['KCallPlay'],sample_first=sample['CPU'],
        sample_last=sample['CPU']+sample['bytes']-1,sample_data=list(sample['data']),labels=labels)
    text=Menu.controller(image)
    text='local W='+Base.O.G.Current.Cadence.Previous.Timing.value(cfg)+'\n'+text
    text=once(text,'local function finish(ok,why)',
        'local water={init_tracks={},play_calls=0,DMC_reads=0,DMC_starts=0,peak_play_call=0}\nlocal function finish(ok,why)')
    text=once(text,'characters=#results,results=results,captures=0,files_written=0',
        'water=water,characters=#results,results=results,captures=0,files_written=0')
    text,count=re.subn(r'local heroes=\{.*?\}\n',"local heroes={'KIRBY'}\n",text,count=1,flags=re.S)
    assert count==1
    text=once(text,' for i,name in ipairs(heroes)do',
        " for i=1,21 do press('down')end\n press('right')\n for i,name in ipairs(heroes)do")
    text=once(text,"r('SoundTestHero')==i-1 and r('SoundTestKind')==0",
        "r('SoundTestHero')==21 and r('SoundTestKind')==0 and emu.read(W.labels.SoundTestIndex,emu.memType.nesDebug)==1")
    text=once(text,"active=true;press('a');wait(240)","active=true;press('a');wait(5500)")
    text=once(text,'ticks==nmis and ticks>=270','ticks==nmis and ticks>=5500')
    text=once(text,"if active then nmis=nmis+1;nmiStart=emu.getState()['cpu.cycleCount']end",
        "if active then assert(not nmiStart,'No recursive audio NMI');nmis=nmis+1;nmiStart=emu.getState()['cpu.cycleCount']end")
    text=once(text,"if nmiStart then maxCycles=math.max(maxCycles,emu.getState()['cpu.cycleCount']-nmiStart);nmiStart=nil end",
        "if nmiStart then local elapsed=emu.getState()['cpu.cycleCount']-nmiStart;if elapsed>maxCycles then maxCycles=elapsed;water.peak_play_call=water.play_calls end;nmiStart=nil end")
    hooks=r'''
emu.addMemoryCallback(guarded(function()
 if not active or bank(W.init)~=108 then return end
 local a=emu.getState()['cpu.a'];water.init_tracks[#water.init_tracks+1]=a+1
 assert(a==43 and #water.init_tracks<=2,'Original water44 selected without repeated restart')
end),emu.callbackType.exec,W.init)
emu.addMemoryCallback(guarded(function()
 if not active or bank(W.play)~=108 then return end
 assert(emu.read(W.labels.SelectedCharacter,emu.memType.nesDebug)==13,'Real Kirby music owner')
 water.play_calls=water.play_calls+1
end),emu.callbackType.exec,W.play)
emu.addMemoryCallback(guarded(function(address,value)
 if not active or bank(address)~=109 then return end
 assert(W.sample_data[address-W.sample_first+1]==value,'Actual original DMC sample byte')
 water.DMC_reads=water.DMC_reads+1
end),emu.callbackType.read,W.sample_first,W.sample_last)
emu.addMemoryCallback(guarded(function(address,value)
 if active and value&16~=0 then water.DMC_starts=water.DMC_starts+1 end
end),emu.callbackType.write,0x4015)
'''
    text=once(text,'local function wait(n)',hooks+'\nlocal function wait(n)')
    text=once(text," finish(true,'Sustained sound menu all37')",
        " assert(water.play_calls>=5500 and #water.init_tracks==1 and water.DMC_reads>0 and water.DMC_starts>0,'Complete water stress with genuine sample activity')\n finish(true,'Kirby original water44 full-cycle native timing stress')")
    text=once(text,"scope='Controller-only37 overworld Sound Test selections, one audio tick per NMI,30 static pixel checks each. No all-track waveform or gameplay claim.'",
        "scope='Controller-only Kirby water44 for5500+ original plays; full native NMI timing includes OAM and DMC stalls, no recursive NMI, actual DMC bytes, static menu pixels. Gameplay VRAM producers and active scanline IRQ remain separate.'")
    Base.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def main(prepare=False):
    C=importlib.import_module('compose_kirby_smb3_host_1211')
    installed=Base.ROM.read_bytes();source=Path(C.__file__).read_bytes()
    image=C.compose(installed);assert C.inverse(image)==installed
    assert Path(C.__file__).read_bytes()==source
    text=controller(image,C)
    if prepare:
        print('WATER_NATIVE_CONTROLLER '+json.dumps(dict(passed=True,bytes=len(text.encode()),
            SHA256=C.H(text.encode()),candidate_SHA256=C.H(image),Mesen=False,ROM_files=0)),flush=True)
        return
    target,script=Base.SHARED/'candidate.nes',Base.SHARED/'controller.lua'
    assert set(Base.SHARED.iterdir())=={target,script} and target.read_bytes()==installed
    previous=script.read_bytes();guard=Base.check(Base.ROM)
    assert not guard['matching_patch_files']
    result=dict(passed=False,diagnostic_only=True,delivery_qualified=False,
        parent_SHA256=C.H(installed),candidate_SHA256=C.H(image),
        source_SHA256=C.H(Path(__file__).read_bytes()),composer_SHA256=C.H(source),
        captures=0,no_releases=True)
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(result,separators=(',',':'))+'\n')
    save()
    try:
        target.write_bytes(image);script.write_bytes(text.encode())
        observed=Base.Native.run(script,target,Base.SHARED/'capture',C.H(image),240,long_no_capture=True)
        result['result']=observed;save()
        assert observed['passed'] and not observed['images'] and not observed['outputs_written']
        result['passed']=True
        print('KIRBY_WATER_NATIVE '+json.dumps(dict(passed=True,
            candidate_SHA256=C.H(image),water=observed['receipt']['water'],
            playback=observed['receipt']['results']),separators=(',',':')),flush=True)
    except BaseException as error:
        result['failure']=repr(error);raise
    finally:
        script.write_bytes(previous);target.write_bytes(installed);save()
        assert Base.ROM.read_bytes()==target.read_bytes()==installed
        assert Base.check(Base.ROM)==guard and set(Base.SHARED.iterdir())=={target,script}


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--prepare',action='store_true')
    args=ap.parse_args();main(args.prepare)
