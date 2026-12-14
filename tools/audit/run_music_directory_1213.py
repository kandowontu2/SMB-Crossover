"""Compare the real 45-row menu against its pre-compaction rendering and audio."""
import json,sys
import run_goku_menu_1213 as M
from run_goku_menu_1213 import B,H,Quick,Header
OUT=Header.ROOT/'build/music-directory-1213'
PIN='744aed5c5e2e066e4c4d30d62bdd64f2ed891e6385e33e1bbcd3deb716c8f16b'

def controller(image,parent):
    assert H(parent)==PIN
    text=Quick.Menu.controller(image)
    head=M.head(parent)
    names=[''.join(chr(v+48) if v<10 else chr(v+55) if v<36 else ' ' for v in name).rstrip()
           for name in head['all_names']]
    text=text[:text.index('local heroes={')]+'local heroes='+Quick.Gameplay.R.PREV.Timing.value(names)+text[text.index('\nlocal frame,'):]
    for a,b in [('wait(70);press','wait(300);press'),('wait(240)','wait(64)'),('ticks>=270','ticks>=76'),
                ('for f=1,30','for f=1,5'),('maxCycles,30,expected','maxCycles,5,expected'),
                ('local function wait(n)','local counts='+Quick.Gameplay.R.PREV.Timing.value(list(head['tables']['SoundTestSfxCounts']))+'\nlocal function wait(n)'),
                (' for i,name in ipairs(heroes)do',""" for i,name in ipairs(heroes)do
  assert(r('SoundTestHero')==i-1,'row '..name)
  press('select')
  assert(r('SoundTestKind')==1,'effects '..name)
  local first=pixels()
  press('left')
  assert(emu.read(0x73cb,emu.memType.nesDebug)==counts[i]-1,'wrap '..name)
  local last=pixels()
  press('right')
  assert(pixels()==first,'first label '..name)
  press('select')
  assert(r('SoundTestKind')==0 and emu.read(0x73cb,emu.memType.nesDebug)==0,'music '..name)
"""),("  active=false;press('start')","  results[#results].first=first;results[#results].last=last\n  active=false;press('start')")]:
        text=M.one(text,a,b)
    Quick.Gameplay.R.PREV.LuaRuntime().compile(text)
    return text

def run(image,parent,target):
    script=B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==image
    try:
        script.write_text(controller(image,parent),encoding='utf8')
        res=B.Native.run(script,target,B.SHARED/'capture',H(image),360,long_no_capture=True)
        obs=res['receipt']
        assert res['passed'] and not res['images'] and not res['outputs_written'],obs.get('reason')
        assert len(obs['results'])==45
        return obs['results']
    finally:script.write_bytes(idle)

def compare(raw):
    import component_compact_music_menu_1213 as Compact
    proof=json.loads((OUT/'baseline.json').read_bytes())
    assert proof['parent']==H(raw)
    image=Compact.compose(raw)
    assert Compact.inverse(image)==raw
    shared=B.SHARED/'candidate.nes'
    assert shared.read_bytes()==raw
    try:
        shared.write_bytes(image)
        rows=run(image,raw,shared)
        for a,b in zip(proof['rows'],rows,strict=True):
            for k in a:
                if k!='max_NMI_cycles':assert a[k]==b[k],(a['character'],k,a[k],b[k])
        result=dict(parent=PIN,candidate=H(image),passed=True,rows=rows)
        (OUT/'candidate.json').write_text(json.dumps(result)+'\n')
        print('Matched',len(rows),H(image))
    finally:
        shared.write_bytes(raw)
        assert shared.read_bytes()==B.ROM.read_bytes()==raw

if __name__=='__main__':
    raw=B.ROM.read_bytes()
    assert H(raw)==PIN and not B.check(B.ROM)['matching_patch_files']
    if '--compare' in sys.argv:
        compare(raw)
        sys.exit()
    rows=run(raw,raw,B.ROM)
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'baseline.json').write_text(json.dumps(dict(parent=PIN,rows=rows))+'\n')
    print('Baseline',len(rows))
