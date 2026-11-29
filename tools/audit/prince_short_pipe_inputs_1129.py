"""Independent input-only short-pipe probes; root owns every Mesen launch."""

from hashlib import sha256
import re

from check_ff_stdout_controller_source_1110 import LuaRuntime
import run_prince_pipe_walk_only_1126 as Walk
import prince_fourth_oam_audit_1129 as OAM


BUTTONS = dict(tap=1, up=8, run=1, sneak=65, jump=129, **{'flush-up': 8, 'standing-jump': 128})
POLICY = r'''
local short={mode='@MODE@',control=@PAD@,started=false,phase='prefix',events={},trace={},taps={},
             requested_start_gap={17,17},gap_units='hardware OAM cell bounds in world pixels',
             opaque_pixel_edge_verified=false,maximum_reverse=0,maximum_source_reverse=0}
late.short_pipe=short
local face=short
local function shortState(s)
 s=probeState(s);s.requested_pad=pad
 s.native_body_gap=448-s.body_world[3]
 s.native_avatar_gap=448-(s.x+16)
 local v=short.last_render
 if v then s.rendered={physical=v.physical,draw_commit=v.draw_commit,pose=v.pose,
     world_anchor=v.world_anchor,world_bounds=v.world_bounds,gap=v.gap,
     visible_parts=v.visible_parts,hidden_parts=v.hidden_parts}end
 return s
end
local function shortPhase(name,buttons)
 short.phase=name;short.entered=commits
 local q=shortState(state());q.phase=name
 if #short.events>=48 then table.remove(short.events,3)end
 short.events[#short.events+1]=q
 progress,pad,changedAt='walk-only-short-'..name,buttons,commits
end
local function shortCap(s)
 return s.y_high==1 and s.y>=143 and s.y<=145 and math.abs(s.foot-176)<=1
        and s.x+2>=448 and s.x+13<480 and solid(s.x+2,176)and solid(s.x+13,176)
end
local function shortFloor(s)
 return floor(s)and solid(s.x+2,208)and solid(s.x+13,208)
end
local function costumeGap(s)
 local r=short.last_render
 if not r or not r.world_bounds or r.draw_native_x~=s.x or s.y<172 then return nil end
 local screen=emu.getScreenBuffer()
 local b=r.world_bounds
 local edge=nil
 -- In this particular 1-1 scene the pipe and hills are green, the sky is
 -- blue, and the ground begins at 208. Inspect the white tunic and warm
 -- skin/hair colors inside the displayed sprite rectangle above the floor.
 for wy=math.max(32,b[2]),math.min(207,b[4]) do
  for wx=math.max(r.camera,b[1]),math.min(r.camera+255,b[3]) do
   local rgb=screen[1+wy*256+wx-r.camera]
   local red,green,blue=(rgb>>16)&255,(rgb>>8)&255,rgb&255
   if (red>=225 and green>=225 and blue>=225) or (red>green+24 and red>blue+40) then
    edge=math.max(edge or wx,wx)
   end
  end
 end
 return edge and 447-edge
end
local function shortDone(ok,reason,s)
 short.stop=shortState(s);short.net_pixels=short.start and s.x-short.start.x or 0
 short.stop.costume_pixel_gap=costumeGap(s)
 short.final_gap=short.stop.rendered and short.stop.rendered.gap
 final=short.stop;finish(ok,reason)
end
local function shortBegin(s)
 short.start=shortState(s);short.best_x=s.x;short.best_source=s.source_x
 short.start.original_controls={}
 for _,addr in ipairs({0x02c,0x03b,0x03c,0x03d,0x03e,0x03f,0x040,0x4f4,0x4f5,0x6c6,0x735}) do
  short.start.original_controls[#short.start.original_controls+1]=source(addr)
 end
 short.start.costume_pixel_gap=costumeGap(s)
 print('SMB_NATIVE_PROGRESS '..encode({milestone='Prince-short-pipe-idle-gap',mode=short.mode,start=short.start}))
 if short.mode=='tap'then shortPhase('tap',1)
 elseif short.mode=='up'then short.gap_up={start=short.start};shortPhase('up',8)
 elseif short.mode=='flush-up'then shortPhase('flush-run',1)
 else shortPhase('drive',short.control)end
end
local function probeTick(s)
 s=probeState(s)
 if not short.started and(progress=='usability-approach'or progress=='usability-held')then
  short.started=commits;shortPhase('seek',1);return
 end
 if not short.started then return end
 local q=shortState(s)
 short.last_state=q
 assert(commits-short.started<1100,'Bounded independent short-pipe probe')
 assert(s.hp==initial.hp and s.lives==initial.lives,'Short-pipe inputs preserve initial HP and both lives')
 if commits%4==0 then
  if #short.trace==16 then table.remove(short.trace,1)end
  short.trace[#short.trace+1]=q
 end
 if short.start then
  short.best_x=math.max(short.best_x,s.x);short.best_source=math.max(short.best_source,s.source_x)
  short.maximum_reverse=math.max(short.maximum_reverse,short.best_x-s.x)
  short.maximum_source_reverse=math.max(short.maximum_source_reverse,short.best_source-s.source_x)
 end
 local age=commits-short.entered
 local v=short.last_render
 local currentDraw=v and v.world_bounds and v.physical>=frame-1 and v.draw_native_x==s.x
 local drawn=currentDraw and v.pose==15
 if short.phase=='seek'then
  if s.x>=388 then shortPhase('prepare',0)end
  return
 end
 if short.phase=='correct'then
  if s.nativeInput==short.correction then shortPhase('prepare',0)end
  assert(age<20,'Real input correction reaches the native controller')
  return
 end
 if short.phase=='prepare'then
  if short.last_x~=s.x then short.last_x=s.x;short.last_change=commits end
  if shortFloor(s)and idle(s)and drawn and commits-(short.last_change or commits)>=8 and age>=12 then
   if v.gap==17 and s.facing==255 then shortBegin(s);return end
   short.corrections=(short.corrections or 0)+1
   assert(short.corrections<=32,'Could not reproduce the actual rendered idle gap')
   short.correction=s.facing~=255 and 1 or(v.gap>17 and 1 or 2)
   shortPhase('correct',short.correction);return
  end
  assert(age<160,'Native idle and hardware OAM settle before the independent probe')
  return
 end
 if short.phase=='tap'then
  assert(floor(s),'Direction-only taps remain on the native floor')
  if s.nativeInput==1 then
   short.tap={before=short.tap_origin or short.start,press=q,completed_updates=age};shortPhase('release',0)
  end
  assert(age<12,'One Right tap reaches a real completed update');return
 end
 if short.phase=='release'then
  if short.last_x~=s.x then short.last_x=s.x;short.last_change=commits end
  if idle(s)and floor(s)and drawn and age>=12 and commits-(short.last_change or commits)>=8 then
   short.tap.stop=q;short.taps[#short.taps+1]=short.tap
   local pixelGap=costumeGap(s)
   if pixelGap and pixelGap>=-1 and pixelGap<=4 and s.native_body_gap>=0
      and s.native_body_gap<=4 and s.x>short.start.x then
    shortDone(true,'Repeated released Right taps advanced to visible first-pipe contact',s);return
   end
   if #short.taps>=12 then shortDone(false,'Repeated Right taps did not reach visible first-pipe contact',s);return end
   short.tap_origin=q;shortPhase('tap',1);return
  end
  assert(age<100,'A released tap settles through original control');return
 end
 if short.phase=='flush-run'then
  if shortFloor(s)and s.facing==255 and(s.wall_timer>0 or source(0x8d)==1)
     and s.native_body_gap>=-1 and s.native_body_gap<=4 then
   short.flush={contact=q,Up_start=q};shortPhase('up',8);return
  end
  if age>=180 then shortDone(false,'Ordinary Right did not establish authentic flush contact for independent Up',s)end
  return
 end
 if short.phase=='up'or short.phase=='drive'then
  if short.mode=='jump' or short.mode=='standing-jump' then
   short.minimum_source_y=math.min(short.minimum_source_y or source(0x611),source(0x611))
  end
  if (short.mode=='jump' or short.mode=='standing-jump') and age<=90 then
   short.jump_trace=short.jump_trace or {}
   local row={commits,s.x,s.y,s.action,s.pose,s.mode,s.foot,source(0x611),
              source(0x88),source(0x40a),source(0x9f),source(0x7f)}
   short.jump_trace[#short.jump_trace+1]=row
  end
  if short.mode=='standing-jump' then
   if s.action==3 then short.takeoff=short.takeoff or q end
   short.minimum_y=math.min(short.minimum_y or s.y,s.y)
   if short.takeoff then pad=0 end
   if short.takeoff and age>=25 and shortFloor(s) and idle(s) then
    shortDone(short.minimum_y<=short.start.y-2 and short.minimum_source_y<=short.start.source_y-6
              and s.x>short.start.x and s.x<448 and short.maximum_reverse<=4,
              'Standing A initiated the original forward jump and landed before the pipe',s);return
   end
  end
  if short.phase=='up'and s.nativeInput==8 then
   local t=short.flush or short.gap_up
   if t then t.first_Up_update=t.first_Up_update or q end
  end
  if s.action==28 then short.reach_attempt=short.reach_attempt or q end
  if s.mode==2 or s.mode==6 or s.action==10 then short.reach=short.reach or q end
  if shortCap(s) and (idle(s) or s.action==10 and s.mode==0) then
   short.cap=q;shortPhase('cap-rest',0);return
  end
  if short.mode=='run'or short.mode=='sneak'then
   if short.last_x~=s.x then short.last_x=s.x;short.last_change=commits end
   if age>=64 and floor(s)and commits-(short.last_change or commits)>=32 and currentDraw then
    local pixelGap=costumeGap(s)
    local close=pixelGap and pixelGap>=-1 and pixelGap<=4 and s.native_body_gap>=0 and s.native_body_gap<=4
    local forward=short.maximum_reverse<=4 and(short.maximum_rendered_reverse or 0)<=4
    shortDone(close and forward and s.x>short.start.x,'Independent '..short.mode..' first-pipe approach measured',s);return
   end
  end
  if short.mode=='jump'and s.nativeInput&128~=0 then
   if s.action==3 or s.action==4 then short.takeoff=short.takeoff or q end
   short.minimum_y=math.min(short.minimum_y or s.y,s.y)
   if short.takeoff and short.minimum_y<short.start.y-6 and s.y>short.minimum_y then pad=1 end
   short.jump_previous_y=s.y
  end
  if short.mode=='jump'and short.takeoff and s.x>=496 and shortFloor(s)then
   short.jump_clear=q;shortPhase('bank-rest',0);return
  end
  if short.mode=='jump' and short.takeoff and short.minimum_y<=short.start.y-2
     and short.minimum_source_y<=short.start.source_y-6 and shortFloor(s)
     and age>=90 and currentDraw and s.x>short.start.x and s.native_body_gap>=0 and s.native_body_gap<=4 then
   shortDone(true,'Forward jump landed against the real pipe face',s);return
  end
  if age>=300 then
   shortDone(false,'Independent '..short.mode..' did not establish a resting first-pipe cap',s)
  end
  return
 end
 if short.phase=='cap-rest'then
  if not shortCap(s)then short.cap_lost=q;shortDone(false,'Original neutral control did not keep the real short-pipe cap',s);return end
  if age>=25 and idle(s)and drawn then
   shortDone(true,'Independent '..short.mode..' reached and rested on the real short-pipe cap',s)
  end
  if age>=160 then shortDone(false,'Physical cap support remained but original control did not reach actual idle',s)end
 end
 if short.phase=='bank-rest'then
  if not shortFloor(s)or s.x+2<480 then shortDone(false,'Jump clear did not retain the real far-bank floor',s);return end
  if age>=25 and idle(s)and drawn then shortDone(true,'Independent jump cleared the short pipe and rested on its far bank',s)end
  if age>=160 then shortDone(false,'Far-bank floor remained supported without reaching actual idle',s)end
 end
end
'''


