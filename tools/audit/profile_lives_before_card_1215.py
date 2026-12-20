"""Mesen controller-only cycle attribution from confirm through card entry."""
import json,sys
from pathlib import Path
import profile_lives_exit_native_1215 as Base

T=Base.T
HOOK='''
local pre={frames={},top={},covered=0}
qm.preCard=pre
local previousPre=nil
emu.addMemoryCallback(guarded(function(a)
 if not lifeArmed or pre.done then return end
 local row=pre.frames[#pre.frames]
 if row and row.frame==frame and not row.pad then row.pad=row.cycles end
end),emu.callbackType.read,0x4016)
emu.addMemoryCallback(guarded(function(a)
 if not lifeArmed or pre.done then return end
 local now=emu.getState()['cpu.cycleCount']
 if previousPre then
  local delta=now-previousPre.start
  local old=previousPre.bucket
  old.cycles=old.cycles+delta
  old.regions[previousPre.key]=(old.regions[previousPre.key] or 0)+delta
  pre.covered=pre.covered+delta
 end
 if lifeSeen or (a==0xb3f0 and emu.convertAddress(a).address==3*8192+0x13f0) then
  pre.done=now
  for _,row in ipairs(pre.frames) do
   local ranked={}
   for k,v in pairs(row.regions) do ranked[#ranked+1]={k,v} end
   table.sort(ranked,function(l,r)return l[2]>r[2]end)
   row.regions={}
   for i=1,math.min(12,#ranked) do row.regions[i]=ranked[i] end
  end
  return
 end
 local row=pre.frames[#pre.frames]
 if not row or row.frame~=frame then
  row={frame=frame,cycles=0,regions={},mode=r(0x771),task=r(0x773),screen=r(0x73f)}
  pre.frames[#pre.frames+1]=row
 end
 local p=emu.convertAddress(a)
 local key=string.format('%d/%d/%04X',p and p.memType or -1,p and p.address//8192 or -1,a&0xffe0)
 previousPre={key=key,bucket=row,start=now}
end),emu.callbackType.exec,0,0xffff)
'''

def run(names,component=None):
    raw=T.B.ROM.read_bytes()
    original=raw
    sha=T.H(raw)
    script=T.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and (T.B.SHARED/'candidate.nes').read_bytes()==raw
    target=T.B.SHARED/'candidate.nes' if component else T.B.ROM
    if component:
        raw=component.compose(original)
        assert component.inverse(raw)==original
        sha=T.H(raw)
    path=Path('build/global-lag-1214/dispatch.json')
    data=json.loads(path.read_bytes())
    group=data.setdefault('before_card_costs_1215',{}).setdefault(sha,{})
    try:
        if component:target.write_bytes(raw)
        for name in names:
            lua=Base.Lives.controller(raw,T.Q.R.PREV.roster(raw)[name],transition=True,settled=True,foot=True)
            shot="print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))"
            mark='local task=coroutine.create(function()'
            assert lua.count(shot)==2 and lua.count(mark)==1
            script.write_text(lua.replace(shot,'-- no images').replace(mark,HOOK+mark),encoding='utf8')
            obs=T.B.Native.run(script,target,T.B.SHARED/'capture',sha,180)
            assert obs['passed'] and not obs['images'],obs['receipt'].get('reason')
            q=obs['receipt']['qm']
            pre=q['preCard']
            assert abs(pre['done']-q['lives_entry']['cycle'])<10
            assert 0<=pre['done']-q['confirm_cycle']-pre['covered']<600
            pre['input_free']=q['controller_frame_phases']['before_lives']['input_free_frames']
            pre['script']=obs['script_SHA256']
            group[name]=pre
            path.write_text(json.dumps(data))
            print(name,pre['input_free'],pre['covered'],flush=True)
    finally:
        script.write_bytes(idle)
        if component:target.write_bytes(original)

if __name__=='__main__':
    if sys.argv[1]=='--late':
        import study_lives_late_map_1215 as Late
        run(sys.argv[2:],Late)
    elif sys.argv[1]=='--fill':
        import study_lives_late_fill_1215 as Fill
        run(sys.argv[2:],Fill)
    else:run(sys.argv[1:])
