"""Drive both controllers across 1-1 using the live terrain and actor positions."""
import json
from pathlib import Path
from coop_mega_probe import ROW_TWO
from coop_turtles import TURTLES,IDS
from coop_ice import ICE,IDS as ICE_IDS
from coop_ice_native import check_stage as check_ice_stage
from coop_ff import CLASSES,PAGES
from coop_smb2 import MODES,check_stage
GUNNERS={'samus':135,'bill':131,'lance':133}

def check_gunner(q,partner,lead):
    pages={'samus':{'106':159,'94':147,'97':150},
           'bill':{'22':29,'30':37},'lance':{'82':118,'86':124}}
    # The reentry walk can land on a firing frame instead of WALK1.
    # Both use the native pose map checked in check_native_poses.
    expected=[pages[partner]]
    if partner=='bill':
        expected.extend([{'24':31,'30':37},{'22':29,'24':31,'30':37}])
    if partner=='lance':
        expected.append({'84':122,'86':124})
    if partner=='samus':
        expected.extend([{'101':154,'106':159,'97':150},{'101':154,**pages['samus']}])
    assert q['gunPages'] in expected,q['gunPages']
    assert q['reentry']==[lead,GUNNERS[partner],lead//8]
    assert q['reentryWrites']>5 and q['finished']>=q['arrived']+32
    assert q['pole']<q['arrived'] and q['route'][-1][5:10]==[8,1,194,GUNNERS[partner],194]
    assert q['restores']>120

def route(text,powered,partner=False):
    if partner in GUNNERS:
        text=text.replace('#qm.stage_Main_costs>=250','#qm.stage_Main_costs>=186').replace('#audio.frames<=400','#audio.frames<=192')
    text=text.replace('frame<=2000','frame<=9000').replace('#audio.frames<=192','#audio.frames<=9000')
    text=text.replace('#qm.stage_Main_costs>=186','(qm.finished or qm.failedLife or #qm.stage_Main_costs>=7000)')
    a=text.index(' emu.setInput({right=(n>=50')
    b=text.index('end),emu.eventType.inputPolled)',a)
    script=text[:a]+"""
 local cam=r(0x71d)*256+r(0x71f)
 local x=r(0x75)+256*r(0x5c)
 local y=r(0xbd)
 local u=cam+r(0x5d9d)
 local v=r(0x5d9e)
 if qm.lastLives~=r(0x75f) then
  qm.lifeChanges=qm.lifeChanges or {}
  table.insert(qm.lifeChanges,{n,x,r(0x75f)})
  qm.lastLives=r(0x75f)
 end
 if r(15)==8 and r(0x761)==0 then
  if qm.lastX and x+512<qm.lastX then
   qm.restarts=qm.restarts or {}
   table.insert(qm.restarts,{n,qm.lastX,x,r(0x75f)})
  end
  qm.lastX=x
 end
 local function solid(x,y)
  if y<32 or y>=240 then return false end
  local t=r(0x300+((x>>8)&1)*208+((y-32)//16)*16+((x>>4)&15))
  return t~=0 and t~=0xc2 and t~=0xc3
 end
 local function jump(x,foot,d)
  for i=0,5 do
   local gap=r(0x76+i)+256*r(0x5d+i)-x
   if r(16+i)==1 and r(23+i)<21 and r(31+i)<2 and gap>=0 and gap<55 and math.abs(r(0xbe+i)-foot+16)<26 then return true end
  end
  return solid(x+17,foot-1) or solid(x+d,foot-1) or not solid(x+24,foot+1)
 end
 if r(0x761)==1 and r(15)==8 and r(0x5d9c)==194 then
  qm.finished=n
  qm.reentry={r(0x6002),r(0x768),r(0x730a)}
 end
 if r(15)==4 and x>3000 then qm.pole=n end
 -- A lost life is not a completed course. Let the checkpoint restart.
 if r(15)==11 and r(0x75f)==0 then qm.failedLife=n end
 if r(0x1e)==0 then
  if n>(qm.hold or -10)+4 and (jump(x,y+32,42) or x>=1740 and x<1780) then qm.hold=n+22 else qm.hold=-10 end
 end
 local slow=r(0x6002)==8 and x>=1480 and x<1730
 -- Clear the low brick shelf before jumping over the next enemy group.
 if r(0x6002)==8 and x>=1690 and x<1810 then
  if x<1780 then qm.hold=-10 else qm.hold=n+12 end
 end
 emu.setInput({right=true,b=not slow,a=n<=(qm.hold or -10)},0,0)
 emu.setInput({right=true,a=r(0x5d9f)==0 and jump(u,v+16,25)},1,1)
 if n%40==0 or qm.finished then
  qm.route=qm.route or {}
  table.insert(qm.route,{n,x,y,u,v,r(15),r(0x761),r(0x767),r(0x768),r(0x5d9c),r(0x5daa)})
 end
"""+text[b:]
    native_pair=partner in ('toad','peach','tank','sunny','celeste','madeline')
    if partner=='peach':
        script=script.replace('x>=1480 and x<1730','x>=1400 and x<1730')
    if native_pair:partner=False
    if not partner:
        script=script.replace(' local slow=', '''
 if x>=1430 and x<1570 then
  qm.hold=x<1495 and -10 or n+14
 end
 local slow=''')
        # Native jump height depends on holding A during ascent.
        script=script.replace('a=r(0x5d9f)==0 and jump(u,v+16,25)',
                              'a=r(0x5d9f)>=128 or r(0x5d9f)==0 and jump(u,v+16,25)')
    if (not partner or partner=='mike' or partner in TURTLES+ICE) and not powered:
        script=script.replace('if x<1780 then','if x<1745 then')
    if partner in ROW_TWO or partner in CLASSES+MODES+TURTLES+ICE or partner=='kirby':
        # A shot may hit an enemy before the opening probe's fixed sample.
        script=script.replace("if n==50 then assert(pellets==2,'missing Buster graphics') end",
                              "if n==150 then assert((qm.ringChecks or 0)>0,'No visible stage shots') end")
    if partner or native_pair:
        script=script.replace('  qm.finished=n\n  qm.reentry=',"""  qm.arrived=qm.arrived or n
  if r(0x768)==14 and n>qm.arrived then
   assert(qm.bank7==14,'Tank lost stock atlas '..tostring(qm.bank7))
   qm.tankAtlas=(qm.tankAtlas or 0)+1
  end
  if n>=qm.arrived+32 then qm.finished=n end
  qm.reentry=""")
        if partner:
            # A zero Y speed can be an airborne apex. Always release A after
            # a press so a failed airborne attempt can retry on solid ground.
            script=script.replace('right=true,a=r(0x5d9f)', 'right=true,b=n%24<5,a=r(0x5da0)<128 and r(0x5d9f)')
        if partner=='mike':
            # Short return range lets Mike throw more frequently than Rygar.
            script=script.replace('b=n%24<5','b=n%18<5')
        script+="""
emu.addMemoryCallback(guarded(function(a,v)
 if not qm.arrived then return end
 local page=qm.upper*256+v
 local gb=r(0x76b)==1
 if r(0x768)==18 or r(0x768)==20 then
  assert(page==760-r(0x768),'Celeste CHR '..page)
  qm.returnPages={[tostring(page)]=true}
 elseif r(0x768)==16 then
  assert(page==724,'Sunny CHR '..page)
  qm.returnPages={['724']=true}
 elseif r(0x768)==14 then
  assert(page==14,'Tank page '..page)
  qm.returnPages={['14']=true}
 elseif r(0x768)==10 or r(0x768)==12 then
  local base=r(0x768)==10 and 902 or 909
  assert(page==base or page==base+1,'Partner page '..page)
  qm.returnPages=qm.returnPages or {}
  qm.returnPages[tostring(page)]=true
 elseif r(0x768)>=145 or (r(0x768)&0xf5)==53 or (r(0x768)&0xfd)==29 then
  qm.classReturn=qm.classReturn or {}
  qm.classReturn[tostring(page)]=r(0x72da)
 elseif r(0x768)==135 or r(0x768)==131 or r(0x768)==133 then
  qm.gunPages=qm.gunPages or {}
  qm.gunPages[tostring(page)]=r(0x14e)
 elseif r(0x768)==33 then
  assert(page==340 or page==342,'Reentry Kirby graphics '..page)
  qm.returnPages=qm.returnPages or {}
  qm.returnPages[tostring(page)]=true
 elseif r(0x768)==17 then assert(page==708,'Reentry Mike graphics '..page)
 elseif r(0x768)==49 then assert(r(0x14e)==216 and page==216,'Reentry Jay graphics '..page)
 elseif r(0x768)==81 then assert(r(0x14e)==220 and page==220,'Reentry Steve graphics '..page)
 elseif r(0x768)==3 or r(0x768)==11 then assert(page>=412 and page<=421,'Reentry Chip/Dale graphics '..page)
 elseif r(0x768)==21 then assert(page>=114 and page<=116,'Reentry Scrooge graphics '..page)
 elseif r(0x768)==139 then assert(page>=135 and page<=139,'Reentry Bass graphics '..page)
 elseif r(0x768)==141 then assert(page==142 or page==143,'Reentry Ryu graphics '..page)
 elseif r(0x768)==143 then assert(page==150 or page==151,'Reentry Sophia graphics '..page)
 elseif r(0x768)==137 then assert(page==130 or page==131,'Reentry Rygar graphics '..page)
 elseif gb then assert(page==808 or page==809 or page==812,'Reentry GB graphics '..page)
 else assert(page==124 or page==125,'Reentry Pit graphics '..page) end
 assert(r(0x5fe0)==0,'Lead variant changed')
 qm.reentryVariant=r(0x76b)
 qm.reentryWrites=(qm.reentryWrites or 0)+1
end),emu.callbackType.write,0x5127)
"""
    script=script.replace(' emu.setInput({right=true,b=not slow', '''
 if x>=1690 and x<1810 and r(0x6002)==0 then
  qm.hold=x<1760 and -10 or n+12
 end
 if x>=1830 and x<2060 then
  if r(0x6002)==8 then
   qm.hold=(x>=1880 and (x<1900 or r(0x1e)==0)) and n+8 or -10
  elseif x<1900 then qm.hold=-10
  elseif x<1930 then qm.hold=n+8
  elseif r(0x1e)==0 then qm.hold=n+5
  elseif y<150 then qm.hold=-10 end
 end
 emu.setInput({right=true,b=not slow''')
    if partner in ('link','z2','simon'):
        script=script.replace('qm.arrived+32','qm.arrived+80')
    if not partner:
        script=script.replace('x>=1880 and (x<1900','x>=1914 and (x<1950')
    if partner:
        # Both brothers now use Mario's movement tables. Share the controller
        # policy only, leaving the identity and graphics observers untouched.
        start=script.index(' if r(0x1e)==0 then',script.index(' local function jump'))
        end=script.index('},0,0)',start)+6
        script=script[:start]+"""
 if r(0x1e)==0 then
  if n>(qm.hold or -10)+4 and (jump(x,y+32,42) or x>=1740 and x<1780) then qm.hold=n+22 else qm.hold=-10 end
 end
 if x>=1690 and x<1810 then qm.hold=x<1760 and -10 or n+12 end
 if x>=1830 and x<2060 then
  if x<1900 then qm.hold=-10 elseif x<1930 then qm.hold=n+8 elseif r(0x1e)==0 then qm.hold=n+5 elseif y<150 then qm.hold=-10 end
 end
 if x>=720 and x<730 and r(0x1e)==0 then qm.hold=r(0xdc)>=128 and -10 or n+22 end
 if x>=2300 and x<2450 and x-u>50 and r(0x1e)==0 then qm.waitForPartner=true
 elseif x-u<35 or x>=2450 or x<2300 then qm.waitForPartner=false end
 qm.startHold=n<32
 local slow=(x>=1800 and x<1980 or x>=2270 and x<2390)
 emu.setInput({right=true,b=not slow,a=n<=(qm.hold or -10)},0,0)"""+script[end:]
        if partner in ICE+TURTLES+('link','z2','simon','scrooge'):
            script=script.replace('if x<1900 then qm.hold=-10 elseif x<1930 then qm.hold=n+8',
                                  'if x<1915 then qm.hold=-10 elseif x<1950 then qm.hold=n+14')
        if partner in ('fighter','black'):
            script=script.replace(' local slow=(x>=1800', '''
 if x>=2600 and x<2740 and r(0x1e)==0 then
  qm.hold=(x<2655 or r(0xdc)>=128) and -10 or n+18
 end
 local slow=(x>=1800''')
        if partner=='s2peach':
            # Reunite before the staircase so the left camera stop cannot
            # interrupt the following jump while Peach is still hovering.
            script=script.replace('x>=2300 and x<2450 and x-u>50 and r(0x1e)==0',
                                  'x>=2280 and x<2450 and x-u>50').replace('or x<2300 then','or x<2280 then')
    # Give the trailing partner room to catch up before the next running jump.
    return script.replace("not solid(x+24,foot+1)", "not solid(x+(d==25 and 10 or 24),foot+1)").replace("right=true,b=not slow", "right=not qm.startHold and not qm.waitForPartner and (x>=1440 or x-u<88 or r(0x1e)~=0 or jump(x,y+32,50)),b=not slow")

def check(result,powered,receipt,mirror=False,partner=False):
    for name,v in result['rows'].items():
        state=v['receipt']['qm']
        if not state.get('pole'):
            print(name,'first attempt',[p[:3] for p in state['route'] if p[0]<1450][-12:])
    for name,v in result['rows'].items():
        q=v['receipt']['qm']
        print(name,q.get('pole'),q['route'][-4:])
        print('Lives',q['lifeChanges'],'restarts',q.get('restarts',[]))
        assert q.get('pole') and q.get('finished') and q['route'][-1][5:8]==[8,1,194]
        lead=0 if name=='MARIO' else 8
        second=137 if partner=='rygar' else 9 if partner else lead if mirror else 8-lead
        if partner=='tank':
            second=14
            assert q['returnPages']=={'14':True}
        if partner=='sunny':
            second=16
            assert q['returnPages']=={'724':True}
        if partner in ('celeste','madeline'):
            second=18 if partner=='celeste' else 20
            assert q['returnPages']=={str(760-second):True}
        if partner in ('toad','peach'):
            second=10 if partner=='toad' else 12
            assert q['returnPages'] and q['pole']<q['arrived']
        if partner in ROW_TWO:second=ROW_TWO[partner][1]
        if partner=='kirby':
            second=33
            assert q['returnPages'] and q['checkedKirby']>5 and q['ringChecks']>0
        if partner in MODES:
            second=209+2*MODES.index(partner)
            check_stage(q,partner,lead)
        if partner in TURTLES:
            second=IDS[TURTLES.index(partner)]
            assert q['classReturn'] and all(int(p) in (604,608,618,620) and v==255 for p,v in q['classReturn'].items())
        if partner in ICE:
            second=ICE_IDS[ICE.index(partner)]
            check_ice_stage(q,partner,lead)
        if partner in CLASSES:
            i=CLASSES.index(partner)
            second=145+2*i
            assert q['ringChecks']>0 and q['classReturn']
            assert all(int(page) in PAGES[i] and owner==255 for page,owner in q['classReturn'].items())
        if partner in GUNNERS:
            second=GUNNERS[partner]
            check_gunner(q,partner,lead)
        if partner in ROW_TWO and partner!='scrooge':assert q['ringChecks']>0
        assert q['reentry']==[lead,second,lead//8]
        assert q['route'][-1][8:10]==[second,194]
        if partner:
            assert q['reentryVariant']==int(partner=='gbpit')
            if partner=='tank':
                # Stock atlas is retained until its bank changes.
                assert q['reentryWrites']>=1 and q['tankAtlas']==32
            else:
                assert q['reentryWrites']>5
            assert q['finished']>=q['arrived']+32
        if mirror:
            assert len(q['lifeChanges'])==1 and not q.get('restarts')
        if powered:assert q['route'][-1][-1]==2
    result['scope']='Controller-only 1-1 flagpole and 1-2 two-player reentry.'
    if partner:result['scope']+=' Check P2 '+partner+' identity and graphics through 32 more updates.'
    if mirror:result['scope']+=' Mario/Mario and Luigi/Luigi, no life changes or checkpoint retries.'
    if powered:result['scope']='Fixture ROM grants P2 fire form during flagpole slide to verify 1-2 persistence.'
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')

if __name__=='__main__':
    from coop_private_probe import run
    run(stage=True)
