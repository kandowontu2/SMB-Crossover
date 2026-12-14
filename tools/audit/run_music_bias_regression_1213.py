"""Matched controller route over the parent music menu. No capture files."""
import json
from run_excite_music_1213 import B,C,G,H,Q,native

def controller(image,names,labels=False):
    text=G.Quick.Menu.controller(image)
    text=text[:text.index('local heroes={')]+'local heroes='+Q.R.PREV.Timing.value(names)+text[text.index('\nlocal frame,'):]
    watch="""
local events,hash=0,2166136261
local function sample(pc,v)
 if active then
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
    if len(names)==65:
        # The first Contra Force selection swaps WRAM banks under forced blank.
        text=G.one(text,"active=true;press('a');wait(95)","press('a');wait(45);active=true;wait(110)")
        text=G.one(text,'frame<16000','frame<26000')
    return text

def main(C=C,count=50,labels=False):
    raw=B.ROM.read_bytes()
    image,_=C.build(raw)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    rows=C.Menu.read_rows(raw)
    assert len(rows)==count and list(C.Menu.read_rows(image))[:count]==list(rows)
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
    report=dict(parent=H(raw),candidate=H(image),differences=delta,rows=tests[1],passed=not delta)
    C.OUT.mkdir(exist_ok=True,parents=True)
    (C.OUT/'regression.json').write_text(json.dumps(report)+'\n')
    assert not delta,delta

if __name__=='__main__':
    import sys
    if '--mini' in sys.argv:
        import compose_mini_music_1214 as Mini
        main(Mini,65,True)
    elif '--cf' in sys.argv:
        import compose_cf_music_1214 as CF
        main(CF,61,True)
    elif '--karnov' in sys.argv:
        import compose_karnov_music_1213 as Karnov
        main(Karnov,60,True)
    elif '--prince' in sys.argv:
        import compose_prince_music_1213 as Prince
        main(Prince,59,True)
    elif '--metal' in sys.argv:
        import compose_metal_music_1213 as Metal
        main(Metal,58,True)
    elif '--bubble' in sys.argv:
        import compose_bubble_music_1213 as BB
        main(BB,56,True)
    elif '--bt' in sys.argv:
        import compose_battletoads_music_1213 as Bt
        main(Bt,52,True)
    elif '--rcr' in sys.argv:
        import compose_rcr_music_1213 as Rcr
        main(Rcr,52,True)
    elif '--thomas' in sys.argv:
        import compose_thomas_music_1213 as Thomas
        main(Thomas,51,True)
    else:main()
