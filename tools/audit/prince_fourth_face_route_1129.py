"""Normal-input fourth-pipe face, climb and walk-off regression.

Retain the real sword/stage approach through the first three pipes.  Take over
at X870, before the fourth pipe, and independently test both direction-only
face contacts before asking Up to climb.  Root owns emulator execution.
"""

from hashlib import sha256

from check_ff_stdout_controller_source_1110 import LuaRuntime
import check_prince_pipe_controls_1123 as Replay


POLICY = r'''
local face={left_edge=912,right_edge=944,top=144,phase='land-before-approach',samples={},events={},
            stable_required=64,maximum_reverse_pixels=4}
late.fourth_face=face
local function faceState(s)
 s.source_x=source(0x60f)+256*source(0x610)
 s.source_y=source(0x611)+256*source(0x612)
 s.previous_foot=source(0x86)+256*source(0x87)
 s.surface=source(0x7f)+256*source(0x80)
 s.material=source(0x9f)
 s.wall_timer=read(@WALL@);s.source_pad=source(0x40a);s.pad=pad
 s.body_world={read(0x658)+s.scroll,read(0x659),read(0x65a)+s.scroll,read(0x65b)}
 s.gap_left=face.left_edge-s.body_world[3];s.gap_right=s.body_world[1]-face.right_edge
 s.pipe={tile(912,144),tile(928,144),tile(912,160),tile(928,160)}
 return s
end
local function facePhase(name,buttons,s)
 face.phase=name;face.entered=commits
 assert(#face.events<24,'Bounded fourth-face milestones')
 face.events[#face.events+1]={phase=name,state=faceState(s)}
 pad=buttons
 print('SMB_NATIVE_PROGRESS '..encode({milestone='fourth-face-'..name,commit=commits,x=s.x,y=s.y}))
end
local function faceContact(s,side)
 local dir=side=='left'and 1 or 2
 local q=faceState(s)
 assert(pad==dir and s.nativeInput&136==0,
        'Fourth-pipe face measurement uses direction alone without Up or A')
 local t=face[side]
 if not t then
  t={start=q,best=q,last_x=s.x,last_change=commits,max_reverse_displacement=0,
     max_reverse_step=0,previous_x=s.x,started=commits};face[side]=t
 end
 local wall_stance=s.action==1 or s.action==30 or s.action==32
 local near_floor=s.y_high==1 and (s.ground==0 or wall_stance) and math.abs(s.foot-208)<=4 and
                  (solid(s.x+2,208) or solid(s.x+13,208))
 if not t.armed and not (floor(s) or near_floor)then
  assert(commits-t.started<80,
         'The approach must land on the floor before measuring contact')
  return
 end
 if not face.grounded_start and side=='left' then
  if s.action==20 or not (support(s) or near_floor) then return end
  face.grounded_start=q
 end
 assert(s.hp==face.grounded_start.hp and s.lives==face.initial.lives,'Health and lives retained during fourth-pipe contact')
 local expected=dir==1 and 255 or 0
 local gap=side=='left'and q.gap_left or q.gap_right
 if not t.armed and s.facing==expected and gap<=32 then
  t.armed=q;t.best=q;t.previous_x=s.x;t.last_x=s.x;t.last_change=commits
 end
 if t.armed then
  local sign=dir==1 and 1 or -1
  if(s.x-t.best.x)*sign>0 then t.best=q end
  local reverse=(t.best.x-s.x)*sign
  t.max_reverse_displacement=math.max(t.max_reverse_displacement,reverse)
  t.max_reverse_step=math.max(t.max_reverse_step,math.max(0,(t.previous_x-s.x)*sign))
  t.previous_x=s.x
  if reverse>face.maximum_reverse_pixels then
   t.recoil={from=t.best,to=q,pixels=reverse};final=q
   finish(false,'Fourth-pipe '..side..' approach recoiled '..reverse..' pixels');return
  end
 end
 if s.x~=t.last_x then t.last_x=s.x;t.last_change=commits end
 if commits-t.last_change>=face.stable_required then
  t.stop=q;t.stable_commits=commits-t.last_change;t.gap_native=gap
  t.close=t.armed and (floor(s) or near_floor) and gap>=-1 and gap<=4
  if not t.close then final=q;finish(false,'Fourth-pipe '..side..' stop is not flush');return end
  facePhase(side..'-up',8,s);return
 end
 if commits-t.started>=180 then
  t.stop=q;final=q;finish(false,'Fourth-pipe '..side..' continuous contact did not settle');return
 end
end
local function fourthFaceTick(s)
 if not face.started then
  face.started=commits;face.entered=commits;face.initial=faceState(s)
  assert(s.x>=870 and s.x<900,'Take over the normal fourth approach before its face')
  pad=0
 end
 if face.phase=='land-before-approach' then
  if floor(s) and support(s) and idle(s) then facePhase('left-approach',1,s) end
  if commits-face.started>=160 then final=faceState(s);finish(false,'Landing from the third pipe did not settle')end
  return
 end
 if commits%4==0 then
  if #face.samples==64 then table.remove(face.samples,1)end
  face.samples[#face.samples+1]={phase=face.phase,state=faceState(s)}
 end
 if face.phase=='left-approach'then faceContact(s,'left');return end
 if face.phase=='right-approach'then faceContact(s,'right');return end
 local side=face.phase:sub(1,5)=='left-'and'left'or'right'
 local t=assert(face[side],'Recorded independent face contact')
 local leftFoot,rightFoot=capFeet(s,face.left_edge,face.top)
 local oncap=(leftFoot or rightFoot)and math.abs(s.y+32-face.top)<=1
 if face.phase==side..'-up'then
  if s.action==10 and not t.climb then t.climb=faceState(s);pad=0 end
  if t.climb and oncap and idle(s)then
   t.cap=faceState(s);facePhase(side..'-rest',0,s);return
  end
  if commits-face.entered>=180 then
   t.climb_terminal=faceState(s);final=t.climb_terminal
   finish(false,'Fourth-pipe '..side..' Up climb did not land');return
  end
 elseif face.phase==side..'-rest'then
  if not oncap or t.first_loss then
   t.first_loss=t.first_loss or faceState(s)
   if commits-t.first_loss.commit>=16 then
    final=faceState(s);finish(false,'Fourth-pipe '..side..' cap lost support');return
   end
   return
  end
  if commits-face.entered>=20 and idle(s)then
   t.rest=faceState(s);facePhase(side..'-walkoff',side=='left'and 1 or 2,s);return
  end
 elseif face.phase==side..'-walkoff'then
  local cleared=side=='left'and s.x>=964 or side=='right'and s.x<=876
  if cleared and floor(s)and support(s)then
   t.walkoff=faceState(s)
   if s.hp~=face.grounded_start.hp or s.lives~=face.initial.lives then
    final=t.walkoff;finish(false,'Fourth-pipe crossing lost health or lives');return
   end
   if side=='left'then facePhase('right-approach',2,s);return end
   face.complete=true;final=t.walkoff
   finish(true,'Fourth pipe continuous contacts, Up climbs, cap rests and walk-offs both sides');return
  end
  if commits-face.entered>=180 then
   final=faceState(s);finish(false,'Fourth-pipe '..side..' directional walk-off did not land');return
  end
 end
end
'''


