"""Controller-only Diskarmor hit with Leonardo leading in 1-1."""
from unittest.mock import patch
import coop_rygar_pair as pair


def route(text, menu=pair.route):
    text=menu(text).replace('>=186','>=400').replace('#audio.frames<=192','#audio.frames<=450')
    start=text.index(' emu.setInput({b=n>=35')
    end=text.index('end),emu.eventType.inputPolled)',start)
    return text[:start]+"""
 local x=r(0x5d9d)+r(0x71f)+256*r(0x71d)
 local lead=r(0x75)+256*r(0x5c)
 local g,st,y=-1,-1,-1
 for i=0,4 do
  if r(16+i)==1 and r(23+i)==6 then
   g=r(0x76+i)+256*r(0x5d+i)
   st=r(31+i)
   y=r(0xbe+i)
   break
  end
 end
 emu.setInput({right=n>=35 and lead<160},0,0)
 emu.setInput({right=n>=30 and x<194,b=g>x and g-x<=49 and st<32},1,1)
 if qm.last~=n and n>=30 and (n%10==0 or (g>0 and g-x<70)) then
  qm.last=n
  qm.test=qm.test or {}
  table.insert(qm.test,{n,lead,x,g,st,y,r(0x5dad),r(0x5db3),r(0x5daf)+r(0x71f)+256*r(0x71d),r(0x5db1),r(0x5d9e),r(0x5da8),r(0x5db2)})
 end
"""+text[end:]


def verify(image,low):
    from coop_expanded_gate import read
    row=read('rygar-goomba'+('-low' if low else ''))
    assert row['passed'] and row['candidate_SHA256']==pair.H(image)
    receipt=row['rows']['LEONARDO']['receipt']
    assert receipt['controller_only'] and not receipt['script_RAM_writes']
    t=row['trace']
    hit=next(i for i,r in enumerate(t) if r[4]>=32)
    assert t[hit-1][4]==0 and t[hit][3]-t[hit][2]>24
    assert t[hit][9]==(191 if low else 184)
    assert t[hit][7]>0 and t[hit][6]==0
    assert all(r[11]==0 and r[10]==192 for r in t)
    assert any(r[12]==128 and 0<r[7]<t[hit][7] for r in t[hit+1:])
    assert t[-1][6:8]==[0,0]


def run(image,low=False):
    def play(text):
        return route(text).replace('b=g>x','down=n>=300,b=g>x') if low else route(text)
    with patch.object(pair,'route',play):
        pair.native(lambda:image,'LEONARDO','goomba'+('-low' if low else ''))
    verify(image,low)
