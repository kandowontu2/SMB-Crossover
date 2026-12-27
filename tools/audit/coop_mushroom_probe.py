"""Controller and live OAM checks for P2 Toad and Peach."""
import json
from pathlib import Path

def route(text,alt):
    variant={'toad':5,'peach':6}[alt]
    a=text.index('  if r(0x6002)==',text.index(' for cycle=1,12 do'))
    text=text[:a]+f"  if r(0x730a)=={variant} then break end\n end\n assert(r(0x730a)=={variant},'P2 alternate')\n"+text[text.index(' qm.pair_selection=',a):]
    a=text.index('  if n>=30 then assert(qm.bank7')
    b=text.index('  qm.phaseNow=',a)
    return text[:a]+"""
  if n>=30 and n<=150 then
   local tiles={}
   for i=0x210,0x2fc,4 do
    if r(i)<240 and r(i+1)&193==193 then
     table.insert(tiles,{r(i+1)&62,r(i+3)-r(0x5d9d),r(i)-r(0x5d9e)})
    end
   end
   qm.pose=qm.pose or {}
   qm.pose[tostring(n)]={r(0x768),r(0x6002),r(0x730a),r(0x5d9e),r(0x73e7),qm.bank7,tiles}
  end
"""+text[b:]+"""
local upper=0
emu.addMemoryCallback(guarded(function(a,v)
 if a==0x5130 then upper=v&3 end
 if a==0x5127 and qm.stage_Main_costs and #qm.stage_Main_costs>20 then
  qm.pages=qm.pages or {}
  qm.pages[tostring(upper*256+v)]=true
 end
end),emu.callbackType.write,0x5127,0x5130)
"""

def check(result,alt,receipt):
    base=902 if alt=='toad' else 909
    for name,v in result['rows'].items():
        q=v['receipt']['qm']
        poses=q['pose']
        print(name,alt,q['pages'],poses['30'],poses['90'])
        assert set(q['pages'])=={str(base),str(base+1)}
        for n,(p2,p1,var,y,mode,bank,tiles) in poses.items():
            assert (p2,p1,var)==(10 if alt=='toad' else 12,0 if name=='MARIO' else 8,int(name=='LUIGI'))
            assert mode==131 and len(tiles)==(2 if alt=='toad' else 4)
            t=tiles[0][0]
            assert t in (36,44,52,60,4)
            assert [row[0] for row in tiles]==[t,t+2,t-4,t-2][:len(tiles)]
            assert [row[2] for row in tiles]==[0,0,-16,-16][:len(tiles)]
        assert poses['90'][3]<poses['30'][3]==poses['150'][3]
        assert poses['30'][6][0][0]==36 and poses['90'][6][0][0]==4
    result['scope']='P2 alternate identity, sprite pages, tile layout and jump in the 1-1 opening. No full moveset or palette claim.'
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')

if __name__=='__main__':
    from coop_private_probe import run
    for name in ('toad','peach'):run(alt=name)
