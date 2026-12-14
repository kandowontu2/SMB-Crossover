"""Compare every displayed frame from boot to Zelda II Link's opening walk."""
import json
from unittest.mock import patch
from run_dk_music_1213 import B,Q,native
from compact_z2_music_pages_1214 import OUT,ROM,H,sample
WATCH="""
qm={screens={},poses=0}
emu.addMemoryCallback(guarded(function(pc)
 if bankAt(pc)==69 then qm.poses=qm.poses+1 end
end),emu.callbackType.exec,0xa4cf)
emu.addEventCallback(guarded(function()
 local h=2166136261
 for _,v in ipairs(emu.getScreenBuffer())do h=((h~v)*16777619)&0xffffffff end
 qm.screens[#qm.screens+1]=h
end),emu.eventType.endFrame)
"""
def run():
    raw=ROM.read_bytes()
    image,_=sample()
    shared,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and shared.read_bytes()==raw
    assert not B.check(B.ROM)['matching_patch_files']
    rows=[]
    try:
        for data in (raw,image):
            row=Q.R.PREV.roster(data)['ZELDA II LINK']
            with patch.object(Q,'WATCH',WATCH):
                text=Q.controller(data,row,0x25)
            shared.write_bytes(data)
            obs=native(script,shared,data,text)['qm']
            print(H(data),len(obs['screens']),obs['poses'],flush=True)
            assert obs['poses']>=64 and len(obs['screens'])>=64
            rows.append(obs)
    finally:
        shared.write_bytes(raw)
        script.write_bytes(idle)
    a,b=rows
    diff=[i for i,(x,y) in enumerate(zip(a['screens'],b['screens'],strict=True)) if x!=y]
    print('Different frames',len(diff),diff[:12])
    assert not diff and a==b
    q=dict(parent=H(raw),candidate=H(image),passed=True,frames=len(a['screens']),poses=a['poses'],
           screen_hash=H(json.dumps(a['screens']).encode()),scope='Mesen boot to Link 2 opening 64 main ticks, complete screen hashes including selection. No captures.')
    (OUT/'native.json').write_text(json.dumps(q,indent=2)+'\n')
if __name__=='__main__':run()
