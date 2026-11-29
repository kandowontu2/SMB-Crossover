"""Exercise the opening coin block and early pipe climb landings in MMC5."""

import argparse
import json
from pathlib import Path

import check_prince_pipe_play_1124 as Pipes
import compose_prince_ledge_landing_1124 as Build


INSTALL_TESTS = ('224', '405', 'ordinary', 'fourth', 'stage')
extra_contact_extents = None
completed_cap_route = False
first_face_reach_route = False
aim_opening_powerup = False


LEDGE_ROUTE = """
local ledge={left=@LEFT@,top=@TOP@,trace={}}
late.ledge=ledge
local function ledgeState(s)
 s.before=source(0x86)+256*source(0x87)
 s.source_x=source(0x60f)+256*source(0x610)
 s.align=source(0x7d)+256*source(0x7e)
 s.material=source(0x9f)
 s.surface=source(0x7f)+256*source(0x80)
 s.point_x=source(0x1369,3)+256*source(0x136a,3)
 s.point_y=source(0x136b,3)
 s.tile=tile(ledge.left,ledge.top)
 s.feet={tile(s.x+2,ledge.top),tile(s.x+13,ledge.top)}
 s.coins=read(0x75e)
 return s
end
local function onLedge(s)
 local function foot(x)
  return x>=ledge.left and x<ledge.left+@WIDTH@ and solid(x,ledge.top)
 end
 return math.abs(s.y+32-ledge.top)<=1 and support(s) and (foot(s.x+2) or foot(s.x+13))
end
local function ledgeTick(s)
 local age=commits-changedAt
 if age>=250 then final=ledgeState(s);finish(false,'Timeout in '..progress);return end
 if progress=='ledge-approach' and s.x>=@BRAKE@ then
  ledge.brake=ledgeState(s);switch('ledge-settle',0)
 elseif progress=='ledge-settle' and idle(s) and floor(s) then
  ledge.approach=ledgeState(s);switch('ledge-climb',8)
 elseif progress=='ledge-climb' then
  if s.action==10 and not ledge.climb then
   ledge.climb=ledgeState(s)
   pad=0
  end
  if ledge.climb and (s.action~=10 or commits-ledge.climb.commit>=54) and #ledge.trace<64 then
   ledge.trace[#ledge.trace+1]=ledgeState(s)
  end
  if ledge.climb and s.action==49 then
   ledge.recovery_y=math.max(ledge.recovery_y or s.y,s.y)
  end
  if ledge.climb and s.action~=10 and onLedge(s) and idle(s) then
   ledge.stand=ledgeState(s);switch('ledge-rest',0)
  elseif ledge.climb and commits-ledge.climb.commit>=60 and floor(s) then
   final=ledgeState(s);finish(false,'Prince fell to the ground after climbing');return
  end
 elseif progress=='ledge-rest' then
  if not onLedge(s) then
   final=ledgeState(s);finish(false,'Prince slipped off after climbing');return
  end
  if age>=20 then final=ledgeState(s);finish(true,'Stable ledge landing');return end
 end
end
"""


def ledge_controller(raw, brake, reverse=False, used_return=False, return_brake=307):
    pipe = brake >= 400
    text = Pipes.Replay.controller(raw, 9)
    before = 'local function laterTick(s)'
    assert text.count(before) == 1
    route = LEDGE_ROUTE.replace('@BRAKE@', str(brake))
    if used_return:
        marker = "  if age>=20 then final=ledgeState(s);finish(true,'Stable ledge landing');return end"
        assert route.count(marker) == 1
        route = route.replace(marker, """  if age>=20 then
   assert(tile(256,144)==0xc4,'Expected the used coin block')
   if ledge.outbound then
    final=ledgeState(s)
    finish(s.facing==0 and s.hp==ledge.outbound.hp and s.lives==initial.lives,'Used block climbed from both sides')
   else
    ledge.outbound=ledgeState(s);switch('ledge-cross',1)
   end
   return
  end
 elseif progress=='ledge-cross' and s.x>=320 and floor(s) then
  ledge.climb=nil;ledge.stand=nil;ledge.trace={};switch('ledge-return',2)
 elseif progress=='ledge-return' and s.facing==0 and s.x<=RETURN_BRAKE then
  switch('ledge-settle',0)""".replace('RETURN_BRAKE', str(return_brake)))
        route += """
for _,pc in ipairs({0xa446,0xa481,0xa484,0xa490,0xa493,0xa4af,0xa4b0,0xa4b3,0xa4ba,0xa4cd,0xa51b,0xa51e,0xa52f,0xa547,0xa553,0xa556,0xa56b,0xa5b6,0xa970}) do
 observe(pc,3,function()
  if not ledge.outbound or progress~='ledge-climb' or source(0x616)~=28 then return end
  ledge.path=ledge.path or {}
  if #ledge.path<32 then
   ledge.path[#ledge.path+1]={pc,source(0x4b1),source(0x4b2),source(0x4b3),source(0x4bc)}
  end
 end)
end
observe(0xb310,3,function()
 if not ledge.outbound or progress~='ledge-climb' then return end
 local x=source(0x1369,3)+256*source(0x136a,3)
 local y=source(0x136b,3)
 if y<96 or y>192 then return end
 ledge.queries=ledge.queries or {}
 if #ledge.queries>=32 then return end
 local row={x,y,tile(x,y),source(0x616)}
 for _,v in ipairs(ledge.queries)do
  if v[1]==x and v[2]==y and v[4]==row[4] then return end
 end
 ledge.queries[#ledge.queries+1]=row
end)
"""
    if reverse:
        route = route.replace(f's.x>={brake}', f's.x<={brake} and s.facing==0')
    for token, value in zip(('@LEFT@', '@TOP@', '@WIDTH@'), (448, 176, 32) if pipe else (256, 144, 16)):
        route = route.replace(token, str(value))
    text = text.replace(before, route + before, 1)
    before = "  if progress:sub(1,10)=='usability-'then"
    assert text.count(before) == 1
    text = text.replace(before, "  if progress:sub(1,6)=='ledge-'then ledgeTick(s);return end\n" + before, 1)
    if pipe:
        before = "switch('usability-approach',1)"
        assert text.count(before) == 2
        text = text.replace(before, "switch('ledge-approach',1)")
    elif reverse:
        before = "if s.x>=400 then switch('usability-approach',1) else switch('approach',1) end"
        assert text.count(before) == 1
        text = text.replace(before, "switch('ledge-approach',2)", 1)
    else:
        before = "    switch('approach',1)"
        assert text.count(before) == 1
        text = text.replace(before, "    switch('ledge-approach',1)", 1)
    Pipes.Replay.Original.LuaRuntime().compile(text)
    return text


