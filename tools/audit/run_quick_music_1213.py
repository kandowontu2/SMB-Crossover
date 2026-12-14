"""Check actual BGM selections, restoration and audio writes in Mesen."""
import json
import compose_quick_music_1213 as C
import run_quick_host_1213 as Gameplay
import run_sound_menu_current_1130 as Menu

B,H=Gameplay.B,C.H
TRACKS=(6,7,0,11,23,13,10,65,15,21,23,15,21,11)
OBS='''
local function readQ(pc)return emu.read(pc,emu.memType.nesDebug)end
local calls,tones,writes,frames={},0,0,0
local saved=0
emu.addMemoryCallback(guarded(function(pc)
 if not active or bank(pc)~=9 then return end
 assert(readQ(0x73c9)==43 and readQ(0x6002)==9 and readQ(0x5fe5)==32,'Quick identity')
 assert(bank(0x8000)==104 and bank(0xc000)==50,'Quick music mapping')
 if pc==0xa003 then
  calls[#calls+1]=emu.getState()['cpu.a']
  tones=0;writes=0;frames=0
 else frames=frames+1 end
end),emu.callbackType.exec,0xa000,0xa003)
emu.addMemoryCallback(guarded(function(pc,v)
 if not active or frames==0 then return end
 writes=writes+1
 if pc%4==2 then tones=tones+1 end
end),emu.callbackType.write,0x4000,0x400f)
'''

def controller(image,index=43):
    t=Menu.controller(image)
    one=Gameplay.R.one
    t=one(t,"wait(70);press('down')","wait(300);press('down')")
    t=one(t,'local function wait(n)',OBS+'\nlocal function wait(n)')
    t=one(t,' for i,name in ipairs(heroes)do',"""
 saved=readQ(0x5fe5)
 for step=1,%d do press('up')end
 for cue=0,13 do
  local i=%d
  local name='%s '..cue
  assert(readQ(0x73cb)==cue,'Music index')
  calls={};tones=0;writes=0;frames=0
"""%(44-index,index+1,{17:'Bass',18:'Roll',43:'Quick Man'}[index]))
    t=one(t,"active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name);press('down')","""
  active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name)
  assert(readQ(0x5fe5)==saved,'Restore alternate')
  local row=results[#results]
  row.requests=calls;row.tones=tones;row.writes=writes;row.frames=frames
  if cue<13 then press('right')end""")
    t=one(t,'if active then nmis=nmis+1;nmiStart=',"if active then assert(not nmiStart,'Recursive NMI');nmis=nmis+1;nmiStart=")
    Gameplay.R.PREV.LuaRuntime().compile(t)
    return t

def run(image,target,indices):
    script=B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    rows={}
    try:
        for index in indices:
            script.write_text(controller(image,index),encoding='utf8')
            result=B.Native.run(script,target,B.SHARED/'capture',H(image),300,long_no_capture=True)
            obs=result['receipt']
            assert result['passed'] and not result['images'] and not result['outputs_written'],(index,obs.get('reason'),len(obs.get('results',[])))
            group=obs['results']
            print(index,[(r['requests'],r['tones']) for r in group],flush=True)
            assert len(group)==14
            for i,r in enumerate(group):
                assert r['ticks']==r['nmis'] and r['max_NMI_cycles']<29780
                assert r['static_frames']==30 and not r['visible_scroll_writes'] and not r['IRQ_calls']
                if index==43:
                    assert r['requests']==([6] if i>=7 else [])+[TRACKS[i]],r
                    assert r['tones'] and r['frames']>=270,r
                else:assert not r['requests'] and not r['frames']
            rows[str(index)]=group
    finally:script.write_bytes(idle)
    return rows

def main():
    raw=B.ROM.read_bytes()
    image=C.compose(raw)
    target=B.SHARED/'candidate.nes'
    guard=B.check(B.ROM)
    assert target.read_bytes()==raw and not guard['matching_patch_files']
    assert (B.SHARED/'controller.lua').read_bytes().startswith(b'-- Shared Mesen queue idle.')
    try:
        target.write_bytes(image)
        rows=run(image,target,(43,17,18))
    finally:
        target.write_bytes(raw)
        assert B.check(B.ROM)==guard and B.ROM.read_bytes()==raw
    (C.OUT/'menu.json').write_text(json.dumps(dict(passed=True,sha=H(image),rows=rows))+'\n')

if __name__=='__main__':main()
