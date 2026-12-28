"""Controller and live OAM checks for P2 Toad and Peach."""
import json
from pathlib import Path

def route(text,alt):
    if alt in ('celeste','madeline'):
        return route(text,'toad').replace('if n%10==0 then','if n>=30 then').replace('r(0x730a)==5',
            f'(r(0x730a)==4 and (r(0x7ffc)&128)=={128 if alt=="madeline" else 0})')
    if alt=='sunny':
        text=route(text,'toad')
        a=text.index(' for cycle=1,12 do')
        b=text.index(' qm.pair_selection=',a)
        text=text[:a]+"""
 for _,p in ipairs({4,4,1,1,1,1,1,1}) do
  pairPad=p
  for j=1,4 do coroutine.yield() end
  pairPad=0
  for j=1,15 do coroutine.yield() end
 end
 assert(r(0x7309)==22 and r(0x6002)==23 and r(0x766)==2,'Sunny P2')
"""+text[b:]
        return text.replace('if n%10==0 then\n  local s=', 'if n>=30 and n<=150 then\n  local s=').replace('select=p==32','select=p==32,right=p==1,down=p==4')
    if alt=='tank':
        text=text.replace('right=n>=70','b=n>=35 and n<50,right=n>=70').replace('if n%10==0 then','if n>=30 then')
    variant={'toad':5,'peach':6,'tank':7}[alt]
    a=text.index('  if r(0x6002)==',text.index(' for cycle=1,12 do'))
    text=text[:a]+f"  if r(0x730a)=={variant} then break end\n end\n assert(r(0x730a)=={variant},'P2 alternate')\n"+text[text.index(' qm.pair_selection=',a):]
    text=text.replace('a=n>=80 and n<93','a=n>=80 and n<199')
    text=text.replace('>=186','>=225').replace('#audio.frames<=192','#audio.frames<=290')
    a=text.index('  if n>=30 then assert(qm.bank7')
    b=text.index('  qm.phaseNow=',a)
    return text[:a]+"""
  if n>=100 and n<=220 then
   qm.hover=qm.hover or {}
   qm.hover[tostring(n)]={r(0x5d9e),r(0x5db9),r(0x5d9f)}
  end
  if n>=30 and n<=150 then
   local tiles={}
   for i=0x210,0x2fc,4 do
    if r(i)<240 and r(i+1)&193==193 then
     table.insert(tiles,{r(i+1)&62,r(i+3)-r(0x5d9d),r(i)-r(0x5d9e)})
    end
   end
   if r(0x768)==14 and r(0x5dac)~=0 and r(0x5dad)~=0 and r(0x5daa)==0 then qm.tankDual=true end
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
    if alt in ('celeste','madeline'):
        ident,page=(18,742) if alt=='celeste' else (20,740)
        for name,v in result['rows'].items():
            q=v['receipt']['qm']
            assert q['pages']=={str(page):True},q['pages']
            poses=q['pose']
            assert len(poses)==121 and poses['90'][3]<poses['30'][3]
            for p in poses.values():
                assert p[:3]==[ident,8 if name=='LUIGI' else 0,4 if name in ('CELESTE MARIO','MADELINE') else int(name=='LUIGI')],p
                assert p[4:6]==[130,page&255] and len(p[6])==2,p
                assert p[6][0][0] in (44,0,4,8,16) and p[6][1][0]==p[6][0][0]+2,p
            assert poses['30'][6][0][0]==44 and poses['90'][6][0][0]==16
        result['scope']='P2 selection, lead restoration, small body, jump, tiles and live CHR page.'
        Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
        return
    if alt=='sunny':
        for name,v in result['rows'].items():
            q=v['receipt']['qm']
            assert q['pages']=={'724':True},q['pages']
            poses=q['pose']
            assert len(poses)==121 and poses['90'][3]<poses['30'][3]
            for p in poses.values():
                assert p[:3]==[16,8 if name=='LUIGI' else 0,int(name=='LUIGI')]
                assert p[4:6]==[130,212] and len(p[6])==2,p
                assert p[6][0][0] in (0,12,16,20) and p[6][1][0]==p[6][0][0]+2,p
            assert poses['30'][6][0][0]==0 and poses['90'][6][0][0]==20
        result['scope']='Sunny P2 opening, identity, small pose tiles, jump and physical page.'
        Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
        return
    if alt=='tank':
        for name,v in result['rows'].items():
            q=v['receipt']['qm']
            poses=q['pose']
            print(name,q['pages'],poses['30'],poses['90'],q['dual']['40'])
            assert q.get('tankDual') and q['pages']=={'14':True} and len(poses)==121
            for p in poses.values():
                assert p[:3]==[14,8 if name=='LUIGI' else 0,int(name=='LUIGI')]
                assert p[4:6]==[0,14] and len(p[6])==2,p
                t=p[6][0][0]
                assert t in (0,4,8,12,20) and p[6][1][0]==t+2
            assert poses['90'][3]<poses['30'][3]==poses['150'][3]
        result['scope']='Tank P2 opening, identity, small body and jump.'
        Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
        return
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
        hover=q['hover']
        print(name,alt,hover)
        assert poses['90'][3]<poses['30'][3]==hover['220'][0]
        if alt=='peach':
            levels=[hover[str(i)][0] for i in range(120,171,10)]
            assert 1<=max(levels)-min(levels)<=2
            assert hover['110'][1]==60 and hover['170'][1]==0
            assert hover['120'][0]<poses['30'][3]
            assert hover['100'][1]==60 and hover['120'][1]-hover['160'][1]==40
            assert hover['180'][1]==0 and hover['180'][0]>hover['160'][0]
        else:
            assert all(v[1]==0 for v in hover.values())
            assert poses['150'][3]==poses['30'][3]
        assert poses['30'][6][0][0]==36 and poses['90'][6][0][0]==4
    result['scope']='P2 alternate identity, sprite pages, tile layout and jump in the 1-1 opening. No full moveset or palette claim.'
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')

if __name__=='__main__':
    from coop_private_probe import run
    for name in ('toad','peach'):run(alt=name)
