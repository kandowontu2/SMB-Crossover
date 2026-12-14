"""DK driver entry, mask and native audio checks with no video output."""
from unittest.mock import patch
import json
import compose_dk_music_1213 as C
import run_quick_host_1213 as Q
import run_goku_menu_1213 as G
from run_quick_host_1213 import B,H

def watch(symbols,menu):
    jr=symbols['DkActive']==0x6f4f
    data='''
local function readDK(at)return emu.read(at,emu.memType.nesDebug)end
local dk={ticks=0,pitch=0,requests={},hash=2166136261}
local function resetDK()dk={ticks=0,pitch=0,requests={},hash=2166136261}end
emu.addMemoryCallback(guarded(function(pc)
 if ENABLED and BANK(pc)==99 then
  assert(BANK(0xc000)==47 and readDK(0x6002)==28,'DK bank/identity')
  dk.ticks=dk.ticks+1
 end
end),emu.callbackType.exec,TICK)
emu.addMemoryCallback(guarded(function(pc)
 if ENABLED and BANK(pc)==99 then
  dk.requests[#dk.requests+1]=emu.getState()['cpu.a']
  assert(#dk.requests<40,'DK repeated cue')
 end
end),emu.callbackType.exec,CUE)
emu.addMemoryCallback(guarded(function(pc,v)
 if ENABLED and dk.ticks>0 and pc%4==2 then
  dk.pitch=dk.pitch+1
  dk.hash=((dk.hash~((pc<<8)|v))*16777619)&0xffffffff
 end
end),emu.callbackType.write,0x4000,0x400f)
'''
    if jr:data=data.replace('==47','==48').replace('==28','==40')
    return (data.replace('ENABLED','active' if menu else 'true')
            .replace('BANK','bank' if menu else 'bankAt')
            .replace('CUE',str(symbols['DkMusicCue'])).replace('TICK',str(symbols['DkMusicTick'])))

def controller(image,symbols):
    rows=C.Menu.read_rows(image)
    jr=symbols['DkActive']==0x6f4f
    assert len(rows)==46+jr and rows[-1]['name']==C.Labels.tiles('DONKEY KONG JR' if jr else 'DONKEY KONG')
    text=G.Quick.Menu.controller(image)
    names=[''.join(chr(v+48) if v<10 else chr(v+55) if v<36 else ' ' for v in r['name']).rstrip() for r in rows]
    text=text[:text.index('local heroes={')]+'local heroes='+Q.R.PREV.Timing.value(names)+text[text.index('\nlocal frame,'):]
    for a,b in [('wait(70);press','wait(300);press'),
                ('local function wait(n)',watch(symbols,True)+'\nlocal function wait(n)'),
                (' for i,name in ipairs(heroes)do',""" press('up')
 for cue=0,13 do
  local i=46
  local name=heroes[i]..' '..cue
  assert(readDK(0x73cb)==cue and readDK(0x73c9)==45,'DK menu index')
  resetDK()"""),
                ("active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name);press('down')",
                 """results[#results].dk=dk
  active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name)
  if cue<13 then press('right')end""")]:
        text=G.one(text,a,b)
    if jr:text=text.replace('local i=46','local i=47').replace('readDK(0x73c9)==45','readDK(0x73c9)==46')
    Q.R.PREV.LuaRuntime().compile(text)
    return text

def native(script,target,scene,text):
    script.write_text(text,encoding='utf8')
    response=B.Native.run(script,target,B.SHARED/'capture',H(scene),320,long_no_capture=True)
    obs=response['receipt']
    assert response['passed'] and not response['images'] and not response['outputs_written'],obs.get('reason')
    return obs

def run(image,symbols,masks,installed=False):
    raw=B.ROM.read_bytes()
    shared,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and shared.read_bytes()==raw
    assert not B.check(B.ROM)['matching_patch_files']
    target=B.ROM if installed else shared
    roster=Q.R.PREV.roster(image)
    rows=[]
    try:
        names=['DONKEY KONG','DONKEY KONG JR','GOKU','MARIO','QUICK MAN']
        if symbols['DkActive']==0x6f4f:
            names=['DONKEY KONG JR','DONKEY KONG']+[n for n in roster if n.startswith('FF ')]
        for name in names:
            for role in range(5 if name==names[0] and not installed else 1):
                scene,room=Q.R.scene(image,role)
                if installed:assert raw==scene
                else:target.write_bytes(scene)
                setup,callbacks=watch(symbols,False).split('emu.addMemoryCallback',1)
                with patch.object(Q,'WATCH','emu.addMemoryCallback'+callbacks),patch.object(Q,'OBS',Q.OBS+setup):
                    text=Q.controller(scene,roster[name],room)
                compare_motion=name=='DONKEY KONG JR' and role==1
                if compare_motion:
                    # The underwater entrance can hold Jr in place. Compare
                    # controller endpoints to the delivered build directly.
                    text=G.one(text,"ticks==64 and phases[2].after.x>phases[2].before.x,'Right moves through the empty opening'",
                        "ticks==64,'Complete underwater audio sample'")
                    prior,_=Q.R.scene(raw,role)
                    target.write_bytes(prior)
                    baseline=native(script,target,prior,text.replace(H(scene),H(prior)))
                    target.write_bytes(scene)
                obs=native(script,target,scene,G.one(text,'qm=qm,audio=audio','qm=dk,audio=audio'))
                d=obs['qm']
                if compare_motion:
                    for result in (baseline,obs):
                        print('Water X',result['phases'][1]['before']['x'],result['phases'][1]['after']['x'],flush=True)
                    assert all(baseline['phases'][1][k]['x']==obs['phases'][1][k]['x'] for k in ('before','after'))
                print(name,role,d,flush=True)
                if name==names[0]:
                    assert d['requests'][-1]==masks[role] and d['ticks']>=64 and d['pitch']>0
                else:assert not d['ticks'] and not d['requests']
                rows.append(dict(name=name,role=role,dk=d))
        menu=native(script,target,image,controller(image,symbols))['results']
        assert len(menu)==14
        for i,r in enumerate(menu):
            d=r['dk']
            print(i,d,flush=True)
            assert d['requests'][-1]==masks[i] and d['ticks']>0 and d['pitch']>0
        return dict(candidate=H(image),installed=installed,rooms=rows,menu=menu)
    finally:
        script.write_bytes(idle)
        if not installed:shared.write_bytes(raw)
        assert raw==shared.read_bytes()==B.ROM.read_bytes()

if __name__=='__main__':
    import sys
    if '--jr' in sys.argv:import compose_dkjr_music_1213 as C
    image,symbols=C.build(B.ROM.read_bytes())
    print(H(image),symbols,flush=True)
    result=run(image,symbols,C.MASKS)
    C.OUT.mkdir(exist_ok=True,parents=True)
    (C.OUT/'candidate.json').write_text(json.dumps(result)+'\n')
