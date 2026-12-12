"""Real Darkwing music calls and41-row UI; root owns the one Mesen queue."""
import argparse
import importlib
import json
from pathlib import Path
from unittest.mock import patch

import relocate_darkwing_original_music_1211 as D
import run_darkwing_music_baselines_native_1211 as Baseline
import run_ff_music_native_1211 as FfObserver
import compose_ff_joint_host_addon_v2_1211 as Ff

B,ROOT=Baseline.Base,D.ROOT
OUT=ROOT/'build/darkwing-music-native-1211/receipt.json'
MENU_OUT=ROOT/'build/darkwing-music-menu-native-1211/receipt.json'
once=Baseline.once


def observer(C):
    p=C.program();dw=p['dw'];s=p['symbols']
    from check_shared_empty_sfx_mix_1202 import W
    bundle=W.Symbols.bundle()
    cfg=dict(bank=51,return_pc=s['JCoreReturn'],hero=W.address(bundle,'SoundTestHero'),
        mode=W.address(bundle,'OperMode'),task=W.address(bundle,'OperMode_Task'),irq=W.address(bundle,'IrqScrollSplit'),
        entries=[dict(pc=dw['APIs'][n],kind=n.lower())for n in('Init','Play')],
        writers=[dict(pc=dw['symbols'][f'DwWrite{pc:04X}'],address=at,mode=mode)for pc,at,mode in dw['APU_writers']],
        mappers=[dict(pc=dw['symbols'][f'DwMapper{pc:04X}'],address=at)for pc,at in dw['mapper_writers']])
    return r'''
local DC=@@CONFIG@@
local function dwRead(at)return emu.read(at,emu.memType.nesDebug)end
local function dwBank(pc,bank)
 local q=emu.convertAddress(pc)
 return q and q.memType==emu.memType.nesPrgRom and q.address//8192==bank
end
emu.addMemoryCallback(guarded(function()
 if dwRead(DC.mode)~=1 or dwRead(DC.task)~=3 or dwRead(0x6f37)~=0xf5 then return end
 dw.irq_calls=dw.irq_calls+1
 local line=tostring(emu.getState()['ppu.scanline']);dw.irq_lines[line]=(dw.irq_lines[line]or 0)+1
end),emu.callbackType.exec,DC.irq)
for _,entry in ipairs(DC.entries)do
 emu.addMemoryCallback(guarded(function()
  if not dwBank(entry.pc,51)then return end
  assert(not dw.pending,'No overlapping Darkwing calls')
  local s=emu.getState()
  local q={kind=entry.kind,regs={s['cpu.a'],s['cpu.x'],s['cpu.y'],s['cpu.ps']},
   owner=dwRead(0x6f37),family=dwRead(0x727d),hero=dwRead(DC.hero),events={},mapper={},begin=s['cpu.cycleCount']}
  dw.calls[#dw.calls+1]=q;dw.pending=q;assert(#dw.calls<=512,'Bounded Darkwing calls')
 end),emu.callbackType.exec,entry.pc)
end
for _,writer in ipairs(DC.writers)do
 emu.addMemoryCallback(guarded(function()
  if not dw.pending or not dwBank(writer.pc,51)then return end
  local s=emu.getState();local offset=writer.mode=='abx'and s['cpu.x']or writer.mode=='aby'and s['cpu.y']or 0
  assert(writer.address+offset<=0x4015,'Original Darkwing APU address domain')
  dw.pending.events[#dw.pending.events+1]={writer.address+offset,s['cpu.a']}
 end),emu.callbackType.exec,writer.pc)
end
for _,writer in ipairs(DC.mappers)do
 emu.addMemoryCallback(guarded(function()
  if not dw.pending or not dwBank(writer.pc,51)then return end
  dw.pending.mapper[#dw.pending.mapper+1]={writer.address,emu.getState()['cpu.a']}
 end),emu.callbackType.exec,writer.pc)
end
emu.addMemoryCallback(guarded(function()
 if not dw.pending or(not dwBank(DC.return_pc,109)and not dwBank(DC.return_pc,110))then return end
 local q=dw.pending;local s=emu.getState()
 q.final={s['cpu.a'],s['cpu.x'],s['cpu.y'],s['cpu.ps']};q.state={}
 for at=0x7400,0x749f do q.state[#q.state+1]=dwRead(at)end
 q.cycles=s['cpu.cycleCount']-q.begin;q.begin=nil;dw.pending=nil
end),emu.callbackType.exec,DC.return_pc)
'''.replace('@@CONFIG@@',B.O.G.Current.Cadence.Previous.Timing.value(cfg))


def controller(image,row,C):
    text=Baseline.controller(image,row)
    text=once(text,'local function finish(ok,why)',
        'local dw={calls={},pending=nil,irq_calls=0,irq_lines={}}\nlocal function finish(ok,why)')
    text=once(text,'audio=audio,phases=phases,','audio=audio,dw=dw,phases=phases,')
    text=once(text,'local function frames(n)',observer(C)+'\nlocal function frames(n)')
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text);return text


