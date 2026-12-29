"""Exercise a P1 last-life loss and a surviving P2 on both controllers."""
import json
from pathlib import Path


def route(text,kind):
    text=text.replace('frame<=2000','frame<=4000')
    assert text.count('right=n>14 and n<250')==1
    assert text.count('right=n>=30 and n<90')==1
    start='n>=525 and n<532' if kind=='lead-continue' else 'false'
    moving='n>=466 and n<660' if kind=='lead-scroll' else 'n>=465 and n<500'
    text=text.replace('right=n>14 and n<250',
                      'right=n>14 and n<250,left=false,a=false,b=false,start='+start)
    jump='(n>=523 and n<548)' if kind=='lead-scroll' else 'false'
    text=text.replace('right=n>=30 and n<90',
                      'right=(n>=30 and n<90) or ('+moving+'),left=false,a='+jump+',b=false,start=false')
    text=text.replace('local y=r(0x5d9e)',"""
 if n>=420 then
  qm.spectator=qm.spectator or {}
  if n%6==0 or n>=520 and n<540 then
   table.insert(qm.spectator,{n,r(15),r(0x75f),r(0x766),r(0x571),r(0x5d9d),r(0x5d9e),
    r(0x79b),r(0x71f)+256*r(0x71d),r(0xdc),r(0xdd),r(0x771),r(0x775),r(0x5da3),r(0x74a)})
  end
 end
 local y=r(0x5d9e)""")
    if kind=='lead-scroll':
        text=text.replace('>=610','>=720').replace('#audio.frames<=690','#audio.frames<=910')
    return text


def verify(result,kind,receipt):
    assert result['passed'] and set(result['rows'])=={'MARIO','LUIGI'}
    for row in result['rows'].values():
        state=row['receipt']['qm']
        trace=state['spectator']
        first=next(v for v in trace if v[2]==255)
        waiting=[v for v in trace if first[0]<=v[0]<525]
        assert first[0]<465 and len(waiting)>10
        assert all(v[1:4]==[6,255,0] and v[6]<224 and v[11]==1 for v in waiting)
        assert waiting[-1][5]>first[5]+10 and waiting[-1][13]!=first[13]
        if kind=='lead-continue':
            back=next(v for v in trace if v[2]==2)
            assert 525<=back[0]<535 and back[1]==8 and back[3]==0 and back[7]>0,back
            assert trace[-1][1:4]==[8,2,0]
        else:
            assert trace[-1][1:4]==[6,255,0]
            if kind=='lead-scroll':assert trace[-1][8]>first[8]+20
    result['scope']='Last-life fixture with no spare reserves. P1 loses through contact and P2 remains active. '+kind
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
