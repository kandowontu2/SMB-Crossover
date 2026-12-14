"""Compare Mega Man and Proto Man on the two sides of the Prince music mount."""
import json
from pathlib import Path
from unittest.mock import patch
from run_dk_music_1213 import B,H,Q,native

PARENT='035fc60aa62f1f79946622b2a6925e166504ae6c16e38450e038277e7ee4a49f'
OUT=Path('build/mm3-controls-1213')
WATCH="""
qm={maps=0,old=0,live=0,apu=0,hash=2166136261}
emu.addMemoryCallback(guarded(function(pc,v)
 qm.maps=qm.maps+1
 if pc==0x5115 and v==0x8b then qm.old=qm.old+1 end
 if pc==0x5115 and v==0xc0 then qm.live=qm.live+1 end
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
        for name in ('MEGA MAN','PROTO MAN'):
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
def menu(raw,name):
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
    rows=Samus.Menu.read_rows(raw)
    names=[''.join(chr(v+48) if v<10 else chr(v+55) if v<36 else ' ' for v in r['name']).rstrip() for r in rows]
    hero=names.index(name)
    assert len(rows[hero]['native'])+len(rows[hero]['common'])==21
    text=text.replace('local i=5\n for n=2,i',f'local i={hero+1}\n for n=2,i').replace('14 or 18','14 or 21')
    assert f'local i={hero+1}\n for n=2,i' in text
    text=text.replace('local count=kind','local choices=kind').replace('count-1','choices-1')
    text=text.replace("'selection'","'selection '..kind..'/'..cue..' got '..r('SoundTestKind')..'/'..emu.read(0x73cb,emu.memType.nesDebug)")
    text=text.replace("active=true;press('a')","count=0;hash=2166136261;active=true;press('a')").replace("active=false;press('start')","samples[#samples+1]={count,hash};active=false;press('start')").replace("minimum=minimum,seen=seen","samples=samples")
    try:
        target.write_bytes(raw)
        rows=native(script,target,raw,text)['results'][0]['samples']
        assert len(rows)==35 and all(a>0 for a,h in rows)
        return rows
    finally:
        target.write_bytes(B.ROM.read_bytes())
        script.write_bytes(idle)
if __name__=='__main__':
    import sys
    raw=B.ROM.read_bytes()
    assert H(raw)==PARENT
    candidate='--candidate' in sys.argv
    poison='--poison' in sys.argv
    if poison:
        import component_mm3_merge_1213 as Merge
        candidate=True
        image=bytearray(Merge.build(raw))
        for bank,start,end in Merge.FREED:
            a=Merge.off(bank,start)
            image[a:a+end-start]=bytes([0])* (end-start)
        image=bytes(image)
    elif candidate:
        import compose_prince_music_1213 as C
        image=C.build(raw)[0]
    else:image=raw
    OUT.mkdir(exist_ok=True,parents=True)
    report=dict(image=H(image),menu={n:menu(image,n) for n in ("MEGA MAN","PROTO MAN")},rooms=run(image))
    if candidate:
        prior=json.loads((OUT/'baseline.json').read_bytes())
        assert prior['image']==PARENT and prior['menu']==report['menu']
        for x,y in zip(prior['rooms'],report['rooms'],strict=True):
            assert all(x[k]==y[k] for k in ('name','role','apu','hash','maps')) and not y['old'] and y['live'],(x,y)
    (OUT/('comparison.json' if candidate else 'baseline.json')).write_text(json.dumps(report)+'\n')
