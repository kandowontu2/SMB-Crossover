"""Exercise P2 browsing across P1 variants using real controller edges."""
from pathlib import Path
import json
VEHICLES=('VIC VIPER','OCTOPUS','TWINBEE','PENTAROU')

SPECIAL=('SUPERMAAA MARIO','KAMIKAZE MARIO','CELESTE MARIO','MADELINE','MARIO THE TANK','MINI MARIO','MEGA GIANT MARIO')

FOURTH=(
    ('SMB2 MARIO','SMB2 LUIGI','SMB2 TOAD','SMB2 PEACH','IMAJIN','LINA','PAPA','MAMA'),
    ('MR GIMMICK','BUB','BOB','SONIC','SUPER SONIC'),
    ('SMB3 BOWSER','SMB1 BOWSER','DONKEY KONG','DONKEY KONG JR'),
    ('HULK HOGAN','TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN','RANDY SAVAGE','ANDRE THE GIANT'),
    ('EXCITEBIKE','PRINCE PERSIA','BURNS','SMITH','IRON','BEANS','ARTHUR','GOKU'),
)
PRIVATE_PAGES={'MR GIMMICK':(5,818),'DONKEY KONG':(5,823),'DONKEY KONG JR':(6,961)}

LAND=('LEONARDO','RAPHAEL','MICHELANGELO','DONATELLO','POPO','NANA','ALEX','RYAN','FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF','SUNNY','RASH','ZITZ')

NAMES=('MEGA MAN','PROTO MAN','SAMUS ARAN','BILL RIZER','LANCE BEAN')
ROW2=('SCROOGE MCDUCK','DARKWING DUCK','BASS','QUICK MAN','RYU HAYABUSA','SHINOBI','THOMAS','SOPHIA III','METAL STORM','KIRBY','META KNIGHT','CHIP','DALE','LITTLE MAC','DOC LOUIS','MIKE TYSON','MIKE JONES','JAY MCCRAY','STEVE HERMANN')
MORE=('LINK','ZELDA II LINK','SIMON BELMONT','GRANT','SYPHA','ALUCARD','GETSU FUMA','PIT','GB PIT','RYGAR','KARNOV','ROGUE DAWN')

def route(text,row,luigi):
    text=text.replace(' pairPad=16\n press(16)',""" qm.expectedP1={r(0x6002),r(0x73dd),r(0x5fee),r(0x6c05),r(0x7309)}
 pairPad=16
 press(16)""")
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
 qm.mikeLead=r(0x730b)&96
 qm.cdLead=r(0x5fe1)
 local raw=r(0x6002)
 qm.turtleLead=r(0x5fe6)
 qm.iceLead=r(0x5fec)
 qm.ffLead=r(0x5fef)
 qm.s2Lead=r(0x5fe3)
 local playable=raw==23 or raw==20 or raw==19 or raw==25 or raw==22 or raw==7 or raw==16 or raw==11 or raw==14 or (raw==12 and r(0x73df)==0) or (raw==9 and r(0x5feb)==0 and r(0x5fe5)&32==0) or (raw==10 and r(0x5fe5)&64==0)
 if raw==13 and r(0x5fe9)==0 then playable=true end
 if SLOT>6 and not playable or SLOT==5 and r(0x5fe7)~=0 or SLOT==2 and r(0x5fee)~=0 then
  checkTurn('P2','LOCK')
  edge(16)
  assert(r(0x7307)==2 and r(0x76a)==2,'Locked start escaped')
  checkTurn('P2','LOCK')
 end
 if SLOT>=2 and SLOT<=11 and SLOT~=3 and SLOT~=4 and SLOT~=6 then
  -- Cycle out of a locked alternate and verify the base is reachable.
  local want={[2]=2,[5]=5,[7]=7,[8]=12,[9]=9,[10]=10,[11]=11}
  for step=1,6 do
   edge(32)
   if r(0x6002)==want[SLOT] and r(0x766)==2 then break end
  end
  assert(r(0x6002)==want[SLOT] and r(0x766)==2,'Base partner unreachable '..r(0x6002))
  checkTurn('P2','OK  ')
 else
  edge(32)
 end
 if SLOT==18 then assert(r(0x5fe6)~=qm.turtleLead,'Turtle alternate') end
 if SLOT==19 then assert(r(0x5fec)~=qm.iceLead,'Climber alternate') end
 if SLOT==21 then assert(r(0x5fef)~=qm.ffLead,'Class alternate') end
 if SLOT==24 then assert(r(0x5fe3)~=qm.s2Lead,'SMB2 alternate') end
 if SLOT==15 then assert(r(0x730b)&96~=qm.mikeLead,'Mike alternate') end
 if SLOT==13 then assert(r(0x5fe1)~=qm.cdLead,'Chip alternate') end
 if SLOT==3 then assert(r(0x6c05)~=qm.expectedP1[4],'P2 alternate did not change')
 elseif SLOT>=2 and (SLOT<7 or SLOT>11) and SLOT~=2 then assert(r(0x6002)==qm.expectedP1[1] and r(0x5fee)==qm.expectedP1[3] and r(0x6c05)==qm.expectedP1[4],'P2 changed P1 alternate') end
 qm.browse={r(0x73dd),r(0x5fee),r(0x6c05)}
 if SLOT==0 then
  for n=1,12 do
   if r(0x730a)==0 then break end
   edge(32)
  end
 end
 if SLOT>=8 then
  local reverse={[1]=2,[2]=1,[4]=8,[8]=4}
  for n=#C.directions,1,-1 do edge(reverse[C.directions[n]]) end
 else
  for n=1,SLOT do edge(2) end
 end
 assert(r(0x7309)==0 and r(0x6002)==0,'P2 reached Mario')
