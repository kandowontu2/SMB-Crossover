"""Measure ordinary continuous direction-only contact with the first 1-1 pipe.

The retained cold menu/opening enemy prefix runs normally.  From its real
X400 approach, hold Right alone until the native Prince stops.  Optional
``--both`` then uses the already qualified Up+Right crossing solely to reach
the other bank, and measures a separate Left-only approach.  Root owns Mesen.
No ROM, game-state, position, powerup or save-state writer is present.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

import check_prince_pipe_controls_1123 as Replay
from check_ff_stdout_controller_source_1110 import LuaRuntime
from mesen_session_guard_v1 import require_free_workspace
from nightly_patch_guard_v1 import check
from run_sonic_current_empty_cadence_1122 import SHARED
from run_stdout_mesen_1110 import run


PIN = '83b387931d2cf22981b6267fe062d246ba684d1bcb62e066d932dc9ae82aee40'
ROM = Replay.ROM

POLICY = r'''
local walk={both=@BOTH@,samples={},left_samples={},face_left=448,face_right=480,
            maximum_reverse_pixels=4,approach_bound=160,required_stability=64,
            scope='direction-only first-pipe contact; Up is used only between the two approach tests'}
late.walk_only=walk
local walkTraceRecoil
local function walkState(s)
 s=probeState(s)
 s.surface=source(0x7f)+256*source(0x80)
 s.prior_foot=source(0x86)+256*source(0x87)
 s.source_material=source(0x9f)
 s.requested_pad=pad
 s.pipe_tiles={tile(448,176),tile(464,176),tile(448,192),tile(464,192)}
 s.gap_avatar_left=448-(s.x+16)
 s.gap_avatar_right=s.x-480
 s.gap_native_left=448-s.body_world[3]
 s.gap_native_right=s.body_world[1]-480
 return s
end
local function walking(s,which)
 local dir=which=='left_face'and 1 or 2
 assert(pad==dir and pad&136==0,'The measured approach holds direction alone without Up or A')
 assert(s.nativeInput&136==0,'No native Up or A reached the measured movement update')
 local q=walkState(s)
 local t=walk[which]
 if not t then
  t={start=q,last_x=s.x,last_change=commits,min_x=s.x,max_x=s.x,updates=0,
     max_reverse_displacement=0,max_reverse_step=0}
  walk[which]=t
 end
 t.updates=t.updates+1;t.min_x=math.min(t.min_x,s.x);t.max_x=math.max(t.max_x,s.x)
 local gap=which=='left_face'and q.gap_native_left or q.gap_native_right
 local facing=dir==1 and 255 or 0
 if not t.armed and s.facing==facing and gap<=32 then
  t.armed=q;t.best=q;t.previous_x=s.x
 end
 if t.armed then
  local direction=dir==1 and 1 or -1
  if(s.x-t.best.x)*direction>0 then t.best=q end
  local reverse=(t.best.x-s.x)*direction
  local step=math.max(0,(t.previous_x-s.x)*direction)
  t.max_reverse_displacement=math.max(t.max_reverse_displacement,reverse)
  t.max_reverse_step=math.max(t.max_reverse_step,step)
  t.previous_x=s.x
  if reverse>walk.maximum_reverse_pixels then
   t.recoil={from=t.best,to=q,pixels=reverse};t.stop=q;final=q
   if walkTraceRecoil then walkTraceRecoil(q)end
   error('Direction-only pipe approach recoiled '..reverse..' pixels after its best advance')
  end
 end
 if t.last_x~=s.x then t.last_x=s.x;t.last_change=commits end
 local rows=which=='left_face'and walk.samples or walk.left_samples
 if #rows<96 and(t.updates%4==0 or #rows==0)then rows[#rows+1]=q end
 assert(s.hp==initial.hp and s.lives==initial.lives and floor(s),
        'Direction-only contact remains on the native floor with its initial health and lives')
 if which=='left_face'then assert(s.x<448,'Right alone never climbs or crosses the first pipe')
 else assert(s.x>=464,'Left alone never climbs or crosses the right pipe face')end
 if commits-t.last_change>=walk.required_stability then
  t.stop=q;t.stable_commits=commits-t.last_change
  t.gap_native=which=='left_face'and q.gap_native_left or q.gap_native_right
  t.gap_avatar=which=='left_face'and q.gap_avatar_left or q.gap_avatar_right
  t.close=t.gap_native>=-1 and t.gap_native<=4
  assert(t.armed and t.max_reverse_displacement<=walk.maximum_reverse_pixels,
         'Stable flush contact did not follow a larger recoil')
  print('SMB_NATIVE_PROGRESS '..encode({milestone='Prince-walk-only-'..which,
        stop_x=s.x,gap_native=t.gap_native,gap_avatar=t.gap_avatar,
        body_world=s.body_world,source_x=s.source_x,stable_commits=t.stable_commits,
        max_reverse_displacement=t.max_reverse_displacement,max_reverse_step=t.max_reverse_step}))
  if which=='left_face'and walk.both then
   switch('walk-only-cross',9);return
  end
  final=q
  local close=t.close and(not walk.both or walk.left_face.close)
  finish(close,'Direction-only first-pipe stop distance measured');return
 end
 if commits-changedAt>=walk.approach_bound then
  t.stop=q;final=q;finish(false,'Direction-only approach did not settle within its bound')
 end
end
local function probeTick(s)
 if progress=='usability-approach'or progress=='usability-held'then
  if not walk.started then walk.started=walkState(s);switch('walk-only-right',1);return end
 end
 if progress=='walk-only-right'then walking(s,'left_face');return end
 if progress=='walk-only-left'then
  if not walk.right_face and s.nativeInput~=2 and commits-changedAt<=4 then return end
  walking(s,'right_face');return
 end
 if progress=='walk-only-settle'then
  if floor(s)and support(s)and idle(s)then switch('walk-only-left',2);return end
  if commits-changedAt>=100 then final=walkState(s);finish(false,'Landing to the right of the pipe did not settle')end
  return
 end
 if progress=='walk-only-cross'then
  walk.cross_tail=walk.cross_tail or{}
  if #walk.cross_tail<36 and(commits-changedAt)%8==0 then walk.cross_tail[#walk.cross_tail+1]=walkState(s)end
  if s.x>=516 and floor(s)and support(s)then
   walk.right_bank=walkState(s);switch('walk-only-settle',0);return
  end
  if commits-changedAt>=360 then
   final=walkState(s);finish(false,'Normal Up+Right crossing could not reach the separate reverse approach')
  end
 end
end
'''


TRACE = r'''
-- Read source state by its physical WRAM bank; CPU aliases are accepted only
-- after convertAddress proves they address that exact canonical byte.
local trace={writes={},calls={},points={},snapshots={},write_count=0,call_count=0,opcode_count=0,
             ring_limit=16,scope='actual writes and recent call/return/jump PCs at first recoil'}
walk.trace_enabled=true
local function traceActive()
 if trace.emitted or progress~='walk-only-right'or read(0x6002)~=38 then return false end
 local x=read(0x75)+256*read(0x5c)
 if x>=426 and x<448 then trace.armed=true end
 return not not trace.armed
end
local function traceRing(rows,q)
 rows[#rows+1]=q;if #rows>trace.ring_limit then table.remove(rows,1)end
end
local function traceMap(pc)
 local m=emu.convertAddress(pc)
 return m and{kind=m.memType,address=m.address}or nil
end
local function traceSnapshot(name,q,cpu)
 if #trace.snapshots>=4 then return end
 local sp=cpu['cpu.sp'];local bytes,calls={},{}
 for i=1,12 do bytes[#bytes+1]=read(0x100+((sp+i)&255))end
 for _,v in ipairs(trace.calls)do calls[#calls+1]=v end
 trace.snapshots[#trace.snapshots+1]={name=name,write=q,SP=sp,
       stack_pop_order='SP+1 through SP+12',return_bytes=bytes,recent_calls=calls}
end
local function traceWrite(kind,at,value,physical)
 if not traceActive()then return end
 local cpu=emu.getState();local pc=cpu['cpu.pc']
 local old=physical and emu.read(physical,emu.memType.nesWorkRam)or read(at)
 if old==value then return end
 local q={commit=commits,kind=kind,at=at,physical=physical,old=old,value=value,
          PC=pc,opcodePC=trace.last_pc,map=traceMap(pc),SP=cpu['cpu.sp'],
          x=read(0x75)+256*read(0x5c),source_x=source(0x60f)+256*source(0x610),
          action=source(0x616),mode=source(0x618),wall_timer=read(@WALL@)}
 if kind=='native-x-low'then
  local pointer=read(0x09)+256*read(0x0a);local row=read(0x05)
  q.collision={R0=read(0x03),R2=row,R6=read(0x09),R7=read(0x0a),pointer=pointer,
               row_offset=row,buffer_address=pointer+row,buffer_tile=read(pointer+row),
               query_tile=read(0x06),query_x=read(0x08),query_y=row+32,
               player_y=read(0xbd),source_y=source(0x611)}
 end
 if kind=='source-x-low'then q.before=q.source_x;q.after=value+256*source(0x610)
 elseif kind=='source-x-high'then q.before=q.source_x;q.after=source(0x60f)+256*value
 elseif kind=='native-x-low'then q.before=q.x;q.after=value+256*read(0x5c)
 elseif kind=='native-x-high'then q.before=q.x;q.after=read(0x75)+256*value end
 trace.write_count=trace.write_count+1;traceRing(trace.writes,q)
 if kind=='source-x-low'and trace.last_pc==0xc427 then
  local owning=emu.convertAddress(trace.last_pc)
  if owning and owning.memType==emu.memType.nesWorkRam and owning.address==2*8192+0x427 then
   traceSnapshot('source-align-C427',q,cpu)
   if not trace.trigger then trace.trigger=q end
  end
 elseif kind=='source-action'and value==47 then
  traceSnapshot('source-action-47',q,cpu)
 end
end
for _,window in ipairs({0x6000,0x8000,0xa000,0xc000,0xe000})do
 for _,field in ipairs({{0x60f,'source-x-low'},{0x610,'source-x-high'},
                        {0x616,'source-action'},{0x618,'source-mode'}})do
  local offset,name=field[1],field[2];local address=window+offset
  emu.addMemoryCallback(guarded(function(at,value)
   if not traceActive()then return end
   local actual=emu.convertAddress(at)
   local physical=2*8192+offset
   if actual and actual.memType==emu.memType.nesWorkRam and actual.address==physical then
    traceWrite(name,at,value,physical)
   end
  end),emu.callbackType.write,address)
 end
end
for _,field in ipairs({{0x75,'native-x-low'},{0x5c,'native-x-high'},
                       {@WALL@,'native-wall-timer'}})do
 local address,name=field[1],field[2]
 emu.addMemoryCallback(guarded(function(at,value)traceWrite(name,at,value)end),
                       emu.callbackType.write,address)
end
emu.addMemoryCallback(guarded(function(pc)
 if not traceActive()then return end
 trace.last_pc=pc;trace.opcode_count=trace.opcode_count+1
 if trace.opcode_count>300000 then return end
 if pc==0xa9c9 or pc==0xc427 then
  local mapped=emu.convertAddress(pc)
  local expected=pc==0xa9c9 and 3*8192+(pc&8191)or 2*8192+(pc&8191)
  if mapped and mapped.memType==emu.memType.nesWorkRam and mapped.address==expected and #trace.points<8 then
   trace.points[#trace.points+1]={commit=commits,PC=pc,physical=mapped.address,
      x=read(0x75)+256*read(0x5c),source_x=source(0x60f)+256*source(0x610),
      action=source(0x616),mode=source(0x618),align=source(0x7d)+256*source(0x7e),wall_timer=read(@WALL@)}
  end
 end
 local op=read(pc)
 if op~=0x20 and op~=0x4c and op~=0x6c and op~=0x60 and op~=0x40 then return end
 local cpu=emu.getState();local q={commit=commits,PC=pc,opcode=op,map=traceMap(pc),SP=cpu['cpu.sp']}
 if op==0x20 or op==0x4c or op==0x6c then q.target=read(pc+1)+256*read(pc+2)end
 trace.call_count=trace.call_count+1;traceRing(trace.calls,q)
end),emu.callbackType.exec,0x8000,0xffff)
walkTraceRecoil=function(q)
 trace.emitted=true
 trace.terminal={commit=commits,x=q.x,source_x=q.source_x,action=q.action,mode=q.mode,
                 wall_timer=q.wall_timer,nativeInput=q.nativeInput,source_pad=q.source_pad}
 walk.recoil_trace=trace
 print('SMB_NATIVE_PROGRESS '..encode({milestone='Prince-recoil-write-trace',trace=trace}))
end
'''


def controller(raw, both=False, trace=False):
    # Replay.controller authenticates the supplied exact Prince packet and
    # publishes its current hash/cookie, including a root-qualified trial.
    assert isinstance(raw, bytes) and len(raw) == 2097168
    text = Replay.controller(raw, 9)
    start = text.index('local function probeTick(s)')
    stop = text.index('local function laterTick(s)', start)
    text = text[:start] + POLICY.replace('@BOTH@', 'true' if both else 'false') + text[stop:]
    if trace:
        # This address is already resolved by the retained exact binding.
        wall = re.findall(r's\.wall_timer=read\((\d+)\)', text)
        assert len(wall) == 1
        marker = 'local function walking(s,which)'
        assert text.count(marker) == 1
        text = text.replace(marker, TRACE.replace('@WALL@', wall[0]) + '\n' + marker, 1)
    old = "  if progress:sub(1,10)=='usability-'then probeTick(s);return end"
    assert text.count(old) == 1
    text = text.replace(old, "  if progress:sub(1,10)=='walk-only-'then probeTick(s);return end\n" + old, 1)
    # The original direct factory changes pad only on its first approach tick;
    # the replacement above immediately installs direction-only control.
    LuaRuntime().compile(text)
    executable = '\n'.join(line.split('--', 1)[0] for line in text.splitlines())
    assert not re.search(r'\bio\s*[.:]|\bemu\s*[.:]\s*(?:write|save|load)|os\s*\.\s*(?:execute|remove|rename)', executable)
    return text


def metadata(raw, both=False, trace=False):
    text = controller(raw, both, trace)
    return dict(passed=True, ROM_SHA256=sha256(raw).hexdigest(), controller_SHA256=sha256(text.encode()).hexdigest(),
                controller_bytes=len(text.encode()), both=both, trace=trace, input_only=True,
                route_executed=False, Mesen=False, outputs=0)


def compact_audit(audit):
    """Display the measured recoil and contact result without all frame samples."""
    def state(row):
        if not row:
            return row
        fields = ('commit', 'x', 'y', 'hp', 'lives', 'action', 'mode', 'facing',
                  'nativeInput', 'source_pad', 'source_x', 'body_world',
                  'gap_native_left', 'gap_native_right')
        return {key: row[key] for key in fields if key in row}

    result = {key: audit[key] for key in ('both', 'maximum_reverse_pixels', 'approach_bound',
                                        'required_stability', 'trace_enabled', 'recoil_trace') if key in audit}
    for name in ('left_face', 'right_face'):
        if name not in audit:
            continue
        t = audit[name]
        fields = ('updates', 'min_x', 'max_x', 'stable_commits', 'gap_native', 'gap_avatar',
                  'close', 'max_reverse_displacement', 'max_reverse_step')
        out = {key: t[key] for key in fields if key in t}
        out.update({key: state(t[key]) for key in ('start', 'armed', 'best', 'stop') if key in t})
        if 'recoil' in t:
            out['recoil'] = dict(pixels=t['recoil']['pixels'],
                                 before=state(t['recoil']['from']), after=state(t['recoil']['to']))
        result[name] = out
    return result


def native(raw, both=False, trace=False):
    guard = check(ROM)
    assert guard['ROM_sha256'] == PIN and not guard['matching_patch_files']
    candidate, script = SHARED / 'candidate.nes', SHARED / 'controller.lua'
    assert set(SHARED.iterdir()) == {candidate, script} and candidate.read_bytes() == raw
    require_free_workspace(Replay.Original.R, ROM, allow_interactive=True)
    previous = script.read_bytes()
    try:
        text = controller(raw, both, trace)
        script.write_bytes(text.encode())
        result = run(script, ROM, SHARED / 'capture', PIN, 135, variant=3, long_no_capture=True)
        assert result['script_SHA256'] == sha256(text.encode()).hexdigest()
        assert not result['outputs_written'] and not result['images']
        receipt = result['receipt']
        audit = receipt['later_route'].get('walk_only', {})
        print('PRINCE_WALK_ONLY ' + json.dumps(dict(
            passed=result['passed'], ROM_SHA256=PIN, receipt_SHA256=result['receipt_SHA256'],
            controller_SHA256=result['script_SHA256'], reason=receipt['reason'],
            terminal=receipt['terminal'], audit=compact_audit(audit)), separators=(',', ':')), flush=True)
        return result
    finally:
        script.write_bytes(previous)
        assert ROM.read_bytes() == raw and candidate.read_bytes() == raw and check(ROM) == guard


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', help='Root only: launch the installed Downloads ROM')
    parser.add_argument('--both', action='store_true', help='Use Up+Right only to reach a separate Left-only approach')
    parser.add_argument('--trace', action='store_true', help='Observe actual canonical source writes and a bounded recent CPU-PC ring at recoil')
    args = parser.parse_args()
    raw = ROM.read_bytes()
    if args.run:
        return int(not native(raw, args.both, args.trace)['passed'])
    print('PRINCE_WALK_ONLY_METADATA ' + json.dumps(metadata(raw, args.both, args.trace), separators=(',', ':')), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
