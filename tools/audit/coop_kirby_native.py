"""Controller-only P2 Kirby checks including duplicate and opposite alternate."""
import json
from pathlib import Path


def route(text,row,mode):
    import coop_mega_probe
    text=coop_mega_probe.route(text,row,'mega')
    a=text.index(" assert(r(0x7309)==0,'P1 input during P2 selection')")
    b=text.index(' qm.pair_selection=',a)
    setup="""
 local function p2edge(key)
  pairPad=key
  for j=1,4 do coroutine.yield() end
  pairPad=0
  for j=1,15 do coroutine.yield() end
 end
"""
    if mode=='kirbypair':
        text=text.replace('#audio.frames<=192','#audio.frames<=480')
        setup+="""
 assert(r(0x7309)==12,'P2 did not inherit Kirby slot')
 if r(0x5fe9)~=0 then checkTurn('P2','LOCK');p2edge(32) end
"""
    else:
        setup+="""
 assert(r(0x7309)==0,'P1 changed P2 cursor')
 for _,key in ipairs({4,1,1,1,1}) do p2edge(key) end
 checkTurn('P2','OK  ')
 p2edge(32)
 checkTurn('P2','LOCK')
 assert(r(0x5fe9)==1,'Meta Knight toggle')
 p2edge(32)
"""
    text=text[:a]+setup+"""
 assert(r(0x7309)==12 and r(0x6002)==13 and r(0x5fe9)==0 and r(0x766)==2,'Kirby not selectable')
"""+text[b:]
    text=text.replace('right=p==1','right=p==1,down=p==4')
    text=text.replace('b=n==35 or','b=(n>=34 and n<=38) or')
    text=text.replace("if n==50 then assert(pellets==2,'missing Buster graphics') end",
                      "if n==50 then assert(r(0x5dac)~=0 and r(0x5dad)~=0,'Missing P2 shot lanes') end")
    # In the opening observe emitted OAM at the actual end of the shared
    # reader's invocation. A retained draw uses the preceding buffer.
    return text+"""
local pieces
emu.addMemoryCallback(guarded(function(a)
 if emu.convertAddress(a).address//8192~=109 or not qm.stage_Main_costs then return end
 local n=#qm.stage_Main_costs
 if n<25 or n>=150 then return end
 assert(r(0x768)==33 and r(0x5fe9)==LEAD_ALT,'Wrong Kirby player')
 assert(r(0x6002)==LEAD_RAW and r(0x72da)==LEAD_MUSIC,'P1 music or identity changed')
 assert(emu.convertAddress(0xc000).address//8192==73,'Kirby body bank')
 local id=0
 local speed=r(0x5d9f)
 if speed~=0 then id=speed>=128 and 34 or 42
 elseif r(0xdd)&3~=0 then id=({18,20,22,20})[((r(0x5da3)>>2)&3)+1] end
 if r(0x5da2)&64~=0 then id=id+1 end
 local ptr=r(9)+256*r(10)
 assert(ptr==r(0xc07a+id)+256*r(0xc0f4+id) and r(0x14e)==r(0xc000+id),'Wrong Kirby pose '..id)
 assert(r(0x73e7)==129 and r(0x73ee)~=0 and r(ptr)==8,'Wrong Kirby page')
 pieces={}
 for i=1,5,4 do
  table.insert(pieces,{(r(0x5d9e)+r(ptr+i+2)-16)&255,r(ptr+i)|193,r(ptr+i+1)|1,(r(0x5d9d)+r(ptr+i+3))&255})
 end
 qm.kirbyFrames=qm.kirbyFrames or {}
 local key=tostring(id)
 qm.kirbyFrames[key]=(qm.kirbyFrames[key] or 0)+1
end),emu.callbackType.exec,0xac55)
emu.addMemoryCallback(guarded(function(a)
 if not pieces or emu.convertAddress(a).address//8192~=109 then return end
 for _,part in ipairs(pieces) do
  local seen=false
  for i=0x210,0x2fc,4 do
   if r(i)==part[1] and r(i+1)==part[2] and r(i+2)==part[3] and r(i+3)==part[4] then seen=true;break end
  end
  assert(seen,'Missing Kirby OAM '..table.concat(part,','))
 end
 qm.checkedKirby=(qm.checkedKirby or 0)+1
 pieces=nil
end),emu.callbackType.exec,0xa970)
""".replace('LEAD_RAW',str(row['raw'])).replace('LEAD_MUSIC',str(13 if mode=='kirbypair' else 255)).replace('LEAD_ALT',str(int(row['name']=='META KNIGHT')))