""".replace('SLOT',str(row['slot']))+text[b:]
    text=text.replace('start=p==16,select=p==32','start=p==16,select=p==32,left=p==2,right=p==1,up=p==8,down=p==4')
    text=text.replace('and qm.bank0==(r(0x6002)==8 and 132 or 14)','')
    if row['slot']==15:text=text.replace('qm.phaseNow={',"if n>=30 then assert(r(0x730b)&96==qm.mikeLead,'Mike group lead changed') end\n  qm.phaseNow={")
    if row['slot']==18:text=text.replace('qm.phaseNow={',"if n>=30 then assert(r(0x5fe6)==qm.turtleLead and r(0x72da)==19,'Turtle lead changed') end\n  qm.phaseNow={")
    if row['slot']==19:text=text.replace('qm.phaseNow={',"if n>=30 then assert(r(0x5fec)==qm.iceLead and r(0x72da)==20,'Climber lead changed') end\n  qm.phaseNow={")
    if row['slot']==21:text=text.replace('qm.phaseNow={',"if n>=30 then assert(r(0x5fef)==qm.ffLead and r(0x72da)==22,'Class lead changed') end\n  qm.phaseNow={")
    if row['slot']==24:text=text.replace('qm.phaseNow={',"if n>=30 then assert(r(0x5fe3)==qm.s2Lead and r(0x72da)==25,'SMB2 lead changed') end\n  qm.phaseNow={")
    if row['slot']==13:text=text.replace('qm.phaseNow={',"if n>=30 then assert(r(0x5fe1)==qm.cdLead,'Chip lead changed') end\n  qm.phaseNow={")
    text=text.replace('qm.phaseNow={','qm.guest={r(0x6002),r(0x73dd),r(0x5fee),r(0x6c05),r(0x72da),r(0x768),r(0x767)}\n  qm.phaseNow={')
    if luigi:
        text=text.replace(' qm.pair_selection=',""" edge(32)
 for n=1,16 do coroutine.yield() end
 assert(r(0x6002)==8,'P2 reached Luigi')
 qm.pair_selection=""")
    # The input callback can interrupt OAM clearing. Inspect the finished
    # buffer at the existing stage Main completion witness instead.
    marker="qm.stage_Main_costs[#qm.stage_Main_costs+1]=emu.getState()['cpu.cycleCount']-stageStart"
    assert marker in text
    text=text.replace(marker,marker+"""
 local n=#qm.stage_Main_costs
 if n>=20 and n~=qm.lastSample and (qm.lastSample or r(0x13c)==0) then
  local tick=r(0x5da3)
  if qm.lastSample then
   assert(tick==(qm.tick+1)%256,'P2 missed update at '..n)
  end
  qm.tick=tick
  qm.lastSample=n
  local x,y=r(0x5d9d),r(0x5d9e)
  local sx,sy=x,y
  if r(0x13c)>0 then
   sx,sy=qm.renderX,qm.renderY
   qm.skipped=(qm.skipped or 0)+1
   if x~=sx or y~=sy then qm.movingSkipped=(qm.movingSkipped or 0)+1 end
  else
   qm.renderX,qm.renderY=x,y
  end
  local found=false
  for i=0x210,0x2f8,4 do
   if r(i)==sy and r(i+4)==sy and r(i+1)&0xc1==0xc1 and r(i+5)==r(i+1)+2
      and math.min(r(i+3),r(i+7))==sx and math.max(r(i+3),r(i+7))==sx+8
      and r(i+2)&3==1 and r(i+6)&3==1 then found=true;break end
  end
  assert(found,'P2 missing from combined OAM at '..table.concat({n,x,y,r(15),r(0x5d9c),r(0x5daa),r(0x210),r(0x214),r(0x218)},','))
  local owner=qm.expectedP1[1]
  if owner==2 and qm.expectedP1[3]==1 then owner=0x82 end
  assert(r(0x72da)==owner,'P1 music identity lost')
  qm.present=(qm.present or 0)+1
  local px=r(0x75)+256*r(0x5c)
  qm.p1start=qm.p1start or px
  if n>=50 and px>qm.p1start then qm.p1moved={n,px} end
  CHECK_VARIANTS
  if n<45 then qm.origin={x,y} end
  if n>=90 and n<135 and y<qm.origin[2] then qm.airborne={n,x,y} end
  if n>=150 and y==qm.origin[2] and x~=qm.origin[1] then qm.landed={n,x,y} end
 end
 """)
    text=text.replace(' if n%10==0 then',' if n>=125 and n<139 and r(0xdc)==1 and r(0xdd)==2 then qm.opposed=n end\n if n%10==0 then')
    checks=[f"assert(r({c['address']})=={c['value']},'P1 variant {key} lost')" for key,c in zip(row['variants'],row['checks'])]
    checks.append(f"assert(r(0x7ffc)&128=={row['checks'][-1]['value']},'Madeline flag lost')")
    if row['name']=='GETSU FUMA':
        # Menu alias 5/4 is converted into independent gameplay identity 42.
        checks=["assert(r(0x6002)==42,'Getsu gameplay identity')"]
    text=text.replace('CHECK_VARIANTS','\n  '.join(checks))
    if row['name'] in PRIVATE_PAGES:
        slot,page=PRIVATE_PAGES[row['name']]
        text+="""
