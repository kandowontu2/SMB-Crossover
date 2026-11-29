"""Input-only opening powerup alignment and physical late-pipe recognition.

No ROM, state, terrain or acceptance edits. Locate the loaded native C1
MushFlower block, use explicit released direction pulses from real idle, and
observe returned head-query X before retrying original Up. Every attempt uses
the existing turn, walk, brake, Up and recovery controls. Root owns Mesen.
"""
from check_ff_stdout_controller_source_1110 import LuaRuntime


STATE = r'''
local pickupAim={target_tile=0xc1,target_y=144,attempts={},heads={},maximum_attempts=3,corrections=0}
late.physical_pickup_aim=pickupAim
'''
POLICY = r'''
local function pickupAimReport(name,row)
 print('SMB_NATIVE_PROGRESS '..encode({milestone='pickup-aim-'..name,commit=commits,
   target=pickupAim.target,goal=pickupAim.goal,goal_facing=pickupAim.goal_facing,observation=row}))
end
local function pickupAimTarget(s)
 if pickupAim.target then return pickupAim.target end
 local found=nil
 for wx=math.max(256,s.scroll&~15),math.min(400,s.scroll+239),16 do
  if tile(wx,144)==pickupAim.target_tile then
   assert(not found,'One loaded opening MushFlower tile in the native buffer')
   found=wx
  end
 end
 assert(found,'Loaded native C1 MushFlower block required before alignment')
 pickupAim.target={left=found,right=found+16,center=found+8,y=144,raw=tile(found,144)}
 pickupAim.goal=found;pickupAim.goal_facing=255
 local cells={}
 for wx=found-16,found+48,16 do cells[#cells+1]={wx,tile(wx,144)}end
 pickupAimReport('loaded-target',{state=s,cells=cells})
 return pickupAim.target
end
local function pickupAimStart(s)
 pickupAimTarget(s)
 assert(#pickupAim.attempts<pickupAim.maximum_attempts,'Bounded physical pickup alignment attempts')
 local attempt={number=#pickupAim.attempts+1,start=s,heads={}}
 pickupAim.attempts[#pickupAim.attempts+1]=attempt;pickupAim.active=attempt
 pickupAimReport('standing-Up',s)
end
local function pickupAimRetry(s)
 local attempt=pickupAim.active
 if not attempt or itemSeen or not attempt.hit or attempt.hit.target then return false end
 if commits-changedAt<48 then return false end
 assert(#pickupAim.attempts<pickupAim.maximum_attempts,'Native powerup did not spawn within physical alignment attempts')
 if #pickupAim.attempts==1 then
  -- Correct the measured idle-to-head displacement using actual settled X,
  -- not the former run/backtrack threshold. Turns and movement stay distinct.
  pickupAim.goal=math.max(pickupAim.target.left-24,math.min(pickupAim.target.left+24,
    attempt.start.x+pickupAim.target.center-attempt.hit.query_x))
  pickupAim.goal_facing=255
 else
  -- The opposite authentic reach has a different source clearance alignment.
  pickupAim.goal=pickupAim.target.left+8;pickupAim.goal_facing=0
 end
 pickupAimReport('retry-after-adjacent-brick',{state=s,hit=attempt.hit,next_idle_x=pickupAim.goal})
 switch('pickup-aim-recover',0)
 return true
end
local function pickupAimPrepare(s)
 if pickupAim.last_x~=s.x then pickupAim.last_x=s.x;pickupAim.last_change=commits end
 local age=commits-changedAt
 if floor(s) and idle(s) and solid(s.x+8,208) and age>=12 and
    commits-(pickupAim.last_change or changedAt)>=8 then
  if math.abs(s.x-pickupAim.goal)<=2 and s.facing==pickupAim.goal_facing then
   pickupAimStart(s);switch('pickup-jump',8);return
  end
  pickupAim.corrections=pickupAim.corrections+1
  assert(pickupAim.corrections<=24,'Bounded explicit idle alignment corrections')
  local direction
  if s.x<pickupAim.goal-2 then direction=1
  elseif s.x>pickupAim.goal+2 then direction=2
  else direction=pickupAim.goal_facing==255 and 1 or 2 end
  pickupAim.correction=direction
  pickupAimReport('idle-direction-pulse',{state=s,direction=direction,correction=pickupAim.corrections})
  switch('pickup-aim-pulse',direction);return
 end
 assert(age<160,'Native idle settles before the next physical alignment pulse')
end
'''
HEAD = r'''
            local aim=pickupAim
            if progress=='pickup-jump' and aim.active then
              local dx=(read(8)-(row.x&255))&255
              local hit={x=row.x,y=row.y,query_low=read(8),adder=dx,tile=row.tile,
                pose=row.pose,action=row.action,dy=row.dy,R0_R7={}}
              for k=3,10 do hit.R0_R7[#hit.R0_R7+1]=read(k)end
              if dx<=31 then hit.query_x=row.x+dx end
              if hit.query_x then
                hit.target=hit.query_x>=aim.target.left and hit.query_x<aim.target.right and
                           hit.tile==aim.target_tile
                if hit.tile~=0 and hit.tile~=0x23 and not aim.active.hit then aim.active.hit=hit end
              end
              if #aim.heads<24 and (#aim.active.heads==0 or
                  aim.active.heads[#aim.active.heads].tile~=hit.tile or
                  aim.active.heads[#aim.active.heads].query_x~=hit.query_x)then
                aim.heads[#aim.heads+1]=hit;aim.active.heads[#aim.active.heads+1]=hit
                print('SMB_NATIVE_PROGRESS '..encode({milestone='pickup-aim-head',commit=commits,
                  attempt=aim.active.number,target=aim.target,observation=hit}))
              end
            end
'''
RECOVERY = r'''
  elseif progress=='pickup-aim-recover' then
    if floor(s) and idle(s) then
      pickupAimReport('recovered-before-retry',s);switch('pickup-aim-prepare',0)
    end
    assert(age<120,'Original Up recovery returns to the real floor before retry')
  elseif progress=='pickup-aim-pulse' then
    if s.nativeInput==pickupAim.correction then switch('pickup-aim-prepare',0)end
    assert(age<20,'Physical alignment direction reaches a real native update')
  elseif progress=='pickup-aim-prepare' then
    pickupAimPrepare(s)
'''


