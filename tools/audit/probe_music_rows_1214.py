"""Private 75-row menu navigation and selector-write test, no playback claim."""
import json
import plan_music_rows_1214 as P
import run_cv3_regression_1214 as R
from audit_celeste_tails_1214 import B,G,H,native

def test(raw):
    rows,new=P.proposed(raw)
    image=P.M.apply(raw,P.M.make(raw,rows+new)['records'])
    text=R.controller(image,list(map(P.label,rows+new)),True)
    head,tail=text.split(' for i,name in ipairs(heroes)do')
    start=tail.split('  ticks,nmis,irqCount')[0]
    end=tail[tail.index(" press('b');assert(r('CrossoverMenuState')"):]
    tables='local selectors={'+','.join('{%d,%d,%d}'%(r['raw_id'],r['variant_pointer'],r['variant_value']) for r in rows+new)+'}'
    testcode="""
 local current=nil
 local function observe(pc,v)
  if not current then return end
  if pc==0x6002 and v==current.id then current.owner=true end
  if pc==current.ptr and v==current.value then current.variant=true end
 end
 for _,p in ipairs({0x6002,0x5fe7,0x5fe5,0x730b,0x5ffe,0x5feb,0x5fe0}) do
  emu.addMemoryCallback(guarded(observe),emu.callbackType.write,p,p)
 end
 for i,name in ipairs(heroes)do
"""
    body="""
  local spec=selectors[i]
  local row={character=name,index=i,label=pixels(),first=first,last=last}
  if i>=69 or name=='GB PIT' or name=='ROLL' then
   row.id=spec[1];row.ptr=spec[2];row.value=spec[3]
   row.owner=false;row.variant=row.ptr==0;current=row
   press('a');wait(45)
   current=nil
   assert(r('SoundTestHero')==i-1,'selection changed '..name)
   press('start');assert(r('SoundTestPlaying')==0,'stop '..name)
  end
  results[#results+1]=row
  press('down')
 end
 assert(r('SoundTestHero')==0,'last row must wrap')
 press('up');assert(r('SoundTestHero')==74,'first row must wrap')
 press('down')
"""
    t=head+tables+testcode+start+body+end.replace('Sustained sound menu all37','75 row identity test')
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    try:
        target.write_bytes(image)
        results=native(script,target,image,t)['results']
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    assert len(results)==75
    checks=[r for r in results if 'owner' in r]
    for r in checks:print(r['character'],r['owner'],r['variant'])
    assert len(checks)==9 and all(r['owner'] and r['variant'] for r in checks)
    assert len({r['label'] for r in checks})==9
    return dict(parent=H(raw),fixture=H(image),tested=75,checks=checks,
        scope='Private navigation, SFX label wrap and observed owner writes. No music or SFX qualification for added entries.')
if __name__=='__main__':
    result=test(B.ROM.read_bytes())
    P.OUT.mkdir(exist_ok=True)
    (P.OUT/'menu.json').write_text(json.dumps(result,indent=2)+'\n')