def attach_rendered(text, raw):
    audit = OAM.AUDIT[:OAM.AUDIT.index(" local side=q.phase=='left-approach'")]
    audit = audit.replace('late.fourth_rendered=visible', 'short.rendered=visible')
    audit = audit.replace('@DEFER@', 'false')
    audit = audit.replace('cells=cells}', 'cells=nil}')
    audit = audit.replace('bounded(visible.recent,row,40)', 'bounded(visible.recent,row,12)')
    audit = audit.replace('bounded(visible.projection_rejections,q.rejection,8)',
                          'bounded(visible.projection_rejections,q.rejection,2)')
    audit += r'''
 row.gap=hi and 448-(hi+1)
 row.draw_native_x=q.native_x
 short.last_render=row
 if row.gap and short.start then
  if not short.worst_gap or row.gap>short.worst_gap.gap then short.worst_gap=row end
  if not short.closest_gap or row.gap<short.closest_gap.gap then short.closest_gap=row end
  if not short.best_draw or row.world_anchor>short.best_draw.world_anchor then short.best_draw=row end
  local back=short.best_draw.world_anchor-row.world_anchor
  if back>(short.maximum_rendered_reverse or 0) then
   short.maximum_rendered_reverse=back
   short.render_recoil={from=short.best_draw,to=row}
  end
 end
end
'''
    for name, value in OAM.config(raw).items():
        audit = audit.replace('@' + name + '@', str(value))
    assert '@' not in audit
    marker = 'local function laterTick(s)'
    assert text.count(marker) == 1
    text = text.replace(marker, audit + '\n' + marker, 1)
    marker = '  frame=frame+1\n'
    assert text.count(marker) == 1
    return text.replace(marker, marker + '  renderedFrameAudit()\n', 1)


