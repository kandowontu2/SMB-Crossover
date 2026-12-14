"""Compare Mesen menu, loading and walk frames on original vs repacked graphics."""
from unittest.mock import patch
import json
from run_mini_music_1214 import B,Q,G,H,native
from compact_cv3_music_pages_1214 import build,archive,overlay,ROOT
OUT=ROOT/'build/cv3-native-1214'
WATCH="""
local upper=0
emu.addMemoryCallback(guarded(function(pc,v) upper=v&3 end),emu.callbackType.write,0x5130)
emu.addMemoryCallback(guarded(function(pc,v)
 local page=(upper<<8)|v
 if page>=460 and page<=493 then body.pages[page]=true end
end),emu.callbackType.write,0x5120,0x512b)
emu.addEventCallback(guarded(function()
 local h=2166136261
 for _,v in ipairs(emu.getScreenBuffer())do h=((h~v)*16777619)&0xffffffff end
 body.frames[#body.frames+1]=h
end),emu.eventType.endFrame)
"""
def main():
    raw=B.ROM.read_bytes()
    _,parts=archive()
    image=overlay(build(raw,b''.join(parts))[0])
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    assert not B.check(B.ROM)['matching_patch_files']
    roster=Q.R.PREV.roster(raw)
    result={}
    try:
        for name in ('GRANT','SYPHA','ALUCARD'):
            pair=[]
            for data in (raw,image):
                target.write_bytes(data)
                with patch.object(Q,'OBS',Q.OBS+'\nlocal body={pages={},frames={}}\n'),patch.object(Q,'WATCH',WATCH):
                    t=Q.controller(data,roster[name],0x25)
                t=G.one(t,'qm=qm,audio=audio','qm=body,audio={}')
                d=native(script,target,data,t)['qm']
                print(name,len(d['frames']),d['pages'],flush=True)
                assert d['pages'] and len(d['frames'])>=64
                pair.append(d)
            a,b=pair
            assert max(map(int,b['pages']))<476
            assert a['frames']==b['frames'],[i for i,(x,y) in enumerate(zip(a['frames'],b['frames']))if x!=y][:12]
            result[name]=dict(frames=len(a['frames']),before=a['pages'],after=b['pages'],
                              digest=H(json.dumps(a['frames']).encode()))
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(dict(parent=H(raw),candidate=H(image),
        passed=True,checks=result,scope='Frame hashes up to end of opening walk, no new music routing.'),indent=2)+'\n')
if __name__=='__main__':main()
