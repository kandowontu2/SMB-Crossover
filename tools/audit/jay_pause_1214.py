"""Physical Start and B check during Jay's 1-1 opening."""
from music_eight_1214 import T,S,OUT,ROM,patch,json

WATCH="""
qm={paused=0,notes=0,resumed=0,shots=0}
emu.addMemoryCallback(guarded(function(a,v)
 if ticks<1 then return end
 if a==0x5007 and emu.getState()['cpu.pc']<0x8800 then
  qm.notes=qm.notes+1
  if qm.unpaused then qm.resumed=qm.resumed+1 end
 elseif a==0x5007 then qm.shots=qm.shots+1 end
end),emu.callbackType.write,0x5007)
"""

def run():
    image=ROM.read_bytes()
    raw=S.ROM.read_bytes()
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    try:
        target.write_bytes(image)
        with patch.object(T.Q,'WATCH',WATCH):
            scene=T.Q.controller(image,T.Q.R.PREV.roster(raw)['JAY MCCRAY'],0x25)
        scene=scene.replace('menuDone and active()','menuDone and not qm.hold and active()')
        scene=scene.replace('press(16);menuDone=true','''press(16);menuDone=true
 ready(function() return ticks>=15 end)
 qm.hold=true
 press(16)
 local before=qm.notes
 for i=1,36 do
  assert(r(0x777)&1~=0,'Pause remains active')
  qm.paused=qm.paused+1
  frames(1)
 end
 assert(qm.notes==before,'Bass is silent while paused')
 press(16)
 assert(r(0x777)&1==0,'Resumed')
 qm.hold=false
 qm.unpaused=true
 ''').replace('right=pad&1','b=ticks>=36 and ticks<40,right=pad&1')
        result=T.native(script,target,image,scene)['qm']
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    print(result)
    assert result['paused']==36 and result['resumed']>0
    (OUT/'pause.json').write_text(json.dumps(dict(image=S.H(image),result=result))+'\n')


if __name__=='__main__':run()
