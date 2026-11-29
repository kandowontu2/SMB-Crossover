"""Physical-frame Prince OAM audit over the unchanged fourth-face replay.

The emitter identifies Prince cells and their signed pose offsets.  Actual
DMA publication and hardware OAM establish which pose was displayed.  The
native IRQ's real horizontal-scroll write supplies camera correction.  No
screenshots, dumps, gameplay writes, states or emulator launch at import.
"""

import argparse
from hashlib import sha256
import json

from check_ff_stdout_controller_source_1110 import LuaRuntime
import prince_fourth_face_route_1129 as Face


AUDIT = r'''
local visible={version=2,units='physical rendered frames',maximum_reverse_pixels=4,
               frames=0,DMAs=0,draws=0,IRQ_scroll_writes=0,fully_clipped_frames=0,
               projection_rejections={},recent={},source_checks_deferred=@DEFER@}
late.fourth_rendered=visible
local latestPrince,displayedPrince,frameCamera
local drawSerial=0
local function bounded(rows,row,n)
 if #rows==n then table.remove(rows,1)end
 rows[#rows+1]=row
end
local function signed(v)return v<128 and v or v-256 end
local function nativeHook(pc,physical,fn)
 emu.addMemoryCallback(guarded(function()
  local p=emu.convertAddress(pc)
  if read(0x6002)==38 and p and p.memType==emu.memType.nesPrgRom and p.address==physical then fn()end
 end),emu.callbackType.exec,pc)
end
nativeHook(@RENDER_PC@,@RENDER_PHYSICAL@,function()
 if not face.started or read(@R0@)+256*read(@R1@)~=0xc200 then return end
 local count=read(0xc200)
 assert(count>0 and count%4==0 and count<=52,'Bounded original Prince metasprite packet')
 local x=read(@R4@)+256*read(@R5@);if x>=32768 then x=x-65536 end
 local y=read(@R6@)+256*read(@R7@)-256
 local base=read(@OAM_OFFSET@)
 if read(@ROTATION_ACTIVE@)~=0 then base=(base+read(@ROTATION@))&255 end
 drawSerial=drawSerial+1;visible.draws=visible.draws+1
 local q={serial=drawSerial,commit=commits,physical=frame,phase=face.phase,pad=pad,
          native_x=read(0x75)+256*read(0x5c),source_x=source(0x60f)+256*source(0x610),
          action=source(0x616),pose=source(0x617),facing=source(0x615),mode=source(0x618),
          anchor_screen=x,anchor_y=y,draw_scroll=read(0x71f)+256*read(0x71d),cells={},hidden={}}
 for i=0,count//4-1 do
  local at=0xc200+count-4*i
  local dx,dy=signed(read(at)),signed(read(at-1))
  local sx,sy=x+dx,y+dy
  if sx>=0 and sx<256 and sy>=0 and sy<240 then
   local attr=read(at-2);local mix=read(@R3@)
   if attr&32~=0 then mix=mix&252 end
   q.cells[#q.cells+1]={slot=(base+4*i)&255,dx=dx,dy=dy,
                       expected={sy,read(at-3),(attr|mix)&243,sx}}
  else
   -- The genuine emitter intentionally hides clipped parts and still advances
   -- the OAM cursor. An emitter call need not publish a visible Prince pose.
   q.hidden[#q.hidden+1]={slot=(base+4*i)&255,dx=dx,dy=dy,projected_x=sx,projected_y=sy}
  end
 end
 if #q.cells==0 then
  local registers,descriptor={},{}
  for at=@R0@,@R7@ do registers[#registers+1]=read(at)end
  for at=0xc200,0xc200+count do descriptor[#descriptor+1]=read(at)end
  local mapping=emu.convertAddress(0xc200)
  q.rejection={commit=commits,physical=frame,native_x=q.native_x,source_x=q.source_x,
               anchor_screen=x,anchor_y=y,draw_scroll=q.draw_scroll,pose=q.pose,
               registers=registers,descriptor=descriptor,
               C200_mapping=mapping and{address=mapping.address,mem_type=mapping.memType},
               canonical_C200_count=source(0x200),
               render_cache={source(0x1cfe,3),source(0x1cff,3),source(0x1d00,3),source(0x1d01,3)},
               source_y=source(0x611)+256*source(0x612),hidden=q.hidden}
  bounded(visible.projection_rejections,q.rejection,8)
 end
 latestPrince=q
end)
-- This instruction is the final STX $2005 in the real world/HUD IRQ split.
-- Its X is the scroll actually applied to the gameplay scanlines, including
-- frames with no new source update or DMA.
nativeHook(@SCROLL_PC@,@SCROLL_PHYSICAL@,function()
 local c=emu.getState()
 frameCamera={low=c['cpu.x'],page=read(@IRQ_CTRL@)&1,physical=frame}
 visible.IRQ_scroll_writes=visible.IRQ_scroll_writes+1
end)
emu.addMemoryCallback(guarded(function(_,page)
 if page~=2 or not face.started or not latestPrince then return end
 local q=latestPrince
 -- Match the actual DMA source, rather than assuming that the latest commit
 -- or the current collision box belongs to the pose entering hardware OAM.
 for _,cell in ipairs(q.cells)do
  cell.published={}
  for i=1,4 do
   local v=read(0x200+cell.slot+i-1)
   assert(v==cell.expected[i],'Prince DMA source equals the original emitted pose')
   cell.published[i]=v
  end
 end
 for _,cell in ipairs(q.hidden)do
  cell.published={}
  for i=1,4 do cell.published[i]=read(0x200+cell.slot+i-1)end
  assert(cell.published[1]==248,'The genuine Prince emitter hides clipped DMA parts')
 end
 displayedPrince=q;visible.DMAs=visible.DMAs+1
end),emu.callbackType.write,0x4014)
local function renderedFrameAudit()
 if not face.started or not displayedPrince then return end
 assert(frameCamera and frameCamera.physical>=frame-1,
        'Actual gameplay IRQ scroll was observed in the physical frame')
 local q=displayedPrince
 local modulo=frameCamera.low+256*frameCamera.page
 local camera=modulo+512*math.floor((q.draw_scroll-modulo+256)/512)
 local lo,hi,top,bottom,anchor,offsetLo,offsetHi
 local cells={}
 for _,cell in ipairs(q.hidden)do
  for i=1,4 do
   assert(emu.read(cell.slot+i-1,emu.memType.nesSpriteRam)==cell.published[i],
          'Actual hidden Prince hardware OAM equals its published DMA cells')
  end
 end
 for _,cell in ipairs(q.cells)do
  local hw={}
  for i=1,4 do
   hw[i]=emu.read(cell.slot+i-1,emu.memType.nesSpriteRam)
   assert(hw[i]==cell.published[i],'Actual Prince hardware OAM equals its published DMA cells')
  end
  local world=hw[4]+camera
  local normalized=world-cell.dx
  assert(not anchor or anchor==normalized,'All displayed Prince parts recover one pose-normalized world anchor')
  anchor=normalized;lo=math.min(lo or world,world);hi=math.max(hi or world+7,world+7)
  top=math.min(top or hw[1]+1,hw[1]+1);bottom=math.max(bottom or hw[1]+16,hw[1]+16)
  offsetLo=math.min(offsetLo or cell.dx,cell.dx);offsetHi=math.max(offsetHi or cell.dx+7,cell.dx+7)
  cells[#cells+1]={cell.slot//4,hw[1],hw[2],hw[3],hw[4],cell.dx,cell.dy}
 end
 local row={physical=frame,draw=q.serial,draw_commit=q.commit,commit_now=commits,
            phase=q.phase,pad=q.pad,pose=q.pose,action=q.action,facing=q.facing,mode=q.mode,
            draw_native_x=q.native_x,draw_source_x=q.source_x,camera=camera,
            draw_scroll=q.draw_scroll,visible_parts=#q.cells,hidden_parts=#q.hidden,
            screen_anchor=anchor and anchor-camera,world_anchor=anchor,
            world_bounds=anchor and{lo,top,hi,bottom},pose_x_bounds=anchor and{offsetLo,offsetHi},cells=cells}
 visible.frames=visible.frames+1
 if not anchor then
  visible.fully_clipped_frames=visible.fully_clipped_frames+1
  row.rejection=q.rejection
 end
 bounded(visible.recent,row,40)
 local side=q.phase=='left-approach'and'left'or(q.phase=='right-approach'and'right'or nil)
 if not side then return end
 local sign=side=='left'and 1 or -1
 if q.pad~=(side=='left'and 1 or 2)then return end
 -- On the return trip the player presses Left while still landing and facing
 -- away from the pipe. Keep those frames in the full publication audit. Start
 -- the contact displacement measurement when the gameplay route records the
 -- grounded, correctly facing approach, up to 32 pixels before collision.
 local approach=face[side]
 if not approach or not approach.armed or q.commit<approach.armed.commit then return end
 -- Start before contact, after the actual sprite publication is near the face.
 if side=='left'and q.native_x<880 or side=='right'and q.native_x>976 then return end
 if not anchor then
  visible[side..'_fully_clipped_frames']=(visible[side..'_fully_clipped_frames']or 0)+1
  return
 end
 local t=visible[side]
 if not t then
  t={frames=0,unique_draws=0,repeated_frames=0,max_reverse_displacement=0,max_reverse_step=0,
     max_raw_leading_reverse=0,best=row,previous=row,first=row,recent={}}
  visible[side]=t
 end
 t.frames=t.frames+1
 if t.last_draw~=q.serial then t.unique_draws=t.unique_draws+1 else t.repeated_frames=t.repeated_frames+1 end
 t.last_draw=q.serial
 if(anchor-t.best.world_anchor)*sign>0 then t.best=row end
 local reverse=(t.best.world_anchor-anchor)*sign
 local step=math.max(0,(t.previous.world_anchor-anchor)*sign)
 local leading=side=='left'and hi or lo
 t.best_leading=t.best_leading or leading
 if(leading-t.best_leading)*sign>0 then t.best_leading=leading end
 t.max_raw_leading_reverse=math.max(t.max_raw_leading_reverse,(t.best_leading-leading)*sign)
 t.max_reverse_step=math.max(t.max_reverse_step,step)
 if reverse>t.max_reverse_displacement then
  t.max_reverse_displacement=reverse;t.recoil={pixels=reverse,from=t.best,to=row}
  if reverse>visible.maximum_reverse_pixels then
   print('SMB_PRINCE_RENDERED_PIPE '..encode({side=side,pixels=reverse,from=t.best,to=row}))
  end
 end
 t.previous=row;t.last=row;bounded(t.recent,row,24)
end
'''


