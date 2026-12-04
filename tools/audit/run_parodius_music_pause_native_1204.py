"""Extend the frozen natural music opening with real Start pause/resume."""
from pathlib import Path
import json
from unittest.mock import patch

import run_parodius_music_smoke_native_1204 as Base

ORIGINAL = Base.controller
FLOW = r'''
 ready(function()return ticks>=32 end)
 pad=0;frames(2)
 press(16);ready(function()return r(0x777)&1~=0 end)
 local held=audio.ticks
 local heldBank=r(0x6f39);local heldPointer=r(0xde)+256*r(0xdf)
 local heldDac=emu.getState()['apu.dmc.outputLevel']
 frames(20)
 assert(audio.ticks==held,'Paused ordered decoder must not advance')
 assert(r(0x6f37)==0xf0,'Pause preserves music owner')
 assert(r(0x6f39)==heldBank and r(0xde)+256*r(0xdf)==heldPointer,
  'Pause preserves source cursor')
 assert(emu.getState()['apu.dmc.outputLevel']==heldDac,'Pause preserves DAC output')
 audio.pause={held_video_frames=20,ticks=held,stream=heldBank,pointer=heldPointer,DAC=heldDac}
 ready(function()return r(0x777)&0x80==0 end)
 press(16);ready(function()return r(0x777)&1==0 end)
 ready(function()return audio.ticks>=held+4 end)
 assert(r(0x6f37)==0xf0,'Resume preserves music owner')
 audio.pause.resumed_ticks=audio.ticks
 pauseDone=true
 while true do coroutine.yield()end
'''


def controller(raw,row,candidate):
    text=ORIGINAL(raw,row,candidate)
    old='local audio={ticks=0,frames={},acquires={},sampleReads=0,sampleReadPrefix={}}'
    assert text.count(old)==1
    text=text.replace(old,old+'\nlocal pauseDone=false',1)
    old='if ticks>=32 then'
    assert text.count(old)==1
    text=text.replace(old,'if ticks>=32 and pauseDone then',1)
    old=' while true do coroutine.yield()end'
    assert text.count(old)==1
    text=text.replace(old,FLOW,1)
    Base.Opening.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


if __name__=='__main__':
    try:
        with patch.object(Base,'controller',controller):Base.main()
    finally:
        if Base.OUT.exists():
            q=json.loads(Base.OUT.read_bytes())
            q['pause_adapter_SHA256']=Base.H(Path(__file__).read_bytes())
            q['scope']='Natural opening plus actual Start pause20 video frames/resume; ordered source events and native sample reads. Not all owner/area transitions.'
            Base.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
            print('PARODIUS_PAUSE_RECEIPT '+Base.H(Base.OUT.read_bytes()),flush=True)
