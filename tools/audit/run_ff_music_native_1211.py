"""Root-owned FF original-driver observation, real input, no capture files.

Record ordered source intents and all100 original bytes independently from
the physical mixer writes. Exercise four cold roster starts and the actual
41-row Music Test UI. Private candidates never leave the shared test queue.
"""
import argparse
import json
from pathlib import Path

import compose_ff_joint_host_addon_1211 as C
import run_kirby_smb3_music_native_1211 as Prior
import run_sound_menu_current_1130 as Menu

Base,Core,ROOT=Prior.Base,C.Compact.Core,C.ROOT
OUT=ROOT/'build/ff-music-native-1211/receipt.json'
MENU_OUT=ROOT/'build/ff-music-menu-native-1211/receipt.json'
NAMES=tuple(Core.IDENTITIES)
once=Prior.once


def observer():
    p=C.program();s=p['symbols'];ff=p['core']['symbols']
    from check_shared_empty_sfx_mix_1202 import W
    cfg=dict(bank=C.CORE_BANK,score_bank=C.SCORE_BANK,return_pc=s['JCoreReturn'],
        entries=[dict(pc=ff[label],kind=kind)for label,kind in(('FfNativeInit','init'),('FfPB000','play'))],
        writers=[dict(pc=ff[f'FfWrite{at:04X}'],address=at)for at in Core.program(Core.original()[1])['APU_store_targets']],
        irq=W.address(W.Symbols.bundle(),'IrqScrollSplit'),
        hero=W.address(W.Symbols.bundle(),'SoundTestHero'))
    lua=Base.O.G.Current.Cadence.Previous.Timing.value(cfg)
    return r'''
local FC=@@CONFIG@@
local function ffRead(at)return emu.read(at,emu.memType.nesDebug)end
local function ffBank(pc,bank)
 local q=emu.convertAddress(pc)
 return q and q.memType==emu.memType.nesPrgRom and q.address//8192==bank
end
emu.addMemoryCallback(guarded(function()
 if not ff.pending then return end
 ff.irq_calls=ff.irq_calls+1
 local line=tostring(emu.getState()['ppu.scanline']);ff.irq_lines[line]=(ff.irq_lines[line]or 0)+1
end),emu.callbackType.exec,FC.irq)
for _,entry in ipairs(FC.entries)do
 emu.addMemoryCallback(guarded(function()
  if not ffBank(entry.pc,FC.bank)then return end
  assert(not ff.pending,'No overlapping FF source callbacks')
  assert(ffBank(0xa000,FC.score_bank),'Complete original FF score is mapped')
  local s=emu.getState()
  local q={kind=entry.kind,regs={s['cpu.a'],s['cpu.x'],s['cpu.y'],s['cpu.ps']},
   owner=ffRead(0x6f37),family=ffRead(0x727d),hero=ffRead(FC.hero),events={},begin=s['cpu.cycleCount']}
  ff.calls[#ff.calls+1]=q;ff.pending=q
  assert(#ff.calls<=1600,'Bounded FF callback record count')
 end),emu.callbackType.exec,entry.pc)
end
for _,writer in ipairs(FC.writers)do
 emu.addMemoryCallback(guarded(function()
  if not ff.pending or not ffBank(writer.pc,FC.bank)then return end
  ff.pending.events[#ff.pending.events+1]={writer.address,emu.getState()['cpu.a']}
 end),emu.callbackType.exec,writer.pc)
end
emu.addMemoryCallback(guarded(function()
 if not ff.pending or(not ffBank(FC.return_pc,109)and not ffBank(FC.return_pc,110))then return end
 local q=ff.pending;local s=emu.getState()
 q.final={s['cpu.a'],s['cpu.x'],s['cpu.y'],s['cpu.ps']};q.state={}
 for at=0x7400,0x7463 do q.state[#q.state+1]=ffRead(at)end
 q.cycles=s['cpu.cycleCount']-q.begin;q.begin=nil;ff.pending=nil
end),emu.callbackType.exec,FC.return_pc)
'''.replace('@@CONFIG@@',lua)


def controller(image,row):
    text=Base.controller(image,row,C.H(image))
    text=once(text,'if bank~=43 and bank~=119 and bank~=120 and bank~=125 and bank~=127 then return end',
        'if bank~=43 and bank~=109 and bank~=110 and bank~=119 and bank~=120 and bank~=125 and bank~=127 then return end')
    text=once(text,'local function finish(ok,why)',
        'local ff={calls={},pending=nil,irq_calls=0,irq_lines={}}\nlocal function finish(ok,why)')
    text=once(text,'audio=audio,phases=phases,','audio=audio,ff=ff,phases=phases,')
    text=once(text,'local function frames(n)',observer()+'\nlocal function frames(n)')
    Base.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def menu_controller(image):
    text=Menu.controller(image)
    text=once(text,"'PENTAROU','LEONARDO','RAPHAEL','MICHELANGELO','DONATELLO'}",
        "'PENTAROU','LEONARDO','RAPHAEL','MICHELANGELO','DONATELLO','FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF'}")
    text=once(text,'local function finish(ok,why)',
        'local ff={calls={},pending=nil,irq_calls=0,irq_lines={}}\nlocal function finish(ok,why)')
    text=once(text,'characters=#results,results=results,captures=0,files_written=0',
        'ff=ff,characters=#results,results=results,captures=0,files_written=0')
    text=once(text,'local function wait(n)',observer()+'\nlocal function wait(n)')
    text=text.replace('Controller-only37 overworld','Controller-only41 overworld').replace('Sustained sound menu all37','Sustained sound menu all41')
    Base.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def array(value):return []if value=={}else value