def check(result,mode,receipt):
    assert result['passed']
    assert set(result['rows'])==({'KIRBY','META KNIGHT'} if mode=='kirbypair' else {'MARIO','LUIGI'})
    for name,row in result['rows'].items():
        state=row['receipt']['qm']
        frames=state['kirbyFrames']
        assert state['checkedKirby']==sum(frames.values())>5
        assert '0' in frames and '34' in frames and '42' in frames,frames
        assert any(int(f)&1 for f in frames) and any(f in frames for f in ('18','20','22')),frames
        assert state['poses']['90'][7]<state['poses']['30'][7]
        assert state['ringChecks']>0 and state['restores']>5
    result['scope']='Controller 2 Kirby, lead identity and music, independent Kirby poses checked against native OAM, shared ranged shots. Opening only.'
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')


def flight_route(text):
    # Hold Up, then let gravity return the partner to the floor. Keep the
    # lead idle so that camera recovery cannot account for the ascent.
    a=text.index(' emu.setInput({right=(n>=50')
    b=text.index(' if n%10==0 then',a)
    text=text[:a]+"""
 emu.setInput({up=false,down=false,left=false,right=false,a=false,b=false,start=false,select=false},0,0)
 emu.setInput({up=n>=36 and n<171,down=false,left=false,right=false,a=false,b=false,start=false,select=false},1,1)
"""+text[b:]
    text=text.replace('#qm.stage_Main_costs>=186','#qm.stage_Main_costs>=282')
    for lim in (192,480):text=text.replace('#audio.frames<='+str(lim),'#audio.frames<=800')
    text=text.replace("if n==50 then assert(r(0x5dac)~=0 and r(0x5dad)~=0,'Missing P2 shot lanes') end",
                      "assert(r(0x5dac)==0 and r(0x5dad)==0,'Up fired a shot')")
    text=text.replace('n<25 or n>=150','n<25 or n>=270')
    text=text.replace('if speed~=0 then id=',"""
 qm.peak=math.min(qm.peak or 255,r(0x5d9e))
 if n>=246 then qm.landedY=r(0x5d9e) end
 local leadX=r(0x75)+256*r(0x5c)
 qm.leadAnchor=qm.leadAnchor or {leadX,r(0xbd),n}
 assert(leadX==qm.leadAnchor[1] and r(0xbd)==qm.leadAnchor[2],
     'P1 moved with P2 '..table.concat(qm.leadAnchor,',')..' to '..leadX..','..r(0xbd)..' at '..n)
 if r(0xdd)&8~=0 then
  id=82+((r(0x5da3)-1)&2)
  assert(r(0x5db8)==id,'Inflated animation')
 elseif speed~=0 then id=""")
    text=text.replace('r(ptr)==8','r(ptr)==(id>=82 and 24 or 8)').replace('for i=1,5,4 do','for i=1,r(ptr),4 do')
    return text+"""
emu.addMemoryCallback(guarded(function(a,v)
 if not qm.stage_Main_costs or #qm.stage_Main_costs<30 then return end
 local page=qm.upper*256+v
 assert(page==340 or page==342 or page==348,'Unexpected flight page '..page)
 qm.flightPages=qm.flightPages or {}
 qm.flightPages[tostring(page)]=true
end),emu.callbackType.write,0x5127)
"""


def check_flight(result,mode,receipt):
    assert result['passed']
    assert set(result['rows'])==({'KIRBY','META KNIGHT'} if mode=='kirbypair' else {'MARIO','LUIGI'})
    for name,row in result['rows'].items():
        state=row['receipt']['qm']
        frames=state['kirbyFrames']
        assert state['checkedKirby']==sum(frames.values())>50
        assert set(('0','82','84','42'))<=set(frames),frames
        assert state['flightPages']=={'340':True,'342':True,'348':True}
        assert state['leadAnchor'][2]<36
        assert state['peak']==0 and state['landedY']==192
        assert state['poses']['90'][7]<state['poses']['30'][7]
    result['scope']='P2 Up flight, both inflated poses and physical pages, unobstructed ascent to Y=0 then landing. P1 stationary.'
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
