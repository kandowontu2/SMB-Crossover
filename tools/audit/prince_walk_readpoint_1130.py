"""Read-only failure context for the unchanged Prince walk-only assertions.

Records four real fixed-bank Main returns. The existing endFrame controller,
inputs, success conditions and failure assertions remain unchanged.
"""
import run_global_opening_lag_1129 as Current

FLOOR_ASSERT = """ assert(s.hp==initial.hp and s.lives==initial.lives and floor(s),
        'Direction-only contact remains on the native floor with its initial health and lives')"""

OBSERVER = r'''
local walkReadPoint={completed={},returns=0,
 scope='Read-only endFrame failure versus stack-matched complete native Main returns'}
late.walk_readpoint=walkReadPoint
local walkPendingMain
local walkReadPointOnComplete,walkCompletedTick
local function walkFixedMainPC(pc)
 local q=emu.convertAddress(pc)
 return q and q.memType==emu.memType.nesPrgRom
     and q.address==126*8192+(pc&8191)
end
local function walkPCMap(pc)
 local q=emu.convertAddress(pc)
 return q and {kind=q.memType,address=q.address}or nil
end
local function walkReadPointState(label)
 local s=state()
 local c=emu.getState()
 s.readpoint=label;s.PC=c['cpu.pc'];s.SP=c['cpu.sp']
 s.A=c['cpu.a'];s.X=c['cpu.x'];s.Y=c['cpu.y'];s.P=c['cpu.ps']
 s.PC_map=walkPCMap(s.PC)
 s.A_map=walkPCMap(0xa000);s.C_map=walkPCMap(0xc000)
 s.E_map=walkPCMap(0xe000)
 s.A_shadow=read(0x145);s.C_shadow=read(0x7da1)
 s.prior_foot=source(0x86)+256*source(0x87)
 s.source_y=source(0x611)+256*source(0x612)
 s.source_y_raw=source(0x611)
 s.origin=source(0x89)+256*source(0x8a)
 s.delta=source(0x88);s.last_source_y=source(0x8b)
 s.source_phase=source(0x2c)
 s.surface=source(0x7f)+256*source(0x80)
 s.native_foot=s.y+32+256*(s.y_high-1)
 s.requested_pad=pad
 s.floor_components={native_high=s.y_high==1,
    native_y=math.abs(s.y-176)<=2,source_foot=s.foot>=207 and s.foot<=211}
 return s
end
emu.addMemoryCallback(guarded(function()
 if read(0x6002)~=38 or not walkFixedMainPC(0x82d9) then return end
 assert(not walkPendingMain,'No overlapping native Main calls in walk diagnostic')
 local c=emu.getState();local sp=c['cpu.sp']
 local ret=(read(0x100+((sp+1)&255))+256*read(0x100+((sp+2)&255))+1)&65535
 assert(ret==0x82be or ret==0x82d0,'Known fixed-bank Main caller in walk diagnostic')
 walkPendingMain={ret=ret,sp=(sp+2)&255,source_before=commits,
                  entry=walkReadPointState('Main82D9-entry')}
end),emu.callbackType.exec,0x82d9)
for _,pc in ipairs({0x82be,0x82d0})do
 emu.addMemoryCallback(guarded(function()
  local pending=walkPendingMain
  if not pending or pending.ret~=pc or not walkFixedMainPC(pc) then return end
  if emu.getState()['cpu.sp']~=pending.sp then return end
  walkPendingMain=nil
  local s=walkReadPointState('Main82D9-return-'..string.format('%04x',pc))
  s.source_before=pending.source_before
  s.source_changed=commits>pending.source_before
  s.entry_commit=pending.entry.commit
  s.original_walk_floor=floor(s)
  walkReadPoint.returns=walkReadPoint.returns+1
  s.return_count=walkReadPoint.returns
  local rows=walkReadPoint.completed
  rows[#rows+1]=s
  if #rows>4 then table.remove(rows,1)end
  if walkReadPointOnComplete then walkReadPointOnComplete(s,pending)end
  if walkCompletedTick and progress:sub(1,10)=='walk-only-'
     and commits>pending.source_before then walkCompletedTick(s)end
 end),emu.callbackType.exec,pc)
end
local function walkReadPointFailure(s,which,q)
 local failure=walkReadPointState('original-endFrame-floor-assertion')
 failure.which=which;failure.walk_sample=q
 failure.original_walk_floor=floor(s)
 failure.health_ok=s.hp==initial.hp
 failure.lives_ok=s.lives==initial.lives
 failure.incomplete_Main=walkPendingMain
 failure.recent_completed={}
 for i,v in ipairs(walkReadPoint.completed)do failure.recent_completed[i]=v end
 walkReadPoint.failure=failure
 print('SMB_NATIVE_PROGRESS '..encode({milestone='Prince-walk-floor-readpoint',failure=failure}))
end
'''

