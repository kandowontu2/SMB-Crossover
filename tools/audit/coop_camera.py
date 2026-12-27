"""Drive the leader past an idle partner with real controller input."""
from pathlib import Path
import json

def route(text):
    text=text.replace('>=186','>=350').replace('#audio.frames<=192','#audio.frames<=400')
    a=text.index(' emu.setInput({right=(n>=50')
    b=text.index('end),emu.eventType.inputPolled)',a)
    return text[:a]+"""
 local cam=r(0x71d)*256+r(0x71f)
 local x=r(0x75)+r(0x5c)*256
 local gap=999
 for i=0,5 do
  if r(16+i)==1 and r(23+i)==6 and r(31+i)<2 then
   local d=r(0x76+i)+256*r(0x5d+i)-x
   if d>0 then gap=math.min(gap,d) end
  end
 end
 emu.setInput({right=n>14 and x<302,a=gap<55},0,0)
 emu.setInput({},1,1)
 if n>=25 then
  local pos=r(0x5d9d)
  if qm.lastPos and pos>qm.lastPos+32 then
   qm.rejoins=qm.rejoins or {}
   table.insert(qm.rejoins,{n,cam,qm.lastPos,pos,r(0x571),r(0x5d9e),r(0xbd),r(0x5daa)})
  end
  qm.lastPos=pos
  if n%25==0 then
   qm.route=qm.route or {}
   table.insert(qm.route,{n,x,cam,pos,r(0x5d9e),r(15)})
  end
 end
"""+text[b:]

def check(result):
    for name,v in result['rows'].items():
        q=v['receipt']['qm']
        print(name,q['rejoins'])
        assert len(q['rejoins'])==2
        for n,cam,prev,pos,lead,y,top,form in q['rejoins']:
            assert prev<4 and cam>40 and abs(pos-lead)<=3
            assert abs(y-top-16)<=6 and form==0
        assert all(row[-1]==8 for row in q['route'])
        assert q['route'][-1][1]>=302 and q['route'][-1][4]==192
    result['scope']='1-1 opening. Idle P2 rejoins at the left camera boundary in both brother orders.'
    Path('docs/qa/coop-camera.json').write_text(json.dumps(result,separators=(',',':'))+'\n')

if __name__=='__main__':
    from coop_private_probe import run
    run(camera=True)
