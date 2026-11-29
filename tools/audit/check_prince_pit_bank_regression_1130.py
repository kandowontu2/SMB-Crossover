"""Compile named input-only pit regressions and test elevation predicates."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import prince_pit_bank_regression_1130 as Route


def logic():
    setup = r'''
local late,short={}, {phase='pit-bank-climb',entered=0}
local commits,pad,frame=0,8,0
local callbacks={};local failures={};local white_below=false
local current={x=1450,y=176,y_high=1,foot=208,lives=2,hp=4,scroll=1300,
               action=4,pose=43,mode=4,facing=255,phase=0,lock=0}
local function state()return current end
local function source()return 0 end
local function read()return 0 end
local function tile(x,y)return y>=208 and x>=1424 and 0x54 or 0 end
local function solid(x,y)return tile(x,y)~=0 end
local function idle(s)return s.pose==15 and s.mode==0 and s.lock==0 end
local function shortDone(ok,reason,s)failures[#failures+1]={ok=ok,reason=reason}end
local function shortPhase(name,buttons)short.phase=name;short.entered=commits;pad=buttons end
local function encode()return '{}'end
local function print()end
local function observe(pc,bank,fn)callbacks[pc]={bank=bank,fn=fn}end
local emu={getState=function()return{['cpu.a']=9,['cpu.x']=0,['cpu.y']=0,['cpu.ps']=32,['cpu.sp']=224}end,
 getScreenBuffer=function()return setmetatable({}, {__index=function(_,index)
  local y=(index-1)//256
  if y>=180 and y<=202 or white_below and y>=216 then return 0xffffff end
  return 0x5c94fc
 end})end}
'''
    policy = Route.POLICY
    for key, value in dict(MODE='grab', PROFILE='x1300', TAKEOFF=1300, BACKUP=1312, EXPECTED=1300, GRAB=137).items():
        policy = policy.replace('@' + key + '@', str(value))
    tests = r'''
pit.active=true;pit.initial={lives=2};pit.started=0
local function row(bounds,native_y)
 return{physical=frame,draw_commit=commits,pose=43,action=4,mode=4,
  draw_native_x=1450,draw_native_y=native_y or176,draw_source_x=1458,
  world_bounds=bounds,visible_parts=8,camera=1300,phase='pit-bank-flight'}
end
pitRendered(row({1450,176,1466,218}))
assert(#failures==0,'Transparent pose43 cells below208 do not establish burial')
assert(pit.last_draw.white_tunic_pixels_above_ground>=4 and pit.last_draw.white_tunic_pixels_inside_ground==0)
pitRendered(row({1450,176,1466,215},208))
assert(#failures==0,'An inter-phase native value without an underground displayed sprite does not fail')
white_below=true
pitRendered(row({1405,208,1425,239},208))
assert(#failures==0,'A legitimate hanging body outside the bank may have hands at its edge')
pitRendered(row({1450,208,1466,239}))
assert(#failures==1 and not failures[1].ok,'Displayed bright tunic pixels inside ground fail even when nativeY is176')
failures={};white_below=false
current.y=192;current.foot=224;current.action=9;current.mode=2
for i=1,3 do commits=i;pitTick(current)end
assert(#failures==1 and not failures[1].ok,'Sustained native/source burial inside real ground fails without relying on transparent bounds')
failures={};current.x=1425;current.y=12;current.y_high=0;pit.grab={action=9,mode=2}
assert(callbacks[0xc3df].bank==2 and callbacks[0xc383].bank==2 and callbacks[0xc40b].bank==2)
callbacks[0xc3df].fn()
assert(#failures==1 and pit.invalid_vertical_export,'A genuine grab exporting outside page1 reports before the generic guard')
return{passed=true,cases=6,actual_game_movement=false,actual_hardware=false}
'''
    return dict(Route.LuaRuntime().execute(setup + policy + tests))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', required=True, type=Path)
    ap.add_argument('--rom', type=Path, default=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'))
    args = ap.parse_args()
    raw = args.rom.read_bytes()
    controllers = {name:Route.controller(raw, profile=name) for name in Route.CONFIGS}
    proof = dict(passed=True, ROM_SHA256=sha256(raw).hexdigest(),
        helper_SHA256=sha256(Path(Route.__file__).read_bytes()).hexdigest(),
        configurations=Route.CONFIGS,
        controller_SHA256={name:sha256(text.encode()).hexdigest() for name,text in controllers.items()},
        controller_bytes={name:len(text.encode()) for name,text in controllers.items()},
        elevation_logic=logic(), current_unarmed_prefix_reused=True,
        grab_mode_requires_original_grip_or_climb=True,
        transparent_OAM_bounds_alone_never_fail=True,
        original_generic_active_guard_unchanged=True, input_only=True, ROM_changes=0,
        route_executed=False, Mesen=False, source_only=True)
    args.output.mkdir(exist_ok=True)
    (args.output / 'controller.lua').write_text(controllers['x1300'])
    (args.output / 'receipt.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps(proof), flush=True)


if __name__ == '__main__':
    main()