def config(raw):
    W = Face.Replay.Original.W
    bundle = W.Symbols.bundle()
    address = lambda name: W.address(bundle, name)
    location = lambda name: W.location(bundle, name)
    render, irq = address('MetaspriteRenderLoop'), address('IrqScrollSplit')
    render_at, irq_at = location('MetaspriteRenderLoop'), location('IrqScrollSplit')
    irq_bytes = raw[irq_at:irq_at + 68]
    sites = [i for i in range(66) if irq_bytes[i:i+3] == bytes.fromhex('8e0520')]
    assert len(sites) == 1, (hex(irq), irq_bytes.hex())
    assert raw[render_at:render_at+3] == bytes((0xAE, address('CurrentOAMOffset') & 255,
        address('CurrentOAMOffset') >> 8)), raw[render_at:render_at+6].hex()
    fields = {name: address(symbol) for name, symbol in (
        ('R0', 'R0'), ('R1', 'R1'), ('R3', 'R3'), ('R4', 'R4'), ('R5', 'R5'),
        ('R6', 'R6'), ('R7', 'R7'), ('OAM_OFFSET', 'CurrentOAMOffset'),
        ('ROTATION_ACTIVE', 'GuestOamRotationActive'), ('ROTATION', 'RgOamRotation'),
        ('IRQ_CTRL', 'IrqPPUCTRL'))}
    fields.update(RENDER_PC=render, RENDER_PHYSICAL=render_at-16,
                  SCROLL_PC=irq+sites[0], SCROLL_PHYSICAL=irq_at+sites[0]-16)
    return fields


