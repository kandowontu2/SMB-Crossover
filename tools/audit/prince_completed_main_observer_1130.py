"""Verify brick support at actual Main returns, never an interrupted BG pass.

The original input-only route is unchanged through its25-update brick rest.
Only its final assertion moves:25 complete native Main returns must preserve
the exact exposed roof, feet, health and lives. The old foot145 state still
fails. All observations remain in memory; this emits no captures or states.
"""

import run_global_opening_lag_1129 as Current


def attach(text, raw):
    Current.current_observer_image(raw)
    before = "   shortDone(idle(s) and support(s) and math.abs(s.foot-144)<=1,'Climbed the exposed end of the floating brick row and rested on top',s)"
    assert text.count(before) == 1
    text = text.replace(before, """   short.completed_pending=true
   pad=0""", 1)
    text += r'''

-- B37C counts the original source commit before native BG processing.
-- endFrame can interrupt9B7D..9C6E between its falling reset and floor result.
-- Observe the real fixed-bank caller and its stack-matched full Main return.
local completedMainFrame
local function fixedMainPC(pc)
 local q=emu.convertAddress(pc)
 return q and q.memType==emu.memType.nesPrgRom
     and q.address==126*8192+(pc&8191)
end
emu.addMemoryCallback(guarded(function()
 if not fixedMainPC(0x82d9) then return end
 assert(not completedMainFrame,'No overlapping native Main calls')
 local c=emu.getState();local sp=c['cpu.sp']
 local ret=(read(0x100+((sp+1)&255))+256*read(0x100+((sp+2)&255))+1)&65535
 assert(ret==0x82be or ret==0x82d0,'Known fixed-bank Main caller')
 completedMainFrame={ret=ret,sp=(sp+2)&255,source=commits}
end),emu.callbackType.exec,0x82d9)
for _,pc in ipairs({0x82be,0x82d0})do
 emu.addMemoryCallback(guarded(function()
  local pending=completedMainFrame
  if not pending or pending.ret~=pc or not fixedMainPC(pc) then return end
  if emu.getState()['cpu.sp']~=pending.sp then return end
  completedMainFrame=nil
  if not short.completed_pending or commits<=pending.source then return end
  local s=state()
  local proof=short.completed_Main
  if not proof then
   proof={returns=0,source_commit_first=s.commit,first=s,
          readpoint='Fixed126 Main82D9 return82BE/82D0, mappedPC andSP matched'}
   short.completed_Main=proof
  end
  proof.returns=proof.returns+1;proof.last=s
  local ok=idle(s) and support(s) and s.y==112 and s.foot==144
       and s.hp>0 and s.lives==initial.lives
  proof.exact_support=ok and proof.exact_support~=false
  if not ok then
   shortDone(false,'Lost exact roof support at a complete native Main return',s)
   return
  end
  if proof.returns>=25 then
   shortDone(true,'Climbed the exposed brick and held exact support for25 complete native updates',s)
  end
 end),emu.callbackType.exec,pc)
end
'''
    return text