def check_support(raw):
    from py65.devices.mpu6502 import MPU

    (_, _, _, private), _, _, _ = Build.Pipe.extract(raw)
    _, _, _, labels, _ = Build.worker(raw)
    x = 243
    tile = 0x300 + 0xD0 + 112
    floor = {0x75: x, 0x5C: 0, 0xBD: 112, 0xC084: 145, 0xC086: 145,
             0x95D9: 0xD0, tile: 0xC4, 0xC080: 1}
    cases = (
        ('used block under right foot', {}, True),
        ('used block under left foot', {0x75: 10, 0x5C: 1}, True),
        ('live power-up block', {tile: 0xC1}, True),
        ('pipe cap', {tile: 0x13}, True),
        ('ordinary brick', {tile: 0x51}, True),
        ('lower projection', {0xBD: 114, 0xC084: 147, 0xC086: 146}, True),
        ('unprojected sole', {0xC084: 144, 0xC086: 144}, True),
        ('clear edge', {0x75: 242}, False),
        ('shaft', {tile: 0x15}, False),
        ('coin', {tile: 0xC2}, False),
        ('axe', {tile: 0xC5}, False),
        ('covered block', {tile - 16: 0x51}, False),
        ('deep crossing', {0xC084: 148}, False),
        ('previous sole was airborne', {0xC086: 143}, False),
    )
    for name, changes, expected in cases:
        memory = bytearray(65536)
        memory[0xA000:0xA000 + len(private)] = private
        attr = 16 + 127 * 8192 + (0xEF36 & 8191)
        memory[0xEF36:0xF036] = raw[attr:attr + 256]
        for address, value in (floor | changes).items():
            memory[address] = value
        cpu = MPU(memory=memory, pc=labels['LedgeSupport'])
        cpu.x, cpu.y, cpu.sp = 51, 93, 224
        cpu.stPushWord(0x5AFF)
        for _ in range(225):
            if cpu.pc == 0x5B00:
                break
            cpu.step()
        else:
            raise AssertionError((name, hex(cpu.pc)))
        assert (cpu.x, cpu.y, cpu.sp) == (51, 93, 224), name
        assert cpu.a == (144 if expected else 0), (name, cpu.a)
        assert memory[0xC080] == (0 if expected else 1), name
    return len(cases)


def replay_extents(raw):
    import compose_prince_used_ledge_grab_1126 as Grab
    import compose_prince_idle_walkoff_1126 as Edge
    regions = (*Build.static_extents(raw), *Grab.static_extents(raw), *Edge.static_extents(raw))
    import compose_prince_pipe_face_1126 as Face
    extra = extra_contact_extents(raw) if extra_contact_extents else ()
    return regions + Face.static_extents(raw) + tuple(extra)


