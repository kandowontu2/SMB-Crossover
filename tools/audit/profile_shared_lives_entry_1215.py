"""Read-only controller-start profiler. Keep only hot instructions per Main."""
import json,sys
import profile_lives_exit_native_1215 as Trace

HOOK='''
local bucket=nil
local count={}
local function finishBucket()
 if not bucket then return end
 local top={}
 for key,n in pairs(count) do table.insert(top,{key,n}) end
 table.sort(top,function(a,b) if a[2]==b[2] then return a[1]<b[1] end return a[2]>b[2] end)
 while #top>16 do table.remove(top) end
 bucket.top=top
 bucket.cycles=emu.getState()['cpu.cycleCount']-bucket.start
 bucket=nil
end
emu.addMemoryCallback(guarded(function(a)
 if not lifeArmed then return end
 if lifeSeen or a==0x82be or a==0x82d0 then finishBucket();return end
 if a==0x82d9 then
  finishBucket()
  count={}
  bucket={start=emu.getState()['cpu.cycleCount'],frame=frame,mode=r(0x771),task=r(0x773),screen=r(0x73f)}
  qm.entry_hot=qm.entry_hot or {}
  table.insert(qm.entry_hot,bucket)
 end
 if bucket then
  local p=emu.convertAddress(a)
  local k=string.format('%d:%d:%04x',p and p.memType or -1,p and p.address//8192 or -1,a)
  count[k]=(count[k] or 0)+1
 end
end),emu.callbackType.exec,0,0xffff)
'''

def run(names):
    T=Trace.T
    raw=T.B.ROM.read_bytes()
    path=Trace.ROOT/'build/global-lag-1214/dispatch.json'
    ledger=json.loads(path.read_bytes())
    group=ledger.setdefault('entry_hot_1215',{}).setdefault(T.H(raw),{})
    script=T.B.SHARED/'controller.lua'
    target=T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    try:
        for name in names:
            row=T.Q.R.PREV.roster(raw)[name]
            lua=Trace.Lives.controller(raw,row,transition=True,settled=True)
            shot="print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))"
            mark='local lifeArmed,lifeSeen,lifeNmi,lifeReady,lifeFrames=false,false,false,false,0'
            assert lua.count(shot)==2 and lua.count(mark)==1
            script.write_text(lua.replace(shot,'-- no images').replace(mark,mark+'\n'+HOOK),encoding='utf8')
            outcome=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(raw),180)
            assert outcome['passed'] and not outcome['images']
            q=outcome['receipt']['qm']
            rows=q['entry_hot']
            assert rows and all('cycles' in x for x in rows)
            group[name]=dict(updates=rows,phases=q['controller_frame_phases'],script=outcome['script_SHA256'])
            print(name,[(x['screen'],x['cycles'],x['top'][:1]) for x in rows],flush=True)
            path.write_text(json.dumps(ledger))
    finally:
        script.write_bytes(idle)

if __name__=='__main__':
    run(sys.argv[1:])