def extend(text, raw, diagnostic=False):
    """Attach hardware OAM observation; optionally defer source recoil failure.

    The separate diagnostic variant continues both approaches but retains the
    first source failure and cannot pass when that source check failed.
    """
    assert 'late.fourth_face=face' in text and 'fourth_rendered' not in text
    marker = 'local function laterTick(s)'
    audit = AUDIT.replace('@DEFER@', 'true' if diagnostic else 'false')
    for key, value in config(raw).items():
        audit = audit.replace('@'+key+'@', str(value))
    assert '@' not in audit
    assert text.count(marker) == 1
    text = text.replace(marker, audit+'\n'+marker, 1)
    marker = '  frame=frame+1\n'
    assert text.count(marker) == 1
    text = text.replace(marker, marker+'  renderedFrameAudit()\n', 1)
    if diagnostic:
        old = "   finish(false,'Fourth-pipe '..side..' approach recoiled '..reverse..' pixels');return"
        new = "   face.source_failure=face.source_failure or {side=side,reason='Fourth-pipe '..side..' approach recoiled '..reverse..' pixels',recoil=t.recoil}"
        assert text.count(old) == 1
        text = text.replace(old, new, 1)
    marker = 'local function finish(passed,reason)\n'
    assert text.count(marker) == 1
    text = text.replace(marker, marker+'''  if passed and late.fourth_rendered then
    local v=late.fourth_rendered;local f=late.fourth_face
    if f.source_failure then passed=false;reason=f.source_failure.reason..' (diagnostic continued)'end
    for _,side in ipairs({'left','right'})do
      local t=v[side]
      if not t or t.frames<64 or t.unique_draws<4 then
        passed=false;reason='Incomplete physical OAM coverage of '..side..' fourth-pipe approach'
      elseif t.max_reverse_displacement>v.maximum_reverse_pixels then
        passed=false;reason='Rendered fourth-pipe '..side..' approach recoiled '..t.max_reverse_displacement..' pixels'
      elseif (v[side..'_fully_clipped_frames']or 0)>0 then
        passed=false;reason='Prince was fully clipped during '..side..' fourth-pipe contact'
      end
    end
  end
''', 1)
    LuaRuntime().compile(text)
    assert not any(s in text for s in ('emu.write', 'emu.setState', 'saveState', 'loadState', 'io.open', 'dofile', 'takeScreenshot'))
    return text