FAILURE = r''' if not(s.hp==initial.hp and s.lives==initial.lives and floor(s))then
  walkReadPointFailure(s,which,q)
 end
'''


def attach(text, raw):
    """Attach observation only; retain the original floor assertion verbatim."""
    Current.current_observer_image(raw)
    marker = 'local function walking(s,which)'
    assert text.count(marker) == 1
    assert text.count(FLOOR_ASSERT) == 1
    assert 'local walkReadPoint=' not in text
    original_asserts = text.count('assert(')
    result = text.replace(marker, OBSERVER + '\n' + marker, 1)
    result = result.replace(FLOOR_ASSERT, FAILURE + FLOOR_ASSERT, 1)
    assert result.count(FLOOR_ASSERT) == 1
    assert result.count('assert(') == original_asserts + 2
    assert not any(token in result for token in
                   ('emu.write', 'emu.setState', 'emu.saveState', 'emu.loadState'))
    return result


RECOVERY = r'''
walkReadPoint.diagnostic_recovery=true
walkReadPointOnComplete=function(s,pending)
 if not walkReadPoint.recovery_pending then return end
 local failure=walkReadPoint.failure
 walkReadPoint.next_completed=s
 walkReadPoint.recovery_same_source_commit=s.commit==failure.commit
 walkReadPoint.recovery_floor=floor(s)
 walkReadPoint.recovery_health=s.hp==failure.hp and s.lives==failure.lives
 print('SMB_NATIVE_PROGRESS '..encode({milestone='Prince-walk-next-completed-Main',
       original_failure=failure,next_completed=s,
       same_source_commit=walkReadPoint.recovery_same_source_commit,
       original_floor_at_return=walkReadPoint.recovery_floor,
       diagnostic_only=true,passed=false}))
 final=s
 finish(false,'Diagnostic only: original endFrame floor assertion failed; next complete Main recorded')
end
'''


def attach_recovery(text, raw):
    """Retain the first floor failure, observe one Main return, always fail.

    This explicitly diagnostic variant bypasses that one failed walking
    invocation to let the already pending Main finish. It cannot turn the
    recorded failure into a passing result.
    """
    result = attach(text, raw)
    marker = 'local function walking(s,which)'
    result = result.replace(marker, RECOVERY + '\n' + marker + '''
 if walkReadPoint.recovery_pending then return end''', 1)
    recovery_failure = r''' if not(s.hp==initial.hp and s.lives==initial.lives and floor(s))then
  walkReadPointFailure(s,which,q)
  if s.hp==initial.hp and s.lives==initial.lives and not floor(s)then
   walkReadPoint.recovery_pending=true
   return
  end
 end
'''
    assert result.count(FAILURE) == 1
    result = result.replace(FAILURE, recovery_failure, 1)
    assert result.count(FLOOR_ASSERT) == 1
    return result


def attach_completed(text, raw):
    """Sample only walk phases at complete Main returns; keep all assertions.

    The cold menu, opening enemy/input prefix, and their endFrame coroutine
    remain unchanged. Each walk policy invocation requires both a complete
    native Main and a source commit within that Main, matching its original
    source-update admission rather than sampling an unfinished B37C update.
    """
    result = attach(text, raw)
    branch = "  if progress:sub(1,10)=='walk-only-'then probeTick(s);return end"
    assert result.count(branch) == 1
    result = result.replace(branch,
                            "  if progress:sub(1,10)=='walk-only-'then return end", 1)
    marker = 'local function laterTick(s)'
    assert result.count(marker) == 1
    result = result.replace(marker, r'''
walkReadPoint.completed_sampler=true
walkReadPoint.source_commit_filtered=true
walkCompletedTick=function(s)probeTick(s)end
''' + marker, 1)
    assert result.count(FLOOR_ASSERT) == 1
    return result

