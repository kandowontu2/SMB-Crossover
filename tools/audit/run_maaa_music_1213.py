"""Compare Mario and Supermaaa timer-low and noise period writes after Start."""
import json
from pathlib import Path
from unittest.mock import patch
from run_dk_music_1213 import B,H,Q,native

PARENT='e958fa4d37d55601a73145e65d6dbcb4176c57747a3008209181e1e112a454e5'
OUT=Path('build/maaa-music-1213')
WATCH="""
qm={maps=0,apu=0,hash=2166136261}
emu.addMemoryCallback(guarded(function(pc,v)
 qm.maps=qm.maps+1


end),emu.callbackType.write,0x5114,0x5117)
local function sample(pc,v)
 if not menuDone or pc%4~=2 or pc>0x400e then return end
 qm.apu=qm.apu+1
 qm.hash=((qm.hash~((pc<<8)|v))*16777619)&0xffffffff
end
emu.addMemoryCallback(guarded(sample),emu.callbackType.write,0x4000,0x4013)
emu.addMemoryCallback(guarded(sample),emu.callbackType.write,0x5000,0x5015)
"""

def run(image):
    raw=B.ROM.read_bytes()
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert H(raw)==PARENT and idle.startswith(b'-- Shared Mesen queue idle.')
    assert target.read_bytes()==raw and not B.check(B.ROM)['matching_patch_files']
    roster=Q.R.PREV.roster(image)
    rows=[]
    try:
        for name in ('MARIO','SUPERMAAA MARIO'):
            for role in range(5):
                scene,room=Q.R.scene(image,role)
                target.write_bytes(scene)
                with patch.object(Q,'WATCH',WATCH):
                    text=Q.controller(scene,roster[name],room)
                obs=native(script,target,scene,text)
                d=obs['qm']
                print(name,role,d,flush=True)
                assert d['maps'] and d['apu']
                rows.append(dict(name=name,role=role,**d))
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    return rows

if __name__=='__main__':
    rows=run(B.ROM.read_bytes())
    same=[(a['apu'],a['hash'])==(b['apu'],b['hash']) for a,b in zip(rows[:5],rows[5:],strict=True)]
    print(same)
    assert all(a['apu']>0 for a in rows)
    assert all(same)
    (OUT/'rooms.json').write_text(json.dumps(dict(ROM=PARENT,rooms=rows,same=same),indent=2)+'\n')
