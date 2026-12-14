"""Compare Samus and Rogue Dawn on the two sides of the RCR music mount."""
import json
from pathlib import Path
from unittest.mock import patch
from run_dk_music_1213 import B,H,Q,native

PARENT='797bde6e112f138dacc45ff92c448ba5c2378cf653879bd017d9dc01de83e813'
OUT=Path('build/rcr-controls-1213')
WATCH="""
qm={maps=0,old=0,live=0,apu=0,hash=2166136261}
emu.addMemoryCallback(guarded(function(pc,v)
 qm.maps=qm.maps+1
 if v==0x8e or v==0x92 then qm.old=qm.old+1 end
 if v>=0x8f and v<=0x91 then qm.live=qm.live+1 end
end),emu.callbackType.write,0x5114,0x5117)
local function sample(pc,v)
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
        for name in ('SAMUS ARAN','ROGUE DAWN'):
            for role in range(5):
                scene,room=Q.R.scene(image,role)
                target.write_bytes(scene)
                with patch.object(Q,'WATCH',WATCH):
                    text=Q.controller(scene,roster[name],room)
                obs=native(script,target,scene,text)
                d=obs['qm']
                print(name,role,d,flush=True)
                assert d['maps'] and d['apu'] and not d['old']
                rows.append(dict(name=name,role=role,**d))
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    return rows

if __name__=='__main__':
    import sys
    raw=B.ROM.read_bytes()
    OUT.mkdir(parents=True,exist_ok=True)
    if '--candidate' in sys.argv:
        import compose_rcr_music_1213 as C
        if '--bt' in sys.argv:import compose_battletoads_music_1213 as C
        image,_=C.build(raw)
        prior=json.loads((OUT/'baseline.json').read_bytes())
        rows=run(image)
        assert prior['parent']==H(raw) and prior['rows']==rows
        (OUT/'comparison.json').write_text(json.dumps(dict(candidate=H(image),rows=rows))+'\n')
    else:
        (OUT/'baseline.json').write_text(json.dumps(dict(parent=H(raw),rows=run(raw)))+'\n')