def controller(raw, mode):
    """Return a current-bound cold controller; never launch or write anything."""
    assert mode in BUTTONS, (mode, tuple(BUTTONS))
    text = Walk.controller(raw).replace('s.x>=400', 's.x>=380')
    start = text.index('local walk={')
    stop = text.index('local function laterTick(s)', start)
    policy = POLICY.replace('@MODE@', mode).replace('@PAD@', str(BUTTONS[mode]))
    text = text[:start] + policy + text[stop:]
    text = attach_rendered(text, raw)
    marker = 'local function finish(passed,reason)\n'
    assert text.count(marker) == 1
    text = text.replace(marker, marker + '''  local p=late.short_pipe
  if p then p.stop=p.stop or p.last_state;p.last_state=nil;p.passed=passed;p.reason=reason end
''', 1)
    LuaRuntime().compile(text)
    executable = '\n'.join(line.split('--', 1)[0] for line in text.splitlines())
    assert not re.search(r'\bio\s*[.:]|\bemu\s*[.:]\s*(?:write|save|load|setState)|os\s*\.\s*(?:execute|remove|rename)', executable)
    return text


def metadata(raw, mode):
    text = controller(raw, mode)
    return dict(mode=mode, controls=BUTTONS[mode], ROM_SHA256=sha256(raw).hexdigest(),
                controller_SHA256=sha256(text.encode()).hexdigest(), bytes=len(text.encode()),
                input_only=True, actual_hardware_OAM_observer=True, opaque_pixel_edge_verified=False,
                native_Mesen=False, outputs=0)