def unarmed_controller(raw, test='fourth-unarmed'):
    if test in ('fourth-unarmed','floating-brick-left','floating-brick-idle','floating-brick-right','floating-brick-right-idle'):
        import prince_short_pipe_inputs_1129 as Short
        contents = Short.controller(raw, 'up')
        start = contents.index("   shortDone(true,'Independent '..short.mode..' reached")
        end = contents.index('\n', start)
        contents = contents[:start] + "   short.nextpipe=2;shortPhase('next-pipe',1);return" + contents[end:]
        marker = " if short.phase=='seek'then"
        contents = contents.replace(marker, """
 local lips={448,608,736,912}
 local tops={176,160,144,144}
 local n=short.nextpipe
 if n then
  local lip,top=lips[n],tops[n]
  if short.phase=='wait-for-goombas' then
   local walkers=thirdWalkers()
   if #walkers==2 and walkers[1].direction==1 and walkers[2].direction==1 and walkers[1].x>=850 and walkers[2].x>=850 then
    shortPhase('next-pipe',1)
   end
  elseif short.phase=='next-pipe' then
   if n==4 and not short.leapt and s.x>=744 and s.x<768 and s.action==1 and s.mode==1 and s.pose>=6 and s.pose<=13 and s.lock==0 then
    pad=129
   elseif n==4 and s.action==4 then short.leapt=true;pad=1 end
   if s.x>=lip-19 and s.x<=lip-15 and math.abs(s.foot-208)<=3 then shortPhase('next-climb',8) end
  elseif short.phase=='next-climb' then
   if n==4 then
    short.contact_trace=short.contact_trace or {}
    if #short.contact_trace<60 and (not short.last_action or short.last_action~=s.action or age%24==0) then
     table.insert(short.contact_trace,{age,s.x,s.y,s.action,s.pose,s.mode,s.ground,s.foot,s.hp,
      tile(912,144),tile(928,144),tile(912,160),s.facing,pad})
    end
    short.last_action=s.action
   end
   if s.action==10 then pad=0 elseif s.y>=174 then pad=8 end
   if idle(s) and math.abs(s.foot-top)<=1 and s.x+2>=lip and s.x+13<lip+32 then
    if n==4 then shortPhase('fourth-rest',0)
    elseif n==3 then short.nextpipe=4;shortPhase('wait-for-goombas',0)
    else short.nextpipe=n+1;shortPhase('next-pipe',1)end
   end
  elseif short.phase=='fourth-rest' and age>=25 then
   assert(idle(s) and math.abs(s.foot-top)<=1,'Rest above the fourth pipe')
   shortPhase('cross-fourth',1)
  elseif short.phase=='cross-fourth' and s.x>=964 and math.abs(s.foot-208)<=2 then
   shortPhase('fourth-from-right',2)
  elseif short.phase=='fourth-from-right' and s.x>=943 and s.x<=944 and s.facing==0 and math.abs(s.foot-208)<=2 then
   shortPhase('fourth-right-up',8)
  elseif short.phase=='fourth-right-up' then
   if s.action==10 then pad=0 elseif s.y>=174 then pad=8 end
   if idle(s) and math.abs(s.foot-top)<=1 and s.x+2>=lip and s.x+13<lip+32 then shortPhase('fourth-right-rest',0) end
  elseif short.phase=='fourth-right-rest' and age>=25 then
   shortDone(idle(s) and math.abs(s.foot-top)<=1,'Climbed all four pipes, walked off the fourth and climbed it from the right',s)
  end
  if age>=360 then shortDone(false,'Bounded '..short.phase..' at pipe '..n,s);return end
  return
 end
""" + marker, 1).replace('commits-short.started<1100','commits-short.started<2600').replace('s.hp==initial.hp and s.lives==initial.lives','s.hp>0 and s.lives==initial.lives')
        if test.startswith('floating-brick-'):
            contents=contents.replace('commits-short.started<2600','commits-short.started<4000')
            marker='local function laterTick(s)'
            contents=contents.replace(marker, """
for _,addr in ipairs({0x75,0xc60f}) do
 emu.addMemoryCallback(guarded(function(address,value)
  if short.phase~='brick-up' or source(0x616)~=10 then return end
  if addr==0xc60f and not mapped(addr,2) then return end
  short.writes=short.writes or {}
  local old=read(address)
  if old~=value and #short.writes<100 then
   local pc=emu.getState()['cpu.pc']
   local map=emu.convertAddress(pc)
   table.insert(short.writes,{commits-short.entered,pc,address,old,value,
     read(0xbd),source(0x617),source(0x618),source(0x616),source(0x615),read(3),read(4),read(5),
     read(6),read(7),read(8),read(9),read(10),map and map.address})
  end
 end),emu.callbackType.write,addr)
end
for _,pc in ipairs({0xaab8,0xa413,0xa490,0xa51e,0xa52f,0xa5b6,0xa5c2,0xc40b,0xc427,0xd844}) do
 observe(pc,pc>=0xc000 and 2 or 3,function()
  if short.phase~='brick-up' or commits-short.entered>95 then return end
  short.reaches=short.reaches or {}
  if #short.reaches<64 then
   table.insert(short.reaches,{commits-short.entered,pc,read(0x75)+256*read(0x5c),
    source(0x616),source(0x617),source(0x4b1),emu.getState()['cpu.a'],source(0x7d)+256*source(0x7e),
    source(0x78)+256*source(0x79),source(0x7a),emu.getState()['cpu.y']})
  end
 end)
end
""" + marker,1)
            contents=contents.replace("shortPhase('cross-fourth',1)","shortPhase('brick-run',1)",1)
            contents=contents.replace("if short.phase=='wait-for-goombas' then","""if short.phase=='brick-run' then
   if s.x>=1059 and s.x<=1090 and running(s) then shortPhase('brick-first-gap',129) end
  elseif short.phase=='brick-first-gap' then
   if s.action==4 then pad=1 end
   if s.x>=1152 and s.y==176 and support(s) then shortPhase('brick-scan',1) end
  elseif short.phase=='brick-scan' then
   if s.x>=1264 then
    for edge=1248,1312,16 do
     if tile(edge-1,144)==0x51 and tile(edge,144)==0 then short.brick_edge=edge end
    end
   end
   if short.brick_edge and s.x>=short.brick_edge+18 then shortPhase('brick-turn',2) end
  elseif short.phase=='brick-turn' then
   if s.facing==0 and s.x<=short.brick_edge+1 then shortPhase('brick-up',8) end
  elseif short.phase=='brick-up' then
   if age==1 then short.contact_trace={} end
   if short.contact_trace and #short.contact_trace<64 and (short.last_brick_action~=s.action or age%12==0) then
    table.insert(short.contact_trace,{age,s.x,s.y,s.action,s.pose,s.mode,s.lock,s.facing,s.foot,source(0x9f),
     source(0x7f),source(0x84),source(0x78),source(0x79),source(0x7a)})
    short.last_brick_action=s.action
   end
   if s.action==10 then pad=0 end
   if idle(s) and math.abs(s.y-112)<=1 and support(s) and s.x+2<short.brick_edge and solid(s.x+2,144) then shortPhase('brick-rest',0) end
  elseif short.phase=='brick-rest' and age>=25 then
   shortDone(idle(s) and support(s) and math.abs(s.foot-144)<=1,'Climbed the exposed end of the floating brick row and rested on top',s)
  elseif short.phase=='wait-for-goombas' then""",1)
            if test=='floating-brick-idle':
                contents=contents.replace('s.x>=short.brick_edge+18','s.x>=short.brick_edge+65').replace(
                    "if s.facing==0 and s.x<=short.brick_edge+1 then shortPhase('brick-up',8) end",
                    """if s.facing==0 and s.x<=short.brick_edge+43 then shortPhase('brick-brake',0) end
  elseif short.phase=='brick-brake' then
   if idle(s) and s.facing==0 then shortPhase('brick-up',8) end""")
            if test.startswith('floating-brick-right'):
                a=contents.index("   if s.x>=1264 then")
                b=contents.index("  elseif short.phase=='brick-turn'",a)
                contents=contents[:a]+"""   for edge=1216,1264,16 do
    if tile(edge,144)==0x51 and tile(edge-1,144)==0 then short.brick_edge=edge end
   end
   if short.brick_edge and s.x>=short.brick_edge-15 then shortPhase('brick-up',8) end
"""+contents[b:]
                contents=contents.replace('s.x+2<short.brick_edge and solid(s.x+2,144)',
                                          's.x+13>=short.brick_edge and solid(s.x+13,144)')
                if test=='floating-brick-right-idle':
                    contents=contents.replace("if short.brick_edge and s.x>=short.brick_edge-15 then shortPhase('brick-up',8) end",
                       """if short.brick_edge and s.x>=short.brick_edge-45 then shortPhase('brick-brake-right',0) end
  elseif short.phase=='brick-brake-right' then
   if idle(s) and s.facing==255 then shortPhase('brick-up',8) end""")
        if test.startswith('floating-brick-'):
            import prince_completed_main_observer_1130 as Completed
            contents = Completed.attach(contents, raw)
        return contents
    raise ValueError(test)