def controller(raw, baseline, extra_extents=(), reverse_only=False, incoming=False, cap_only=False,
               quick_up=False):
    text = Replay.later_pipe_controller(raw, 4, baseline, extra_extents)
    old = "progress=='third-running-flight' and ((s.x>=897 and idle(s)) or s.mode==2 or s.mode==6)"
    assert text.count(old) == 1
    text = text.replace(old, "progress=='third-running-flight' and s.x>=870", 1)
    old = "then switch('audit-approach',9) end"
    assert text.count(old) == 1
    text = text.replace(old, "then switch('audit-approach',1) end", 1)
    wall = Replay.Original.W.address(Replay.Original.W.Symbols.bundle(), 'SideCollisionTimer')
    marker = 'local function laterTick(s)'
    assert text.count(marker) == 1
    policy = POLICY.replace('@WALL@', str(wall))
    if quick_up or cap_only or incoming:
        policy += """
face.reach_events={}
face.tile_events={}
local projections={}
for _,pc in ipairs({0xa484,0xa490,0xa51b,0xa553,0xb310,0xa5b6,0xa5c2}) do
 observe(pc,3,function()
  if face.phase~='left-up' and face.phase~='right-up' then return end
  if commits-face.entered>28 or #face.tile_events>=100 then return end
  if pc==0xb310 then
   local count=projections[face.phase] or 0
   if count>=12 then return end
   projections[face.phase]=count+1
  end
  table.insert(face.tile_events,{commits,pc,source(0x4b1),source(0x78),source(0x82),source(0x84),source(0x611),source(0x60f),emu.getState()['cpu.a']})
 end)
end
for _,pc in ipairs({0xaab8,0xa413,0xb379}) do
 observe(pc,3,function()
  if face.phase~='left-up' and face.phase~='right-up' then return end
  if commits-face.entered>24 or #face.reach_events>=96 then return end
  local s=state()
  table.insert(face.reach_events,{commits,pc,s.x,s.y,s.action,s.pose,s.mode,source(0x60f),source(0x611),source(0x40a)})
 end)
end
"""
    if quick_up:
        contact_marker = ' if t.armed then'
        assert policy.count(contact_marker) == 1
        policy = policy.replace(contact_marker, """
 local floor_contact=(floor(s) or math.abs(s.foot-208)<=2 and solid(s.x+8,208))
 if t.armed and floor_contact and gap>=0 and gap<=1 then
  t.immediate=true;t.stop=q;facePhase(side..'-up',8,s);return
 end
""" + contact_marker)
        start = policy.index(' if commits-t.last_change>=face.stable_required then')
        end = policy.index(' if commits-t.started>=180 then', start)
        policy = policy[:start] + policy[end:]
        policy = policy.replace('Fourth pipe continuous contacts, Up climbs, cap rests and walk-offs both sides',
                                'Fourth pipe immediate Up after contact, cap rests and walk-offs both sides')
    if cap_only:
        policy = policy.replace('if reverse>face.maximum_reverse_pixels then',
                                'if reverse>face.right_edge-face.left_edge then')
        policy = policy.replace('Fourth pipe continuous contacts, Up climbs, cap rests and walk-offs both sides',
                                'Fourth pipe Up climbs, cap rests and walk-offs both sides')
        policy = policy.replace('if commits-t.last_change>=face.stable_required then',
                                "if t.armed and commits-t.started>=90 and gap>=0 and gap<=3 and floor(s) then")
    if incoming or cap_only:
        policy = policy.replace("phase='land-before-approach'", "phase='left-approach'").replace(
            "pad=0\n end\n if face.phase=='land-before-approach'", "pad=1\n end\n if face.phase=='land-before-approach'")
    if incoming:
        policy += """
face.contact_events={}
for _,pc in ipairs({0xb379,0xa9b3}) do
 observe(pc,3,function()
  if face.phase~='left-approach' or not face.started then return end
  local s=state()
  if s.x<884 or s.x>909 then return end
  local rows=face.contact_events
  local row={commits,pc,s.x,s.y,s.action,s.mode,s.ground,s.foot,read(0x782),read(0x6eba),read(0xdc)}
  if #rows<64 then rows[#rows+1]=row end
 end)
end
"""
    if reverse_only:
        policy = policy.replace("if not oncap or t.first_loss then",
                                "if side=='left' then facePhase('left-walkoff',1,s);return end\n  if not oncap or t.first_loss then")
        policy = policy.replace("Fourth pipe continuous contacts, Up climbs, cap rests and walk-offs both sides",
                                "Fourth pipe reverse face, climb, cap rest and walk-off")
    text = text.replace(marker, policy + '\n' + marker, 1)
    old = "  if progress=='audit-approach' then auditPipe(s);return end"
    assert text.count(old) == 1
    text = text.replace(old, "  if progress=='audit-approach' then fourthFaceTick(s);return end", 1)
    LuaRuntime().compile(text)
    assert not any(v in text for v in ('emu.write', 'emu.setState', 'saveState', 'loadState', 'io.open', 'dofile'))
    return text


