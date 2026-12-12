"""Wait naturally at the supplied Sunny stage start to observe low-time music."""
from unittest.mock import patch
from pathlib import Path
import json
import run_sunny_source_events_1212 as Events

O=Events.Original
OUT=O.ROOT/'build/sunny-source-timer-1212/receipt.json'

def main():
    text=Events.controller().replace('local MAX_FRAMES=3600','local MAX_FRAMES=12000',1)
    text=text.replace('right=frame>=200','right=false',1)
    text=text.replace('sites=rows','sites={}',1)
    text=text.replace('local songs={}','local updates=0\nlocal tempos={}\nlocal songs={}',1)
    text=text.replace('for a=0x4000,0x4017 do',"emu.addMemoryCallback(function() if physical(0xae69)==61 then updates=updates+1 end end,emu.callbackType.exec,0xae69)\nfor a=0x4000,0x4017 do",1)
    text=text.replace('songs=songs,total_APU_writes=totalWrites,','songs=songs,tempos=tempos,total_APU_writes=totalWrites,',1)
    text=text.replace('frame=frame+1',"frame=frame+1\n if frame%600==0 then tempos[#tempos+1]={frame,updates,read(0x159),read(0x178),read(0x179)}end",1)
    text=text.replace('parent=parent}',"parent=parent,stack={read(0x100+((sp+5)&255)),read(0x100+((sp+6)&255)),read(0x100+((sp+7)&255)),read(0x100+((sp+8)&255))},area_pointer=read(0x6b)+256*read(0x6c)}",1)
    with patch.multiple(O,OUT=OUT,LUA=text,MAX_FRAMES=12000):O.main()
    q=json.loads(OUT.read_bytes());q['scope']='Original supplied ROM, three Start pulses then no movement,12000physicalframes. Song-bank/index/caller and tempo observations only; no scripted queue/RAM/ROM changes.'
    q['source_SHA256']=O.digest(Path(__file__).read_bytes())
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('Original Sunny timer requests',q['observation'].get('songs'),flush=True)

if __name__=='__main__':main()
