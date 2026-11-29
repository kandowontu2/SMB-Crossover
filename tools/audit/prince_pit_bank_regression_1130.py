"""Input-only second-pit bank regression after the passed unarmed four pipes.

Reuse root's exact unarmed prefix through its fourth right-cap rest. Continue
with the established running-jump windows, then hold Up+Right on the second
pit's descent. Native/source telemetry and real DMA/hardware OAM distinguish
an inter-phase coordinate from a Prince actually drawn inside the ground.
No emulator launch, ROM, state, terrain, HP or inventory writer is present.
"""
from hashlib import sha256
from pathlib import Path
import re

from check_ff_stdout_controller_source_1110 import LuaRuntime


ROOT_FACTORY = Path(__file__).with_name('check_prince_ledge_landing_1124.py')
LEFT, RIGHT, TOP = 1376, 1424, 208
CONFIGS = {
    'x1300': dict(mode='grab', takeoff=1300, backup=1312, grab_mask=137, expected_launch=1300),
    'x1304': dict(mode='grab', takeoff=1304, backup=1312, grab_mask=137, expected_launch=0),
    'x1308': dict(mode='grab', takeoff=1308, backup=1312, grab_mask=137, expected_launch=0),
    'ground-up': dict(mode='ground-up', takeoff=1340, backup=1312, grab_mask=137, expected_launch=0),
}
POLICY = r'''
local pit={left=1376,right=1424,top=208,active=false,mode='@MODE@',profile='@PROFILE@',
           takeoff=@TAKEOFF@,backup=@BACKUP@,expected_launch=@EXPECTED@,
           trace={},draws={},events={},queries={},grab_mask=@GRAB@}
late.pit_bank=pit
local function pitPush(rows,row,limit)
 if #rows==limit then table.remove(rows,1)end
 rows[#rows+1]=row
end
local function pitState(s)
 local q={}
 for k,v in pairs(s)do q[k]=v end
 q.source_x=source(0x60f)+256*source(0x610);q.source_y=source(0x611)
 q.old_foot=source(0x86)+256*source(0x87)
 q.surface=source(0x7f)+256*source(0x80);q.surface_row=source(0x81)
 q.material=source(0x9f);q.raw_query=source(0x78)+256*source(0x79)
 q.row=source(0x7c);q.current_row=source(0x83);q.room_rows=source(0x82)
 q.grid={source(0x4b1),source(0x4b2),source(0x4b3)}
 q.alignment={source(0xa1),source(0xa2),source(0x7d)+256*source(0x7e)}
 q.delta=source(0x88);q.origin=source(0x89)+256*source(0x8a)
 q.body={read(0x658)+s.scroll,read(0x659),read(0x65a)+s.scroll,read(0x65b)}
 q.native_query={source(0x1369,3)+256*source(0x136a,3),source(0x136b,3),source(0x136c,3),source(0x136d,3)}
 q.requested_pad=pad;q.source_pad=source(0x40a)
 return q
end
local function pitFloor(s)
 return s.y_high==1 and math.abs(s.y-176)<=3 and math.abs(s.foot-208)<=3 and
        solid(s.x+2,208)and solid(s.x+13,208)
end
local function pitRunning(s)
 return pitFloor(s)and s.action==1 and s.mode==1 and s.pose>=6 and s.pose<=13 and s.lock==0
end
local function pitPhase(name,buttons,s)
 shortPhase('pit-'..name,buttons)
 local q=pitState(s);q.phase=short.phase
 pitPush(pit.events,q,24)
 print('SMB_NATIVE_PROGRESS '..encode({milestone=short.phase,commit=commits,state=q}))
end
local function pitFinish(ok,reason,s)
 pit.complete=ok;pit.reason=reason;pit.stop=pitState(s)
 shortDone(ok,reason,s)
end
local function pitGeometry()
 local rows={}
 for x=1360,1504,16 do
  local q={x=x,tiles={}}
  for y=80,224,16 do q.tiles[#q.tiles+1]={y,tile(x,y)}end
  rows[#rows+1]=q
 end
 return rows
end
local function pitIntersection(b)
 if not b then return 0,0 end
 return math.max(0,b[3]-math.max(b[1],pit.right)+1),
        math.max(0,math.min(b[4],239)-math.max(b[2],pit.top)+1)
end
local function pitRendered(row)
 if not pit.active or not row.world_bounds or row.draw_native_x<1392 or row.draw_native_x>1488 then return end
 local q={physical=row.physical,draw_commit=row.draw_commit,pose=row.pose,action=row.action,
   mode=row.mode,native_x=row.draw_native_x,native_y=row.draw_native_y,
   source_x=row.draw_source_x,world_bounds=row.world_bounds,visible_parts=row.visible_parts,
   camera=row.camera,phase=row.phase}
 local w,h=pitIntersection(row.world_bounds)
 q.bank_overlap={w,h}
 -- Hardware cells include transparent padding. Inspect actual displayed
 -- tunic pixels rather than treating their rectangle's bottom as a foot.
 local screen=emu.getScreenBuffer();local white,above=0,0
 for wy=math.max(160,row.world_bounds[2]),math.min(239,row.world_bounds[4]) do
  for wx=math.max(row.world_bounds[1],row.camera),math.min(row.world_bounds[3],row.camera+255) do
    local color=screen[1+wy*256+wx-row.camera]
    local r,g,b=(color>>16)&255,(color>>8)&255,color&255
    if r>=225 and g>=225 and b>=225 then
     if wy<208 then above=above+1
     elseif wy>=216 and wx>=pit.right then white=white+1 end
    end
  end
 end
 q.white_tunic_pixels_inside_ground=white;q.white_tunic_pixels_above_ground=above
 if w>=4 and h>=8 and white>=4 then
   pit.buried_display=q
   print('SMB_NATIVE_PROGRESS '..encode({milestone='pit-bank-buried-display',evidence=q,native=pitState(state())}))
   pitFinish(false,'Bright Prince pixels are displayed deep inside the solid right bank',state());return
 end
 pitPush(pit.draws,q,24);pit.last_draw=q
end
local function pitStart(s)
 assert(idle(s)and math.abs(s.foot-144)<=1,'Passed fourth right-cap rest before the pit extension')
 pit.active=true;pit.started=commits;pit.initial=pitState(s);short.nextpipe=nil
 pitPhase('first-approach',1,s)
end
local function pitTick(s)
 assert(s.lives==pit.initial.lives and s.hp>0,'Pit regression retains both lives and actual positive health')
 assert(commits-pit.started<1800,'Bounded unarmed continuation from fourth pipe to second pit')
 local age=commits-short.entered
 if s.x>=1320 and s.x<=1488 then
  local key=s.x..':'..s.y..':'..s.action..':'..s.pose..':'..s.mode
  if key~=pit.last_key then pit.last_key=key;pitPush(pit.trace,pitState(s),48)end
 end
 if s.x>=1392 and s.x<=1488 then
  if s.x+13>=1424 and s.foot>=204 and not pit.bank_touch then
   pit.bank_touch=pitState(s)
   print('SMB_NATIVE_PROGRESS '..encode({milestone='pit-bank-first-touch',state=pit.bank_touch}))
  end
  if s.mode==2 or s.mode==6 or s.action==8 or s.action==9 or s.action==24 then
   if not pit.grab then pit.grab=pitState(s)
    print('SMB_NATIVE_PROGRESS '..encode({milestone='pit-bank-original-grip',state=pit.grab}))end
  end
  if s.action==10 and not pit.climb then pit.climb=pitState(s)
   print('SMB_NATIVE_PROGRESS '..encode({milestone='pit-bank-original-climb',state=pit.climb}))end
  local onbank=solid(s.x+2,208)and solid(s.x+13,208)
  local deep=onbank and s.y_high==1 and s.y>=184 and s.foot>=216
  pit.buried_updates=deep and(pit.buried_updates or 0)+1 or 0
  if pit.buried_updates>=3 then
   pit.buried_native=pitState(s)
   print('SMB_NATIVE_PROGRESS '..encode({milestone='pit-bank-sustained-native-burial',state=pit.buried_native}))
   pitFinish(false,'Native body and source feet stayed below the solid right-bank top',s);return
  end
 end
 if short.phase=='pit-first-approach' then
  if s.x>=1059 and s.x<=1090 and pitRunning(s) then
   assert(tile(1088,208)==0x54 and tile(1104,208)==0 and tile(1120,208)==0 and tile(1136,208)==0x54,
     'Actual authored first pit and both banks')
   pit.first_request=pitState(s);pitPhase('first-takeoff',129,s)
  elseif s.x>1090 then pitFinish(false,'Missed supported first-pit running jump window',s)end
 elseif short.phase=='pit-first-takeoff' then
  if s.action==4 then pit.first_admission=pitState(s);pitPhase('first-flight',1,s)end
 elseif short.phase=='pit-first-flight' then
  if s.x>=1152 and pitFloor(s) then pit.first_landing=pitState(s);pitPhase('second-approach',1,s)end
 elseif short.phase=='pit-second-approach' then
  if s.x>=1320 and pitFloor(s) then pitPhase('second-brake',0,s)end
 elseif short.phase=='pit-second-brake' then
  if idle(s)and pitFloor(s)then pitPhase('second-backup',2,s)end
 elseif short.phase=='pit-second-backup' then
  if s.x<=pit.backup and s.facing==0 then pitPhase('second-park',0,s)end
 elseif short.phase=='pit-second-park' then
  if idle(s)and pitFloor(s)then pitPhase('second-runup',1,s)end
 elseif short.phase=='pit-second-runup' then
  if s.x>=pit.takeoff and s.x<=1356 and s.phase&3<=1 and pitRunning(s) then
   assert(tile(1360,208)==0x54 and tile(1376,208)==0 and tile(1392,208)==0 and
     tile(1408,208)==0 and tile(1424,208)==0x54,'Three empty columns and actual second-pit right bank')
   pit.geometry=pitGeometry();pit.request=pitState(s);pitPhase('second-takeoff',129,s)
  elseif s.x>=1361 then pitFinish(false,'Missed supported three-column pit takeoff',s)end
 elseif short.phase=='pit-second-takeoff' then
  if s.action==4 then
   pit.admission=pitState(s)
   assert(pit.expected_launch==0 or s.x==pit.expected_launch,'Named pit reproduction keeps its measured original launch X')
   pitPhase('bank-flight',pit.mode=='grab'and 129 or 1,s)
  end
 elseif short.phase=='pit-bank-flight' then
  if pit.mode=='grab' and s.x>=1392 and s.foot>=196 then pad=pit.grab_mask end
  if s.mode==2 or s.mode==6 or s.action==8 or s.action==9 or s.action==24 or s.action==10 then
   pit.grab=pit.grab or pitState(s);pitPhase('bank-climb',8,s)
  elseif s.x>=1432 and pitFloor(s) then
   pit.arrival=pitState(s)
   pitPhase(pit.mode=='ground-up'and'ground-up'or'bank-rest',pit.mode=='ground-up'and 8 or 0,s)
  end
 elseif short.phase=='pit-bank-climb' then
  if s.action==10 then pad=0 else pad=8 end
  if s.x+2>=1424 and pitFloor(s)and idle(s)then pit.arrival=pitState(s);pitPhase('bank-rest',0,s)end
 elseif short.phase=='pit-ground-up' then
  pad=8
  if pit.climb and s.action==10 then pad=0 end
  if age>=120 and idle(s)and pitFloor(s)then pitPhase('bank-rest',0,s)end
 elseif short.phase=='pit-bank-rest' then
  if not pitFloor(s)then pitFinish(false,'Right-bank rest lost actual floor elevation208',s);return end
  local d=pit.last_draw
  local opaque_above=d and d.white_tunic_pixels_above_ground>=4 and d.white_tunic_pixels_inside_ground==0
  if age>=8 and idle(s)and opaque_above and d.draw_commit>=short.entered and pit.mode=='grab'and not(pit.grab or pit.climb)then
   pitFinish(false,'Ordinary jump landed safely but did not reproduce a real bank grip/climb',s);return
  end
  if age>=25 and idle(s)and d and d.pose==15 and opaque_above and d.draw_commit>=short.entered then
   if pit.mode=='grab'and not(pit.grab or pit.climb)then
    pitFinish(false,'Ordinary jump landed safely but did not reproduce a real bank grip/climb',s)
   else
    pitFinish(true,'Three-column pit reached the right bank above ground in native state and hardware OAM',s)
   end
  end
 end
 if age>=300 then pitFinish(false,'Bounded '..short.phase..' without a correctly elevated right-bank rest',s)end
end
for _,pc in ipairs({0xaa51,0xa413,0xa51b,0xa553,0xc40b,0xc427,0xd87d,0xd8c3,0xc383,0xc3df}) do
 observe(pc,pc>=0xc000 and 2 or 3,function()
  if not pit.active then return end
  local s=state();if s.x<1392 or s.x>1472 then return end
  local cpu=emu.getState();local q=pitState(s);q.pc=pc
  q.registers={cpu['cpu.a'],cpu['cpu.x'],cpu['cpu.y'],cpu['cpu.ps'],cpu['cpu.sp']}
  if pc==0xaa51 and(q.registers[1]==8 or q.registers[1]==9 or q.registers[1]==24)and not pit.grab_request then
   pit.grab_request=q
   print('SMB_NATIVE_PROGRESS '..encode({milestone='pit-bank-original-grab-selector',state=q}))
  end
  if pc==0xc383 and(s.mode==2 or s.mode==6 or s.action==9 or s.action==10)then
   pit.grab=pit.grab or q
   if not pit.export_grip then pit.export_grip=q
    print('SMB_NATIVE_PROGRESS '..encode({milestone='pit-bank-grip-before-export',state=q}))end
  end
  pitPush(pit.queries,q,32)
  if pc==0xc3df and(pit.grab or pit.grab_request or pit.climb)and s.y_high~=1 then
   pit.invalid_vertical_export=q
   print('SMB_NATIVE_PROGRESS '..encode({milestone='pit-bank-grab-left-native-viewport',state=q,grip=pit.grab,request=pit.grab_request}))
   pitFinish(false,'Original bank grab exported outside native vertical page1',s)
  end
 end)
end
'''


