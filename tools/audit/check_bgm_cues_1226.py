"""Trace every reachable BGM index with bounded event counters only."""
from pathlib import Path
import sys,json
from check_bgm_dpad_current_1225 import Browse,FIELDS
from qualify_bgm_quick_1226 import Q,SHA
BODY="""
local cold=false
for _,pc in ipairs({0xa41a,0xa40f})do
 emu.addMemoryCallback(guarded(function(a)
  local p=emu.convertAddress(a)
  if p and p.memType==emu.memType.nesPrgRom and p.address//8192==14 then cold=a==0xa41a end
 end),emu.callbackType.exec,pc)
end
local task=coroutine.create(function()
 wait(420);press('down');press('start');for i=1,3 do press('down')end;press('a')
 assert(r('CrossoverMenuState')==8,'BGM opens')
 for step=1,FIRST do press('down') end
 for index=FIRST,LAST do
  local hero=r('SoundTestHero')
  local seen={}
  local function action(key)
   nav={hero=hero,playing=r('SoundTestPlaying'),direction=key,frames=0,mask_writes=0,
    render_disable_writes=0,visible_render_disable_writes=0,visible_render_enable_writes=0,
    visible_PPU_writes=0,render_disabled_endframes=0,visible_PPU_reads=0,
    visible_write_producers={},visible_read_producers={},chrome_hash=chromePixels(),chrome_changed_frames=0,
    cue=r('SoundTestIndex')}
   press(key)
   if key=='a' then
    for n=1,300 do if not cold and r('SoundTestCommand')==0 then break end;wait(1)end
    assert(not cold and r('SoundTestCommand')==0,'start timeout')
    wait(4)
   end
   nav.running=r('SoundTestPlaying')
   nav.critical_flushes=nil
   results[#results+1]=nav
   nav=nil
  end
  for j=1,64 do
   local cue=r('SoundTestIndex')
   if seen[cue] then break end
   seen[cue]=true
   action('a')
   action('right')
  end
  assert(seen[r('SoundTestIndex')],'unbounded index')
  press('start')
  press('down')
 end
 finish(true,'Completed reachable cue loop')
end)
"""

def run(lo,hi):
    raw=Q.ROM.read_bytes()
    assert Q.H(raw)==SHA
    text=Browse.controller(raw)
    i=text.index('local task=coroutine.create(function()')
    j=text.index('\nemu.addEventCallback(guarded(function()\n frame=',i)
    text=text[:i]+BODY.replace('FIRST',str(lo)).replace('LAST',str(hi))+text[j:]
    text=Browse.Title.apply(text).replace('frame<40000','frame<80000')
    idle=Q.SCRIPT.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    try:
        Q.SCRIPT.write_text(text,encoding='utf-8')
        r=Browse.T.B.Native.run(Q.SCRIPT,Q.ROM,Q.OUT,SHA,360,long_no_capture=True)
    finally:
        Q.SCRIPT.write_bytes(idle)
    assert r['passed'],r['receipt'].get('reason')
    rows=r['receipt']['results']
    heroes=json.loads((Q.QA/'bgm-installed-directory-1226.json').read_bytes())['heroes'][lo:hi+1]
    indices={hero:[] for hero in heroes}
    bad=[]
    for v in rows:
        if v['direction']=='a':
            indices[v['hero']].append(v['cue'])
        if any(v[k] for k in FIELDS):
            bad.append({k:v[k] for k in ('hero','cue','direction',*FIELDS)})
    assert all(len(a)==len(set(a)) and a for a in indices.values())
    report=dict(nightly=SHA,controller=r['script_SHA256'],emulator=r['emulator_SHA256'],
        first=lo,last=hi,indices=indices,frames=sum(x['frames'] for x in rows),actions=len(rows),issues=bad,
        scope='Play and Right until index repeats. Visible PPU, mask and header/footer checks only. Does not certify each sound.')
    print(lo,hi,len(rows),len(bad),bad[:2])
    (Q.QA/f'bgm-cues-{lo}-{hi}-1226.json').write_text(json.dumps(report,indent=2)+'\n')
    assert not bad

if __name__=='__main__':
    run(int(sys.argv[1]),int(sys.argv[2]))

