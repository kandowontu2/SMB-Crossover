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
    text=text.replace('#qm.stage_Main_costs>=186','(qm.finished or #qm.stage_Main_costs>=5400)')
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
 if r(15)==11 then qm.finished=n end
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
    native_pair=partner in ('toad','peach','tank','sunny')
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
    if partner in TURTLES+ICE+('rygar','samus','black','s2luigi') or partner in ROW_TWO:
        # Release run sooner so Luigi can land before the next Goomba.
        script=script.replace('x>=1480','x>=1400')
    if partner in TURTLES+ICE+MODES+('fighter','white','thief'):
        # The second pit starts at 1376. Jump before the camera-relative
        # terrain probe can be skipped on a repeated controller poll.
        script=script.replace(' local slow=', '''
 if r(0x6002)==8 and x>=1310 and x<1376 then
  if x<1340 then qm.hold=-10 else qm.hold=n+18 end
 end
 local slow=''')
    if partner in ROW_TWO or partner in CLASSES+MODES+TURTLES+ICE:
        script=script.replace('b=not slow','b=not slow and not (x>=1800 and x<1980 or x>=2270 and x<2390)')
        # Stage shots fire every 24 updates and may hit terrain or enemies.
        # The stationary opening probe checks two simultaneous shots at 50.
        script=script.replace("if n==50 then assert(pellets==2,'missing Buster graphics') end",
                              "if n==150 then assert((qm.ringChecks or 0)>0,'No visible stage shots') end")
    if partner in ('scrooge','mike'):
        script=script.replace('or x>=2270','or r(0x6002)==0 and x>=2270')
    if partner in GUNNERS or partner in CLASSES+MODES+TURTLES+ICE+('pit','sophia','bass','jay','steve','chip','dale','gbpit'):
        # Luigi's long jump from the last pipe otherwise lands inside the
        # first gap. Release run on the descent to land before the lip.
        script=script.replace('b=not slow','b=not slow and not (r(0x6002)==8 and x>=915 and x<1070)')
        script=script.replace('if r(0x761)==1 and', '''if r(0x6002)==8 and x>=1960 and x<2030 then qm.hold=n+10 end
 if r(0x761)==1 and''')
    if partner in ('scrooge','sophia','s2mario','raph','don'):
        # Release A under the ledge, then take a fresh jump from the floor.
        script=script.replace(' emu.setInput({right=true,b=not slow', '''
 if r(0x6002)==8 and x>=1880 and x<2040 then
  if x<1960 then qm.hold=-10 else qm.hold=n+10 end
 end
 emu.setInput({right=true,b=not slow''')
    if partner in ICE+('leo','mike_turtle'):
        script=script.replace(' local slow=', '''
 if r(0x6002)==0 and x>=1690 and x<1810 then
  if x<1760 then qm.hold=-10 else qm.hold=n+14 end
 end
 local slow=''')
    if partner in ('fighter','black','thief'):
        # Re-arm A after landing from the high shelf, before the Goomba.
        script=script.replace(' local slow=', '''
 if r(0x6002)==0 and x>=1860 and x<1930 then
  if x<1905 then qm.hold=-10 else qm.hold=n+12 end
 end
 local slow=''')
    if partner=='s2mario':
        script=script.replace('if x<1960 then','if x<1905 then')
    if partner=='scrooge':
        script=script.replace('if x<1960 then','if x<1905 then').replace('x>=1800 and x<1980','r(0x6002)==0 and x>=1800 and x<1980')
    if partner=='gbpit' or partner in GUNNERS:
        script=script.replace('x>=1960 and x<2030 then qm.hold=n+10','x>=1820 and x<2030 then qm.hold=x<1970 and -10 or n+10')
        script=script.replace('b=not slow','b=not slow and not (r(0x6002)==8 and x>=1800 and x<1980)')
    if partner in GUNNERS or partner in CLASSES+MODES+TURTLES+ICE+('gbpit','scrooge'):
        script=script.replace(' emu.setInput({right=true,b=not slow', '''
 if r(0x6002)==8 and x>=2210 and x<2650 and r(0x1e)~=0 and y<124 then qm.hold=-10 end
 emu.setInput({right=true,b=not slow''')
    if partner in GUNNERS or partner in CLASSES+MODES+TURTLES+ICE+('bass','jay','steve','chip','dale','gbpit'):
        # Land between the first two pits before pressing A again.
        script=script.replace('x<1070','x<1150')
    if partner or native_pair:
        script=script.replace('  qm.finished=n\n  qm.reentry=',"""  qm.arrived=qm.arrived or n
  if r(0x768)==14 and n>qm.arrived then
   assert(qm.bank7==14,'Tank lost stock atlas '..tostring(qm.bank7))
   qm.tankAtlas=(qm.tankAtlas or 0)+1
  end
  if n>=qm.arrived+32 then qm.finished=n end
  qm.reentry=""")
        if partner:script=script.replace('right=true,a=r(0x5d9f)', 'right=true,b=n%24<5,a=r(0x5d9f)')
        if partner=='mike':
            script=script.replace(' emu.setInput({right=true,b=not slow', '''
 if r(0x6002)==0 and x>=1600 and x<1780 then
  if x<1745 then qm.hold=-10 else qm.hold=n+15 end
 elseif r(0x6002)==8 and x>=1540 and x<1690 then
  if x<1635 then qm.hold=-10 else qm.hold=n+15 end
 end
 emu.setInput({right=true,b=not slow''')
            # Short return range lets Mike throw more frequently than Rygar.
            script=script.replace('b=n%24<5','b=n%18<5')
        script+="""
emu.addMemoryCallback(guarded(function(a,v)
 if not qm.arrived then return end
 local page=qm.upper*256+v
 local gb=r(0x76b)==1
 if r(0x768)==16 then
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
    if partner in ('raph','mike_turtle','nana'):
        script=script.replace('x>=1880 and (x<1900','x>=1908 and (x<1940')
    if partner=='raph':
        script=script.replace('x>=1908 and (x<1940','x>=1904 and (x<1924')
    if partner and partner not in TURTLES+ICE:
        script=script.replace(' emu.setInput({right=true,b=not slow', '''
 if x>=720 and x<730 and r(0x1e)==0 then qm.hold=n%20<6 and -10 or n+12 end
 if x>=2300 and x<2450 and x-u>50 and r(0x1e)==0 then
  qm.waitForPartner=true
 elseif x-u<35 or x>=2450 or x<2300 then qm.waitForPartner=false end
 emu.setInput({right=true,b=not slow''')
        script=script.replace('local cam=r(0x71d)', 'qm.startHold=n<32\n local cam=r(0x71d)')
    if partner in ('link','z2','simon'):
        # Legacy CHR writes occur only when the pose changes.
        script=script.replace('qm.arrived+32','qm.arrived+80')
        script=script.replace('if x<1780 then','if x<1745 then')
    if partner=='simon':
        script=script.replace('x>=1880 and (x<1900','x>=1906 and (x<1940')
    # Start together on routes where P2 needs no head start. For the
    # long gap wait before climbing the steps, even while airborne.
    if partner in ('link','z2','simon','mega','proto'):
        script=script.replace('x>=1480','x>=1400').replace('b=not slow','b=not slow and not (r(0x6002)==8 and x>=915 and x<1150) and not (x>=1800 and x<1980 or x>=2270 and x<2390)')
    if partner in ('rygar','s2luigi','scrooge'):
        script=script.replace('qm.startHold=n<32','qm.startHold=false')
    if partner in ('lina','s2peach','mike'):
        script=script.replace('qm.startHold=n<32','qm.startHold=n<(r(0x6002)==0 and 52 or 32)')
    if partner in ('bill','gbpit','samus','mama','steve','imajin','s2toad','papa','lance','mike'):
        lead=0 if partner in ('imajin','papa','s2toad') else 8
        script=script.replace('if x>=2300 and x<2450 and x-u>50 and r(0x1e)==0 then',
            f'if r(0x6002)=={lead} and x>=2290 and x<2440 and x-u>50 or x>=2300 and x<2450 and x-u>50 and r(0x1e)==0 then')
        script=script.replace('right=true,b=not slow',f'left=r(0x6002)=={lead} and qm.waitForPartner and r(0x46)>0 and r(0x46)<128 or false,right=true,b=not slow')
    if partner in ('s2luigi','rygar'):
        script=script.replace('qm.startHold=false','qm.startHold=n<45').replace('and 52 or 32','and 65 or 48')
    if partner=='lance':
        script=script.replace('qm.startHold=n<32','qm.startHold=n<(r(0x6002)==8 and 40 or 32)')
    if partner in ('gbpit','mega','link','simon','z2'):
        script=script.replace('stage_Main_costs>=5400','stage_Main_costs>=7000')
    if partner=='rygar':
        script=script.replace('qm.startHold=n<45','qm.startHold=n<(r(0x6002)==0 and 52 or 32)')
    if partner=='mike':
        script=script.replace('and 52 or 32','and 65 or 48').replace('x>=1600 and x<1780','x>=1690 and x<1780')
    if partner=='s2luigi':
        script=script.replace('x>=1690 and x<1810 and r(0x6002)==0','x>=1580 and x<1810 and r(0x6002)==0').replace('x<1760 and -10','x<1774 and -10')
    if partner=='steve':
        script=script.replace('qm.startHold=n<32','qm.startHold=n<(r(0x6002)==0 and 32 or 0)')
        script=script.replace('if r(0x6002)==8 and x>=2290','if false and x>=2290').replace('x>=2300 and x<2450','r(0x6002)==0 and x>=2300 and x<2450')
    if partner=='rygar':
        script=script.replace('and 52 or 32','and 52 or 60')
    if not partner:
        script=script.replace('x>=1880 and (x<1900','x>=1914 and (x<1950')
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
        if partner in ('toad','peach'):
            second=10 if partner=='toad' else 12
            assert q['returnPages'] and q['pole']<q['arrived']
        if partner in ROW_TWO:second=ROW_TWO[partner][1]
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
