"""Exercise P2 browsing across P1 variants using real controller edges."""
from pathlib import Path
import json

NAMES=('MEGA MAN','PROTO MAN','SAMUS ARAN','BILL RIZER','LANCE BEAN')

def route(text,row,luigi):
    a=text.index(' pairPad=0\n press(1)')
    b=text.index(' qm.pair_selection=',a)
    text=text[:a]+"""
 pairPad=0
 press(1)
 assert(r(0x7309)==SLOT,'P1 input during P2 selection')
 local function edge(button)
  pairPad=button
  for n=1,4 do coroutine.yield()end
  pairPad=0
  for n=1,12 do coroutine.yield()end
 end
 edge(32)
 qm.browse={r(0x73dd),r(0x5fee),r(0x6c05)}
 for n=1,SLOT do edge(2) end
 assert(r(0x7309)==0 and r(0x6002)==0,'P2 reached Mario')
""".replace('SLOT',str(row['slot']))+text[b:]
    text=text.replace('start=p==16,select=p==32','start=p==16,select=p==32,left=p==2')
    text=text.replace('and qm.bank0==(r(0x6002)==8 and 132 or 14)','')
    text=text.replace('qm.phaseNow={','qm.guest={r(0x6002),r(0x73dd),r(0x5fee),r(0x6c05),r(0x72da),r(0x768),r(0x767)}\n  qm.phaseNow={')
    if luigi:
        text=text.replace(' qm.pair_selection=',""" edge(32)
 assert(r(0x6002)==8,'P2 reached Luigi')
 qm.pair_selection=""")
    text=text.replace(' if n%10==0 then',"""
 if n>=20 and n~=qm.lastSample then
  qm.lastSample=n
  local x,y=r(0x5c01),r(0x5c02)
  local found=false
  for i=0x210,0x2f8,4 do
   if r(i)==y and r(i+4)==y and r(i+1)&0xc1==0x41 and r(i+5)==r(i+1)+2
      and math.min(r(i+3),r(i+7))==x and math.max(r(i+3),r(i+7))==x+8
      and r(i+2)&3==1 and r(i+6)&3==1 then found=true;break end
  end
  assert(found,'P2 missing from combined OAM at '..n)
  assert(r(0x72da)==r(0x6002),'P1 music identity lost')
  qm.present=(qm.present or 0)+1
 end
 if n%10==0 then""")
    return text

def check(result,luigi,receipt):
    for name,v in result['rows'].items():
        q=v['receipt']['qm']
        print(name,q['browse'],q['guest'],q['dual']['100'])
        raw=(1,1,2,3,3)[NAMES.index(name)]
        assert q['guest']==[raw,int(name=='PROTO MAN'),0,int(name=='LANCE BEAN'),raw,8 if luigi else 0,194]
        assert q["present"]>=150
        assert q['browse'][raw-1]!=q['guest'][raw]
        at=lambda n:bytes.fromhex(q['dual'][str(n)])
        assert at(130)[3:5]==bytes([1,2])
        assert at(30)[6]==at(100)[6]==194 and at(100)[8]<at(30)[8]
        assert at(150)[8]==192 and at(150)[1]!=at(30)[1]
    result['scope']='P1 guest menu restoration, identity, guest audio owner and P2 jump and combined OAM. Opening only.'
    result['guest_checks_passed']=True
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')

if __name__=='__main__':
    from coop_private_probe import run
    run(guests=NAMES)
    run(guests=NAMES,luigi=True)