def replay(script, path, raw, test, parent):
    if test=='fourth-unarmed' or test.startswith('floating-brick-'):
        contents = unarmed_controller(raw,test)
    elif test.startswith('pit-bank') or test=='pit-landing':
        import prince_pit_bank_regression_1130 as Pit
        takeoff=int(test.split('-')[-1]) if test.split('-')[-1].isdigit() else (1340 if test=='pit-landing' else 1300)
        contents = Pit.controller(raw,mode='landing' if test=='pit-landing' else 'grab',
                                  takeoff=takeoff,grab_mask=137)
        marker='local function probeTick(s)'
        contents=contents.replace(marker,"""
for _,addr in ipairs({0xc40b,0xc427,0xc475}) do
 observe(addr,2,function()
  if not pit.active or source(0x616)~=9 then return end
  pit.align=pit.align or {}
  if #pit.align>=16 then return end
  local cpu=emu.getState()
  local q={pc=addr,a=cpu['cpu.a'],x=cpu['cpu.x'],y=cpu['cpu.y'],commit=commits}
  for _,n in ipairs({0xa1,0xa2,0x78,0x79,0x7a,0x4b1,0x7c,0x7d,0x7e,0x81,0x82,0x83,0x89,0x8a,0x615,0x60f,0x610,0x611,0x84,0x85}) do
   q[string.format('%x',n)]=source(n)
  end
  table.insert(pit.align,q)
 end)
end
""" + marker,1)
    elif test in ('short-tap', 'short-up', 'short-run', 'short-sneak', 'short-jump', 'short-standing-jump', 'short-flush-up', 'short-trace'):
        import prince_short_pipe_inputs_1129 as Short
        contents = Short.controller(raw, 'run' if test == 'short-trace' else test.removeprefix('short-'))
        if test == 'short-trace':
            marker = 'local function laterTick(s)'
            assert contents.count(marker) == 1
            contents = contents.replace(marker, """
short.contact_trace={}
for _,pc in ipairs({0xa9b3,0xa9c9,0xd672,0xc427}) do
 emu.addMemoryCallback(guarded(function()
  if short.phase~='drive' or #short.contact_trace>=30 then return end
  local m=emu.convertAddress(pc)
  if not m or m.memType~=emu.memType.nesWorkRam then return end
  local function word(n)return source(n)+256*source(n+1)end
  table.insert(short.contact_trace,{commits,pc,read(0x75)+256*read(0x5c),word(0x60f),
   source(0x616),source(0x618),source(0x7c),source(0x83),word(0x7d),source(0x9f),
   word(0x7f),word(0x78),source(0x7a),source(0x4b1),emu.getState()['cpu.y'],read(0x782)})
 end),emu.callbackType.exec,pc)
end
""" + marker, 1)
    elif test in ('fourth-face', 'fourth-reverse-face', 'fourth-incoming', 'fourth-cap', 'fourth-quick-up', 'fourth-rendered'):
        import prince_fourth_face_route_1129 as Face
        base = Pipes.Build.inverse(parent)
        contents = Face.controller(raw, base, replay_extents(raw), reverse_only=test=='fourth-reverse-face',
                                   incoming=test=='fourth-incoming', cap_only=test=='fourth-cap',
                                   quick_up=test=='fourth-quick-up')
        if test == 'fourth-rendered':
            import prince_fourth_oam_audit_1129 as Oam
            contents = Oam.extend(contents, raw, diagnostic=True)
    elif test in ('walk-only', 'walk-only-both', 'walk-trace'):
        import run_prince_pipe_walk_only_1126 as Walk
        contents = Walk.controller(raw, both=test == 'walk-only-both', trace=test == 'walk-trace')
    elif test in ('ordinary', 'mixed'):
        contents = Pipes.first_pipe(raw, mixed=test == 'mixed')
    elif test == 'second-return':
        contents = pipe_crossing(raw, None, 2, reverse=True)
    elif test in ('stage', 'stage-early-up', 'fourth', 'fourth-return', 'third-return', 'third-edge', 'third-close'):
        base = Pipes.Build.inverse(parent)
        if test in ('stage', 'stage-early-up'):
            contents = Pipes.Replay.stage_controller(raw, base, replay_extents(raw))
            if first_face_reach_route:
                run_marker = "  elseif progress=='late-finish-run' then"
                assert contents.count(run_marker) == 1
                contents = contents.replace(run_marker, run_marker + """
    local lip=x+15
    local tile_at_face=tile(lip,192)
    if lip%16==0 and (tile_at_face==0x10 or tile_at_face==0x12 or tile_at_face==0x14)
       and math.abs(s.foot-208)<=3 and solid(x+8,208) and s.facing==255
       and commits-p.advanced>=20 then
      p.climbs[#p.climbs+1]={wall=s,stance=s,kind='wall',pipe_left=lip,tiles=finishGeometry(s)}
      switch('late-finish-climb',8);return
    end""", 1)
                # The player can press Up as soon as Prince's body reaches the
                # pipe. A held direction now keeps his contact pose steady.
                marker = "  elseif progress=='third-running-flight' then"
                assert contents.count(marker) == 1
                approach = 's.action==20' if test == 'stage-early-up' else '(s.action==1 or s.action==30 or s.action==32)'
                contents = contents.replace(marker, marker + """
    if APPROACH and s.x==897
       and math.abs(s.foot-208)<=2 and solid(s.x+8,208)
       and read(0x65a)+s.scroll==911 and tile(912,144)==0x10 then
      late.fourth_practical_stand=s;switch('fourth-practical-up',8);return
    end""".replace('APPROACH', approach), 1)
            import compose_prince_fourth_landing_1129 as Landing
            if Build.H(raw) == Landing.CANDIDATE or completed_cap_route:
                begin = contents.index("  elseif progress=='fourth-practical-up' then")
                end = contents.index("  elseif progress==", begin + 12)
                contents = contents[:begin] + """  elseif progress=='fourth-practical-up' then
    if s.action==10 then pad=0 end
    local left,right=capFeet(s,912,144)
    if left and right and idle(s) then
      late.fourth_practical_cap=s;late.fourth_partial=s;late.fourth_full_cap=s
      switch('fourth-cross',1)
    end
""" + contents[end:]
            if test == 'stage-early-up':
                marker = "  elseif progress=='fourth-practical-up' then"
                contents = contents.replace(marker,marker + """
    late.recovery_trace=late.recovery_trace or {}
    local rows=late.recovery_trace
    if #rows<60 then
     rows[#rows+1]={commits,s.x,s.y,s.action,s.pose,s.mode,s.foot,
      source(0x60f),source(0x611),source(0x40a),source(0x88)}
    end
""", 1)
        else:
            contents = pipe_crossing(raw, base, 3 if test.startswith('third-') else 4,
                                     reverse=test != 'fourth', brake=18 if test == 'third-return' else 11,
                                     stop_on_floor=test == 'third-edge')
    elif test in ('used-return', 'used-late'):
        contents = ledge_controller(raw, 224, used_return=True, return_brake=292 if test=='used-late' else 307)
    else:
        contents = ledge_controller(raw, int(test.removeprefix('right-')), test.startswith('right-'))
    if aim_opening_powerup and test in ('fourth-rendered','stage','stage-early-up'):
        import prince_physical_pickup_route_1129 as Pickup
        contents = Pickup.pickup(contents)
    Pipes.Replay.Original.LuaRuntime().compile(contents)
    script.write_bytes(contents.encode())
    return Pipes.run(script, path, Pipes.SHARED / 'capture', Build.H(raw),
                     320 if test in ('stage', 'stage-early-up') else 135, variant=3, long_no_capture=True)