def compact(receipt):
    """Small root-runner report; all measurements live under short_pipe."""
    value = receipt.get('later_route', {}).get('short_pipe', {})
    keys = ('mode', 'control', 'phase', 'passed', 'reason', 'start', 'stop', 'net_pixels',
            'final_gap', 'maximum_reverse', 'maximum_source_reverse', 'maximum_rendered_reverse',
            'worst_gap', 'closest_gap', 'reach_attempt', 'reach', 'cap', 'cap_lost',
            'gap_up', 'flush', 'takeoff', 'jump_clear', 'opaque_pixel_edge_verified', 'gap_units')
    out = {name: value[name] for name in keys if name in value}
    out['trace'] = value.get('trace', [])[-8:]
    out['taps'] = [dict(before=t.get('before', {}).get('x'), press=t.get('press', {}).get('x'),
                        stop=t.get('stop', {}).get('x'), completed_updates=t.get('completed_updates'),
                        rendered=t.get('stop', {}).get('rendered')) for t in value.get('taps', [])]
    render = value.get('rendered', {})
    out['rendered'] = {name: render[name] for name in ('frames', 'draws', 'DMAs',
        'fully_clipped_frames', 'projection_rejections') if name in render}
    return out


def check_support():
    """Regress the reported supported action49/ground2 cap snapshot."""
    setup = r'''
local late={}
local function floor(s)return s.y_high==1 and math.abs(s.y-176)<=2 and s.foot>=207 and s.foot<=211 end
local function solid(x,y)return y==208 or(y==176 and x>=448 and x<480)end
'''
    tests = r'''
local q={x=456,y=144,y_high=1,foot=176,ground=2,action=49,pose=110}
assert(shortCap(q),'Both real feet remain on the short pipe despite ground enum2')
q.ground=0;assert(shortCap(q))
q.y=145;q.foot=177;assert(shortCap(q))
q.x=467;assert(not shortCap(q),'One foot beyond the cap declines physical support')
q.x=456;q.y=150;q.foot=182;assert(not shortCap(q),'Actual descent below the cap declines support')
q.x=433;q.y=176;q.foot=208;q.ground=2;assert(shortFloor(q))
return{passed=true,cases=6,scope='Controller support predicates against declared real tile fixtures; no game movement or emulator claim',outputs=0}
'''
    policy = POLICY.replace('@MODE@', 'up').replace('@PAD@', '8')
    return dict(LuaRuntime().execute(setup + policy + tests))
