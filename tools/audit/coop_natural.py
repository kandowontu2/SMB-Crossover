"""Controller-only 1-1 co-op route, with no starting form changes."""
def life_fixture(text):
    hook=' local jump=false'
    assert text.count(hook)==1
    return text.replace(hook,"""
 if not qm.changedItem then
  for i=0,5 do
   if r(16+i)==1 and r(23+i)==46 and r(31+i)>0 and r(31+i)<128 and r(52+i)==3 then
    qm.changedItem={n,i,r(0x75f),r(0x75b),r(0x5daa),r(0x766),r(0x768)}
    break
   end
  end
 else
  local slot=qm.changedItem[2]
  if not qm.award and r(0x10d+slot)==11 then qm.award={n,r(0x129+slot),r(16+slot)} end
  assert(r(0x75b)==qm.changedItem[4] and r(0x5daa)==qm.changedItem[5],'Form changed')
  local pair=r(0x75f)*256+r(0x766)
  if qm.lastLives~=pair then
   qm.lastLives=pair
   qm.lifeEvents=qm.lifeEvents or {}
   table.insert(qm.lifeEvents,{n,r(0x75f),r(0x766)})
  end
 end
"""+hook)

def check_life(result,receipt):
    import json
    from pathlib import Path
    lead='-p1' in receipt
    for name,row in result['rows'].items():
        q=row['receipt']['qm']
        assert q['changedItem'][6]==8*(('-mirror' in receipt)==(name=='LUIGI'))
        events=q['lifeEvents']
        assert [e[1:] for e in events]==[[2,2],[3,2] if lead else [2,3]],events
        assert q['award'][2]==0 and (q['award'][0]<events[1][0] if lead else q['award'][0]==events[1][0])
    result['scope']='Test ROM replaces mushroom block contents with a 1-Up. Verify unchanged forms and exactly one life for '+('P1' if lead else 'P2')
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')

def route(text):
    text=text.replace('>=186','>=750').replace('#audio.frames<=192','#audio.frames<=800')
    begin=text.index(' emu.setInput({right=(n>=50')
    end=text.index('end),emu.eventType.inputPolled)',begin)
    return text[:begin]+"""
 local cam=r(0x71d)*256+r(0x71f)
 local x=r(0x5d9d)+cam
 local px=r(0x75)+r(0x5c)*256
 local jump=false
 for i=0,5 do
  if r(16+i)==1 and r(23+i)==6 and r(31+i)<2 then
   local gap=r(0x76+i)+256*r(0x5d+i)-x
   if gap>0 and gap<74 then jump=true end
  end
 end
 emu.setInput({right=n>14 and (px<130 or n>310 and px<309),a=n==363},0,0)
 emu.setInput({right=n>106 and (x<336 or n>=435 and n<595 and x<421),left=n>=595 and x>415,a=jump or (n>=405 and n<425) or (n>=650 and n<670)},1,1)
 if n==600 or n==735 then
  qm.tiles=qm.tiles or {}
  table.insert(qm.tiles,{r(0x445),r(0x448),r(0x5daa),r(0x75b),qm.bank7})
 end
 if n%25==0 then
  qm.pos=qm.pos or {}
  local s={n,px,cam,x,r(0x5d9e),r(0x5daa),r(0x75b),r(15)}
  for i=0,5 do if r(16+i)==1 then
    table.insert(s,{r(23+i),r(31+i),r(0x76+i)+256*r(0x5d+i),r(0xbe+i)})
  end end
  table.insert(qm.pos,s)
 end
"""+text[end:]+"""
local savedP1
emu.addMemoryCallback(guarded(function(_,v)
 if not qm.stage_Main_costs then return end
 local state={}
 for _,a in ipairs({0x75,0x5c,0xbd,0x8e,0x759,0x75b,0x717,0x0d}) do state[#state+1]=r(a) end
 if v~=0 then savedP1=state
 elseif savedP1 then
  for i=1,#state do assert(state[i]==savedP1[i],"P1 block context leaked "..i) end
  savedP1=nil
  qm.restores=(qm.restores or 0)+1
 end
end),emu.callbackType.write,0x5dba)
emu.addMemoryCallback(guarded(function()
 if r(0x5dba)==0 then return end
 qm.bumps=qm.bumps or {}
 table.insert(qm.bumps,{#qm.stage_Main_costs,r(0x5dba),r(0x75),r(0x5c),r(0xbd),r(5),r(9),r(10)})
end),emu.callbackType.exec,0x9ef5)
"""

def check(result):
    for v in result['rows'].values():
        q=v['receipt']['qm']
        assert q['restores']==2
        first,second=q['bumps']
        assert first[1:]==[193,80,1,128,112,213,3]
        assert second[1:]==[81,128,1,144,112,216,3]
        assert [v[:4] for v in q['tiles']]==[[196,81,1,0],[196,0,1,0]]
        assert all(row[6]==0 and row[7]==8 for row in q['pos'])
        items=[entry for row in q['pos'] for entry in row[8:] if entry[0]==46]
        assert any(0<state<128 and x==336 for _,state,x,y in items)
        assert any(state>=128 and x>384 for _,state,x,y in items)
        # Native land deceleration carries P2 past the release position.
        assert q['pos'][-1][3:6]==[393,192,1]
        print('Natural growth and brick break passed',first,second)
    import json
    from pathlib import Path
    result['scope']='Both pair orders in 1-1 through 750 updates. Natural P2 question block, mushroom pickup and brick break. P1 context restored after both native bumps.'
    result['natural_checks_passed']=True
    Path('docs/qa/coop-natural.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