def pipe_crossing(raw, base, target, reverse=False, brake=18, stop_on_floor=False):
    if target == 2:
        text = Pipes.Replay.controller(raw, 9, second_pipe=True)
    else:
        text = Pipes.Replay.later_pipe_controller(raw, target, base, replay_extents(raw))
    text = text.replace('if audit.pipe==3 then pad=0 end', 'pad=0', 1)
    marker = ' local floorClear=audit.pipe~=3'
    assert text.count(marker) == 1
    text = text.replace(marker, """ if audit.cap and commits-audit.cap.commit==20 then
  audit.rest=s
  if not (leftFoot or rightFoot) or not idle(s) then
   final=s;finish(false,'Pipe top lost support while waiting');return
  end
  pad=1
 end
 local floorClear=audit.pipe~=3""", 1)
    if target == 2:
        text = text.replace('if audit.cap and commits-audit.cap.commit==20 then', '''if audit.cap and not audit.steady and (leftFoot or rightFoot) and idle(s) then audit.steady=s end
 if audit.steady and commits-audit.steady.commit==200 then''', 1)
        text = text.replace(' if audit.cap and audit.pipe==4', ''' if audit.cap and commits%24==0 then
  local e=enemyNear(audit.left+32)
  if e then
   audit.walkers=audit.walkers or {};audit.walkers[#audit.walkers+1]={commits,e.x,read(0x53f+e.slot)}
  end
 end
 if audit.cap and audit.pipe==4''', 1)
        text = text.replace('  pad=1\n end\n local floorClear', '  pad=65\n end\n local floorClear', 1)
        text = text.replace(' local floorClear=', ''' if audit.rest and not audit.brake and s.x>=audit.left+33 then
  audit.brake=s;pad=0
 end
 local floorClear=''', 1)
    if reverse:
        text = text.replace('audit.pipe~=3 and s.x>=', 's.x>=').replace('(floorClear or steadyCap)', 'floorClear')
        if target == 2:
            text = text.replace('s.x>=audit.left+32 and floor(s) and support(s)',
                                's.x>=audit.left+26 and s.y+32>audit.top+4', 1)
        if target == 3:
            text = text.replace("""  pad=1
 end
 local floorClear""", ''' end
 if audit.rest and not audit.departure then
  local walkers=thirdWalkers()
  if #walkers==2 and walkers[1].direction==1 and walkers[2].direction==1 then
   audit.departure=s;pad=1
  end
 end
 if audit.departure and not audit.brake and s.x>=audit.left+BRAKE then
  audit.brake=s;pad=0
 end
 if audit.brake and s.x>=audit.left+30 then
  audit.edge_motion=audit.edge_motion or {}
  local seq=audit.edge_motion
  if #seq<48 and (#seq==0 or seq[#seq][3]~=s.action) then
   seq[#seq+1]={s.x,s.y,s.action,s.mode,s.foot}
  end
 end
 if audit.brake and not leftFoot and not rightFoot and idle(s) and math.abs(s.y+32-audit.top)<=1 then
  audit.overhang=audit.overhang or s
  if commits-audit.overhang.commit>=20 then
   s.previous_foot=source(0x86);audit.edge=s;final=s;finish(false,'Prince stayed at cap height with both feet past the edge');return
  end
 else
  audit.overhang=nil
 end
 local floorClear'''.replace('BRAKE', str(brake)))
            text = text.replace('s.x>=audit.left+32 and floor(s) and support(s)',
                                's.x>=audit.left+26 and s.y+32>audit.top+4' if not stop_on_floor else 's.x>=audit.left+30 and floor(s) and support(s)')
        marker = ' audit.approach=audit.approach or s'
        assert text.count(marker) == 1
        text = text.replace(marker, """ if audit.return_start then
  local left,right=capFeet(s,audit.left,audit.top)
  if audit.pipe~=4 and not audit.return_climb then
   if not audit.turn and s.facing==0 and floor(s) and s.x<=audit.left+48 then
    audit.turn=s;pad=0
   elseif audit.turn and idle(s) and floor(s) then pad=8 end
  end
  if not audit.return_climb and s.facing==0 and s.action==10 and s.x>=audit.left+16 then
   audit.return_climb=s;pad=0
  end
  if audit.return_climb and (left or right) and idle(s) then
   audit.return_rest=audit.return_rest or s
   if commits-audit.return_rest.commit>=20 then
    final=s;finish(s.hp==audit.return_start.hp and s.lives==initial.lives,'Reverse landing on pipe '..audit.pipe);return
   end
  else
   audit.return_rest=nil
  end
  if commits-audit.return_start.commit>=400 then final=s;finish(false,'Reverse climb timeout on pipe '..audit.pipe) end
  return
 end
""" + marker, 1)
        marker = "  finish(s.hp==audit.approach.hp and s.lives==initial.lives,'Pipe '..audit.pipe..' climbed using Up and Right')"
        assert text.count(marker) == 1
        text = text.replace(marker, '  audit.return_start=s;final=nil;pad=10;return', 1)
        if stop_on_floor:
            text = text.replace(' if audit.return_start then', ''' if audit.brake and s.x>=audit.left+30 and floor(s) and support(s) then
  audit.floor=s;final=s;finish(s.hp==audit.brake.hp and s.lives==initial.lives,'Walked off the pipe and landed');return
 end
 if audit.return_start then''', 1)
    return text