local hi=0
emu.addMemoryCallback(guarded(function(a,v)
 if a==0x5130 then hi=v&3;return end
 if not qm.stage_Main_costs or #qm.stage_Main_costs<20 then return end
 local page=hi*256+v
 if a==0x5120+SLOT and page==PAGE then qm.privateWrites=(qm.privateWrites or 0)+1 end
 if a==0x5127 then
  assert(page==(r(0x768)==8 and 132 or 14),'P2 slot overwritten '..page)
  qm.partnerWrites=(qm.partnerWrites or 0)+1
 end
end),emu.callbackType.write,0x5125,0x5130)
""".replace('SLOT',str(slot)).replace('PAGE',str(page))
    if row['name']=='SMB1 BOWSER':
        # The native SMB music route uses the same sentinel as Mario.
        text=text.replace('local owner=qm.expectedP1[1]','local owner=255')
    if row['slot']==0:
        if row['name']=='MINI MARIO':
            text+="""
for _,addr in ipairs({0xf06f,0xa690}) do
emu.addMemoryCallback(guarded(function(a)
 if qm.stage_Main_costs and #qm.stage_Main_costs>=20 then
  local key=string.format('%d:%04x',emu.convertAddress(a).address//8192,a)
  qm.audioRoute=qm.audioRoute or {}
  qm.audioRoute[key]=(qm.audioRoute[key] or 0)+1
 end
end),emu.callbackType.exec,addr)
end
"""
        else:
            text=text.replace('local owner=qm.expectedP1[1]','local owner=255')
        text=text.replace('qm.present=(qm.present or 0)+1',"""qm.present=(qm.present or 0)+1
  local pieces={}
  for i=0x200,0x2fc,4 do
   if r(i)<240 and math.abs(r(i+3)-r(0x571))<18 then
    table.insert(pieces,table.concat({r(i+1),r(i+2),r(i+3)-r(0x571),r(i)-r(0xbd)},'/'))
   end
  end
  qm.art=qm.art or {}
  local key=table.concat({r(0x730a),r(0x147),r(0x73e0),r(0x1e),table.concat(pieces,',')},':')
  qm.art[key]=(qm.art[key] or 0)+1
  """)
    if row['name']=='GETSU FUMA':
        text=text.replace('local owner=qm.expectedP1[1]','local owner=42')
    if row['name']=='MEGA GIANT MARIO':
        text+="""
emu.addMemoryCallback(guarded(function(a)
 if not qm.stage_Main_costs or #qm.stage_Main_costs<20 or r(0xa11c)~=128 or r(0xa11d)~=162 then return end
 qm.masks=qm.masks or {}
 qm.masks[tostring(r(0xa38b))]=true
end),emu.callbackType.exec,0xa11e)
"""
        text=text.replace("  assert(found,", """  if n>=25 and n<50 and r(0x13c)==0 then
   local top,bottom=0,0
   for i=0x210,0x2fc,4 do
    if r(i)<240 then
     local bank=r(i+1)&0xc1
     if bank==1 then top=top+1 end
     if bank==65 then bottom=bottom+1 end
    end
   end
   qm.giant=qm.giant or {}
   qm.giant[tostring(n)]={top,bottom,r(0x14b),r(0x14c)}
   assert(top>12 and bottom>12,'Giant body missing '..top..'/'..bottom)
  end
  assert(found,""")
    if row['name']=='ROLL':
        text+="""
local upper=0
emu.addMemoryCallback(guarded(function(a,v)
 if a==0x5130 then upper=v&3;return end
 if not qm.stage_Main_costs or #qm.stage_Main_costs<20 then return end
 local page=upper*256+v
 if a==0x5124 then
  assert(page==366 or page==370 or page==374 or page==378,'Roll body '..page)
  qm.rollBodyWrites=(qm.rollBodyWrites or 0)+1
 elseif a==0x5125 then
  assert(page==367,'Roll shot '..page)
  qm.rollShotWrites=(qm.rollShotWrites or 0)+1
 end
end),emu.callbackType.write,0x5124,0x5130)
"""
        text=text.replace('right=(n>=50','b=n==32 or n==72 or n==106,right=(n>=50')
        text=text.replace('qm.present=(qm.present or 0)+1',"""qm.present=(qm.present or 0)+1
  for i=0x210,0x2fc,4 do
   if r(i)<240 then
    local bank=r(i+1)&0xc1
    if bank==1 then qm.body4=n end
    if bank==65 then qm.shot5=n end
   end
  end""")
    if row['name'] in VEHICLES:
        # A lag-frame poll may interrupt the exchange. Sample the fixture
        # only after the complete weapon history has been returned to P1.
        fixture=''
        if 'Fire fixture active' in text:
            first=text.index(' if n>=30 and n<=70 then')
            last=text.index(' if n%10==0 then',first)
            fixture=text[first:last].replace('0x5da','0x6da').replace('0x5db','0x6db')
            text=text[:first]+text[last:]
        text=text.replace('0x5d9','0x6d9').replace('0x5da','0x6da').replace('0x5db','0x6db')
        text=text.replace('a=n==55 or','a=(n>=32 and n<120 and n%12<4) or n==55 or')
        text=text.replace('qm.present=(qm.present or 0)+1',"""qm.present=(qm.present or 0)+1
  local base,limit=0x5d83,9
  if r(0x5fea)~=0 then base,limit=0x5ec5,27 end
  local active=0
  for i=0,limit-1 do if r(base+i)~=0 then active=active+1 end end
  if n>=32 and n<=119 and active>0 then
   qm.firing=(qm.firing or 0)+1
   if r(0x6dac)~=0 and r(0x6dad)~=0 then qm.jointShots=n end
  end""")
        text+="""
local beforeSwap=nil
emu.addMemoryCallback(guarded(function(a)
 if emu.convertAddress(a).address//8192~=120 or r(0x6002)~=18 then return end
 if a==0xa965 and not beforeSwap then
  beforeSwap={}
  for i=0,32 do beforeSwap[i]=r(0x5d9c+i) end
 end
end),emu.callbackType.exec,0xa965)
emu.addMemoryCallback(guarded(function(a)
 if not beforeSwap or emu.convertAddress(a).address//8192~=126 then return end
 for i=0,32 do assert(beforeSwap[i]==r(0x5d9c+i),'Vehicle state leaked '..i..' '..beforeSwap[i]..'->'..r(0x5d9c+i)..' n='..(qm.restored or 0)) end
 beforeSwap=nil
 qm.restored=(qm.restored or 0)+1
 local n=qm.restored
"""+fixture+"""
end),emu.callbackType.exec,0x8447)
"""
    return text.replace('>=186','>=260').replace('#audio.frames<=192','#audio.frames<=640')+"""
emu.addMemoryCallback(guarded(function(a)
 if not qm.pair_selection or qm.first_stage_frame then return end
 if emu.convertAddress(a).address//8192~=62 then return end
 assert(r(0x7b00)==0xa9 and r(0x7b80)==0x3f,'Wrong CHR source for loader')
 qm.verifiedMount=(qm.verifiedMount or 0)+1
end),emu.callbackType.exec,0xa22d)
emu.addMemoryCallback(guarded(function(a)
 if not qm.pair_selection or qm.first_stage_frame then return end
 if emu.convertAddress(a).address//8192~=66 then return end
 if a==0xa7fc or a==0xa7fe or a==0xa806 or a==0xa824 or a==0xa832 then
  qm.admit=qm.admit or {}
  if #qm.admit<16 then table.insert(qm.admit,{a,emu.getState()['cpu.a'],r(0x7308),r(0x6002)}) end
 end
end),emu.callbackType.exec,0xa7fc,0xa832)
emu.addEventCallback(guarded(function()
 if qm.pair_selection and not qm.first_stage_frame then
  qm.after={r(0x7307),r(0x7308),r(0x6002),r(0x767),r(0x768),r(0x769),r(0x76a),r(0x76c),r(0x7309),r(0x730a),r(0x771),r(0x773)}
 end
end),emu.eventType.endFrame)
"""

def check(result,luigi,receipt):
    for name,v in result['rows'].items():
        q=v['receipt']['qm']
        print(name,q['guest'],q['present'],q.get('airborne'),q.get('opposed'),q.get('landed'))
        raw,proto,rogue,lance,slot=q['expectedP1']
        if name=='GETSU FUMA':
            assert raw==5 and slot==5
            raw=42
        owner=255 if slot==0 or name=='SMB1 BOWSER' else 0x82 if name=='ROGUE DAWN' else raw
        if name=='MINI MARIO':
            owner=41
            assert q['audioRoute']['14:a690']>100,q['audioRoute']
        if name=='MEGA GIANT MARIO':
            assert {str(255^(1<<i)) for i in range(8)}<=set(q['masks'])
            assert all(v[2:]==[168,170] for v in q['giant'].values())
        assert q['guest']==[raw,proto,rogue,lance,owner,8 if luigi else 0,194]
        assert q["present"]>=150
        if name in VEHICLES:
            assert q.get('restored',0)>=240 and q.get('firing',0)>0,name
            if q.get('fire'):assert q.get('jointShots'),name
        if name in PRIVATE_PAGES:assert q.get('privateWrites') and q.get('partnerWrites'),name
        if name in ('SUNNY','ZELDA II LINK'):assert q.get('verifiedMount')==1,name
        if slot==1:assert q['browse'][0]!=proto
        assert q.get('opposed') and q.get('airborne') and q.get('landed'),name
        assert q.get('p1moved'),name
        if name=='ROLL':
            assert q.get('body4') and q.get('shot5'),(q.get('body4'),q.get('shot5'))
            assert q['rollBodyWrites']>0 and q['rollShotWrites']>0
    result['scope']='P1 guest menu restoration, identity, guest audio owner and P2 jump and combined OAM. Opening only.'
    result['guest_checks_passed']=True
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')

if __name__=='__main__':
    from coop_private_probe import run
    run(guests=NAMES)
    run(guests=NAMES,luigi=True)
