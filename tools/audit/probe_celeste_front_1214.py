"""Trace real ingress before replacing the vanilla playback call."""
from unittest.mock import patch
from run_mini_music_1214 import B,Q,G,native
import run_mini_music_1214 as Mini
import component_split_music_1214 as S
import pack_celeste_music_1214 as Cel
import json
OUT=S.ROOT/'build/celeste-front-1214'
WATCH="""
local tap={}
local function observe(a)
 local loc=emu.convertAddress(a)
 local function r(x)return emu.read(x,emu.memType.nesDebug) end
 local key=string.format('%%d:%%04x owner%%d alt%%d area%%d event%%d',loc.address//8192,a,r(0x6002),r(0x730a),r(0x101),r(0x102))
 tap[key]=(tap[key] or 0)+1
end
for _,v in ipairs({0xaa23,0xaaac,0xae22,0xb79f,0xdb00,%d})do
 emu.addMemoryCallback(observe,emu.callbackType.exec,v)
end
"""
def run(image,z,raw):
    script=B.SHARED/'controller.lua'
    target=B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    result={}
    try:
        target.write_bytes(image)
        row=Q.R.PREV.roster(image)['CELESTE MARIO']
        t=Q.R.Open.controller(image,row)
        t=G.one(t,'local function finish(ok,why)',WATCH%z['Route']+'\nlocal function finish(ok,why)')
        t=G.one(t,'audio=audio,phases=phases,','audio={},tap=tap,phases=phases,')
        result['game']=native(script,target,image,t)['tap']
        print([k for k in result['game'] if k.startswith('14:')],flush=True)
        with patch.object(Mini,'watch',lambda *_:WATCH%z['Route']+'\nlocal function fresh()return {calls=0,ticks=0,changes={}}end\nlocal cf=fresh()\n'):
            t=Mini.menu_controller(image,z,True).replace('results[#results].driver=cf','results[#results].driver=tap')
        t=t.replace('for i=66,66,-1','for i=67,67,-1')
        result['menu']=native(script,target,image,t)['results'][0]['driver']
        print(result['menu'],flush=True)
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)
    return result
if __name__=='__main__':
    raw=B.ROM.read_bytes()
    with patch.object(Cel,'OUT',OUT/'component.json'):
        _,_,player,score,_=Cel.assemble()
    image,z=S.candidate(raw,[score,player['image']])
    result=run(image,z,raw)
    (OUT/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
