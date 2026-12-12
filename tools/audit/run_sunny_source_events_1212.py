"""Read original Sunny song requests under natural controller gameplay."""
from unittest.mock import patch
from pathlib import Path
import json
import run_sunny_music_source_1212 as Original

OUT=Original.ROOT/'build/sunny-source-events-1212/receipt.json'

def controller():
    text=Original.LUA.replace('local MAX_FRAMES=360','local MAX_FRAMES=3600',1)
    text=text.replace('local sites={}','local songs={}\nlocal sites={}',1)
    observer='''
emu.addMemoryCallback(function()
 local s=emu.getState();local bank=physical(0xadad)
 if bank~=61 then return end
 local sp=s['cpu.sp'];local call=read(0x100+((sp+1)&255))+256*read(0x100+((sp+2)&255))+1
 local parent=read(0x100+((sp+3)&255))+256*read(0x100+((sp+4)&255))+1
 songs[#songs+1]={frame=frame,index=s['cpu.a'],data_bank=read(0x2a),saved_bank=read(0x42),caller=call,parent=parent}
 assert(#songs<=200,'Original song-request bound')
end,emu.callbackType.exec,0xadad)
'''
    text=text.replace('for a=0x4000,0x4017 do',observer+'\nfor a=0x4000,0x4017 do',1)
    text=text.replace('emu.setInput({start=pulse},0)','emu.setInput({start=pulse,right=frame>=200},0)',1)
    text=text.replace('total_APU_writes=totalWrites,','songs=songs,total_APU_writes=totalWrites,',1)
    return text

def main():
    with patch.multiple(Original,OUT=OUT,LUA=controller(),MAX_FRAMES=3600):Original.main()
    q=json.loads(OUT.read_bytes());q['scope']='Original supplied ROM, three Start pulses then continuous Right,3600physicalframes. Song-bank/index/caller observations only; lifecycle names require source context.'
    q['source_SHA256']=Original.digest(Path(__file__).read_bytes())
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('Original Sunny requests',q['observation'].get('songs'),flush=True)

if __name__=='__main__':main()
