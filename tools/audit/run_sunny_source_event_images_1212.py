"""Two bounded stills identify the natural original life-loss/game-over events."""
from pathlib import Path
import json
import base64
import run_sunny_source_events_1212 as E

O=E.Original
OUT=O.ROOT/'build/sunny-source-event-images-1212'
B64=r'''
local abc='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
local function base64(data)
 return ((data:gsub('.',function(x)
 local n=x:byte();local s='';for k=8,1,-1 do s=s..(n%2^k-n%2^(k-1)>0 and '1'or'0')end;return s
 end)..'0000'):gsub('%d%d%d?%d?%d?%d?',function(x)
 if #x<6 then return ''end;local c=0;for i=1,6 do c=c+(x:sub(i,i)=='1'and 2^(6-i)or 0)end
 return abc:sub(c+1,c+1)end)..({'','==','='})[#data%3+1])
end
'''

def main():
    raw=O.ROM.read_bytes();assert O.digest(raw)==O.PIN
    target,script=O.SHARED/'candidate.nes',O.SHARED/'controller.lua'
    installed=O.B.ROM.read_bytes();idle=script.read_bytes();guard=O.B.check(O.B.ROM)
    assert target.read_bytes()==installed and not guard['matching_patch_files']
    text=E.controller().replace('local MAX_FRAMES=3600','local MAX_FRAMES=1800',1)
    text=text.replace('local frame=0',B64+'\nlocal frame=0',1)
    text=text.replace('sites=rows','sites={}',1)
    text=text.replace('frame=frame+1',"frame=frame+1\n if frame==550 or frame==1730 then print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))end",1)
    q=dict(passed=False,ROM_SHA256=O.PIN,scope='Exact original ROM; controller only, two stills at life-loss and terminal event, no video or image sequence.')
    try:
        target.write_bytes(raw);script.write_text(text.replace('@@PIN@@',O.PIN),encoding='utf8')
        result=O.B.Native.run(script,target,O.SHARED/'capture',O.PIN,120)
        images=result.pop('images');assert result['passed']and len(images)==2
        OUT.mkdir(parents=True,exist_ok=True)
        for name,row in zip(('life-loss','game-over'),images,strict=True):
            (OUT/(name+'.png')).write_bytes(base64.b64decode(row.pop('base64')))
        q.update(passed=True,result=result,images=images,source_SHA256=O.digest(Path(__file__).read_bytes()))
    finally:
        target.write_bytes(installed);script.write_bytes(idle)
        assert O.B.ROM.read_bytes()==target.read_bytes()==installed and O.B.check(O.B.ROM)==guard
        OUT.mkdir(parents=True,exist_ok=True);(OUT/'receipt.json').write_text(json.dumps(q,separators=(',',':'))+'\n')

if __name__=='__main__':main()
