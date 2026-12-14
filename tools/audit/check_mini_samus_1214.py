"""Use the real Samus opening with a walk into the first enemy."""
from run_mini_music_1214 import B,C,Q,G,H,native
import json
OUT=C.ROOT/'build/mini-samus-1214'
WATCH="""
local death={frames={},seen={},calls=0}
local upper=0
emu.addMemoryCallback(guarded(function(pc,v) upper=v&3 end),emu.callbackType.write,0x5130)
emu.addMemoryCallback(guarded(function(pc,v)
 if pc>=0x5120 and pc<=0x512b and upper==0 and v>=110 and v<=113 then
  death.seen[v]=true
 end
end),emu.callbackType.write,0x5120,0x512b)
emu.addMemoryCallback(guarded(function(pc)
 if bankAt(pc)==10 and r(0x6009)<41 then death.calls=death.calls+1 end
end),emu.callbackType.exec,0xb0bf)
emu.addEventCallback(guarded(function()
 if death.calls>0 and #death.frames<43 then
  local h=2166136261
  for _,v in ipairs(emu.getScreenBuffer())do h=((h~v)*16777619)&0xffffffff end
  death.frames[#death.frames+1]=h
 end
end),emu.eventType.endFrame)
"""
def main():
    raw=B.ROM.read_bytes()
    image,_=C.build(raw)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    row=Q.R.PREV.roster(raw)['SAMUS ARAN']
    tests=[]
    try:
        for data in (raw,image):
            target.write_bytes(data)
            from unittest.mock import patch
            with patch.object(Q,'OBS',Q.OBS+WATCH.split('emu.addMemoryCallback',1)[0]),patch.object(Q,'WATCH','emu.addMemoryCallback'+WATCH.split('emu.addMemoryCallback',1)[1]):
                t=Q.controller(data,row,0x25)
            t = G.one(t,'qm=qm,audio=audio','qm=death,audio=audio')
            t=t.replace("if ticks>=64 then assert(ticks==64 and phases[2].after.x>phases[2].before.x,'Right moves through the empty opening');", "if #death.frames==43 then ")
            t=t.replace('phases[2].after=state();pad=0','phases[2].after=state();pad=1')
            t=t.replace("for i=0,5 do assert(r(0x10+i)==0,'Enemy entered empty profile')end","")
            t=t.replace('#audio.frames<=192','#audio.frames<=800').replace("audio=audio,phases=phases","audio={},phases=phases")
            d=native(script,target,data,t)['qm']
            print(d['calls'],len(d['frames']),d['seen'],flush=True)
            tests.append(d)
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    assert all(d['calls']==41 and len(d['frames'])==43 for d in tests)
    assert tests[0]['frames']==tests[1]['frames']
    assert set(tests[0]['seen'])=={'110','111','112','113'} and set(tests[1]['seen'])=={'110'}
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(dict(parent=H(raw),candidate=H(image),passed=True,tests=tests))+'\n')
if __name__=='__main__':main()
