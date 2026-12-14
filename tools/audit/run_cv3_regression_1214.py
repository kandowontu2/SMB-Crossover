"""Matched controller route over the parent music menu. No capture files."""
import json
from run_mini_music_1214 import B,G,H,Q,native
import compose_cv3_music_1214 as C
from compose_mini_music_1214 import Menu
OUT=C.ROOT/'build/cv3-regression-1214'

def controller(image,names,labels=False):
    text=G.Quick.Menu.controller(image)
    text=text[:text.index('local heroes={')]+'local heroes='+Q.R.PREV.Timing.value(names)+text[text.index('\nlocal frame,'):]
    watch="""
local events,hash=0,2166136261
local sunny,armed=false,false
local function sample(pc,v)
 if armed and (pc==0x4002 or pc==0x4006 or pc==0x400a) and v>0 then armed=false end
 if (sunny and not armed and events<1500) or (not sunny and active) then
  hash=((hash~((pc<<8)|v))*16777619)&0xffffffff
  events=events+1
 end
end
emu.addMemoryCallback(guarded(sample),emu.callbackType.write,0x4000,0x4013)
emu.addMemoryCallback(guarded(sample),emu.callbackType.write,0x5000,0x5015)
"""
    for a,b in [('wait(70);press','wait(420);press'),('wait(240)','wait(130)'),
                ('ticks>=270','ticks>=130'),('for f=1,30','for f=1,5'),('maxCycles,30,expected','maxCycles,5,expected'),
                ('local function wait(n)',watch+'\nlocal function wait(n)'),
                ("  active=true;press","  events,hash=0,2166136261\n  active=true;press"),
                ("  active=false;press('start')","  results[#results].events=events;results[#results].hash=hash\n  active=false;press('start')")]:
        text=G.one(text,a,b)
    if labels:
        text=G.one(text,' for i,name in ipairs(heroes)do',""" for i,name in ipairs(heroes)do
  press('select')
  assert(r('SoundTestKind')==1,'effects '..name)
  local first=pixels()
  press('left')
  local last=pixels()
  press('right')
  assert(first==pixels(),'effect label '..name)
  press('select')
  assert(r('SoundTestKind')==0,'music '..name)""")
        text=G.one(text,'  results[#results].events=events','  results[#results].first=first;results[#results].last=last\n  results[#results].events=events')
        text=G.one(text,'wait(130)','wait(95)')
        text=G.one(text,'ticks>=130','ticks>=95')
    if len(names)>=66:
        # The first Contra Force selection swaps WRAM banks under forced blank.
        text=G.one(text,"active=true;press('a');wait(95)","sunny=name=='SUNNY';armed=sunny;press('a');for w=1,200 do if r('SoundTestPlaying')==1 and r('SoundTestCommand')==0 then break end;wait(0)end;wait(45);active=true;wait(sunny and 500 or 110);if sunny then assert(events==1500,'Sunny sequence')end")
        text=G.one(text,'frame<16000','frame<26000')
    return text

def main(C=C,count=50,labels=False):
    raw=B.ROM.read_bytes()
    image,_=C.build(raw)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    rows=Menu.read_rows(raw)
    assert len(rows)==count and list(Menu.read_rows(image))[:count]==list(rows)
    names=[''.join(chr(v+48) if v<10 else chr(v+55) if v<36 else ' ' for v in r['name']).rstrip() for r in rows]
    tests=[]
    try:
        for rom in (raw,image):
            target.write_bytes(rom)
            results=native(script,target,rom,controller(rom,names,labels))['results']
            print(H(rom),len(results),flush=True)
            assert len(results)==count
            tests.append(results)
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    fields=('character','events','hash','ticks','pixel_hash')+(('first','last') if labels else ())
    delta=[a['character'] for a,b in zip(*tests) if any(a[k]!=b[k] for k in fields)]
    print(delta,flush=True)
    for a,b in zip(*tests):
        if a['character']=='SUNNY':print(a,b,flush=True)
    assert len(delta)==len(C.NAMES) and set(delta)==set(C.NAMES)
    for a,b in zip(*tests):
        assert all(a[k]==b[k] for k in fields if k not in ('events','hash')),(a,b)
    report=dict(parent=H(raw),candidate=H(image),differences=delta,rows=tests[1],passed=True)
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'regression.json').write_text(json.dumps(report)+'\n')



if __name__=='__main__':main(C,66,True)
