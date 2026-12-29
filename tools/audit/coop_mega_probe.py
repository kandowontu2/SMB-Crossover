"""Controller-only proof for P2 Mega Man, independent of P1 identity."""
from pathlib import Path
import json

DUO=('chip','dale')
ROW_TWO={'jay':(15,49,216,216,4,4),'steve':(15,81,220,220,4,4),'mike':(15,17,196,196,4,4),'chip':(13,3,163,157,5,6),'dale':(13,11,163,159,5,6),'scrooge':(8,21,167,168,9,9),'bass':(9,139,224,225,12,12),'ryu':(10,141,231,231,5,5),'sophia':(11,143,239,240,6,7)}

def route(text,row,mode):
    text=text.replace('if a==0x5120 then qm.bank0=v','if a==0x5130 then qm.upper=v&3 elseif a==0x5121 then qm.shared=(qm.upper or 0)*256+v elseif a==0x5120 then qm.bank0=v').replace('write,0x5120,0x5127)','write,0x5120,0x5130)')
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
    if mode in ('samus','bill','lance'):
        text=text.replace(' qm.pair_selection=',""" pairPad=1
 for n=1,4 do coroutine.yield() end
 pairPad=0
 for n=1,15 do coroutine.yield() end
 assert(r(0x7309)==2 and r(0x6002)==2,'P2 Samus')
 qm.pair_selection=""")
    if mode in ('bill','lance'):
        text=text.replace(' qm.pair_selection=',""" pairPad=1
 for n=1,4 do coroutine.yield() end
 pairPad=0
 for n=1,15 do coroutine.yield() end
 assert(r(0x7309)==3 and r(0x6002)==3,'P2 Contra')
 for n=1,SWITCHES do
  pairPad=32
  for j=1,4 do coroutine.yield() end
  pairPad=0
  for j=1,15 do coroutine.yield() end
  assert(r(0x6c05)==n%2,'Contra alternate')
 end
 qm.pair_selection=""".replace('SWITCHES','1' if mode=='lance' else '2'))
    if mode=='contra':
        text=text.replace('#audio.frames<=192','#audio.frames<=400')
        a=text.index(" assert(r(0x7309)==0,'P1 input during P2 selection')")
        b=text.index(' qm.pair_selection=',a)
        text=text[:a]+"""
 assert(r(0x7309)==3,'P1 input during P2 selection')
 qm.leadVariant=r(0x6c05)
 pairPad=32
 for j=1,4 do coroutine.yield() end
 pairPad=0
 for j=1,15 do coroutine.yield() end
 assert(r(0x6c05)==1-qm.leadVariant,'Alternate did not change')
"""+text[b:]
        text=text.replace("  qm.phaseNow=", """  if n>=30 then
   assert(r(0x6c05)==qm.leadVariant and r(0x72da)==3,'P1 identity or music changed')
  end
  qm.phaseNow=""")
    if mode in ROW_TWO:
        slot=ROW_TWO[mode][0]
        text=text.replace('right=p==1','right=p==1,down=p==4')
        if slot==8:
            text=text.replace(' pairPad=1\n for n=1,4',' pairPad=4\n for n=1,4').replace('==1 and r(0x6002)==1,\'P2 Mega Man\'','==8 and r(0x6002)==12,\'P2 Scrooge\'')
        else:
            text=text.replace(' qm.pair_selection=',""" for step=9,SLOT do
  pairPad=step==9 and 4 or 1
  for j=1,4 do coroutine.yield() end
  pairPad=0
  for j=1,15 do coroutine.yield() end
 end
 assert(r(0x7309)==SLOT and r(0x6002)==RAW,'P2 row 2 '..r(0x7309)..'/'..r(0x6002))
 qm.pair_selection=""".replace('SLOT',str(slot)).replace('RAW',str(14 if mode in DUO else 16 if slot==15 else slot)))
        if slot==15:
            text=text.replace(' qm.pair_selection=',""" for j=1,3 do
  if r(0x730b)&96==TARGET then break end
  pairPad=32
  for k=1,4 do coroutine.yield() end
  pairPad=0
  for k=1,15 do coroutine.yield() end
 end
 assert(r(0x730b)&96==TARGET,'P2 Mike group variant')
 qm.pair_selection=""".replace('TARGET',str(ROW_TWO[mode][1]-17)))
        if mode in DUO:
            text=text.replace(' qm.pair_selection=',""" if r(0x5fe1)~=VARIANT then
  pairPad=32
  for j=1,4 do coroutine.yield() end
  pairPad=0
  for j=1,15 do coroutine.yield() end
 end
 assert(r(0x5fe1)==VARIANT,'P2 variant')
 qm.pair_selection=""".replace('VARIANT',str(DUO.index(mode))))
    same_slot=mode=='jspair'
    if same_slot:
        mode='steve' if row['name']=='JAY MCCRAY' else 'jay'
        a=text.index(" assert(r(0x7309)==0,'P1 input during P2 selection')")
        b=text.index(' qm.pair_selection=',a)
        text=text[:a]+"""
 assert(r(0x7309)==15,'P2 Mike group')
 qm.leadVariant=r(0x730b)&96
 for step=1,2 do
  pairPad=32
  for j=1,4 do coroutine.yield() end
  pairPad=0
  for j=1,15 do coroutine.yield() end
  if r(0x730b)&96==96-qm.leadVariant then break end
 end
 assert(r(0x730b)&96==96-qm.leadVariant,'Jay/Steve switch')
"""+text[b:]
        text=text.replace("  qm.phaseNow=", """  if n>=30 then
   assert(r(0x730b)&96==qm.leadVariant and r(0x72da)==16,'Jay/Steve lead or music changed '..r(0x72da))
  end
  qm.phaseNow=""")
    chip_pair=mode=='cdpair'
    if chip_pair:
        text=text.replace('>=186','>=260').replace('#audio.frames<=192','#audio.frames<=360')
        mode='dale' if row['name']=='CHIP' else 'chip'
        a=text.index(" assert(r(0x7309)==0,'P1 input during P2 selection')")
        b=text.index(' qm.pair_selection=',a)
        text=text[:a]+"""
 assert(r(0x7309)==13,'P2 Chip slot')
 qm.leadVariant=r(0x5fe1)
 pairPad=32
 for j=1,4 do coroutine.yield() end
 pairPad=0
 for j=1,15 do coroutine.yield() end
 assert(r(0x5fe1)==1-qm.leadVariant,'Chip alternate did not change')
"""+text[b:]
        text=text.replace("  qm.phaseNow=", """  if n>=30 then
   assert(r(0x5fe1)==qm.leadVariant and r(0x72da)==14,'Chip lead or music changed')
  end
  qm.phaseNow=""")
    pair=mode=='pitpair'
    if pair:
        mode='pit' if row['name']=='GB PIT' else 'gbpit'
        text=text.replace('#audio.frames<=192','#audio.frames<=400')
        a=text.index(" assert(r(0x7309)==0,'P1 input during P2 selection')")
        b=text.index(' qm.pair_selection=',a)
        text=text[:a]+"""
 assert(r(0x7309)==6,'P2 Pit selection')
 qm.leadVariant=r(0x5fe0)
 pairPad=32
 for j=1,4 do coroutine.yield() end
 pairPad=0
 for j=1,15 do coroutine.yield() end
 assert(r(0x5fe0)==1-qm.leadVariant,'Pit alternate did not change')
"""+text[b:]
        text=text.replace("  qm.phaseNow=", """  if n>=30 then
   assert(r(0x5fe0)==qm.leadVariant and r(0x76b)==1-qm.leadVariant and r(0x72da)==6,'Pit variant or music changed')
  end
  qm.phaseNow=""")
    if mode=='rygar':
        text=text.replace(' qm.pair_selection=',""" for step=2,7 do
  pairPad=1
  for j=1,4 do coroutine.yield() end
  pairPad=0
  for j=1,15 do coroutine.yield() end
 end
 assert(r(0x7309)==7 and r(0x6002)==7,'P2 Rygar')
 qm.pair_selection=""")
    if mode in ('pit','gbpit') and not pair:
        text=text.replace(' qm.pair_selection=',""" for step=2,6 do
  pairPad=1
  for j=1,4 do coroutine.yield() end
  pairPad=0
  for j=1,15 do coroutine.yield() end
 end
 assert(r(0x7309)==6 and r(0x6002)==6 and r(0x5fe0)==0,'P2 Pit')
 qm.pair_selection=""")
    if mode in ('pit','gbpit'):
        if mode=='gbpit':
            if not pair:
                text=text.replace(' qm.pair_selection=',""" pairPad=32
 for j=1,4 do coroutine.yield() end
 pairPad=0
 for j=1,15 do coroutine.yield() end
 assert(r(0x5fe0)==1,'P2 GB Pit alternate')
 qm.pair_selection=""")
            text+="""
emu.addMemoryCallback(guarded(function(a,v)
 if not qm.stage_Main_costs or #qm.stage_Main_costs<=20 or r(15)~=8 or r(0x5d9c)~=194 then return end
 local page=qm.upper*256+v
 assert(r(0x5fe0)==0 and r(0x76b)==1,'Pit alternate leaked')
 assert(page==808 or page==809 or page==812,'GB Pit CHR '..page..' low '..r(0x14e)..' mode '..r(0x73e7)..' area '..r(0x761)..' n '..#qm.stage_Main_costs)
 qm.pages=qm.pages or {}
 qm.pages[tostring(page)]=true
end),emu.callbackType.write,0x5127)
"""
        text+="""
local previousC
emu.addMemoryCallback(guarded(function(a)
 if emu.convertAddress(a).address//8192~=109 then return end
 previousC={r(0x7da1),emu.convertAddress(0xc000).address}
end),emu.callbackType.exec,0xacb7)
emu.addMemoryCallback(guarded(function(a)
 if emu.convertAddress(a).address//8192~=109 then return end
 assert(previousC and previousC[1]==r(0x7da1) and previousC[2]==emu.convertAddress(0xc000).address,'P2 C window restoration')
 previousC=nil
 qm.restores=(qm.restores or 0)+1
end),emu.callbackType.exec,0xab98)
"""
    elif mode=='proto':
        text=text.replace(' qm.pair_selection=',""" pairPad=32
 for n=1,4 do coroutine.yield() end
 pairPad=0
 for n=1,15 do coroutine.yield() end
 assert(r(0x73dd)==1,'P2 Proto Man')
 qm.pair_selection=""")
        text+="""
local upper=0
emu.addMemoryCallback(guarded(function(a,v)
 if a==0x5130 then upper=v&3 end
 if a==0x5127 and qm.stage_Main_costs and #qm.stage_Main_costs>20 then
  local page=upper*256+v
  assert(page>=256 and page<=265,'Proto Man CHR '..page)
  qm.pages=qm.pages or {}
  qm.pages[tostring(page)]=true
 end
end),emu.callbackType.write,0x5127,0x5130)
"""
    text=text.replace('right=n>=70','b=n==35 or n==43 or (n>=92 and n<97),right=n>=70')
    if mode in ('pit','gbpit'):
        text=text.replace('n==35 or n==43','(n>=35 and n<=40) or n==43')
    if same_slot:
        text=text.replace('n==35 or n==43','(n>=34 and n<=37) or (n>=42 and n<=45)').replace('>=186','>=280').replace('#audio.frames<=192','#audio.frames<=640')
    if mode in ROW_TWO or mode in ('mega',True,'helmet','samus','bill','lance','contra','rygar','proto'):
        text+="""
local previousC
emu.addMemoryCallback(guarded(function(a)
 if emu.convertAddress(a).address//8192~=120 then return end
 assert(not previousC,'Reentered native renderer')
 previousC={r(0x7da1),emu.convertAddress(0xc000).address}
end),emu.callbackType.exec,0xac37)
emu.addMemoryCallback(guarded(function(a)
 if not previousC or emu.convertAddress(a).address//8192~=120 then return end
 assert(previousC[1]==r(0x7da1) and previousC[2]==emu.convertAddress(0xc000).address,'P2 native bank restoration')
 previousC=nil
 qm.restores=(qm.restores or 0)+1
end),emu.callbackType.exec,0xa892)
"""
    if mode in DUO or mode in ('jay','steve','mike','mega',True,'helmet'):
        text=text.replace('address//8192~=120','address//8192~=119').replace('exec,0xac37','exec,0xa980').replace('exec,0xa892','exec,0xa970').replace('if not previousC or emu.convertAddress(a).address//8192~=119','if not previousC or emu.convertAddress(a).address//8192~=109')
    if mode in ('samus','bill','lance','contra'):
        text=text.replace('>=186','>=250').replace('#audio.frames<=192','#audio.frames<=400')
        text=text.replace('b=n==35','up=n>=160 and n<180,down=n>=223 and n<235,b=n>=163 and n<166 or n>=172 and n<175 or n>=225 and n<228 or n==35')
        text=text.replace('right=n>=70','right=n>=171 and n<200 or n>=70').replace('left=n>=121','left=n>=223 and n<235 or n>=121')
        if mode=='contra':
            text=text.replace('right=(n>=50 and n<64) or (n>=120 and n<161),a=n==55 or (n>=142 and n<158)','b=n>=163 and n<166 or n>=172 and n<175,right=n>=160 and n<178')
        marker="qm.stage_Main_costs[#qm.stage_Main_costs+1]=emu.getState()['cpu.cycleCount']-stageStart"
        assert marker in text
        text=text.replace(marker,marker+"""
 local n=#qm.stage_Main_costs
 if n==168 or n==170 or n==176 or n==178 or n==228 or n==230 then
  qm.aim=qm.aim or {}
  local s={r(0x14e),r(0x71f),r(0xdc),r(0xdd)}
  for j=0,1 do
   for _,addr in ipairs({0x5dac,0x5db4,0x5dae,0x5db0}) do s[#s+1]=r(addr+j) end
  end
  qm.aim[tostring(n)]=s
  if r(0x6002)==3 then
   for i=0,9 do
    if r(0x6c6b+i)~=0 and (s[5]~=0 or s[9]~=0) then
     qm.leadShot=qm.leadShot or {}
     table.insert(qm.leadShot,{n,i,r(0x6c75+i)+256*r(0x6c7f+i),r(0x6c89+i),r(0x6cd9+i)})
    end
   end
  end
 end
 """)
    if chip_pair:
        # An input poll may span two completed logical updates on a
        # retained frame. Hold each press across separate polling windows.
        text=text.replace('b=n==35 or','b=(n>=34 and n<=38) or')
    a=text.index('  if n>=30 then assert(qm.bank7')
    b=text.index('  qm.phaseNow=',a)
    observe="""
  if n>=30 and n<=150 then
   local count=0
   local pellets=0
   for i=0x210,0x2fc,4 do
    if r(i)<240 and r(i+1)&0xc1==193 then count=count+1 end
    if r(i)==r(0x5db0) and r(i+1)==0x58 and r(i+2)==3 and (r(i+3)==r(0x5dae) or r(i+3)==r(0x5daf)) then pellets=pellets+1 end
   end
   if n==50 then assert(pellets==2,'missing Buster graphics') end
   if pellets>0 then
    local data=''
    for j=0x180,0x19f do data=data..string.format('%02x',emu.read(qm.shared*1024+j,emu.memType.nesChrRom)) end
    assert(data=='0000000000000000000000000000182400000000000000002418000000000000','Unexpected shot pixels '..data)
    qm.ringChecks=(qm.ringChecks or 0)+1
   end
   qm.poses=qm.poses or {}
   qm.poses[tostring(n)]={r(0x14e),qm.bank7,count,r(0x5dac),r(0x5dad),r(0x5db0),r(0x5db1),r(0x5d9e),r(0x6002),r(0x768)}
  end
"""
    if chip_pair:
        # A skipped draw retains the last OAM while projectile coordinates
        # continue advancing. Check every published frame of the two-shot burst.
        observe=observe.replace("if n==50 then assert(pellets==2,'missing Buster graphics') end","""
   if n>=50 and n<=60 then
    assert(r(0x5dac)~=0 and r(0x5dad)~=0,'inactive shot lane')
    if r(0x13c)==0 then
     assert(pellets==2,'missing visible shots '..n..' '..pellets)
     qm.dualDraws=(qm.dualDraws or 0)+1
    end
    if n==60 then assert((qm.dualDraws or 0)>0,'No published shot pair') end
   end""")
    if same_slot:
        # The input poll may see the last completed OAM while logic advances.
        observe=observe.replace('r(i+3)==r(0x5dae) or r(i+3)==r(0x5daf)',
            'r(i+3)==r(0x5dae) or r(i+3)==r(0x5daf) or r(i+3)==qm.lastA or r(i+3)==qm.lastB').replace(
            '   if n==50 then','   qm.lastA,qm.lastB=r(0x5dae),r(0x5daf)\n   if n==50 then')
    if mode=='scrooge':
        text=text.replace('b=n==35 or n==43 or (n>=92 and n<97)', 'b=(n>=35 and n<40) or n>=96,down=n>=96')
        observe=observe.replace("if n==50 then assert(pellets==2,'missing Buster graphics') end","assert(pellets==0,'Unexpected cane shot')")
    if mode in ('rygar','mike'):
        text=text.replace('b=n==35 or n==43 or (n>=92 and n<97),right=n>=70','b=(n>=35 and n<=38) or n==43 or (n>=125 and n<129),right=n>=40')
        observe=observe.replace('r(i)==r(0x5db0)','r(i)==r(0x5db1)').replace('r(i+3)==r(0x5dae) or ','')
        observe=observe.replace("if n==50 then assert(pellets==2,'missing Buster graphics') end","""assert(r(0x5dac)==0,'Duplicate disc')
   qm.disc=qm.disc or {}
   qm.disc[tostring(n)]={r(0x5dad),r(0x5daf),r(0x5d9d),pellets}""")
    if mode in (True,"mega","helmet") or pair or mode=='rygar' or mode in ROW_TWO:
        # Input callbacks can skip Main boundaries. Inspect the completed OAM.
        marker="qm.stage_Main_costs[#qm.stage_Main_costs+1]=emu.getState()['cpu.cycleCount']-stageStart"
        assert marker in text
        a=text.index('  if n>=30 then assert(qm.bank7')
        b=text.index('  qm.phaseNow=',a)
        text=text[:a]+text[b:]
        return text.replace(marker,marker+"\n do local n=#qm.stage_Main_costs\n"+observe+"\n end\n").replace('or n==43 or','or (n>=43 and n<=47) or')
    return text[:a]+observe+text[b:]

