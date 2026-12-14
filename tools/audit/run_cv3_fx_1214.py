"""Observe the DMC sample bank across a real B-button attack."""
from run_cv3_music_1214 import B,Q,G,H,native,ROOT,ROM,build,cues,GROUPS,NAMES,sys,json,WATCH
from unittest.mock import patch
OUT=ROOT/'build/cv3-fx-1214'
WATCH+="""
cv.slots={}
cv.banks={}
cv.owner=0
cv.lost=0
local slot=nil
emu.addMemoryCallback(guarded(function(pc,v)
 if cv.mount==0 then return end
 if pc==0x4012 then
  slot=v
  cv.slots[v]=(cv.slots[v] or 0)+1
 elseif pc==0x4015 then
  if v&16==0 then slot=nil end
 elseif pc==0x715d and v>0 then cv.owner=cv.owner+1
 elseif pc==0x5117 and slot then
  cv.banks[v]=(cv.banks[v] or 0)+1
  if v~=253 then cv.lost=cv.lost+1 end
 end
end),emu.callbackType.write,0x4012,0x4015)
emu.addMemoryCallback(guarded(function(pc,v)
 if cv.mount==0 then return end
 if v>0 then cv.owner=cv.owner+1 end
end),emu.callbackType.write,0x715d)
emu.addMemoryCallback(guarded(function(pc,v)
 if cv.mount>0 and slot then
  cv.banks[v]=(cv.banks[v] or 0)+1
  if v~=253 then cv.lost=cv.lost+1 end
 end
end),emu.callbackType.write,0x5117)
"""
def run(image,installed=False):
    raw=ROM.read_bytes()
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw and not B.check(ROM)['matching_patch_files']
    if installed:
        assert image==raw
        target=ROM
    result=[]
    try:
        roster=Q.R.PREV.roster(raw)
        for i,name in enumerate(NAMES):
            for role in range(1):
                scene,room=Q.R.scene(image,role)
                if installed:assert scene==raw
                else:target.write_bytes(scene)
                setup,callbacks=WATCH.replace('BANK(pc)==5','emu.convertAddress(pc).address//8192==5').split('emu.addMemoryCallback',1)
                with patch.object(Q,'OBS',Q.OBS+setup),patch.object(Q,'WATCH','emu.addMemoryCallback'+callbacks):
                    text=Q.controller(scene,roster[name],room)
                text=G.one(text,'if ticks==48 then','if ticks==12 then pad=64 elseif ticks==16 then pad=0 end; if ticks==48 then')
                text=G.one(text,'{right=pad','{b=pad&64~=0,right=pad')
                text=G.one(text,"ticks==64 and phases[2].after.x>phases[2].before.x,'Right moves through the empty opening'","ticks==64,'Complete alternate room sample'")
                d=native(script,target,scene,G.one(text,'qm=qm,audio=audio','qm=cv,audio={}'))['qm']
                print(name,role,d,flush=True)
                assert d['ticks']>=64 and d['starts'][0]==cues(GROUPS[i]['cues'])[role] and d['pitch']
                result.append(dict(name=name,role=role,driver=d))
    finally:
        if not installed:target.write_bytes(raw)
        script.write_bytes(idle)
    return result
if __name__=='__main__':
    image,z=build(ROM.read_bytes())
    rows=run(image)
    OUT.mkdir(exist_ok=True)
    (OUT/'fx.json').write_text(json.dumps(dict(candidate=H(image),rooms=rows))+'\n')
