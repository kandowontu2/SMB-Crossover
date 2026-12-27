"""Controller-only proof for P2 Mega Man, independent of P1 identity."""
from pathlib import Path
import json

def route(text,row):
    a=text.index(' for cycle=1,12 do')
    b=text.index(' qm.pair_selection=',a)
    text=text[:a]+"""
 pairPad=1
 for n=1,4 do coroutine.yield() end
 pairPad=0
 for n=1,15 do coroutine.yield() end
 assert(r(0x7309)==1 and r(0x6002)==1,'P2 Mega Man')
"""+text[b:]
    text=text.replace('start=p==16,select=p==32','start=p==16,select=p==32,right=p==1')
    text=text.replace('right=n>=70','b=n==35 or n==43 or (n>=92 and n<97),right=n>=70')
    a=text.index('  if n>=30 then assert(qm.bank7')
    b=text.index('  qm.phaseNow=',a)
    return text[:a]+"""
  if n>=30 and n<=150 then
   local count=0
   local pellets=0
   for i=0x210,0x2fc,4 do
    if r(i)<240 and r(i+1)&0xc1==193 then count=count+1 end
    if r(i)==r(0x5db0) and r(i+1)==0xc3 and r(i+2)==3 and (r(i+3)==r(0x5dae) or r(i+3)==r(0x5daf)) then pellets=pellets+1 end
   end
   if n==50 then assert(pellets==2,'missing Buster graphics') end
   qm.poses=qm.poses or {}
   qm.poses[tostring(n)]={r(0x14e),qm.bank7,count,r(0x5dac),r(0x5dad),r(0x5db0),r(0x5db1),r(0x5d9e),r(0x6002),r(0x768)}
  end
"""+text[b:]

def check(result):
    for name,v in result['rows'].items():
        q=v['receipt']['qm']
        poses=q['poses']
        print(name,poses['30'],poses['50'],poses['90'],poses['130'])
        for row in poses.values():
            assert row[8:]==[0 if name=='MARIO' else 8,1],row
            assert row[2]>=8,row
        assert poses['30'][0]==64 and poses['90'][0]==71
        assert poses['50'][3:5]==[4,4]
        assert poses['50'][5:7]==poses['60'][5:7]
        assert poses['90'][7]<poses['30'][7]
    result['scope']='Private opening only. Controller two chooses Mega Man, runs, jumps, fires two level shots, P1 Mario/Luigi retained. No palette or full moveset certification.'
    result['mega_checks_passed']=True
    Path('docs/qa/coop-p2-mega.json').write_text(json.dumps(result,separators=(',',':'))+'\n')

if __name__=='__main__':
    from coop_private_probe import run
    run(mega=True)