def check(result,requested,receipt):
    mode=requested
    for name,v in result['rows'].items():
        q=v['receipt']['qm']
        if requested=='contra':
            assert q['leadVariant']==int(name=='LANCE BEAN')
            mode='bill' if q['leadVariant'] else 'lance'
        if requested=='pitpair':
            assert q['leadVariant']==int(name=='GB PIT')
            mode='pit' if q['leadVariant'] else 'gbpit'
        if requested=='cdpair':
            assert q['leadVariant']==int(name=='DALE')
            mode='dale' if name=='CHIP' else 'chip'
        if requested=='jspair':
            assert q['leadVariant']==(32 if name=='JAY MCCRAY' else 64)
            mode='steve' if name=='JAY MCCRAY' else 'jay'
        lead=16 if requested=='jspair' else 14 if requested=='cdpair' else 6 if requested=='pitpair' else 3 if requested=='contra' else 0 if name=='MARIO' else 8
        poses=q['poses']
        print(name,poses['30'],poses['50'],poses['90'],poses['130'])
        if mode in ('pit','gbpit'):
            assert q['restores']>120
            assert all(s[9]==9 and s[8]==lead for s in poses.values())
            if mode=='gbpit':
                assert set(q['pages'])=={'808','809','812'}
            base=40 if mode=='gbpit' else 213
            assert poses['30'][::2][:2]==[base,4] and poses['90'][::2][:2]==[base,4]
            assert any(s[0]==base+1 and s[2]==6 for s in poses.values()),poses
        elif mode in ('samus','bill','lance'):
            assert q['restores']>120
            aim=q['aim']
            expected={'bill':(32,32,33),'lance':(124,126,127),'samus':(155,155,None)}[mode]
            for n in (168,176,228):
                first,last=aim[str(n)],aim[str(n+2)]
                page=expected[(168,176,228).index(n)]
                if page is not None:assert first[0]==last[0]==page,(name,n,aim)
                if n==168:
                    speeds=[(128,252)]
                elif n==176:
                    speeds=[(128,252),(128,252) if mode=='samus' else (3,253)]
                else:
                    speeds=[(252,0) if mode=='samus' else (253,3)]
                active=[]
                for j in (4,8):
                    if not first[j]:continue
                    vx,vy=first[j:j+2]
                    active.append((vx,vy))
                    assert (last[j+2]-first[j+2]+last[1]-first[1])%256==2*vx%256,(name,n,aim)
                    assert (last[j+3]-first[j+3])%256==2*vy%256,(name,n,aim)
                assert sorted(active)==sorted(speeds),(name,n,aim)
            if requested=='contra':
                shots=q['leadShot']
                assert any(a[1]==b[1] and a[2]!=b[2] and a[0]<b[0] and a[4]<b[4]
                           for a in shots for b in shots),shots
        for row in poses.values():
            assert row[8:]==[lead,{'proto':129,'samus':135,'bill':131,'lance':133,'pit':9,'gbpit':9,'rygar':137}.get(mode,ROW_TWO.get(mode,(0,1))[1])],row
            assert row[2]>0,row
        if mode in ('bill','lance'):
            stand,jump=(([34,27,10],[37,30,5]) if mode=='bill' else ([117,81,12],[124,86,6]))
            assert poses['30'][:3]==stand and poses['90'][:3]==jump
        elif mode in ('pit','gbpit'):
            assert poses['40'][::2][:2]==[base+1,6],poses['40']
        elif mode=='samus':
            assert poses['30'][:3]==[154,101,11] and poses['90'][:3]==[159,106,10]
        elif mode=='scrooge':
            assert q['restores']>120
            assert poses['30'][::2][:2]==[167,9] and poses['90'][::2][:2]==[168,9]
            assert any(p[0]==169 and p[3]>0 for p in poses.values())
            assert any(poses[str(n)][7]==192 and poses[str(n+1)][7]<192 for n in range(100,150))
        elif mode in ROW_TWO and mode!='mike':
            _,_,idle,jump,count,air=ROW_TWO[mode]
            if mode in ('jay','steve'):assert all(p[0]==p[1]==idle for p in poses.values())
            assert q['restores']>120 and q['ringChecks']>0
            assert poses['30'][::2][:2]==[idle,count] and poses['90'][::2][:2]==[jump,air]
        elif mode in ('rygar','mike'):
            disc=[q['disc'][str(i)] for i in range(30,151)]
            assert any(r[2]!=disc[0][2] for r in disc[:25])
            assert q['restores']>120
            if mode=='mike':
                assert all(poses[str(n)][::2][:2]==[196,4] for n in (30,90))
            else:assert poses['30'][::2][:2]==[219,4] and poses['90'][::2][:2]==[220,4]
            assert any(r[0]==4 and r[3] for r in disc[:15])
            assert any(r[0]==252 and r[3] for r in disc[15:30])
            assert all(r[0]==0 for r in disc[35:80])
            assert any(r[0]==252 and r[3] for r in disc[95:105])
            reverse=103 if mode=='mike' else 107
            assert any(r[0]==4 and r[3] for r in disc[reverse:])
            if mode=='mike':assert all(r[0]==0 for r in disc[112:])
        elif mode=='proto':
            assert {'256','260','264','265'}<=set(q['pages']),q['pages']
            assert poses['30'][2]==9 and poses['90'][2]==8
        else:
            from coop_second_guest import mega_frames
            data=mega_frames()
            base=7 if mode=='helmet' else 0
            assert q['restores']>120
            for frame,pose in [('30',0),('90',4)]:
                offset=(base+pose)*32
                assert poses[frame][::2][:2]==list(data[offset:offset+2])
        if mode not in ('rygar','scrooge','mike'):
            assert poses['50'][3:5]==[4,4]
            assert poses['50'][5:7]==poses['60'][5:7]
        assert poses['90'][7]<poses['30'][7]
    result['scope']='Private opening only. Controller two chooses Mega Man, runs, jumps, fires two level shots, P1 Mario/Luigi retained. No palette or full moveset certification.'
    result['mega_checks_passed']=True
    if mode in ('pit','gbpit'):result['scope']='P2 Pit native sprite tables, C window restoration, jump and two shared ranged shots. Opening only.'
    if mode=='gbpit':result['scope']=result['scope'].replace('P2 Pit','P2 GB Pit')
    if requested=='pitpair':result['scope']='Pit and GB Pit in both orders, independent variants, P1 music owner, P2 jump and two shots.'
    if mode in ROW_TWO:result['scope']='P2 '+mode+' selection, native sprites, jumps and two shared shots. Basic movement and weapons only.'
    if requested=='jspair':result['scope']='Jay and Steve in both orders, P1 variant and music owner, P2 movement and shots.'
    if requested=='cdpair':result['scope']='Chip and Dale in both orders, P1 music owner, separate P2 jump and shots.'
    if mode=='scrooge':result['scope']='P2 Scrooge cane swing, jump and Down+B floor bounce with both leads.'
    if mode=='mike':result['scope']='Mike P2, one returning yo-yo, both facings, Mario and Luigi leads.'
    if mode=='rygar':result['scope']='Rygar P2 movement, one returning disc, moving catch, both directions, Mario and Luigi leads.'
    if mode=='proto':result['scope']=result['scope'].replace('Mega Man','Proto Man')
    if mode=='samus':result['scope']=result['scope'].replace('Mega Man','Samus')
    if mode in ('bill','lance'):result['scope']=result['scope'].replace('Mega Man',mode.title())
    if mode=='helmet':result['scope']+=' Helmet form seeded at spawn.'
    if requested=='contra':result['scope']='Bill and Lance in both orders, P1 identity and music owner, P2 jump and two shots. Opening only.'
    if requested in ('samus','contra','bill','lance'):
        result['scope']+=' Directional shots sampled on Main completion, including camera compensation and two concurrently active lanes.'
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')

if __name__=='__main__':
    from coop_private_probe import run
    run(mega=True)
