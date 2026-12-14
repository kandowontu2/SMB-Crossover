"""Actual mapped MM2 starts, local gameplay only, no captures."""
import json,sys
import compose_quick_host_1213 as C
import run_parodius_rooms_1212 as R

B,H=R.B,C.H
OBS='''
local qm={requests={},ticks=0,scoreReads=0,entries=0,cost=0,peak=0,frames=0}
local qStart=nil
local function bankAt(pc)
 local v=emu.convertAddress(pc)
 return v and v.memType==emu.memType.nesPrgRom and v.address//8192 or -1
end
'''
WATCH='''
emu.addMemoryCallback(guarded(function(pc)
 if bankAt(pc)==50 then qm.entries=qm.entries+1 end
end),emu.callbackType.exec,0xc4b4)
emu.addMemoryCallback(guarded(function(pc)
 if bankAt(pc)==126 and r(0x771)==1 and r(0x773)==3 then qStart=emu.getState()['cpu.cycleCount'] end
end),emu.callbackType.exec,0x915b)
emu.addMemoryCallback(guarded(function(pc)
 if qStart and bankAt(pc)==126 then
  local dt=emu.getState()['cpu.cycleCount']-qStart
  qm.cost=qm.cost+dt
  qm.peak=math.max(qm.peak,dt)
  qm.frames=qm.frames+1
  qStart=nil
 end
end),emu.callbackType.exec,0x916c)
emu.addMemoryCallback(guarded(function(pc)
 if bankAt(pc)~=9 then return end
 assert(bankAt(0x8000)==104 and bankAt(0xc000)==50,'MM2 window')
 if pc==0xa003 then
  qm.requests[#qm.requests+1]=emu.getState()['cpu.a']
 else qm.ticks=qm.ticks+1 end
end),emu.callbackType.exec,0xa000,0xa003)
emu.addMemoryCallback(guarded(function(pc)
 if bankAt(0x8000)==104 and bankAt(0xa000)==9 then qm.scoreReads=qm.scoreReads+1 end
end),emu.callbackType.read,0x91cc,0x92ae)
'''

def controller(image,row,room):
    text=R.Open.controller(image,row)
    text=R.one(text,'local function finish(ok,why)',OBS+'\nlocal function finish(ok,why)')
    text=R.one(text,'audio=audio,phases=phases,','qm=qm,audio=audio,phases=phases,')
    text=R.one(text,'local function frames(n)',WATCH+'\nlocal function frames(n)')
    if room!=0x25:
        text=R.one(text,'r(0x754)==5','r(0x754)==%d'%(room&31))
        text=R.one(text,"for i=0,5 do assert(r(0x10+i)==0,'Enemy entered empty profile')end",
                   "assert(r(0x753)==%d and r(0x746)==%d,'Expected scene')"%(room>>5,3 if room==0x2b else 0))
        text=R.one(text,'#audio.frames<=192','#audio.frames<=320')
    R.PREV.LuaRuntime().compile(text)
    return text

def main():
    raw=B.ROM.read_bytes()
    baseline='--baseline' in sys.argv
    fast='--fast' in sys.argv
    image=raw if baseline else C.compose(raw,fast)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    roster=R.PREV.roster(image)
    q=dict(passed=False,candidate=H(image),cases=[])
    try:
        for name in (('QUICK MAN',) if baseline else ('QUICK MAN','BASS','ROLL','LITTLE MAC')):
            for role in range(5 if name=='QUICK MAN' else 1):
                scene,room=R.scene(image,role)
                target.write_bytes(scene)
                script.write_text(controller(scene,roster[name],room),encoding='utf8')
                result=B.Native.run(script,target,B.SHARED/'capture',H(scene),120,long_no_capture=True)
                obs=result.pop('receipt')
                assert result['passed'] and not result['images'] and not result['outputs_written'],(name,room,obs.get('reason'),obs.get('qm'))
                qm=obs['qm']
                row=dict(name=name,role=role,qm=qm,main=obs['measured_Main'],lag=obs['native_lag_NMI'],
                         trace=H(json.dumps([f['events'] for f in obs['audio']['frames'][:64]]).encode()))
                q['cases'].append(row)
                print(row,flush=True)
                assert qm['frames']>=64
                if name=='QUICK MAN' and not baseline:
                    assert qm['requests'][-1]==(6,7,0,11,23)[role] and qm['ticks']>=64
                    if not role:assert qm['scoreReads']>0
                else:assert not qm['requests'] and not qm['ticks']
        q['passed']=True
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)
        assert B.ROM.read_bytes()==raw and B.check(B.ROM)==guard
        (C.OUT/('baseline.json' if baseline else 'fast.json' if fast else 'native.json')).write_text(json.dumps(q)+'\n')

if __name__=='__main__':main()
