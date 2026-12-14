"""Use native controller inputs to compare Karnov game and browser routing."""
import json,sys
from unittest.mock import patch
import run_dk_music_1213 as DK
import compose_karnov_music_1213 as C
from run_dk_music_1213 import B,H,Q,G,native

def watch(z,menu):
    fn='bank' if menu else 'bankAt'
    keys=dict(DkActive=0,DkMusicTick=z['KaMusicTick'],DkMusicCue=z['KaMusicCue'])
    return DK.watch(keys,menu).replace(fn+'(pc)==99',fn+'(pc)==17').replace('0x6002)==28','0x6002)==34').replace('0xc000)==47','0xc000)==114')

def menu_controller(image,z):
    text=G.Quick.Menu.controller(image)
    names=[''.join(chr(v+48) if v<10 else chr(v+55) if v<36 else ' ' for v in r['name']).rstrip() for r in C.Menu.read_rows(image)]
    assert len(names)==61 and names[-1]=='KARNOV'
    text=text[:text.index('local heroes={')]+'local heroes='+Q.R.PREV.Timing.value(names)+text[text.index('\nlocal frame,'):]
    for a,b in [('wait(70);press','wait(420);press'),
                ('local function wait(n)',watch(z,True)+'\nlocal function wait(n)'),
                (' for i,name in ipairs(heroes)do',""" local prior=readDK(0x5fe5)
 press('up')
 for cue=0,13 do
  local i=61
  local name=heroes[i]..' '..cue
  assert(readDK(0x73cb)==cue and readDK(0x73c9)==60,'Karnov menu index')
  resetDK()"""),
                ("active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name);press('down')",
                 """results[#results].driver=dk
  active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name)
  assert(readDK(0x5fe5)==prior,'menu identity restore')
  if cue<13 then press('right')end""")]:
        text=G.one(text,a,b)
    text=text.replace("'Static menu flickers during '..name","'Static menu flickers during '..name..' frame '..f..' ticks '..ticks..' nmis '..nmis..' max '..maxCycles")
    return text.replace("'Audio advances once per physical frame '..name","'Audio cadence '..name..' '..ticks..'/'..nmis..' max '..maxCycles")

def run(image,z,installed=False,controls=False):
    raw=B.ROM.read_bytes()
    shared,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and shared.read_bytes()==raw
    assert not B.check(B.ROM)['matching_patch_files']
    target=B.ROM if installed else shared
    roster=Q.R.PREV.roster(image)
    result=dict(candidate=H(image),rooms=[],installed=installed)
    try:
        names=[] if '--menu' in sys.argv else ['KARNOV']
        if controls:names=['RYU HAYABUSA','SHINOBI','LITTLE MAC','QUICK MAN','SOPHIA III','BUB','THOMAS','RASH']
        for name in names:
            for role in range(5 if name=='KARNOV' and not installed else 1):
                scene,room=Q.R.scene(image,role)
                if installed:assert scene==raw
                else:target.write_bytes(scene)
                setup,callbacks=watch(z,False).split('emu.addMemoryCallback',1)
                with patch.object(Q,'WATCH','emu.addMemoryCallback'+callbacks),patch.object(Q,'OBS',Q.OBS+setup):
                    text=Q.controller(scene,roster[name],room)
                if role:
                    text=G.one(text,"ticks==64 and phases[2].after.x>phases[2].before.x,'Right moves through the empty opening'",
                               "ticks==64,'Complete alternate room audio sample'")
                    prior,_=Q.R.scene(raw,role)
                    target.write_bytes(prior)
                    baseline=native(script,target,prior,text.replace(H(scene),H(prior)))
                    target.write_bytes(scene)
                obs=native(script,target,scene,G.one(text,'qm=qm,audio=audio','qm=dk,audio=audio'))
                if role:
                    def endpoints(v):return [v['phases'][1][k]['x'] for k in ('before','after')]
                    assert endpoints(baseline)==endpoints(obs),(name,role,endpoints(baseline),endpoints(obs))
                    result.setdefault('motion',{})[name+str(role)]=endpoints(obs)
                d=obs['qm']
                print(name,role,d,flush=True)
                if name=='KARNOV':
                    assert d['ticks']>=64 and d['requests'][0]==C.TRACKS[role] and d['pitch']>0

                else:assert not d['ticks'] and not d['requests']
                result['rooms'].append(dict(name=name,role=role,driver=d))
        if controls:return result
        if not installed:target.write_bytes(image)
        menu=native(script,target,image,menu_controller(image,z))['results']
        assert len(menu)==14
        for i,r in enumerate(menu):
            d=r['driver']
            print(i,d,flush=True)
            assert d['requests'][-1]==C.TRACKS[i] and d['ticks']>0 and d['pitch']>0
        result['menu']=menu
        return result
    finally:
        script.write_bytes(idle)
        if not installed:shared.write_bytes(raw)
        assert raw==shared.read_bytes()==B.ROM.read_bytes()

if __name__=='__main__':
    image,z=C.build(B.ROM.read_bytes())
    print(H(image),flush=True)
    controls='--controls' in sys.argv
    result=run(image,z,controls=controls)
    if '--menu' in sys.argv:sys.exit(0)
    C.OUT.mkdir(exist_ok=True,parents=True)
    (C.OUT/('controls.json' if controls else 'candidate.json')).write_text(json.dumps(result)+'\n')
    if '--both' in sys.argv and not controls:
        (C.OUT/'controls.json').write_text(json.dumps(run(image,z,controls=True))+'\n')
