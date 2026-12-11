"""Native Chip/Dale original-driver calls, controller only, no captures.

Every reached original call is replayed independently against the source NSF,
including all ordered APU writes and numeric musical state. One aggregate,
one root-owned Mesen queue; no implicit nightly installation.
"""
import argparse
import json
from pathlib import Path

import compose_shared_chip_host_1211 as C
import run_music_current_native_1204 as Base

ROOT = C.ROOT
OUT = ROOT/'build/chip-music-native-1211/receipt.json'
EXTRA = r'''
local function chipPhysical(pc)
 local a=emu.convertAddress(pc)
 return a and a.memType==emu.memType.nesPrgRom and a.address==101*8192+(pc&8191)
end
emu.addMemoryCallback(guarded(function()
 if chipPhysical(@@ACQUIRE@@)then chip.resets=chip.resets+1 end
end),emu.callbackType.exec,@@ACQUIRE@@)
local function chipEntry(kind)
 return guarded(function()
  local pc=kind=='init' and @@INIT@@ or @@PLAY@@
  if not chipPhysical(pc)then return end
  assert(not chip.pending,'No overlapping original Chip calls')
  local s=emu.getState()
  local row={kind=kind,resets=chip.resets,regs={s['cpu.a'],s['cpu.x'],s['cpu.y'],s['cpu.ps']},events={}}
  chip.calls[#chip.calls+1]=row;chip.pending=row
  assert(#chip.calls<=256,'Bounded original Chip native calls')
 end)
end
emu.addMemoryCallback(chipEntry('init'),emu.callbackType.exec,@@INIT@@)
emu.addMemoryCallback(chipEntry('play'),emu.callbackType.exec,@@PLAY@@)
local function chipStore(pc,address,indexed)
 emu.addMemoryCallback(guarded(function()
  if not chipPhysical(pc)or not chip.pending then return end
  local s=emu.getState()
  chip.pending.events[#chip.pending.events+1]={address+(indexed and s['cpu.y'] or 0),s['cpu.a']}
 end),emu.callbackType.exec,pc)
end
chipStore(@@STATUS@@,0x4015,false)
chipStore(@@STORE00Y@@,0x4000,true)
chipStore(@@STORE01@@,0x4001,false)
chipStore(@@STORE05@@,0x4005,false)
emu.addMemoryCallback(guarded(function()
 if not chipPhysical(@@RELEASE@@)then return end
 assert(chip.pending,'Original call returns before borrowed ZP release')
 local numeric={}
 for i=0,127 do numeric[#numeric+1]=r(0x7400+i)end
 for i=0,24 do numeric[#numeric+1]=r(0x7480+i)end
 chip.pending.numeric=numeric;chip.pending=nil
end),emu.callbackType.exec,@@RELEASE@@)
'''


def controller(raw, row, image):
    text = Base.controller(raw,row,C.H(image))
    p = C.program()
    fields = {name:p['host']['symbols'][symbol] for name,symbol in (
        ('ACQUIRE','Ch24Acquire'),('RELEASE','Ch24Release'),('STATUS','Ch24Status'),
        ('STORE00Y','Ch24Store00Y'),('STORE01','Ch24Store01'),('STORE05','Ch24Store05'))}
    fields.update(INIT=p['core']['symbols']['Ch23PAF99'],PLAY=p['core']['symbols']['Ch23P8000'])
    extra = EXTRA
    for name, value in fields.items():
        extra = extra.replace('@@'+name+'@@',hex(value))
    assert '@@' not in extra
    for old, new in (
        ('local function finish(ok,why)','local chip={calls={},pending=nil,resets=0}\nlocal function finish(ok,why)'),
        ('audio=audio,phases=phases,terminal=state(),','chip=chip,audio=audio,phases=phases,terminal=state(),'),
        ('local function frames(n)',extra+'\nlocal function frames(n)'),
    ):
        assert text.count(old)==1
        text=text.replace(old,new,1)
    Base.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def original(calls):
    plan=json.loads((ROOT/'reference/new-roster-audio/playlist-plan.json').read_bytes())['chip']
    source=(ROOT/plan['source']).read_bytes()
    core=C.Old.Chip.Core
    assert C.H(source)==core.SOURCE_SHA
    last_reset=None;count=writes=0
    for row in calls:
        if row['resets']!=last_reset:
            assert row['kind']=='init'
            bus=core.OriginalBus(source,0x8000)
            cpu=core.NesMPU(memory=bus)
            last_reset=row['resets']
        a,x,y,p=row['regs']
        expected,_=core.call(cpu,0xaf99 if row['kind']=='init' else 0x8000,a=a,x=x,y=y,p=p)
        actual=[] if row['events']=={} else row['events']
        assert actual==[list(q)for q in expected['events']],('Native original ordered APU',count)
        assert row['numeric']==list(bus[0x700:0x780])+list(bus[0xc0:0xd9]),('Native original numeric state',count)
        count+=1;writes+=len(actual)
    assert count>=32 and writes>0
    return dict(passed=True,original_calls=count,ordered_APU_writes=writes,
                complete_numeric_state_exact=True)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--mode',choices=('candidate','downloads'),default='candidate')
    ap.add_argument('--names',nargs='+',choices=('CHIP','DALE'),default=['CHIP','DALE'])
    args=ap.parse_args()
    installed=Base.ROM.read_bytes()
    if args.mode=='candidate':
        assert C.H(installed)==C.PARENT
        raw,image=installed,C.compose(installed)
    else:
        image=installed;raw=C.inverse(image)
        assert C.compose(raw)==image
    target,script=Base.SHARED/'candidate.nes',Base.SHARED/'controller.lua'
    assert set(Base.SHARED.iterdir())=={target,script} and target.read_bytes()==installed
    old_script=script.read_bytes();guard=Base.check(Base.ROM)
    assert not guard['matching_patch_files']
    roster=Base.O.G.Current.Cadence.Previous.roster(raw)
    result=dict(passed=False,mode=args.mode,parent_SHA256=C.PARENT,candidate_SHA256=C.H(image),
        cases=[],captures=0,native_Mesen=True,source_SHA256=C.H(Path(__file__).read_bytes()),
        composer_SHA256=C.H(Path(C.__file__).read_bytes()),no_releases=True)
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(result,separators=(',',':'))+'\n')
    save()
    try:
        target.write_bytes(image)
        for name in args.names:
            script.write_bytes(controller(raw,roster[name],image).encode())
            path=Base.ROM if args.mode=='downloads' else target
            observed=Base.Native.run(script,path,Base.SHARED/'capture',C.H(image),120,long_no_capture=True)
            result['cases'].append(dict(name=name,result=observed));save()
            assert observed['passed'] and not observed['images'] and not observed['outputs_written']
            proof=original(observed['receipt']['chip']['calls'])
            result['cases'][-1]['original_source']=proof;save()
            print('CHIP_NATIVE '+json.dumps(dict(name=name,mode=args.mode,**proof,
                lag=observed['receipt']['native_lag_NMI']),separators=(',',':')),flush=True)
        result['passed']=True
    except BaseException as error:
        result['failure']=repr(error)
        raise
    finally:
        script.write_bytes(old_script);target.write_bytes(installed);save()
        assert Base.ROM.read_bytes()==target.read_bytes()==installed
        assert Base.check(Base.ROM)==guard and set(Base.SHARED.iterdir())=={target,script}
        print('CHIP_NATIVE_RECEIPT '+C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