def fourth_prefix(raw):
    """Reuse exactly the existing passing builder, never its emulator call."""
    from check_prince_ledge_landing_1124 import unarmed_controller
    return unarmed_controller(raw)


def controller(raw, *, profile='x1300', mode=None, takeoff=None, grab_mask=None):
    assert profile in CONFIGS
    settings = dict(CONFIGS[profile])
    if mode is not None:
        settings['mode'] = mode
    if takeoff is not None:
        settings['takeoff'] = takeoff
        if takeoff != CONFIGS[profile]['takeoff']:
            settings['expected_launch'] = 0
    if grab_mask is not None:
        settings['grab_mask'] = grab_mask
    mode, takeoff, grab_mask = (settings[x] for x in ('mode', 'takeoff', 'grab_mask'))
    assert mode in ('grab', 'landing', 'ground-up') and 1288 <= takeoff <= 1356 and grab_mask in (9, 137)
    text = fourth_prefix(raw)
    policy = POLICY.replace('@MODE@', mode).replace('@TAKEOFF@', str(takeoff)).replace('@GRAB@', str(grab_mask))
    policy = policy.replace('@PROFILE@', profile).replace('@BACKUP@', str(settings['backup'])).replace('@EXPECTED@', str(settings['expected_launch']))
    marker = 'local function probeTick(s)\n'
    assert text.count(marker) == 1
    text = text.replace(marker, policy + '\n' + marker, 1)
    marker = 'local function probeTick(s)\n s=probeState(s)\n'
    assert text.count(marker) == 1
    text = text.replace(marker, marker + ' if pit.active then pitTick(s);return end\n', 1)
    old = "shortDone(idle(s) and math.abs(s.foot-top)<=1,'Climbed all four pipes, walked off the fourth and climbed it from the right',s)"
    assert text.count(old) == 1
    text = text.replace(old, 'pitStart(s);return', 1)
    marker = 'native_x=read(0x75)+256*read(0x5c),source_x='
    assert text.count(marker) == 1
    text = text.replace(marker, 'native_y=read(0xbd),native_x=read(0x75)+256*read(0x5c),source_x=', 1)
    marker = 'draw_native_x=q.native_x,draw_source_x='
    assert text.count(marker) == 1
    text = text.replace(marker, 'draw_native_y=q.native_y,draw_native_x=q.native_x,draw_source_x=', 1)
    marker = ' short.last_render=row\n'
    assert text.count(marker) == 1
    text = text.replace(marker, marker + ' pitRendered(row)\n', 1)
    LuaRuntime().compile(text)
    executable = '\n'.join(line.split('--', 1)[0] for line in text.splitlines())
    assert not re.search(r'\bio\s*[.:]|\bemu\s*[.:]\s*(?:write|save|load|setState)|os\s*\.\s*(?:execute|remove|rename)', executable)
    return text


def compact(receipt):
    q = receipt.get('later_route', {}).get('pit_bank', {})
    keys = ('active', 'mode', 'profile', 'takeoff', 'backup', 'expected_launch', 'grab_mask', 'started', 'complete', 'reason', 'initial',
            'first_request', 'first_admission', 'first_landing', 'request', 'admission', 'grab',
            'arrival', 'bank_touch', 'climb', 'grab_request', 'export_grip', 'invalid_vertical_export',
            'stop', 'buried_display', 'buried_native', 'geometry', 'events', 'queries')
    out = {k:q[k] for k in keys if k in q}
    out['trace'] = q.get('trace', [])[-12:]
    out['draws'] = q.get('draws', [])[-8:]
    return out


def metadata(raw):
    text = controller(raw)
    return dict(ROM_SHA256=sha256(raw).hexdigest(),controller_SHA256=sha256(text.encode()).hexdigest(),
        helper_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),bytes=len(text.encode()),
        input_only=True, Mesen=False, expected_pit=(LEFT, RIGHT, TOP),
        actual_DMA_hardware_OAM_and_IRQ_scroll_observed=True, route_executed=False)
