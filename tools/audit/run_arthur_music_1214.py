"""Mesen cue, cadence and room probes for Arthur."""
from run_mini_music_1214 import B,G,Q,H,native
import run_mini_music_1214 as Mini
import run_cv3_rooms_1214 as R
import compose_arthur_music_1214 as A
from unittest.mock import patch
import json,sys
WATCH="""
local function fresh()return {calls=0,ticks=0,pitch=0,starts={},changes={},hash=2166136261,live=false,apu=0,mask=0,periods={}}end
local cf=fresh()
local function owner(pc)return emu.convertAddress(pc).address//8192==5 end
emu.addMemoryCallback(guarded(function(pc)
 if owner(pc) then cf.calls=cf.calls+1;cf.live=true end
end),emu.callbackType.exec,0xc000)
emu.addMemoryCallback(guarded(function(pc)
 if owner(pc) then cf.ticks=cf.ticks+1 end
end),emu.callbackType.exec,0xc380)
emu.addMemoryCallback(guarded(function(pc)
 if owner(pc) then table.insert(cf.starts,emu.getState()['cpu.a']) end
end),emu.callbackType.exec,0xc383)
emu.addMemoryCallback(guarded(function(pc,v)
 if not cf.live then return end
 if pc%%4==2 and v>0 then cf.pitch=cf.pitch+1 end
 cf.hash=((cf.hash~((pc<<8)|v))*16777619)&0xffffffff
end),emu.callbackType.write,0x7282,0x728d)
emu.addMemoryCallback(guarded(function(pc,v)
 if not cf.live then return end
 if pc==0x4015 then cf.mask=cf.mask|(v&7) end
 if pc==0x4002 or pc==0x4006 or pc==0x400a then
  cf.apu=cf.apu+1
  cf.periods['p'..v]=true
 end
end),emu.callbackType.write,0x4000,0x4015)
""".replace('%%','%')
def rooms(image,installed=False):
    with patch.multiple(R,WATCH=WATCH.replace('cf','cv'),NAMES=['ARTHUR'],GROUPS=[dict(cues=A.TRACKS)],cues=lambda r:r):
        rows=R.run(image,installed)
        for r in rows:assert r['driver']['apu'] and len(r['driver']['periods'])>=2 and r['driver']['mask']==7,r
        return rows
def menu(image,brief=False):
    with patch.object(Mini,'watch',lambda *_:WATCH):
        t=Mini.menu_controller(image,{},brief).replace('for i=66,66,-1','for i=68,68,-1').replace('Mini ','Arthur ')
    raw=B.ROM.read_bytes()
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    try:
        target.write_bytes(image)
        rows=native(script,target,image,t)['results']
        for i,r in enumerate(rows):print(i,r['driver']['starts'],r['driver']['mask'],r['driver']['apu'],len(r['driver']['periods']),flush=True)
        assert len(rows)==(1 if brief else 14)
        for i,r in enumerate(rows):
            d=r['driver']
            assert A.TRACKS[i] in d['starts'] and d['ticks']>=275 and d['pitch'],d
            assert d['apu'] and len(d['periods'])>=2 and d['mask']==7,d
        return rows
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
if __name__=='__main__':
    image,z=A.build(B.ROM.read_bytes())
    mode=sys.argv[1] if len(sys.argv)>1 else 'menu'
    rows=rooms(image) if mode=='rooms' else menu(image,mode=='brief')
    A.OUT.mkdir(exist_ok=True)
    (A.OUT/(mode+'.json')).write_text(json.dumps(dict(candidate=H(image),rows=rows))+'\n')
