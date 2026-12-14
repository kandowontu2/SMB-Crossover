"""Matched controller route over all 50 previous music rows. No capture files."""
import json
from run_excite_music_1213 import B,C,G,H,Q,native

def controller(image,names):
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
    return text

def main():
    raw=B.ROM.read_bytes()
    image,_=C.build(raw)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    rows=C.Menu.read_rows(raw)
    assert len(rows)==50 and list(C.Menu.read_rows(image))[:50]==list(rows)
    names=[''.join(chr(v+48) if v<10 else chr(v+55) if v<36 else ' ' for v in r['name']).rstrip() for r in rows]
    tests=[]
    try:
        for rom in (raw,image):
            target.write_bytes(rom)
            results=native(script,target,rom,controller(rom,names))['results']
            print(H(rom),len(results),flush=True)
            assert len(results)==50
            tests.append(results)
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    delta=[a['character'] for a,b in zip(*tests) if any(a[k]!=b[k] for k in ('character','events','hash','ticks','pixel_hash'))]
    report=dict(parent=H(raw),candidate=H(image),differences=delta,rows=tests[1],passed=not delta)
    (C.OUT/'regression.json').write_text(json.dumps(report)+'\n')
    assert not delta,delta

if __name__=='__main__':main()