def compact(receipt):
    audit = receipt.get('later_route', {}).get('fourth_face', {})
    fields = ('commit', 'x', 'y', 'hp', 'lives', 'action', 'pose', 'mode', 'ground',
              'foot', 'source_x', 'source_y', 'wall_timer', 'source_pad', 'pad',
              'body_world', 'gap_left', 'gap_right')
    def state(row):
        return {k: row[k] for k in fields if k in row} if row else row
    out = {k: audit[k] for k in ('phase', 'started', 'complete', 'stable_required', 'maximum_reverse_pixels') if k in audit}
    if 'contact_events' in audit:
        out['contact_events'] = audit['contact_events']
    if 'reach_events' in audit:
        out['reach_events'] = audit['reach_events']
        out['tile_events'] = audit.get('tile_events', [])
    for side in ('left', 'right'):
        if side not in audit:
            continue
        t = audit[side]
        out[side] = {k: t[k] for k in ('immediate', 'stable_commits', 'gap_native', 'close', 'max_reverse_displacement', 'max_reverse_step') if k in t}
        out[side].update({k: state(t[k]) for k in ('start', 'armed', 'best', 'stop', 'climb', 'cap', 'rest', 'walkoff', 'climb_terminal') if k in t})
        if 'recoil' in t:
            out[side]['recoil'] = dict(pixels=t['recoil']['pixels'], before=state(t['recoil']['from']), after=state(t['recoil']['to']))
    if not receipt.get('passed'):
        samples = audit.get('samples') or []
        out['recent'] = [dict(phase=row['phase'], state=state(row['state'])) for row in samples[-12:]]
    return out


def metadata(raw, baseline, extra_extents=()):
    text = controller(raw, baseline, extra_extents)
    return dict(passed=True, controller_SHA256=sha256(text.encode()).hexdigest(),
                controller_bytes=len(text.encode()), route_executed=False, Mesen=False, outputs=0)
