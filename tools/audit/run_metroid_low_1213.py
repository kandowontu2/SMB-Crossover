"""Measure actual Samus PRG reads for every Music Test and SFX Test choice."""
import json
from pathlib import Path
import component_music_menu_packed_1213 as Menu
from run_dk_music_1213 import B,H,Q,G,native

OUT=Path('build/samus-monitor-1213')
WATCH="""
local minimum={65535,65535,65535}
local seen={0,0,0}
local mapped=0
emu.addMemoryCallback(guarded(function(pc,v)
 mapped=v-142
end),emu.callbackType.write,0x5115)
local function watch(pc)
 if mapped>=1 and mapped<=3 then
  local i=bank(pc)-14
  if i>=1 and i<=3 then
   seen[i]=seen[i]+1
   minimum[i]=math.min(minimum[i],pc)
  end
 end
end
emu.addMemoryCallback(guarded(watch),emu.callbackType.read,0xa000,0xbfff)
emu.addMemoryCallback(guarded(watch),emu.callbackType.exec,0xa000,0xbfff)
"""

def controller(raw):
    rows=Menu.read_rows(raw)
    names=[''.join(chr(v+48) if v<10 else chr(v+55) if v<36 else ' ' for v in r['name']).rstrip() for r in rows]
    i=names.index('SAMUS')+1
    effects=len(rows[i-1]['common'])+len(rows[i-1]['native'])
    assert effects>0
    text=G.Quick.Menu.controller(raw)
    text=text[:text.index('local heroes={')]+'local heroes='+Q.R.PREV.Timing.value(names)+text[text.index('\nlocal frame,'):]
    start=text.index(' for i,name in ipairs(heroes)do')
    end=text.index(" press('b');assert",start)
    text=text[:start]+f""" local i={i}
 for n=2,i do press('down') end
 assert(r('SoundTestHero')==i-1,'Samus selected')
 for kind=0,1 do
  if kind==1 then press('select')end
  local count=kind==0 and 14 or {effects}
  for cue=0,count-1 do
   assert(r('SoundTestKind')==kind and emu.read(0x73cb,emu.memType.nesDebug)==cue,'selection')
   active=true;press('a');wait(kind==0 and 320 or 120)
   active=false;press('start')
   if cue<count-1 then press('right')end
  end
 end
 results[1]={{minimum=minimum,seen=seen,music=14,effects={effects}}}
""" +text[end:]
    return G.one(G.one(text,'wait(70);press','wait(420);press'),'local function wait(n)',WATCH+'\nlocal function wait(n)')

def main():
    raw=B.ROM.read_bytes()
    script=B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and not B.check(B.ROM)['matching_patch_files']
    try:
        info=native(script,B.ROM,raw,controller(raw))['results'][0]
        print(info,flush=True)
        assert min(info['seen'])>0
        OUT.mkdir(exist_ok=True,parents=True)
        (OUT/'receipt.json').write_text(json.dumps(dict(parent=H(raw),**info))+'\n')
    finally:script.write_bytes(idle)

if __name__=='__main__':main()
