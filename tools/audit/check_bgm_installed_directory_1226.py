"""Installed-directory BGM test. Check Play, Stop and navigation on each row."""
import json
from check_bgm_dpad_current_1225 import Browse,FIELDS
from qualify_bgm_quick_1226 import Q,SHA
def run():
    raw=Q.ROM.read_bytes()
    assert Q.H(raw)==SHA and raw==Q.TARGET.read_bytes()
    text=Browse.controller(raw)
    start=text.index("  for _,playing in ipairs({false,true})do")
    end=text.index("  if r('SoundTestHero')==first then",start)
    marker=text[text.index("    nav={hero=",start):text.index('    press(direction)',start)]
    body="""
  local function action(direction)
   local playing=r('SoundTestPlaying')~=0
   local loadWait=0
""" + marker + """
   press(direction)
   if direction=='a' then
    for n=1,400 do
     if r('SoundTestPlaying')~=0 and r('SoundTestCommand')==0 and not inCold then break end
     wait(1)
    end
    wait(12)
    assert(r('SoundTestPlaying')~=0 and not inCold,'Play returns on row '..hero)
   end
   nav.result_hero=r('SoundTestHero')
   nav.critical_flushes=nil
   results[#results+1]=nav
   nav=nil
  end
  for _,key in ipairs({'a','right','a','left','start','up','down','down'})do action(key)end
"""
    text=text[:start]+body+text[end:]
    text=text.replace('local task=coroutine.create(function()',"""
local inCold=false
for _,pc in ipairs({0xa41a,0xa40f})do
 emu.addMemoryCallback(guarded(function(a)
  local p=emu.convertAddress(a)
  if p and p.memType==emu.memType.nesPrgRom and p.address//8192==14 then inCold=a==0xa41a end
 end),emu.callbackType.exec,pc)
end
local task=coroutine.create(function()""")
    idle=Q.SCRIPT.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    try:
        Q.SCRIPT.write_text(text,encoding='utf-8')
        r=Browse.T.B.Native.run(Q.SCRIPT,Q.ROM,Q.OUT,SHA,360,long_no_capture=True)
    finally:
        Q.SCRIPT.write_bytes(idle)
    assert r['passed'],r['receipt'].get('reason')
    rows=r['receipt']['results']
    bad=[{k:v.get(k) for k in ('hero','direction','playing',*FIELDS)} for v in rows if any(v[k] for k in FIELDS)]
    summary=dict(nightly=SHA,controller=r['script_SHA256'],emulator=r['emulator_SHA256'],
        heroes=[x['hero'] for x in rows[::8]],actions=len(rows),frames=sum(v['frames'] for v in rows),
        play=sum(x['direction']=='a' for x in rows),failed=bad,
        scope='Each BGM row: Play, Right, Play, Left, Stop, Up, Down, Down. Mask, PPU and static header/footer checks.')
    print(len(rows),len(bad),bad[:2])
    (Q.QA/'bgm-installed-directory-1226.json').write_text(json.dumps(summary,indent=2)+'\n')
    assert len(set(summary['heroes']))==72 and len(rows)==576 and not bad

if __name__=='__main__':
    run()
