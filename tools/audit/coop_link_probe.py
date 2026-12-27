"""Select Link via controller 2 and attack the unmodified opening Goomba."""
import json
from pathlib import Path

def route(text,alt):
    text=text.replace('>=186','>=385').replace('#audio.frames<=192','#audio.frames<=480')
    a=text.index(' for cycle=1,12 do')
    b=text.index(' qm.pair_selection=',a)
    text=text[:a]+"""
 for i=1,4 do
  pairPad=1
  for j=1,4 do coroutine.yield() end
  pairPad=0
  for j=1,15 do coroutine.yield() end
 end
 assert(r(0x7309)==4 and r(0x6002)==4 and r(0x73f8)==0,'P2 Link')
"""+text[b:]
    text=text.replace('start=p==16,select=p==32','start=p==16,select=p==32,right=p==1')
    a=text.index(' emu.setInput({right=(n>=50')
    b=text.index('end),emu.eventType.inputPolled)',a)
    text=text[:a]+"""
 local x=r(0x5d9d)+r(0x71d)*256+r(0x71f)
 local px=r(0x75)+r(0x5c)*256
 local attack=false
 for i=0,4 do
  if r(16+i)==1 and r(23+i)==6 and r(31+i)<2 then
   local gap=r(0x76+i)+256*r(0x5d+i)-x
   if gap>=0 and gap<28 then attack=true end
  end
 end
 emu.setInput({right=n>14 and px<130},0,0)
 emu.setInput({right=n>106 and x<250,left=n>=62 and n<68,b=n>=30 and n<55 or n>=70 and n<76 or attack},1,1)
"""+text[b:]
    marker="qm.stage_Main_costs[#qm.stage_Main_costs+1]=emu.getState()['cpu.cycleCount']-stageStart"
    assert marker in text
    text=text.replace(marker,marker+"""
 local n=#qm.stage_Main_costs
 if n>20 then
  local lead=qm.pair_selection.p1
  assert(r(0x768)==5 and r(0x767)==194 and r(0x6002)==lead and r(0x72da)==255,'Owner changed '..r(0x72da))
  if r(0x13c)==0 and (n<85 or n%20==0) then
   local pieces={}
   for i=0x210,0x2fc,4 do
    if r(i)<240 and r(i+1)&193==193 then
     table.insert(pieces,{r(i+1)&62,r(i+3)-r(0x5d9d),r(i)-r(0x5d9e)})
    end
   end
   qm.sword=qm.sword or {}
   qm.sword[tostring(n)]={r(0x5dac),r(0x14e),r(0x5da2),pieces}
  end
  if qm.hit and r(31+qm.hit.slot)&32~=0 then qm.defeated=true end
 end
""")+"""
emu.addMemoryCallback(guarded(function()
 if emu.convertAddress(0xa880).address//8192~=43 then return end
 local i=emu.getState()['cpu.x']
 assert(not qm.hit and r(23+i)==6,'Unexpected sword hit')
 qm.hit={slot=i,timer=r(0x5dac),gap=r(0x5da9)-r(0x5d9d),n=#qm.stage_Main_costs}
end),emu.callbackType.exec,0x9a8f)
"""
    if alt=='cane':
        text=text.replace('for i=1,4 do\n  pairPad=1','for i=1,1 do\n  pairPad=4')
        text=text.replace('right=p==1','right=p==1,down=p==4')
        text=text.replace("r(0x7309)==4 and r(0x6002)==4 and r(0x73f8)==0,'P2 Link'",
                          "r(0x7309)==8 and r(0x6002)==12 and r(0x73df)==0,'P2 Scrooge'")
        text=text.replace('r(0x768)==5','r(0x768)==21')
    if alt=='simon':
        text=text.replace('for i=1,4 do\n  pairPad=1','for i=1,5 do\n  pairPad=1')
        text=text.replace("r(0x7309)==4 and r(0x6002)==4 and r(0x73f8)==0,'P2 Link'","r(0x7309)==5 and r(0x6002)==5 and r(0x5fe7)==0,'P2 Simon'")
        text=text.replace('r(0x768)==5','r(0x768)==13').replace('gap<28','gap<42')
    if alt=='z2':
        text=text.replace(' qm.pair_selection=',""" pairPad=32
 for j=1,4 do coroutine.yield() end
 pairPad=0
 for j=1,18 do coroutine.yield() end
 assert(r(0x73f8)==1,'P2 Zelda II alternate')
 qm.pair_selection=""").replace('r(0x768)==5','r(0x768)==7 and r(0x73f8)==0')
        text=text.replace('r(0x5da2),pieces','r(0x5da2),pieces,r(0x73e7),qm.bank7')
        text=text.replace('if a==0x5120 then qm.bank0=v','if a==0x5130 then qm.upper=v&3 elseif a==0x5120 then qm.bank0=v').replace('write,0x5120,0x5127)','write,0x5120,0x5130)').replace('qm.bank7=v','qm.bank7=(qm.upper or 0)*256+v')
    return text

def check(result,alt,receipt):
    for name,v in result['rows'].items():
        q=v['receipt']['qm']
        print(name,q.get('hit'),q.get('defeated'))
        assert q.get('defeated') and 4<=q['hit']['gap']<44
        assert (q['hit']['gap']>=30)==(alt=='simon')
        seen=set()
        physical=set()
        for n,(timer,page,flip,pieces,*bank) in q['sword'].items():
            if 46<=int(n)<55:assert timer==0
            if not timer:continue
            phase=1 if timer>=8 else 2 if timer>=4 else 3
            if alt=='cane':
                if page==169:
                    assert len(pieces)==12,pieces
                    seen.add(flip)
                continue
            if alt=='simon':
                assert (page,len(pieces))==((53,11) if phase<3 else (59,8)),(page,pieces)
                if phase<3:
                    assert pieces[-1]==[52,-29 if flip else 37,-8],pieces
                seen.add((phase,flip))
                continue
            if alt=='z2':
                physical.add(bank[1])
                assert page==(57 if phase<3 else 56) and bank[0]==129,(page,bank)
                assert [p[0] for p in pieces]==list(range(0,12 if phase<3 else 10,2)),pieces
                if phase<3:assert pieces[-1][1]==(-16 if flip else 24),pieces
                seen.add((phase,flip))
                continue
            assert page==(43 if phase==1 else 47)
            assert [p[0] for p in pieces]=={1:[46,52,54,56],2:[46,48,50],3:[52,54,56]}[phase]
            assert pieces[-1][1]==(8 if flip else 0)+(-1 if flip else 1)*({1:24,2:17,3:16}[phase])
            seen.add((phase,flip))
        if alt=='cane':assert seen=={0,64},seen
        else:assert len(seen)==6,seen
        if alt=='z2':assert {312,313}<=physical,physical
    result['scope']='P2 Link in 1-1. Both directions, three sword poses, held button lockout and controller-only opening Goomba defeat with Mario and Luigi leading.'
    if alt=='z2':
        result['scope']='P2 Zelda II Link. Both directions, two sword poses across three phases, hold lockout, P1 alternate restoration and opening Goomba defeat with both leads.'
    if alt=='simon':
        result['scope']='P2 Simon Belmont. Whip extension and recovery in both directions, hold lockout and opening Goomba defeat beyond sword range with both leads.'
    if alt=='cane':
        result['scope']='P2 Scrooge cane art in both directions, hold lockout and opening Goomba defeat with both leads.'
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
