"""Bounded actual loading/Main timing profile; no RAM writes or image files."""
from pathlib import Path
import argparse,importlib,json
import probe_jay_fifo_native_1215 as P


def controller(image,name):
    text=P.controller(image,name)
    marker='local stageStart=nil'
    assert text.count(marker)==1
    observer='''
local jayMainStart=nil
local function jayContext()
 local p=emu.convertAddress(emu.getState()['cpu.pc'])
 return {frame=frame,job=jayJob(),page=emu.read(8192+0x1fc6,emu.memType.nesWorkRam),
 count=emu.read(8192+0x1fc0,emu.memType.nesWorkRam),quota=emu.read(8192+0x1fc3,emu.memType.nesWorkRam),
 task=r(0x73f),disable=r(0x775),PC=emu.getState()['cpu.pc'],physical=p and p.address}
end
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if lifeArmed and not qm.first_stage_frame and p and p.memType==emu.memType.nesPrgRom and p.address//8192==126 then
  jayMainStart={cycle=emu.getState()['cpu.cycleCount'],context=jayContext()}
 end
end),emu.callbackType.exec,0x82d9)
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if jayMainStart and p and p.memType==emu.memType.nesPrgRom and p.address//8192==126 then
  local cost=emu.getState()['cpu.cycleCount']-jayMainStart.cycle
  local group=lifeSeen and 'loading' or 'before'
  qm.jay_Main_profile=qm.jay_Main_profile or {}
  local q=qm.jay_Main_profile[group] or {calls=0,total=0,maxima={}}
  q.calls=q.calls+1;q.total=q.total+cost
  if #q.maxima<12 or cost>q.maxima[#q.maxima].cycles then
   q.maxima[#q.maxima+1]={cycles=cost,start=jayMainStart.context,finish=jayContext()}
   table.sort(q.maxima,function(x,y)return x.cycles>y.cycles end)
   if #q.maxima>12 then table.remove(q.maxima)end
  end
  qm.jay_Main_profile[group]=q;jayMainStart=nil
 end
end),emu.callbackType.exec,0x82be)
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if jayMainStart and p and p.memType==emu.memType.nesPrgRom and p.address//8192==126 then
  local cost=emu.getState()['cpu.cycleCount']-jayMainStart.cycle
  local group=lifeSeen and 'loading' or 'before'
  qm.jay_Main_profile=qm.jay_Main_profile or {}
  local q=qm.jay_Main_profile[group] or {calls=0,total=0,maxima={}}
  q.calls=q.calls+1;q.total=q.total+cost
  if #q.maxima<12 or cost>q.maxima[#q.maxima].cycles then
   q.maxima[#q.maxima+1]={cycles=cost,start=jayMainStart.context,finish=jayContext()}
   table.sort(q.maxima,function(x,y)return x.cycles>y.cycles end)
   if #q.maxima>12 then table.remove(q.maxima)end
  end
  qm.jay_Main_profile[group]=q;jayMainStart=nil
 end
end),emu.callbackType.exec,0x82d0)
'''
    return text.replace(marker,observer+'\n'+marker,1)


def run(out,component,name):
    T=P.lives.T;raw=T.B.ROM.read_bytes();image=component.compose(raw)
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    lua=controller(image,name)
    try:
        target.write_bytes(image);script.write_text(lua,encoding='utf8')
        native=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),180)
    finally:script.write_bytes(idle);target.write_bytes(raw)
    assert T.B.ROM.read_bytes()==raw
    receipt=native.get('receipt') or {}
    proof=dict(passed=bool(receipt.get('passed')),source_only=False,installable=False,
        parent_SHA256=T.H(raw),candidate_SHA256=T.H(image),installed_unchanged=True,
        script_SHA256=native.get('script_SHA256'),source_SHA256=T.H(Path(__file__).read_bytes()),
        image_hashes=[q['SHA256']for q in native.get('images',[])],receipt=receipt,
        scope='Read-only native controller; aggregate actual Main cycle maxima including interrupts. No image files or delivery.')
    out.mkdir(parents=True,exist_ok=True);(out/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('JAY_NATIVE_QUANTA',json.dumps(receipt.get('qm',{}).get('jay_Main_profile')),flush=True)
    return proof


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--component',default='study_jay_fifo_current_1215');p.add_argument('--name',default='JAY MCCRAY')
    a=p.parse_args();q=run(a.output,importlib.import_module(a.component),a.name)
    if not q['passed']:raise SystemExit(1)