def source_replay(calls):
    _,bank=Core.original();m=None;count=writes=0
    for row in calls:
        assert(row['owner'],row['family'])==(0xf4,22)
        actual=[tuple(v)for v in array(row['events'])]
        if row['kind']=='init':
            m=Core.Memory(bank);m[0x4b]=row['regs'][0];expected=[]
        else:
            assert row['kind']=='play'and m is not None
            a,x,y,flags=row['regs'];assert(x,y)==(0,0)
            c,_,_=Core.call(m,Core.START,p=flags,a=a,x=x,y=y);expected=m.events
            final=row['final'];assert(final[0],final[1],final[2],final[3]&0xcf)==(c.a,c.x,c.y,c.p&0xcf)
        assert actual==expected,('Native ordered original FF intents',count,actual,expected)
        assert bytes(row['state'])==Core.projected(m,False),('Native all100 FF source bytes',count)
        count+=1;writes+=len(actual)
    assert count and writes
    return dict(passed=True,original_calls=count,ordered_APU_intents=writes,all100_original_source_bytes=True,
        physical_play_AXYP_exact=True,original_driver_replayed=True)


def run(mode,names,menu=False):
    installed=Base.ROM.read_bytes();source=Path(C.__file__).read_bytes()
    raw,image=(installed,C.compose(installed))if mode=='candidate'else(C.inverse(installed),installed)
    assert C.H(raw)==C.PARENT and C.compose(raw)==image
    target,script=Base.SHARED/'candidate.nes',Base.SHARED/'controller.lua'
    assert set(Base.SHARED.iterdir())=={target,script}and target.read_bytes()==installed
    previous=script.read_bytes();guard=Base.check(Base.ROM);assert not guard['matching_patch_files']
    roster=Base.O.G.Current.Cadence.Previous.roster(raw);out=MENU_OUT if menu else OUT
    q=dict(passed=False,mode=mode,parent_SHA256=C.H(raw),candidate_SHA256=C.H(image),cases=[],
        adapter_SHA256=C.H(Path(__file__).read_bytes()),composer_SHA256=C.H(source),captures=0,no_releases=True,
        scope='Four real controller cold starts or41-row real MusicTest sustained playback. No full-stage or all-powerup claim.')
    def save():out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        target.write_bytes(image)
        for name in('AUDIO TEST',)if menu else names:
            script.write_bytes((menu_controller(image)if menu else controller(image,roster[name])).encode())
            result=Base.Native.run(script,Base.ROM if mode=='downloads'else target,Base.SHARED/'capture',C.H(image),300 if menu else 120,long_no_capture=True)
            entry=dict(name=name,result=result);q['cases'].append(entry);save()
            assert result['passed']and not result['images']and not result['outputs_written']
            observed=result['receipt'];calls=observed['ff']['calls']
            if menu:
                assert observed['characters']==41
                # The source bridge temporarily impersonates the roster raw
                # identity, while the actual UI selection stays37..40.
                for hero in range(37,41):
                    cohort=[v for v in calls if v['hero']==hero]
                    assert len(cohort)>=270 and sum(v['kind']=='init'for v in cohort)<=2,('Sustained FF row',hero,len(cohort))
                assert {v['hero']for v in calls}==set(range(37,41))
            else:
                assert 1<=sum(v['kind']=='init'for v in calls)<=3
            entry['original_source']=source_replay(calls);save()
            print('FF_NATIVE '+json.dumps(dict(name=name,mode=mode,**entry['original_source'],lag=observed.get('native_lag_NMI')),separators=(',',':')),flush=True)
        assert Path(C.__file__).read_bytes()==source,'Source advanced during native verification'
        q['passed']=True
    except BaseException as error:q['failure']=repr(error);raise
    finally:
        script.write_bytes(previous);target.write_bytes(installed);save()
        assert Base.ROM.read_bytes()==target.read_bytes()==installed and Base.check(Base.ROM)==guard
        assert set(Base.SHARED.iterdir())=={target,script}


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=('candidate','downloads'),default='candidate')
    ap.add_argument('--menu',action='store_true');ap.add_argument('--names',nargs='+',choices=NAMES,default=list(NAMES))
    args=ap.parse_args();run(args.mode,args.names,args.menu)