def native(raw, installed, parent, tests, install=False):
    rom = Pipes.Replay.ROM
    assert Pipes.check(rom)['ROM_sha256'] == Build.H(installed)
    if install:
        assert tuple(tests) == INSTALL_TESTS
    Pipes.require_free_workspace(Pipes.Replay.Original.R, rom, allow_interactive=True)
    candidate, script = Pipes.SHARED / 'candidate.nes', Pipes.SHARED / 'controller.lua'
    assert set(Pipes.SHARED.iterdir()) == {candidate, script} and candidate.read_bytes() == installed
    before = script.read_bytes()
    delivered = False
    failed = []
    try:
        candidate.write_bytes(raw)
        if install:
            rom.write_bytes(raw)
            assert Pipes.check(rom)['ROM_sha256'] == Build.H(raw)
        for test in tests:
            info = replay(script, rom if install or raw == installed else candidate, raw, test, parent)
            assert not info['images'] and not info['outputs_written']
            receipt = info['receipt']
            result = dict(passed=info['passed'], reason=receipt['reason'], terminal=receipt['terminal'],
                          receipt_SHA256=info['receipt_SHA256'])
            if test.startswith('pit-bank') or test=='pit-landing':
                import prince_pit_bank_regression_1130 as Pit
                result['pit'] = Pit.compact(receipt)
                result['pit']['align']=receipt['later_route'].get('pit_bank',{}).get('align')
            if test.startswith(('short-','floating-brick-')) or test=='fourth-unarmed':
                audit = receipt['later_route'].get('short_pipe', {})
                if test.startswith('floating-brick-'):
                    result['route']=[(s['phase'],s['x'],s['y'],s['action']) for s in audit.get('events',[])][-10:]
                    result['edge']=audit.get('brick_edge')
                    result['reach']=audit.get('reaches')
                    result['writes']=audit.get('writes')
                result['short_pipe'] = {k: audit[k] for k in ('phase','start','stop','cap','flush','net_pixels',
                    'maximum_reverse','maximum_source_reverse','maximum_rendered_reverse','render_recoil','gap_up','final_gap','contact_trace','takeoff','minimum_y','minimum_source_y','jump_trace','completed_Main') if k in audit}
                result['short_pipe']['events'] = [(s.get('commit'),s.get('phase'),s.get('x'),
                    s.get('source_x'),s.get('action'),s.get('rendered',{}).get('gap')) for s in (audit.get('events') or [])]
                result['short_pipe']['tail'] = [(s.get('commit'),s.get('x'),s.get('source_x'),s.get('action'),
                    s.get('pose'),s.get('rendered',{}).get('gap')) for s in (audit.get('trace') or [])[-12:]]
            if test in ('walk-only', 'walk-only-both', 'walk-trace'):
                import run_prince_pipe_walk_only_1126 as Walk
                result['walk_only'] = Walk.compact_audit(receipt['later_route'].get('walk_only', {}))
            if test in ('fourth-face', 'fourth-reverse-face', 'fourth-incoming', 'fourth-cap', 'fourth-quick-up', 'fourth-rendered'):
                import prince_fourth_face_route_1129 as Face
                result['fourth_face'] = Face.compact(receipt)
                if test == 'fourth-rendered':
                    import prince_fourth_oam_audit_1129 as Oam
                    result['rendered'] = Oam.compact(receipt)
            ledge = receipt['later_route'].get('ledge')
            if ledge:
                result = report(dict(result, steps=ledge))
            else:
                result['terminal'] = Pipes.compact(result['terminal'])
            if test in ('stage', 'stage-early-up') and not result['passed']:
                result['recovery_trace'] = receipt['later_route'].get('recovery_trace', [])
                ending = receipt['later_route'].get('finish', {})
                collection = receipt['later_route'].get('collection') or {}
                result['pickup_trace'] = (collection.get('trace') or [])[-16:]
                pickup = receipt['later_route'].get('pickup') or {}
                result['pickup'] = {k: pickup.get(k) for k in ('spawned','minimumY','sword','headHits')}
                result['pickup']['trace'] = (pickup.get('trace') or [])[-10:]
                result['pickup']['headTrace'] = (pickup.get('headTrace') or [])[-8:]
                result['last_climb'] = (ending.get('climbs') or [{}])[-1].get('kind')
                control = receipt['later_route'].get('late_pipe_control') or []
                result['late_controls'] = [(q['phase'],q['state']['x'],q['state']['action'],
                                            q['requested_pad']) for q in control[-6:]]
                result['phase'] = receipt.get('progress')
                result['third_jump'] = {k: Pipes.compact(v) for k, v in receipt['later_route'].items()
                                        if k in ('third_running_request', 'third_running_admission', 'fourth_practical_stand')}
            if test == 'stage-early-up' and result['passed']:
                landing = receipt['later_route']['fourth_practical_stand']
                assert landing['x'] == 897 and landing['action'] == 20
                result['up_during_landing'] = Pipes.compact(landing)
            if test.startswith('third-') or test == 'second-return':
                audit = receipt['later_route'].get('pipe_audit', {})
                result['crossing'] = {key: Pipes.compact(audit[key]) for key in
                                      ('cap', 'departure', 'brake', 'return_start', 'turn', 'return_climb', 'return_rest')
                                      if key in audit}
                if not result['passed'] and 'walkers' in audit:
                    result['walkers'] = audit['walkers']
                if not result['passed'] and 'edge_motion' in audit:
                    result['edge_motion'] = audit['edge_motion']
                if 'edge' in audit:
                    result['unsupported_feet'] = [audit['edge'][key] for key in ('foot', 'previous_foot')]
            print(json.dumps({test: result}), flush=True)
            if not result['passed']:
                failed.append(test)
            if install:
                assert result['passed'], test
                if test == '224':
                    assert ledge['approach']['tile'] == 0xC0 and ledge['stand']['tile'] == 0xC4
                    assert result['states']['terminal']['x'] == ledge['stand']['x']
                elif test == '405':
                    assert ledge['recovery_y'] <= ledge['top'] - 30
                elif test in ('stage', 'stage-early-up'):
                    assert receipt['grounded_1_2_completed_returns'] >= 25
                    assert receipt['persistent_sword']['Sword'] == 1
        if install:
            assert Pipes.check(rom)['ROM_sha256'] == Build.H(raw) and rom.read_bytes() == raw
            delivered = True
    finally:
        script.write_bytes(before)
        if not delivered:
            candidate.write_bytes(installed)
            if install:
                rom.write_bytes(installed)
    if failed:
        raise AssertionError(f'Failed Prince replay(s): {failed}')
    return delivered


