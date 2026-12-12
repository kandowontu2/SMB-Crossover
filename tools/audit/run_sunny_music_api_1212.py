"""Original Sunny native audio API input census; root's one Mesen queue."""
from unittest.mock import patch
from pathlib import Path
import json
import run_sunny_music_source_1212 as Source

EXTRA=r'''
local apis={calls={},updates=0}
for _,pc in ipairs({0xad17,0xad6f,0xadad,0xae69})do
 emu.addMemoryCallback(function()
  local at=emu.convertAddress(pc)
  if not at or at.memType~=emu.memType.nesPrgRom or at.address//8192~=61 then return end
  if pc==0xadad then apis.played=true end
  if pc==0xae69 then
   apis.updates=apis.updates+1
   if not apis.played or apis.recorded then return end
   apis.recorded=true
  end
  assert(#apis.calls<64,'API census bound')
  local s=emu.getState();local data=emu.convertAddress(0x8000)
  local row={pc=pc,frame=frame,a=s['cpu.a'],x=s['cpu.x'],y=s['cpu.y'],
   data_bank=data and data.address//8192 or -1,header={},ram={},scratch={}}
  for a=0x8000,0x802f do row.header[#row.header+1]=read(a)end
  for a=0x100,0x19a do row.ram[#row.ram+1]=read(a)end
  for _,a in ipairs({0x1b,0x1c,0x2a,0x40,0x42})do row.scratch[#row.scratch+1]={a,read(a)}end
  apis.calls[#apis.calls+1]=row
 end,emu.callbackType.exec,pc)
end
'''


if __name__=='__main__':
    text=Source.LUA.replace('for a=0x4000,0x4017 do',EXTRA+'\nfor a=0x4000,0x4017 do')
    text=text.replace('total_APU_writes=totalWrites,','APIs=apis,total_APU_writes=totalWrites,')
    with patch.multiple(Source,LUA=text,OUT=Source.ROOT/'build/sunny-music-api-1212/receipt.json'):
        Source.main()
        q=json.loads(Source.OUT.read_bytes())
        q['adapter_SHA256']=Source.digest(Path(__file__).read_bytes())
        Source.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
