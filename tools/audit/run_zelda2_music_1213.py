"""Use native controller inputs to compare Zelda II game and browser routing."""
import json,sys
from unittest.mock import patch
import run_dk_music_1213 as DK
import compose_zelda2_music_1213 as C
from run_dk_music_1213 import B,H,Q,G,native

def watch(z,menu):
    text=DK.watch(dict(DkActive=0,DkMusicTick=z['exports']['Z2MusicTick'],DkMusicCue=z['exports']['Z2MusicInit']),menu)
    fn='bank' if menu else 'bankAt'
    text=text.replace(fn+'(pc)==99','zbank(pc)==4').replace(fn+'(0xc000)==47 and readDK(0x6002)==28',
        'zbank(0xc000)==7 and readDK(0x6002)==4 and readDK(0x73f8)==1')
    return '''local function zbank(pc)
 local q=emu.convertAddress(pc)
 if not q or q.memType==emu.memType.nesPrgRom then return -1 end
 return q.address//8192
end
'''+text

def menu_controller(image,z):
    text=G.Quick.Menu.controller(image)
    names=[''.join(chr(v+48) if v<10 else chr(v+55) if v<36 else ' ' for v in r['name']).rstrip() for r in DK.C.Menu.read_rows(image)]
    assert len(names)==48 and names[-1]=='ZELDA II LINK'
    text=text[:text.index('local heroes={')]+'local heroes='+Q.R.PREV.Timing.value(names)+text[text.index('\nlocal frame,'):]
    for a,b in [('wait(70);press','wait(420);press'),
                ('local function wait(n)',watch(z,True)+'\nlocal function wait(n)'),
                (' for i,name in ipairs(heroes)do',""" local prior=readDK(0x73f8)
 press('up')
 for cue=0,13 do
  local i=48
  local name=heroes[i]..' '..cue
  assert(readDK(0x73cb)==cue and readDK(0x73c9)==47,'Zelda II menu index')
  resetDK()"""),
                ("active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name);press('down')",
                 """results[#results].driver=dk
  active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name)
  assert(readDK(0x73f8)==prior,'Link variant restore')
  if cue<13 then press('right')end""")]:
        text=G.one(text,a,b)
    return text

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
        names=['ZELDA II LINK','LINK','SUNNY']
        if controls:names=['GRANT','ALUCARD','SYPHA','EXCITEBIKE','PENTAROU','SMB3 BOWSER','SMB1 BOWSER','HULK HOGAN','DONKEY KONG JR']
        for name in names:
            for role in range(5 if name=='ZELDA II LINK' and not installed else 1):
                scene,room=Q.R.scene(image,role)
                if installed:assert scene==raw
                else:target.write_bytes(scene)
                setup,callbacks=watch(z,False).split('emu.addMemoryCallback',1)
                with patch.object(Q,'WATCH','emu.addMemoryCallback'+callbacks),patch.object(Q,'OBS',Q.OBS+setup):
                    text=Q.controller(scene,roster[name],room)
                obs=native(script,target,scene,G.one(text,'qm=qm,audio=audio','qm=dk,audio=audio'))
                d=obs['qm']
                print(name,role,d,flush=True)
                if name=='ZELDA II LINK':
                    assert d['ticks']>=64 and d['requests'][-1]==C.INDICES[role] and d['pitch']>0
                else:assert not d['ticks'] and not d['requests']
                result['rooms'].append(dict(name=name,role=role,driver=d))
        if controls:return result
        menu=native(script,target,image,menu_controller(image,z))['results']
        assert len(menu)==14
        for i,r in enumerate(menu):
            d=r['driver']
            print(i,d,flush=True)
            assert d['requests'][-1]==C.INDICES[i] and d['ticks']>0 and d['pitch']>0
        result['menu']=menu
        return result
    finally:
        script.write_bytes(idle)
        if not installed:shared.write_bytes(raw)
        assert raw==shared.read_bytes()==B.ROM.read_bytes()

if __name__=='__main__':
    image,z,parts=C.build(B.ROM.read_bytes())
    print(H(image),flush=True)
    controls='--controls' in sys.argv
    result=run(image,z,controls=controls)
    C.OUT.mkdir(exist_ok=True,parents=True)
    (C.OUT/('controls.json' if controls else 'candidate.json')).write_text(json.dumps(result)+'\n')