def menu_controller(image,C):
    # The FF observer uses the frozen47 core and the unchanged common E
    # return. Both source families are independently checked in one UI run.
    with patch.object(FfObserver,'C',Ff):text=FfObserver.menu_controller(image)
    text=once(text,'local function finish(ok,why)',
        'local dw={calls={},pending=nil,irq_calls=0,irq_lines={}}\nlocal function finish(ok,why)')
    text=once(text,'ff=ff,characters=#results,','ff=ff,dw=dw,characters=#results,')
    text=once(text,'local function wait(n)',observer(C)+'\nlocal function wait(n)')
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text);return text


def array(v):return []if v=={}else v


def original_call(m,entry,regs):
    c=D.NesMPU(memory=m,pc=entry);c.a,c.x,c.y,c.p=regs;c.sp=0xfd
    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e);m.events=[];m.mapper=[]
    for _ in range(100000):
        if c.pc==0x7f00:break
        m.current_pc=c.pc;assert D.MPU.disassemble[m[c.pc]][0]not in('BRK','???')
        c.step()
    else:raise AssertionError('Original Darkwing call bound')
    assert c.sp==255;return c


def source_replay(calls):
    _,_,data,_=D.original();m=None;stores=mappers=0
    for i,row in enumerate(calls):
        assert(row['owner'],row['family'])==(0xf5,12)
        if row['kind']=='init':m=D.Memory(data)
        else:assert row['kind']=='play'and m is not None
        c=original_call(m,0x8003 if row['kind']=='init'else 0x8000,row['regs'])
        assert array(row['events'])==[list(v)for v in m.events],('Original Darkwing intents',i)
        assert array(row['mapper'])==[list(v)for v in m.mapper],('Original logical mapper intents',i)
        assert bytes(row['state'])==D.projection(m),('Original160 source bytes',i,row['kind'])
        a,x,y,p=row['final'];assert(a,x,y,p&0xcf)==(c.a,c.x,c.y,c.p&0xcf),('Original physical AXYP',i)
        stores+=len(m.events);mappers+=len(m.mapper)
    assert calls and stores
    return dict(passed=True,original_calls=len(calls),ordered_APU_intents=stores,logical_MMC3_intents=mappers,
        all160_original_bytes_and_physical_AXYP=True,original_NSF_executed_independently=True)


def run(mode,menu=False):
    C=importlib.import_module('compose_darkwing_joint_host_1211')
    installed=B.ROM.read_bytes();source=Path(C.__file__).read_bytes()
    raw,image=(installed,C.compose(installed))if mode=='candidate'else(C.inverse(installed),installed)
    assert C.H(raw)==C.PARENT and C.compose(raw)==image
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==installed
    original=script.read_bytes();guard=B.check(B.ROM);assert not guard['matching_patch_files']
    roster=B.O.G.Current.Cadence.Previous.roster(raw);out=MENU_OUT if menu else OUT
    q=dict(passed=False,mode=mode,parent_SHA256=C.H(raw),candidate_SHA256=C.H(image),cases=[],captures=0,
        adapter_SHA256=C.H(Path(__file__).read_bytes()),composer_SHA256=C.H(source),
        scope='Actual cold Darkwing start or41-row sustained MusicTest. Original music state/intents are independent of physical mixed APU. No full-stage claim.')
    def save():out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        target.write_bytes(image)
        script.write_bytes((menu_controller(image,C)if menu else controller(image,roster['DARKWING DUCK'],C)).encode())
        result=B.Native.run(script,B.ROM if mode=='downloads'else target,B.SHARED/'capture',C.H(image),300 if menu else 120,long_no_capture=True)
        case=dict(name='AUDIO TEST'if menu else'DARKWING DUCK',result=result);q['cases'].append(case);save()
        assert result['passed']and not result['images']and not result['outputs_written']
        observed=result['receipt'];calls=observed['dw']['calls']
        if menu:
            assert observed['characters']==41 and {v['hero']for v in calls}=={16}
            assert len(calls)>=270 and sum(v['kind']=='init'for v in calls)<=2
            case['retained_FF_source']=FfObserver.source_replay(observed['ff']['calls'])
        else:
            assert observed['script_RAM_writes']==0 and observed['measured_Main']==64
            assert 1<=sum(v['kind']=='init'for v in calls)<=3
            assert observed['dw']['irq_calls']>0 and set(observed['dw']['irq_lines'])=={'31'}
        case['original_source']=source_replay(calls);save()
        assert Path(C.__file__).read_bytes()==source
        q['passed']=True
        print('DARKWING_NATIVE '+json.dumps(dict(mode=mode,menu=menu,**case['original_source'],lag=observed.get('native_lag_NMI')),separators=(',',':')),flush=True)
    except BaseException as error:q['failure']=repr(error);raise
    finally:
        script.write_bytes(original);target.write_bytes(installed);save()
        assert B.ROM.read_bytes()==target.read_bytes()==installed and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=('candidate','downloads'),default='candidate');ap.add_argument('--menu',action='store_true')
    a=ap.parse_args();run(a.mode,a.menu)
