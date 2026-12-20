"""Paired controller-only BGM tests. Compare ordered channel writes after load."""
import json
from pathlib import Path
import audit_bgm_navigation_native_1214 as browse
import compose_music_fetch_only_1215 as change
from check_music_fetch_native_1215 import WATCH


def controller(image):
    text=browse.controller(image)
    start=text.index(" local first=r('SoundTestHero')")
    end=text.index('\nend)\n',start)
    task='''
 local first=r('SoundTestHero')
 for index=1,128 do
  local hero=r('SoundTestHero')
  if hero==41 or (hero>=66 and hero<=74) then
   local prior=#loads
   press('a')
   for i=1,150 do if #loads>prior then break end;wait(1)end
   assert(#loads==prior+1,'No cold load at '..hero)
   wait(65)
   local row=loads[#loads]
   row.hero=hero
   assert(row.calls>0 and row.irqOpen==0,'Reader IRQ at '..hero)
   assert(row.writes>0,'Missing APU writes at '..hero)
   results[#results+1]=row
   press('start');wait(4)
   assert(r('SoundTestPlaying')==0,'Stop at '..hero)
  end
  press('down')
  if r('SoundTestHero')==first then break end
 end
 assert(#results==10,'Expected all ten extended scores, got '..#results)
 finish(true,'Extended score cold loads and ordered APU writes')
'''
    watch=WATCH.replace('table.insert(loads,active)', '''
   active.writes=0;active.hash=2166136261;active.stop=frame+60
   table.insert(loads,active)''')+'''
emu.addMemoryCallback(guarded(function(a,v)
 local row=loads[#loads]
 if row and frame<row.stop then
  row.hash=(((row.hash~a)*16777619~v)*16777619)&0xffffffff
  row.writes=row.writes+1
 end
end),emu.callbackType.write,0x4000,0x4013)
'''
    return (text[:start]+task+text[end:]).replace('local task=coroutine.create(function()',watch+'\nlocal task=coroutine.create(function()')


def main():
    t=browse.T
    raw=t.B.ROM.read_bytes()
    script=t.B.SHARED/'controller.lua'
    target=t.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    pairs=[]
    try:
        for image in (raw,change.compose(raw)):
            script.write_text(controller(image),encoding='utf8')
            target.write_bytes(image)
            run=t.B.Native.run(script,target,t.B.SHARED/'capture',t.H(image),240)
            assert run['passed'] and not run['images'],run['receipt'].get('reason')
            rows=run['receipt']['results']
            print([(x['hero'],x['tag'],x['writes'],x['hash']) for x in rows],flush=True)
            pairs.append(dict(rom=t.H(image),script=run['script_SHA256'],rows=rows))
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)
    path=Path('build/global-lag-1214/dispatch.json')
    data=json.loads(path.read_bytes())
    data['fetch_bgm_1215']=pairs
    path.write_text(json.dumps(data))
    for a,b in zip(*(p['rows'] for p in pairs),strict=True):
        assert all(a[k]==b[k] for k in ('hero','tag','calls','writes','hash')),(a,b)
        assert b['duration']<a['duration']


if __name__=='__main__':
    main()
