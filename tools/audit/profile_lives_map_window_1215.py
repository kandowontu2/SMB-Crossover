"""Watch the physical map range after the guest reset and before lives."""
import json,sys
from pathlib import Path
import profile_lives_before_card_1215 as B

T=B.T
HOOK='''
local window={hits=0,examples={},tasks={}}
qm.window=window
emu.addMemoryCallback(guarded(function(a)
 if not lifeArmed or lifeSeen then return end
 local p=emu.convertAddress(a)
 if p and p.memType==emu.memType.nesPrgRom and p.address==10*8192+0x260 then
  assert(not window.start)
  window.start=frame
 end
end),emu.callbackType.exec,0xa260)
emu.addMemoryCallback(guarded(function(a)
 if not window.start or lifeSeen then return end
 local p=emu.convertAddress(a)
 if p and p.memType==emu.memType.nesPrgRom and p.address==3*8192+0x121e then
  window.tasks[#window.tasks+1]={frame,r(0x73f),window.hits}
 end
end),emu.callbackType.exec,0xb21e)
for _,op in ipairs({emu.callbackType.read,emu.callbackType.write})do
 emu.addMemoryCallback(guarded(function(a)
  if not window.start or lifeSeen then return end
  local p=emu.convertAddress(a)
  if not p or p.memType~=emu.memType.nesWorkRam or p.address<0x51 or p.address>=0x871 then return end
  window.hits=window.hits+1
  if window.hits<=8 then
   window.examples[window.hits]={frame,op,a,emu.getState()['cpu.pc'],r(0x773),r(0x73f)}
  end
 end),op,0x6000,0xffff)
end
'''

def run(names):
    raw=T.B.ROM.read_bytes()
    sha=T.H(raw)
    script=T.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and (T.B.SHARED/'candidate.nes').read_bytes()==raw
    path=Path('build/global-lag-1214/dispatch.json')
    data=json.loads(path.read_bytes())
    group=data.setdefault('map_window_1215',{}).setdefault(sha,{})
    roster=T.Q.R.PREV.roster(raw)
    if names==['remaining']:names=[n for n in roster if n not in group]
    try:
        for name in names:
            lua=B.Base.Lives.controller(raw,roster[name],transition=True,settled=True,foot=True)
            shot="print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))"
            mark='local task=coroutine.create(function()'
            assert lua.count(shot)==2 and lua.count(mark)==1
            script.write_text(lua.replace(shot,'-- no images').replace(mark,HOOK+mark),encoding='utf8')
            obs=T.B.Native.run(script,T.B.ROM,T.B.SHARED/'capture',sha,180)
            assert obs['passed'] and not obs['images'],obs['receipt'].get('reason')
            q=obs['receipt']['qm']
            row=q['window']
            row.update(script=obs['script_SHA256'],owner=q['lives_entry']['owner'],
                       phases=q['controller_frame_phases'])
            assert row['owner']==0 or row.get('start') and row.get('tasks'),(name,row)
            group[name]=row
            path.write_text(json.dumps(data))
            print(name,row['hits'],row['examples'],flush=True)
    finally:
        script.write_bytes(idle)

if __name__=='__main__':run(sys.argv[1:])
