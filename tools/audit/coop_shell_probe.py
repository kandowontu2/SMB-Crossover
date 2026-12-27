"""Controller-driven first-walker fixture for co-op shell transitions."""
from pathlib import Path
import json

def route(text,mode=True):
    text=text.replace('>=186','>=420').replace('#audio.frames<=192','#audio.frames<=490')
    a=text.index(' emu.setInput({right=(n>=50')
    b=text.index('end),emu.eventType.inputPolled)',a)
    return text[:a]+"""
 local cam=r(0x71d)*256+r(0x71f)
 local x=r(0x5d9d)+cam
 local px=r(0x75)+r(0x5c)*256
 local jump=false
 for i=0,4 do
  if r(16+i)==1 and r(23+i)==ENEMY then
   local pos=r(0x76+i)+256*r(0x5d+i)
   local state=r(31+i)
   if state<2 and pos>x and pos-x<(r(0x768)==8 and 37 or 33) then jump=true end
   if n%10==0 or state~=qm.lastState or r(0x5da8)==64 or (n>=330 and n<=340) then
    qm.samples=qm.samples or {}
    table.insert(qm.samples,{n,x,r(0x5d9e),pos,r(0xbe+i),state,r(0x47+i),r(0x5da8),r(0x5d9f),i,px,r(15)})
    qm.lastState=state
   end
  end
 end
 emu.setInput({right=n>14 and px<130},0,0)
 emu.setInput({right=n>106 and x<229,a=jump},1,1)
""".replace('ENEMY','18' if mode=='spiny' else '0')+text[b:]

def check(result,receipt,mode=True):
    for name,row in result['rows'].items():
        samples=row['receipt']['qm']['samples']
        print(name,samples[::3])
        if mode=='spiny':
            hit=next(i for i,s in enumerate(samples) if s[7]==64)
            before,after=samples[hit-1],samples[hit]
            assert 0<before[8]<128 and before[2]<before[4]
            assert after[5]<2 and after[8]==0 and after[10:]==before[10:] and after[11]==8
            assert after[1]==after[10] and after[2]==192
            continue
        stomp=next(s for s in samples if s[5]==4 and s[8]==252)
        kick=next(s for s in samples if s[0]>stomp[0] and s[5]==132 and s[9]==stomp[9])
        assert kick[0]>stomp[0]+10 and kick[8]<128
        assert any(s[5]==4 and s[2]<stomp[2]-12 for s in samples if stomp[0]<s[0]<kick[0])
        moving=next(s for s in samples if s[0]>=kick[0]+10 and s[5]==132 and s[9]==kick[9])
        assert kick[6]==moving[6]==48 and moving[3]-kick[3]>=24
        assert stomp[7]==kick[7]==moving[7]==0
    result['scope']='Test ROM changes opening Goombas to green Koopas. Controller-only P2 stomp, kick and native travel in both orders.'
    if mode=='spiny':
        result['scope']='Test ROM changes opening Goombas to Spinies. P2 descends onto a live Spiny, takes damage and rejoins P1 in both orders.'
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
