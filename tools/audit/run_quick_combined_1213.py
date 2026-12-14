"""Fresh gameplay entrances and Quick Man SFX on the joined cartridge."""
import json
import component_quick_menu_1213 as Menu
import run_quick_music_1213 as Test
import run_sfx_menu_current_1202 as Effects

B,C,H,G=Test.B,Test.C,Test.H,Test.Gameplay

def sfx(image,target):
    head=Menu.read_header(image,44)
    names=[''.join(chr(n+55) if n<36 else ' ' for n in row).strip() for row in head['all_names']]
    counts=list(head['tables']['SoundTestSfxCounts'])
    w=Effects.Sound.E.W
    symbols=w.Symbols.bundle()
    lua=Test.Menu.controller(image)
    prefix=lua[:lua.index('\nlocal done=false')]
    extra="""
C.first=43
C.count=1
C.heroes=%s
C.counts=%s
C.labels.SoundTestIndex=0x73cb
C.labels.SoundTestCueKind=%d
C.labels.SoundTestCueValue=%d
"""%(G.R.PREV.Timing.value(names),G.R.PREV.Timing.value(counts),
     w.address(symbols,'SoundTestCueKind'),w.address(symbols,'SoundTestCueValue'))
    text=prefix+extra+Effects.LUA.replace("wait(70);press('down')","wait(300);press('down')")
    G.R.PREV.LuaRuntime().compile(text)
    script=B.SHARED/'controller.lua'
    script.write_text(text,encoding='utf8')
    result=B.Native.run(script,target,B.SHARED/'capture',H(image),300,long_no_capture=True)
    obs=result['receipt']
    assert result['passed'] and not result['images'] and not result['outputs_written'],obs.get('reason')
    assert len(obs['results'])==counts[43]
    print('Quick SFX writes',[r['APU_writes'] for r in obs['results']],flush=True)
    return obs['results']

def entrances(image,target,installed=False):
    roster=G.R.PREV.roster(image)
    rows=[]
    for name in ('QUICK MAN','BASS','ROLL','LITTLE MAC'):
        for role in range(5 if name=='QUICK MAN' and not installed else 1):
            scene,room=G.R.scene(image,role)
            if installed:assert scene==image and target==B.ROM
            else:target.write_bytes(scene)
            script=B.SHARED/'controller.lua'
            script.write_text(G.controller(scene,roster[name],room),encoding='utf8')
            response=B.Native.run(script,target,B.SHARED/'capture',H(scene),120,long_no_capture=True)
            obs=response['receipt']
            assert response['passed'] and not response['images'] and not response['outputs_written'],(name,room,obs.get('reason'))
            q=obs['qm']
            if name=='QUICK MAN':
                assert q['requests'][-1]==Test.TRACKS[role] and q['ticks']>=64 and q['scoreReads']
            else:assert not q['requests'] and not q['ticks']
            rows.append(dict(name=name,role=role,requests=q['requests'],main=obs['measured_Main'],
                lag=obs['native_lag_NMI'],trace=H(json.dumps([f['events'] for f in obs['audio']['frames'][:64]]).encode())))
            print(name,role,q['requests'],flush=True)
    return rows

def run(image,installed=False):
    raw=B.ROM.read_bytes()
    shared,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files'] and shared.read_bytes()==raw
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    target=B.ROM if installed else shared
    try:
        if installed:assert raw==image
        else:shared.write_bytes(image)
        effects=sfx(image,target)
        rooms=entrances(image,target,installed)
        return dict(passed=True,sha=H(image),installed=installed,effects=effects,rooms=rooms)
    finally:
        script.write_bytes(idle)
        if not installed:shared.write_bytes(raw)
        assert B.check(B.ROM)==guard and B.ROM.read_bytes()==shared.read_bytes()==raw

if __name__=='__main__':
    result=run(C.compose(B.ROM.read_bytes()))
    (C.OUT/'combined.json').write_text(json.dumps(result)+'\n')
