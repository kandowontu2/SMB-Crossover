"""Read-only NMI timing overlay for the existing opening controller.

Root API: with observing(): run the existing paired opening runner unchanged.
overlay(raw,text) is also available for an already constructed controller.
No ROM/state writes, process launch, emulator or output files in this module.
"""
from contextlib import contextmanager
from hashlib import sha256
import json
import re
from unittest.mock import patch

import run_global_opening_lag_1129 as Current
import check_shared_callback_joint_1130 as J

ALIASES=(119,120,125,127)
ENTRY=bytes.fromhex('488a489848ada17d48ad39011031ee3a01ad7507')
EXIT=bytes.fromhex('688da17d8d165168a868aa6840')
H=lambda data:sha256(data).hexdigest()

LUA=r'''
local nmiTiming={idle={calls=0,cycles=0,minimum=-1,maximum=0,normal={calls=0,cycles=0,minimum=-1,maximum=0},lag={calls=0,cycles=0,minimum=-1,maximum=0}},right={calls=0,cycles=0,minimum=-1,maximum=0,normal={calls=0,cycles=0,minimum=-1,maximum=0},lag={calls=0,cycles=0,minimum=-1,maximum=0}}}
local nmiSpan=nil
local function nmiMapped(pc)
 local q=emu.convertAddress(pc)
 if not q or q.memType~=emu.memType.nesPrgRom or(q.address&8191)~=(pc&8191)then return nil end
 local bank=q.address//8192
 for _,b in ipairs(NMI_CFG.aliases)do if bank==b then return bank end end
 return nil
end
local function nmiBytes(pc,bytes)
 for i,v in ipairs(bytes)do assert(r(pc+i-1)==v,'Actual current NMI hook bytes')end
end
local function nmiAdd(row,elapsed)
 row.calls=row.calls+1;row.cycles=row.cycles+elapsed
 row.minimum=row.minimum<0 and elapsed or math.min(row.minimum,elapsed)
 row.maximum=math.max(row.maximum,elapsed)
end
local function nmiReport()
 return {phases=nmiTiming,pending=nmiSpan~=nil,
  entry_PC=NMI_CFG.entry,RTI_PC=NMI_CFG.rti,idle_Main=48,right_Main=NMI_CFG.stop-48,
  clock='cpu.cycleCount at exec callbacks before first PHA and before matching RTI',
  fixed_hardware_entry_cycles_excluded=7,fixed_RTI_cycles_excluded=6,
  scope='Complete NMIs whose entry occurs after the existing measured window starts and before its final Main return. Phase and normal/lag are sampled at entry. IRQ/DMA time inside NMI is included; no foreground Main time is included.'}
end
'''

HOOKS=r'''
emu.addMemoryCallback(guarded(function()
 if not started or ticks>=NMI_CFG.stop then return end
 local bank=nmiMapped(NMI_CFG.entry);assert(bank,'Actual NMI entry PRG mapping')
 nmiBytes(NMI_CFG.entry,NMI_CFG.entry_bytes)
 assert(not nmiSpan,'Opening NMI timing detected reentry')
 local c=emu.getState();local sp=c['cpu.sp']
 nmiSpan={cycle=c['cpu.cycleCount'],sp=sp,
  status=r(0x100+((sp+1)&255)),lo=r(0x100+((sp+2)&255)),hi=r(0x100+((sp+3)&255)),
  phase=ticks<48 and'idle'or'right',mode=r(NMI_CFG.disable)&128~=0 and'lag'or'normal'}
end),emu.callbackType.exec,NMI_CFG.entry)
emu.addMemoryCallback(guarded(function()
 if not nmiSpan then return end
 assert(nmiMapped(NMI_CFG.rti),'Actual NMI RTI PRG mapping')
 nmiBytes(NMI_CFG.exit,NMI_CFG.exit_bytes)
 local c=emu.getState();local sp=c['cpu.sp'];local p=nmiSpan
 assert(sp==p.sp and r(0x100+((sp+1)&255))==p.status and r(0x100+((sp+2)&255))==p.lo and r(0x100+((sp+3)&255))==p.hi,'Matching NMI hardware return frame')
 local elapsed=c['cpu.cycleCount']-p.cycle;assert(elapsed>=0,'Monotonic complete NMI clock')
 local row=nmiTiming[p.phase];nmiAdd(row,elapsed);nmiAdd(row[p.mode],elapsed);nmiSpan=nil
end),emu.callbackType.exec,NMI_CFG.rti)
'''


def layout(raw):
 bundle=J.W.Symbols.bundle()
 entry,exit,disable=(J.W.address(bundle,n)for n in('NonMaskableInterrupt','ExitNMI','NmiDisable'))
 assert(entry,exit,disable)==(0xe33c,0xe403,0x139)
 for bank in ALIASES:
  at=16+bank*8192
  assert raw[at+(entry&8191):at+(entry&8191)+len(ENTRY)]==ENTRY
  assert raw[at+(exit&8191):at+(exit&8191)+len(EXIT)]==EXIT
  assert int.from_bytes(raw[at+0x1ffa:at+0x1ffc],'little')==entry
 return dict(entry=entry,exit=exit,rti=exit+len(EXIT)-1,disable=disable,
  aliases=list(ALIASES),entry_bytes=list(ENTRY),exit_bytes=list(EXIT))