def report(result):
    steps = result['steps']
    states = [('approach', steps.get('approach')), ('climb', steps.get('climb')),
              ('stand', steps.get('stand')), ('terminal', result['terminal'])]
    result = {key: result[key] for key in ('passed', 'reason', 'receipt_SHA256')}
    if 'recovery_y' in steps:
        result['max_recovery_y'] = steps['recovery_y']
    if 'path' in steps:
        result['grab_path'] = steps['path']
    if 'queries' in steps:
        result['terrain_queries'] = steps['queries']
    result['states'] = {key: Pipes.compact(state) | {field: state[field] for field in ('tile', 'coins') if field in state}
                        for key, state in states if state}
    fields = ('commit', 'x', 'y', 'action', 'mode', 'ground', 'foot', 'before', 'align',
              'source_x', 'point_x', 'point_y', 'material', 'surface', 'tile')
    if not result['passed']:
        trace = steps['trace']
        result['climb_exit'] = [tuple(row[key] for key in fields) for row in trace[::2]] if trace else []
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tests', nargs='+')
    parser.add_argument('--pipe-face', action='store_true', help='Walk into the pipe continuously before climbing')
    parser.add_argument('--climb-cap', action='store_true', help='Test the landing after a completed pipe climb')
    parser.add_argument('--grounded-contact', action='store_true', help='Test pipe contact before rendering')
    parser.add_argument('--complete-contact', action='store_true', help='Test wall contact, grabbing and cap landing')
    parser.add_argument('--first-contact-up', action='store_true', help='Test climbing immediately after walking into a tall pipe')
    parser.add_argument('--swept-reach', action='store_true', help='Test first-contact climbing with pre-render wall collision')
    parser.add_argument('--recovery-up', action='store_true', help='Test holding Up while recovering from a fall against the pipe')
    parser.add_argument('--near-floor-up', action='store_true', help='Test reaches during landing pose offsets above or below the floor')
    parser.add_argument('--body-reach', action='store_true', help='Test the physical pipe face across run, sneak and jump')
    parser.add_argument('--motion-face', action='store_true', help='Test collisions while residual movement continues after an input is released')
    parser.add_argument('--grounded-tall-pipe', type=Path, help='Test a tall-pipe follow-on against the four-pipe walk and the short-pipe input regressions')
    parser.add_argument('--terrain-candidate', type=Path, help='Run terrain regressions on a candidate with a matching CPU validation receipt')
    parser.add_argument('--install-bank', action='store_true', help='Install and validate a ground-bank-only nightly')
    parser.add_argument('--install-standing-brick', action='store_true',
                        help='Deliver the standing brick climb with pipe and pit regressions')
    parser.add_argument('--pipe-only-hold', action='store_true', help='Test stair contacts alongside pipe contacts')
    parser.add_argument('--flush-face', action='store_true', help='Test flush contact without requiring the side-collision timer')
    parser.add_argument('--bank-return', action='store_true', help='Test the wall sweep with restored sprite render bank')
    parser.add_argument('--swept-cap', action='store_true', help='Test early wall contact and cap landing with stock grabs')
    parser.add_argument('--active-fall', action='store_true', help='Test steering during pipe descent')
    parser.add_argument('--walkoff', action='store_true', help='Test both the used-block grab and pipe walk-off updates')
    parser.add_argument('--grab', action='store_true', help='Test the close-range used-block grab update')
    parser.add_argument('--trial', action='store_true')
    parser.add_argument('--install', action='store_true')
    parser.add_argument('--install-short-pipe', action='store_true',
                        help='Deliver a nightly after checking all short-pipe inputs directly in Downloads')
    args = parser.parse_args()
    if args.install_bank:
        assert args.terrain_candidate
        args.install=True
    if args.install_standing_brick:
        assert args.terrain_candidate
        args.install=True
    if args.install_short_pipe:
        assert args.body_reach or args.motion_face
        args.install = True
    if args.motion_face:
        args.body_reach = True
    installed = Pipes.Replay.ROM.read_bytes()
    if args.terrain_candidate:
        raw = args.terrain_candidate.read_bytes()
        source_proof = json.loads(args.terrain_candidate.with_name('receipt.json').read_text())
        assert (source_proof.get('passed') or source_proof.get('CPU',{}).get('passed')
                or not args.install and source_proof.get('inverse_exact'))
        assert source_proof['candidate_SHA256']==Build.H(raw)
        INSTALL_TESTS = ('floating-brick-idle','floating-brick-left','pit-bank','fourth-unarmed',
                         'short-run','short-up','walk-only-both','used-late')
        if args.install_bank:
            INSTALL_TESTS=('pit-bank','pit-landing','fourth-unarmed','short-run','used-late')
        if args.install_standing_brick:
            INSTALL_TESTS=('floating-brick-idle','floating-brick-right-idle',
                           'pit-bank','fourth-unarmed','short-run','used-late')
        native(raw, installed, None, args.tests, args.install)
        raise SystemExit(0)
    if args.grounded_tall_pipe:
        import prince_pipe_motion_geometry_1129 as Motion
        import prince_supported_recovery_reach_1129 as RecoveryReach
        raw = args.grounded_tall_pipe.read_bytes()
        assert Build.H(raw)==RecoveryReach.CANDIDATE
        assert Build.H(installed) in (Motion.CANDIDATE, Build.H(raw))
        INSTALL_TESTS = ('fourth-unarmed','short-run','short-sneak','short-tap','short-up',
                         'short-jump','short-standing-jump','short-flush-up','walk-only-both','used-late')
        assert all(test in (*INSTALL_TESTS,'floating-brick-left','floating-brick-idle') for test in args.tests)
        native(raw, installed, None, args.tests, args.install)
        raise SystemExit(0)
    if args.motion_face and args.tests == ['fourth-unarmed'] and not (args.install or args.trial):
        import prince_pipe_motion_geometry_1129 as Motion
        assert Build.H(installed) == Motion.CANDIDATE
        native(installed, installed, None, args.tests)
        raise SystemExit(0)
    if args.flush_face:
        import compose_prince_flush_face_1129 as Flush
        import compose_prince_first_contact_up_1129 as Reach
        import compose_prince_fourth_landing_1129 as Landing
        import compose_prince_used_ledge_grab_1126 as Grab
        import compose_prince_active_pipe_fall_1126 as Active
        base = installed if Build.H(installed) == Reach.CANDIDATE else Flush.inverse(installed)
        old = Landing.inverse(Reach.inverse(base))
        raw = Flush.compose(base) if args.trial or args.install else installed
        extra_contact_extents = Flush.static_extents
        completed_cap_route = True
        parent = Build.inverse(Grab.inverse(Active.inverse(old)))
        INSTALL_TESTS = ('short-run', 'short-tap', 'short-sneak', 'short-up', 'short-jump', 'short-flush-up',
                         'fourth-quick-up', 'used-late', 'stage')
        native(raw, installed, parent, args.tests, args.install)
        raise SystemExit(0)
    if args.swept_reach or args.recovery_up or args.near_floor_up or args.body_reach or args.pipe_only_hold:
        import compose_prince_first_contact_up_1129 as Reach
        import compose_prince_swept_reach_1129 as Candidate
        import compose_prince_fourth_landing_1129 as Landing
        import compose_prince_used_ledge_grab_1126 as Grab
        import compose_prince_active_pipe_fall_1126 as Active
        from importlib import import_module
        baseline = installed
        for package in ('prince_pipe_motion_geometry_1129', 'compose_prince_body_reach_1129', 'compose_prince_near_floor_up_1129',
                        'compose_prince_recovery_up_1129', 'compose_prince_flush_face_1129'):
            try:
                component = import_module(package)
            except ModuleNotFoundError as missing:
                if missing.name != package:
                    raise
                continue
            if Build.H(baseline) == component.CANDIDATE:
                baseline = component.inverse(baseline)
        if Build.H(baseline) == Landing.CANDIDATE:
            old = Landing.inverse(baseline)
        elif Build.H(baseline) == Reach.CANDIDATE:
            old = Landing.inverse(Reach.inverse(baseline))
        else:
            old = Candidate.inverse(baseline)
        raw = installed
        artifact = Path('build/prince-body-reach-1129/candidate.nes')
        if args.body_reach:
            import compose_prince_body_reach_1129 as Body
        if args.body_reach and (args.trial or args.install) and Body.CANDIDATE and artifact.is_file():
            raw = artifact.read_bytes()
            assert Build.H(raw) == Body.CANDIDATE
        elif args.trial or args.install:
            raw = Candidate.compose(old)
            if args.recovery_up or args.near_floor_up or args.body_reach or args.pipe_only_hold:
                import compose_prince_recovery_up_1129 as Recovery
                raw = Recovery.compose(raw)
            if args.near_floor_up or args.body_reach or args.pipe_only_hold:
                import compose_prince_near_floor_up_1129 as NearFloor
                raw = NearFloor.compose(raw)
            if args.pipe_only_hold:
                import compose_prince_pipe_only_hold_1129 as PipeHold
                raw = PipeHold.compose(raw)
            if args.body_reach:
                import compose_prince_body_reach_1129 as Body
                raw = Body.compose(raw)
        extra_contact_extents = Candidate.static_extents
        if args.body_reach:
            import compose_prince_body_reach_1129 as Body
            extra_contact_extents = Body.static_extents
            aim_opening_powerup = True
        if args.motion_face:
            import prince_pipe_motion_geometry_1129 as Motion
            if args.install or args.trial:
                cached = artifact.parent.parent / 'prince-pipe-motion-1129' / 'candidate.nes'
                raw = cached.read_bytes() if cached.is_file() else Motion.compose(raw)
                assert Build.H(raw) == Motion.CANDIDATE
            extra_contact_extents = Motion.static_extents
        completed_cap_route = True
        first_face_reach_route = True
        parent = Build.inverse(Grab.inverse(Active.inverse(old)))
        INSTALL_TESTS = ('fourth-rendered', 'fourth-quick-up', 'fourth-incoming',
                         'walk-only-both', 'used-late', 'stage-early-up' if args.recovery_up or args.near_floor_up else 'stage')
        if args.body_reach:
            INSTALL_TESTS = ('short-run', 'short-tap', 'short-sneak', 'short-up',
                             'short-flush-up', 'fourth-rendered', 'stage-early-up')
        if args.motion_face:
            INSTALL_TESTS = ('short-run', 'short-tap', 'short-sneak', 'short-up', 'short-jump',
                             'short-standing-jump', 'short-flush-up', 'fourth-rendered','stage-early-up')
        if args.install_short_pipe:
            INSTALL_TESTS = ('short-run', 'short-sneak', 'short-tap', 'short-up', 'short-jump',
                             'short-standing-jump', 'short-flush-up')
        native(raw, installed, parent, args.tests, args.install)
        raise SystemExit(0)
    if args.first_contact_up:
        import compose_prince_first_contact_up_1129 as Candidate
        import compose_prince_fourth_landing_1129 as Landing
        import compose_prince_used_ledge_grab_1126 as Grab
        import compose_prince_active_pipe_fall_1126 as Active
        baseline = installed if Build.H(installed) == Landing.CANDIDATE else Candidate.inverse(installed)
        raw = Candidate.compose(baseline) if args.trial or args.install else installed
        extra_contact_extents = Candidate.static_extents
        completed_cap_route = True
        parent = Build.inverse(Grab.inverse(Active.inverse(Landing.inverse(baseline))))
        INSTALL_TESTS = ('fourth-quick-up', 'fourth-cap', 'walk-only-both', 'used-late', 'stage')
        native(raw, installed, parent, args.tests, args.install)
        raise SystemExit(0)
    if args.grounded_contact or args.complete_contact or args.swept_cap or args.bank_return:
        import compose_prince_active_pipe_fall_1126 as Active
        import compose_prince_used_ledge_grab_1126 as Grab
        import compose_prince_fourth_landing_1129 as Landing
        if args.bank_return:
            import compose_prince_export_bank_return_1129 as Candidate
        elif args.swept_cap:
            import compose_prince_swept_cap_1129 as Candidate
            completed_cap_route = True
        elif args.complete_contact:
            import compose_prince_complete_contact_1129 as Candidate
            completed_cap_route = True
        else:
            import compose_prince_grounded_contact_1129 as Candidate
        INSTALL_TESTS = ('fourth-face', 'fourth-incoming', 'walk-only-both', 'used-late', 'stage')
        if Build.H(installed) == Landing.CANDIDATE:
            old = Landing.inverse(installed)
        elif Build.H(installed) == Active.CANDIDATE:
            old = installed
        else:
            old = Candidate.inverse(installed)
        raw = Candidate.compose(old) if args.trial or args.install else installed
        extra_contact_extents = Candidate.static_extents
        parent = Build.inverse(Grab.inverse(Active.inverse(old)))
        native(raw, installed, parent, args.tests, args.install)
        raise SystemExit(0)
    if args.pipe_face or args.climb_cap:
        import compose_prince_active_pipe_fall_1126 as Active
        import compose_prince_used_ledge_grab_1126 as Grab
        INSTALL_TESTS = ('fourth-face', 'walk-only-both', 'ordinary', 'second-return', 'third-edge', 'third-close',
                         'fourth-return', 'used-late', 'stage')
        if args.climb_cap:
            INSTALL_TESTS = ('fourth-cap', 'walk-only-both', 'used-late', 'stage')
        old = raw = installed
        if Build.H(installed) != Active.CANDIDATE or args.trial or args.install:
            if args.climb_cap:
                import compose_prince_fourth_landing_1129 as Face
            else:
                import compose_prince_pipe_face_1126 as Face
            old = installed if Build.H(installed) == Active.CANDIDATE else Face.inverse(installed)
            raw = Face.compose(old) if args.trial or args.install else installed
        parent = Build.inverse(Grab.inverse(Active.inverse(old)))
        native(raw, installed, parent, args.tests, args.install)
        raise SystemExit(0)
    if args.active_fall:
        import compose_prince_used_ledge_grab_1126 as Grab
        import compose_prince_active_pipe_fall_1126 as Active
        INSTALL_TESTS = ('second-return', 'third-close', 'stage', 'third-edge', 'ordinary', 'fourth-return', 'used-late')
        base = Active.Fallback.inverse(installed) if Build.H(installed) == Active.FALLBACK else Active.inverse(installed)
        rom = Active.compose(base)
        native(rom, installed, Build.inverse(Grab.inverse(base)), args.tests, args.install)
        raise SystemExit(0)
    if args.walkoff:
        import compose_prince_used_ledge_grab_1126 as Grab
        import compose_prince_idle_walkoff_1126 as Edge
        INSTALL_TESTS = ('third-edge', 'stage', 'ordinary', 'fourth-return', 'used-late', '224', '405')
        base = installed if Build.H(installed) == Grab.CANDIDATE else Edge.inverse(installed)
        rom = Edge.compose(base)
        native(rom, installed, Build.inverse(Grab.inverse(base)), args.tests, args.install)
        raise SystemExit(0)
    if args.grab:
        import compose_prince_used_ledge_grab_1126 as Grab
        INSTALL_TESTS = ('used-late', '224', '405', 'ordinary', 'fourth-return', 'stage')
        base = Grab.inverse(installed) if Build.H(installed) == Grab.CANDIDATE else installed
        rom, used = Grab.compose(base)
        assert Grab.inverse(rom) == base
        native(rom, installed, Build.inverse(base), args.tests, args.install)
        raise SystemExit(0)
    parent = Build.inverse(installed) if Build.H(installed) == Build.CANDIDATE else installed
    rom, used = Build.compose(parent) if args.trial or args.install else (installed, 0)
    if used:
        assert Build.inverse(rom) == parent
        print(json.dumps(dict(ROM_SHA256=Build.H(rom), packet_bytes=used,
                              linked_cases=check_support(rom))), flush=True)
    if native(rom, installed, parent, args.tests, args.install):
        print(f'Delivered {Pipes.Replay.ROM}', flush=True)