def controller(raw, baseline, extra_extents=(), diagnostic=False, **kwargs):
    return extend(Face.controller(raw, baseline, extra_extents, **kwargs), raw, diagnostic)


def compact(receipt):
    value = receipt.get('later_route', {}).get('fourth_rendered', {})
    out = {k: value[k] for k in ('version', 'units', 'maximum_reverse_pixels', 'frames', 'DMAs',
                               'draws', 'IRQ_scroll_writes', 'fully_clipped_frames',
                               'left_fully_clipped_frames', 'right_fully_clipped_frames',
                               'projection_rejections', 'source_checks_deferred') if k in value}
    for side in ('left', 'right'):
        if side in value:
            row = value[side]
            out[side] = {k: row[k] for k in ('frames', 'unique_draws', 'repeated_frames',
                'max_reverse_displacement', 'max_reverse_step', 'max_raw_leading_reverse',
                'first', 'best', 'last', 'recoil', 'recent') if k in row}
    if not receipt.get('passed'):
        out['recent'] = (value.get('recent') or [])[-12:]
    source_failure = receipt.get('later_route', {}).get('fourth_face', {}).get('source_failure')
    if source_failure:
        out['deferred_source_failure'] = source_failure
    return out


def check_observer():
    """In-memory observer fixtures; no ROM, emulator or output artifacts."""
    fields = dict(RENDER_PC=0x9000, RENDER_PHYSICAL=0x1000, SCROLL_PC=0xF000,
        SCROLL_PHYSICAL=0xFF000, R0=3, R1=4, R3=6, R4=7, R5=8, R6=9, R7=10,
        OAM_OFFSET=0x6DE, ROTATION_ACTIVE=0x700, ROTATION=0x701, IRQ_CTRL=0x702)
    audit = AUDIT.replace('@DEFER@', 'true')
    for key, value in fields.items():
        audit = audit.replace('@'+key+'@', str(value))
    lua = LuaRuntime()
    setup = r'''
local mem,hw,src,callbacks,cpu={},{},{},{},{['cpu.x']=0}
local face={started=1,phase='left-approach',left={armed={commit=0}},right={armed={commit=0}}}
local late,frame,commits,pad={},100,1900,1
local function read(a)return mem[a]or 0 end
local function source(a)return src[a]or 0 end
local function encode(v)return '{}'end
local function print(v)end
local function guarded(fn)return fn end
local emu={memType={nesDebug=0,nesPrgRom=1,nesSpriteRam=2},callbackType={exec=0,write=1}}
function emu.read(a,t)return t==2 and(hw[a]or 0)or read(a)end
function emu.getState()return cpu end
function emu.convertAddress(pc)return{memType=1,address=pc==0x9000 and 0x1000 or 0xff000}end
function emu.addMemoryCallback(fn,kind,pc)callbacks[kind..'/'..pc]=fn end
mem[0x6002]=38;mem[3]=0;mem[4]=0xc2;mem[6]=0;mem[9]=205;mem[10]=1
mem[0x6de]=16;mem[0x700]=1;mem[0x701]=32
src[0x617]=6;src[0x616]=1;src[0x615]=255;src[0x618]=1
'''
    tests = r'''
local function draw(anchor,camera,dx,phase,buttons)
 frame=frame+1;commits=commits+1;face.phase=phase;pad=buttons
 mem[7]=(anchor-camera)&255;mem[8]=0
 mem[0x75]=(anchor-8)&255;mem[0x5c]=(anchor-8)>>8
 src[0x60f]=anchor&255;src[0x610]=anchor>>8
 mem[0x71f]=camera&255;mem[0x71d]=camera>>8
 mem[0xc200]=8
 -- Two original body parts; the native emitter visits them backwards.
 for i=0,1 do
  local p=0xc201+4*i;mem[p]=2+2*i;mem[p+1]=1;mem[p+2]=250;mem[p+3]=(dx+8*i)&255
 end
 callbacks['0/36864']()
 for i=0,1 do
  local at=48+4*i
  local part=1-i
  mem[0x200+at]=199;mem[0x201+at]=2+2*part;mem[0x202+at]=1
  mem[0x203+at]=anchor-camera+dx+8*part
  for j=0,3 do hw[at+j]=mem[0x200+at+j]end
 end
 callbacks['1/16404'](0x4014,2)
 cpu['cpu.x']=camera&255;mem[0x702]=(camera>>8)&1;callbacks['0/61440']()
 renderedFrameAudit()
end
draw(910,800,-8,'left-approach',1)
draw(910,801,-10,'left-approach',1)
assert(visible.left.max_reverse_displacement==0,'Pose offsets and camera cannot manufacture recoil')
-- A sampled CPU overshoot without a new DMA must not move the visible body.
frame=frame+1;mem[0x75]=141;cpu['cpu.x']=33;callbacks['0/61440']();renderedFrameAudit()
assert(visible.left.max_reverse_displacement==0 and visible.left.repeated_frames==1)
draw(897,801,-8,'left-approach',1)
assert(visible.left.max_reverse_displacement==13 and visible.left.max_reverse_step==13)
draw(960,801,-8,'right-approach',2)
draw(950,802,-6,'right-approach',2)
draw(963,802,-8,'right-approach',2)
assert(visible.right.max_reverse_displacement==13 and visible.right.max_reverse_step==13)
-- A legitimate all-clipped emitter call must be followed through real DMA
-- and hardware publication, not mistaken for an observer assertion failure.
frame=frame+1;commits=commits+1;face.phase='left-approach';pad=1
mem[7]=44;mem[8]=1;mem[0x75]=874&255;mem[0x5c]=874>>8
callbacks['0/36864']()
for i=0,1 do
 local at=48+4*i;mem[0x200+at]=248
 for j=0,3 do hw[at+j]=mem[0x200+at+j]end
end
callbacks['1/16404'](0x4014,2);callbacks['0/61440']();renderedFrameAudit()
assert(visible.fully_clipped_frames==1 and #visible.projection_rejections==1)
assert(visible.projection_rejections[1].anchor_screen==300)
assert(visible.left_fully_clipped_frames==nil,'Pre-contact clipping is recorded separately')
hw[48]=198
assert(not pcall(renderedFrameAudit),'Mismatching hardware OAM must fail loudly')
return {passed=true,fixtures=8,physical_samples=visible.frames,clipped_frames=visible.fully_clipped_frames,
        left_recoil=visible.left.max_reverse_displacement,right_recoil=visible.right.max_reverse_displacement,
        actual_emulator=false,outputs=0}
'''
    return dict(lua.execute(setup+audit+tests))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Compile only, no emulator')
    parser.add_argument('--diagnostic', action='store_true', help='Continue after source recoil; final result still fails')
    args = parser.parse_args()
    import check_prince_ledge_landing_1124 as Run
    import compose_prince_fourth_landing_1129 as Landing
    import compose_prince_active_pipe_fall_1126 as Active
    import compose_prince_used_ledge_grab_1126 as Grab
    installed = Run.Pipes.Replay.ROM.read_bytes()
    assert Run.Build.H(installed) == Landing.CANDIDATE, 'This standalone run tests the installed cd16 nightly exactly'
    old = Landing.inverse(installed)
    parent = Run.Build.inverse(Grab.inverse(Active.inverse(old)))
    baseline = Run.Pipes.Build.inverse(parent)
    text = controller(installed, baseline, Run.replay_extents(installed), args.diagnostic)
    if args.check:
        print(json.dumps(dict(passed=True, ROM_SHA256=sha256(installed).hexdigest(),
            controller_SHA256=sha256(text.encode()).hexdigest(), controller_bytes=len(text.encode()),
            native_hooks=config(installed), observer_fixtures=check_observer(), outputs=0, Mesen=False)))
    else:
        original_controller, original_compact = Face.controller, Face.compact
        Face.controller = lambda raw, *a, **kw: extend(original_controller(raw, *a, **kw), raw, args.diagnostic)
        Face.compact = lambda receipt: dict(source=original_compact(receipt), rendered=compact(receipt))
        Run.native(installed, installed, parent, ('fourth-face',), False)