def overlay(raw,text):
 original=text
 stop=re.search(r'if ticks>=(64|96) then assert\(ticks==\1',text)
 assert stop and "if ticks==48 then phases[1].after=state()"in text
 cfg=layout(raw);cfg['stop']=int(stop[1])
 def once(old,new):
  nonlocal text
  assert text.count(old)==1,old
  text=text.replace(old,new,1)
 once('local function finish(ok,why)',
  'local NMI_CFG='+Current.Cadence.Previous.Timing.value(cfg)+'\n'+LUA+'\nlocal function finish(ok,why)')
 once('inclusive_Main_costs=costs,','inclusive_Main_costs=costs,opening_NMI_costs=nmiReport(),')
 once('local function frames(n)',HOOKS+'\nlocal function frames(n)')
 # Existing controller logic and every original assertion remain byte-exact.
 recovered=text.replace('local NMI_CFG='+Current.Cadence.Previous.Timing.value(cfg)+'\n'+LUA+'\n','',1)
 recovered=recovered.replace('opening_NMI_costs=nmiReport(),','',1).replace(HOOKS+'\n','',1)
 assert recovered==original
 executable='\n'.join(line.split('--',1)[0]for line in text.splitlines())
 assert not re.search(r'\bemu\s*[.:]\s*(?:write|save|load)|\bio\s*[.:]|os\s*\.\s*(?:execute|remove|rename)',executable)
 Current.Cadence.Previous.LuaRuntime().compile(text)
 return text


@contextmanager
def observing():
 """Wrap current controller construction and expose timing in stdout receipts."""
 cadence=Current.Cadence;base=cadence.Previous
 original_controller,original_run=cadence.controller,base.run
 def controller(raw,row):return overlay(raw,original_controller(raw,row))
 def run(*args,**kwargs):
  result=original_run(*args,**kwargs);receipt=result.get('receipt',{})
  if result.get('passed'):
   timing=receipt['opening_NMI_costs'];assert not timing['pending']
   assert sum(p['calls']for p in timing['phases'].values())>0
  print('OPENING_NMI_COSTS '+json.dumps(dict(ROM=receipt.get('ROM_SHA256'),
   character=receipt.get('character'),passed=result.get('passed'),
   timing=receipt.get('opening_NMI_costs'),receipt_SHA256=result.get('receipt_SHA256')),separators=(',',':')),flush=True)
  return result
 with patch.object(cadence,'controller',controller),patch.object(base,'run',run):yield


def mock_controls(raw):
 """Execute the production hooks against Lua tables, never an emulator."""
 cfg=layout(raw);cfg['stop']=64
 rt=Current.Cadence.Previous.LuaRuntime(unpack_returned_tuples=True)
 harness=r'''
local started,done,ticks=false,false,0
local mem,callbacks,cpu={},{},{['cpu.sp']=224,['cpu.cycleCount']=0}
local function r(a)return mem[a]or 0 end
emu={memType={nesPrgRom=1},callbackType={exec=1}}
function emu.read(a)return r(a)end
function emu.convertAddress(pc)return{memType=1,address=127*8192+(pc&8191)}end
function emu.getState()return cpu end
function emu.addMemoryCallback(fn,kind,pc)callbacks[pc]=fn end
local function guarded(fn)return fn end
'''
 setup=r'''
for i,v in ipairs(NMI_CFG.entry_bytes)do mem[NMI_CFG.entry+i-1]=v end
for i,v in ipairs(NMI_CFG.exit_bytes)do mem[NMI_CFG.exit+i-1]=v end
mem[0x1e1]=0x31;mem[0x1e2]=0x34;mem[0x1e3]=0x12
return{sample=function(t,on,lag,begin,elapsed)
 ticks=t;started=on;mem[NMI_CFG.disable]=lag and 255 or 0
 cpu['cpu.cycleCount']=begin;callbacks[NMI_CFG.entry]()
 cpu['cpu.cycleCount']=begin+elapsed;callbacks[NMI_CFG.rti]()
end,report=nmiReport}
'''
 api=rt.execute(harness+'\nlocal NMI_CFG='+Current.Cadence.Previous.Timing.value(cfg)+'\n'+LUA+'\n'+HOOKS+'\n'+setup)
 api['sample'](0,False,False,0,999)
 api['sample'](0,True,False,1000,100)
 api['sample'](47,True,True,2000,140)
 api['sample'](48,True,False,3000,90)
 api['sample'](64,True,False,4000,777)
 q=api['report']();idle,right=q['phases']['idle'],q['phases']['right']
 assert(idle['calls'],idle['cycles'],idle['minimum'],idle['maximum'])==(2,240,100,140)
 assert(idle['normal']['calls'],idle['lag']['calls'])==(1,1)
 assert(right['calls'],right['cycles'],right['minimum'],right['maximum'])==(1,90,90,90)
 assert not q['pending']
 return dict(passed=True,production_Lua_hooks_executed=True,known_spans=3,
  warm_and_post_window_entries_excluded=True,idle_right_and_normal_lag_totals_exact=True,
  emulator=False,emulated_RAM_writes=0)


def validate(raw,names=('HULK HOGAN','FF FIGHTER','ROGUE DAWN')):
 rows=Current.Cadence.Previous.roster(raw);reference=Current.current_observer_image(raw);compiled=[]
 for name in names:
  old=Current.Cadence.controller(reference,rows[name]);new=overlay(raw,old)
  compiled.append(dict(name=name,old_SHA256=H(old.encode()),overlay_SHA256=H(new.encode()),
   idle_Main=48,right_Main=int(re.search(r'if ticks>=(64|96) then',old)[1])-48))
 return dict(passed=True,source_only=True,Mesen=False,ROM_copies=0,output_files=0,
  ROM_SHA256=H(raw),layout=layout(raw),controllers=compiled,mock=mock_controls(raw),
  original_controller_exact_after_overlay_removal=True,
  note='Both existing64/96-Main variants are supported without changing inputs or assertions.')


if __name__=='__main__':
 print('OPENING_NMI_OBSERVER_SOURCE '+json.dumps(validate(Current.Cadence.Previous.Timing.ROM.read_bytes()),separators=(',',':')),flush=True)
