"""Compare Samus and Rogue Dawn on the two sides of the Bubble Bobble music mount."""
import json
from pathlib import Path
from unittest.mock import patch
from run_dk_music_1213 import B,H,Q,native

import compose_bubble_music_1213 as C
PARENT=C.PARENT
OUT=Path('build/bb-controls-1213')
WATCH="""
qm={maps=0,old=0,live=0,apu=0,hash=2166136261}
emu.addMemoryCallback(guarded(function(pc,v)
 qm.maps=qm.maps+1
 if v==0x8f or v==0x90 then qm.old=qm.old+1 end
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
                assert d['maps'] and d['apu']
                rows.append(dict(name=name,role=role,**d))
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    return rows

import run_metroid_low_1213 as Samus
def menu(raw):
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==B.ROM.read_bytes()
    watch="""
local samples={}
local count,hash=0,2166136261
local function log(pc,v)
 if active then count=count+1;hash=((hash~((pc<<8)|v))*16777619)&0xffffffff end
end
emu.addMemoryCallback(guarded(log),emu.callbackType.write,0x4000,0x4013)
emu.addMemoryCallback(guarded(log),emu.callbackType.write,0x5000,0x5015)
"""
    with patch.object(Samus,'WATCH',watch):text=Samus.controller(raw)
    text=text.replace('local count=kind','local choices=kind').replace('count-1','choices-1')
    text=text.replace("'selection'","'selection '..kind..'/'..cue..' got '..r('SoundTestKind')..'/'..emu.read(0x73cb,emu.memType.nesDebug)")
    text=text.replace("active=true;press('a')","count=0;hash=2166136261;active=true;press('a')").replace("active=false;press('start')","samples[#samples+1]={count,hash};active=false;press('start')").replace("minimum=minimum,seen=seen","samples=samples")
    try:
        target.write_bytes(raw)
        rows=native(script,target,raw,text)['results'][0]['samples']
        assert len(rows)==32 and all(a>0 for a,h in rows)
        return rows
    finally:
        target.write_bytes(B.ROM.read_bytes())
        script.write_bytes(idle)
if __name__=='__main__':
    import sys
    raw=B.ROM.read_bytes()
    assert H(raw)==PARENT
    candidate='--candidate' in sys.argv
    image=C.build(raw)[0] if candidate else raw
    OUT.mkdir(exist_ok=True,parents=True)
    report=dict(image=H(image),menu=menu(image),rooms=run(image))
    if candidate:
        prior=json.loads((OUT/'baseline.json').read_bytes())
        assert prior['image']==PARENT and prior['menu']==report['menu']
        for x,y in zip(prior['rooms'],report['rooms'],strict=True):
            assert all(x[k]==y[k] for k in ('name','role','apu','hash','maps')) and not y['old'],(x,y)
    (OUT/('comparison.json' if candidate else 'baseline.json')).write_text(json.dumps(report)+'\n')