def pickup(text):
    def once(old, new):
        nonlocal text
        assert text.count(old) == 1, old
        text = text.replace(old, new, 1)
    once('local itemSeen=false', STATE + '\nlocal itemSeen=false')
    once('local function tick()\n', POLICY + '\nlocal function tick()\n')
    marker = "      switch('pickup-jump',8)\n    end\n  elseif progress=='pickup-jump' then"
    once(marker, "      pickupAimTarget(s)\n      switch('pickup-aim-prepare',0)\n    end\n" + RECOVERY +
         "  elseif progress=='pickup-jump' then\n    if pickupAimRetry(s)then return end")
    once("            row.tile=emu.getState()['cpu.a']\n", "            row.tile=emu.getState()['cpu.a']\n" + HEAD)
    assert 'emu.write' not in text and 'emu.setState' not in text
    LuaRuntime().compile(text)
    return text


def observe(text):
    """Add bounded streamed observations to root's existing lineup attempt."""
    assert 'local pickupAim=' not in text
    for old, new in (
        ('local itemSeen=false', STATE + '\nlocal itemSeen=false'),
        ('local function tick()\n', POLICY + r'''
local function tick()
  if progress:sub(1,7)=='pickup-' then
    local observed=state()
    if progress=='pickup-turn' or progress=='pickup-align-step' or progress=='pickup-align-settle' or
       progress=='pickup-jump' then
      pickupAimTarget(observed)
      if progress=='pickup-jump' and not pickupAim.active then pickupAimStart(observed)end
      local key=progress..':'..observed.x..':'..observed.y..':'..observed.action..':'..observed.pose..':'..observed.mode
      pickupAim.observations=pickupAim.observations or 0
      if key~=pickupAim.last_key and pickupAim.observations<40 then
        pickupAim.last_key=key;pickupAim.observations=pickupAim.observations+1
        pickupAimReport('live-lineup',{phase=progress,pad=pad,state=observed,
          source_x=source(0x60f)+256*source(0x610),source_y=source(0x611),
          native_mushroom={flag=read(0x15),id=read(0x1c),state=read(0x24),
            x=read(0x7b)+256*read(0x62),y=read(0xc3)}})
      end
    end
  end
'''),
        ("            row.tile=emu.getState()['cpu.a']\n",
         "            row.tile=emu.getState()['cpu.a']\n" + HEAD),
    ):
        assert text.count(old) == 1, old
        text = text.replace(old, new, 1)
    LuaRuntime().compile(text)
    return text


LATE = r'''
    local lip=x+15
    local material=tile(lip,192)
    local wall_stance=s.action==0 or s.action==1 or s.action==13 or s.action==30 or s.action==32
    if wall_stance and lip%16==0 and(material==0x10 or material==0x12 or material==0x14)
       and s.y_high==1 and math.abs(s.foot-208)<=3 and solid(x+8,208)
       and s.facing==255 and commits-p.advanced>=20 then
      p.climbs[#p.climbs+1]={wall=s,stance=s,kind='wall',pipe_left=lip,tiles=finishGeometry(s)}
      print('SMB_NATIVE_PROGRESS '..encode({milestone='late-physical-pipe-face',commit=commits,
        x=x,foot=s.foot,native_ground=s.ground,material=material,face=lip}))
      switch('late-finish-climb',8);return
    end
'''


def late_pipes(text):
    marker = "  elseif progress=='late-finish-run' then"
    assert text.count(marker) == 1
    assert 'late-physical-pipe-face' not in text
    text = text.replace(marker, marker + '\n' + LATE, 1)
    LuaRuntime().compile(text)
    return text


def extend(text, *, opening=True, late_faces=False):
    if opening:
        text = pickup(text)
    if late_faces:
        text = late_pipes(text)
    return text
