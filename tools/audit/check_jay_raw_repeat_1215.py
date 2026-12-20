"""Real controller-only lift crossing to pit and repeat starts."""
import sys
from pathlib import Path
import runpy
from unittest.mock import patch
import study_lives_map_init_1215 as audit
import study_jay_raw_pages_1215 as trial

original=audit.extended


def route(lua,attack):
    text=original(lua,attack)
    start=text.index('  emu.setInput({right=playing')
    end=text.index('  return',start)
    ref=Path('tools/playthroughs/jay_scroll_stdout_1111.lua').read_text()
    controls=ref[ref.index(" if phase=='first' and x>=400"):ref.index(" if phase=='fourthLanding' and x>=995")]
    platform=ref[ref.index('local function platform(left)'):ref.index('local function header(bank)')]
    text=text[:start]+'''
  local x=256*r(0x5c)+r(0x75)
  local y=r(0xbd)
  if #runs>=3 then
   emu.setInput({right=playing,a=playing and age%68>=16 and age%68<62,b=playing and age%12<6},0)
   return
  end
  local read,entries,boards,bits=r,age,{},0
  local phase,heldUntil,previousTop=qm.maps.phase or 'first',qm.maps.held or 0,qm.maps.top
  local function beginJump(nextPhase,length)
   phase,heldUntil=nextPhase,entries+length
  end
''' + platform + controls + '''
  qm.maps.phase,qm.maps.held,qm.maps.top=phase,heldUntil,previousTop
  local retry=(x>=428 and x<448 or x>=590 and x<608 or x>=620 and x<640)
  local back=false
  for _,left in ipairs({688,880}) do
   if x>=left-32 and x<left+48 and y>112 then
    local top,slot,rider=platform(left)
    if x>left+21 and y>=170 then qm.maps.reverse=true end
    if x<=left-11 then qm.maps.reverse=false end
    back=qm.maps.reverse
    if top and rider==slot and y+32==top and age>(qm.maps.lift or 0) then
     qm.maps.lift=age+26
    end
    bits=(back and 0 or 1)|((age<(qm.maps.lift or 0) or not back and age%46<22) and 128 or 0)
   end
  end
  if x>=660 and x<970 and not platform(688) and not platform(880) then
   back=false
   bits=1|(age%46<18 and 128 or 0)
  end
  emu.setInput({right=playing and bits&1~=0,left=playing and back or false,a=playing and (bits&128~=0 or retry and age%32<24),b=playing},0)
''' + text[end:]
    text=text.replace('   qm.maps.play=age','''   qm.maps.play=age
   if age%60==0 then
    qm.maps.route=qm.maps.route or {}
    table.insert(qm.maps.route,{age,256*r(0x5c)+r(0x75),r(0xbd),r(0xdc),r(0x75f),qm.maps.phase,qm.maps.top})
   end''')
    return text.replace('frame<=2600','frame<=16500').replace('first_stage_frame>=1520','first_stage_frame>=15000')


if __name__=='__main__':
    if sys.argv[1:2] == ['--pass-switch']:
        import study_jay_pass_1215 as trial
        del sys.argv[1]
    with (patch.object(audit,'extended',route),
          patch.dict(sys.modules,study_lives_mirror_palette_1215=trial),
          patch.object(sys,'argv',[__file__,'--mirror',*sys.argv[1:]])):
        runpy.run_module('study_lives_phase_cost_1215',run_name='__main__')
