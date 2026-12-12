"""Root queue. Separate live controller checks from the private 2-2 audio fixture."""
import json
from pathlib import Path
import re

import compose_area_music_1211 as C
import run_sound_menu_current_1130 as Menu
import run_darkwing_music_native_1211 as D

B,once=D.B,D.once
Prev=B.O.G.Current.Cadence.Previous
PIN='4dfcce816bb09de607ccee8a3fcd542b2ed3beffa769978717c1d5ebb1eb57dd'
OUT=C.ROOT/'build/area-music-native-1211/receipt.json'


def underground(image):
    text=Menu.controller(image)
    observer=D.observer(C.DW)
    pc=C.DW.program()['symbols']['JDwCoreReturn']
    observer=once(observer,'local function dwRead(at)',f'DC.return_pc={pc}\nlocal function dwRead(at)')
    observer=once(observer,'if not dw.pending or(not dwBank(DC.return_pc,109)and not dwBank(DC.return_pc,110))then return end',
                  'if not dw.pending or not dwBank(DC.return_pc,51)then return end')
    observer=once(observer,'#dw.calls<=512','#dw.calls<=1400')
    text=once(text,'local function finish(ok,why)',
        'local dw={calls={},pending=nil,irq_calls=0,irq_lines={}}\nlocal function finish(ok,why)')
    text=once(text,'characters=#results,results=results,captures=0,files_written=0',
        'dw=dw,characters=#results,results=results,captures=0,files_written=0')
    text=once(text,'local function wait(n)',observer+'\nlocal function wait(n)')
    text,count=re.subn(r'local heroes=\{.*?\}\n',"local heroes={'DARKWING DUCK'}\n",text,count=1,flags=re.S)
    assert count==1
    text=once(text,' for i,name in ipairs(heroes)do',
        " for i=1,16 do press('down')end\n press('right');press('right')\n for i,name in ipairs(heroes)do")
    at=Menu.E.W.address(Menu.E.W.Symbols.bundle(),'SoundTestIndex')
    text=once(text,"r('SoundTestHero')==i-1 and r('SoundTestKind')==0",
              f"r('SoundTestHero')==16 and r('SoundTestKind')==0 and dwRead({at})==2")
    text=once(text,"active=true;press('a');wait(240)","active=true;press('a');wait(1200)")
    text=once(text,'ticks==nmis and ticks>=270','ticks==nmis and ticks>=1200')
    text=once(text,"if active then nmis=nmis+1;nmiStart=emu.getState()['cpu.cycleCount']end",
              "if active then assert(not nmiStart,'Recursive NMI');nmis=nmis+1;nmiStart=emu.getState()['cpu.cycleCount']end")
    return text.replace('Sustained sound menu all37','Darkwing underground').replace(
        'Controller-only37 overworld Sound Test selections','Darkwing underground Audio Test')


WATER=r'''
local function r(n,i)return emu.read(assert(L[n],n)+(i or 0),emu.memType.nesDebug)end
local buttons,waiting,frame={},0,0
local q={writes=0,tones=0,ticks=0,variant=C.variant}
results[1]=q
local function view()
 return table.concat({frame,r('CrossoverMenuState'),r('CrossoverMenuIndex'),r('OperMode'),r('OperMode_Task'),
  r('GameEngineSubroutine'),r('SelectedCharacter'),r('S2Variant'),r('WorldNumber'),r('LevelNumber'),
  r('AreaType'),r('RgAudioRam',72),r('RgAudioRam',29),r('Player_X_Position'),r('Player_Y_Position'),
  r('PlayerEntranceCtrl'),r('AltEntranceControl'),r('AreaPointer'),r('Player_PageLoc'),r('Player_X_Speed'),
  r('Player_SprAttrib'),r('ChangeAreaTimer'),r('ScreenLeft_X_Pos'),r('ScreenLeft_PageLoc')},',')
end
emu.addEventCallback(guarded(function()emu.setInput(buttons,0)end),emu.eventType.inputPolled)
emu.addMemoryCallback(guarded(function(addr,val)
 if not q.start then return end
 q.writes=q.writes+1
 if addr<0x400c and addr%4>=2 then q.tones=q.tones+1 end
end),emu.callbackType.write,0x4000,0x400f)
emu.addMemoryCallback(guarded(function()
 if q.start and emu.convertAddress(L.S2HostNmiTick).address//8192==74 then q.ticks=q.ticks+1 end
end),emu.callbackType.exec,L.S2HostNmiTick)
local function wait(n)coroutine.yield(n)end
local function press(k)buttons={[k]=true};wait(2);buttons={};wait(8)end
local function ready(f,limit,tag)
 local first=frame
 while not f() and frame-first<limit do
  wait(1)
 end
 assert(f(),tag..' '..view())
end
local task=coroutine.create(function()
 wait(70)
 if C.room~='ground' then
 press('down');press('start')
 assert(r('CrossoverMenuState')==4,'Options')
 press('down');press('down');press('a')
 assert(r('CrossoverMenuState')==6,'Cheats')
 press('down')
 for i=1,5 do press('right')end
 assert(r('CheatStartLevel')==0x25 and r('CheatInvincible')==0,'2-2 only')
 press('b');press('b')
 ready(function()return r('CrossoverMenuState')==0 and r('CrossoverTitleDrawn')==1 and r('DisableScreenFlag')==0 end,180,'title')
 end
 press('start')
 ready(function()return r('CrossoverMenuState')==2 and r('DisableScreenFlag')==0 end,180,'roster')
 for i=1,3 do press('down')end
 assert(r('CrossoverMenuIndex')==24,'SMB2 slot '..view())
 for i=1,C.cycle do press('select')end
 press('start')
 if C.room=='intro' then
  buttons={right=true}
  wait(1800)
  q.scene=view()
  q.entered_water=r('AreaType')==0
  assert(r('WorldNumber')==1 and r('LevelNumber')==1 and r('SelectedCharacter')==25,'2-2 start')
  finish(true,'2-2 entrance observation only')
  return
 end
 local function active()
  return r('WorldNumber')==C.level and r('LevelNumber')==C.level and r('AreaType')==1-C.level
   and r('OperMode')==1 and r('OperMode_Task')==3 and r('GameEngineSubroutine')==8
 end
 ready(active,1800,C.room)
 assert(r('SelectedCharacter')==25 and r('S2Variant')==C.variant,'identity '..view())
 q.start=frame;q.room=C.room;q.theme=r('RgAudioRam',72);q.driver=r('RgAudioRam',29)
 for i=1,180 do
  wait(1)
  assert(active() and r('RgAudioRam',72)==C.theme and r('RgAudioRam',29)==C.theme,'Theme '..view())
 end
 q.frames=frame-q.start
 assert(q.writes>10 and q.tones>10 and q.ticks>=180,'Audio playback '..view())
 finish(true,C.room)
end)
emu.addEventCallback(guarded(function()
 frame=frame+1;assert(frame<3200,'Controller bound '..view())
 if waiting>0 then waiting=waiting-1;return end
 local ok,n=coroutine.resume(task);assert(ok,n);waiting=n or 0
end),emu.eventType.endFrame)
'''


def water(image,row,room):
    bundle=Menu.E.W.Symbols.bundle()
    labels={n:Menu.E.W.address(bundle,n) for n in (
        'CrossoverMenuState','CrossoverMenuIndex','CheatStartLevel','CheatInvincible','CrossoverTitleDrawn',
        'DisableScreenFlag','WorldNumber','LevelNumber','AreaType','SelectedCharacter','S2Variant','RgAudioRam',
        'OperMode','OperMode_Task','GameEngineSubroutine','S2HostNmiTick','Player_X_Position',
        'Player_Y_Position','PlayerEntranceCtrl','AltEntranceControl','AreaPointer','Player_PageLoc','Player_X_Speed',
        'Player_SprAttrib','ChangeAreaTimer','ScreenLeft_X_Pos','ScreenLeft_PageLoc')}
    assert row['slot']==24 and row['raw']==25
    cfg=dict(sha=C.H(image),labels=labels,banks={},variant=row['variants'].get('S2Variant',0),cycle=row['cycle'],
             room=room,level=int(room!='ground'),theme=1 if room=='ground' else 2)
    prefix=re.sub(r"  scope='[^\n]+",f"  scope='SMB2 {room}, no Lua state edits.',",Menu.PREFIX)
    return 'local C='+Prev.Timing.value(cfg)+'\n'+prefix+WATER


def run(mode,out=OUT):
    assert mode in ('candidate','downloads')
    installed=B.ROM.read_bytes()
    raw=C.parent()
    image=C.compose(raw)
    assert C.H(image)==PIN and C.inverse(image)==raw
    assert installed==(image if mode=='downloads' else raw)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script} and target.read_bytes()==installed
    previous=script.read_bytes()
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    bindings={str(Path(p).resolve()):C.H(Path(p).read_bytes()) for p in
              (__file__,C.__file__,D.__file__,Menu.__file__,B.Native.__file__,Menu.BASE)}
    report=dict(passed=False,mode=mode,candidate_SHA256=PIN,parent_SHA256=C.PARENT,
                bindings=bindings,captures=0,cases=[])
    def save():
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(report,separators=(',',':'))+'\n')
    save()
    try:
        roster=Prev.roster(raw)
        tests=[('underground',C.DARKWING,image),('intro',C.S2[0],image)]
        if mode=='candidate':
            # Diagnostic only. Skip the stalled automatic entrance in a private
            # level-selector fixture, leaving all actual room data unchanged.
            levels=bytes.fromhex('0001030400010304000102030001030400010203000102030001030400010203')
            assert image.count(levels)==1
            at=image.index(levels)+5
            fixture=image[:at]+bytes([2])+image[at+1:]
            report['fixture']=dict(offset=at,before=1,after=2,SHA256=C.H(fixture),delivered=False)
            tests.append(('intro',C.S2[0],raw))
            tests.extend(('water_fixture',n,fixture) for n in C.S2)
        tests.extend(('ground',n,image) for n in C.S2)
        for room,name,payload in tests:
            target.write_bytes(payload)
            text=underground(payload) if name==C.DARKWING else water(payload,roster[name],room)
            Prev.LuaRuntime().compile(text)
            script.write_bytes(text.encode())
            result=B.Native.run(script,B.ROM if mode=='downloads' else target,B.SHARED/'capture',C.H(payload),
                                120,long_no_capture=True)
            obs=result.pop('receipt')
            assert result['passed'] and not result['images'] and not result['outputs_written'],(name,obs['reason'],obs['results'])
            assert len(obs['results'])==1
            row=obs['results'][0]
            case=dict(name=name,room=room,result=result,observed=row)
            if name==C.DARKWING:
                calls=obs['dw']['calls']
                assert [r['regs'][0] for r in calls if r['kind']=='init']==[9]
                assert {r['hero'] for r in calls}=={16} and len(calls)>=1200
                case['original_source']=D.source_replay(calls)
            elif room!='intro':
                assert row['theme']==row['driver']==(2 if room=='water_fixture' else 1) and row['frames']>=180
            report['cases'].append(case)
            save()
            print('AREA_PLAYED',name,row,flush=True)
        assert all(C.H(Path(p).read_bytes())==h for p,h in bindings.items())
        if mode=='candidate':
            assert report['cases'][1]['observed']==report['cases'][2]['observed']
        report['natural_2_2']=report['cases'][1]['observed']['entered_water']
        report['passed']=True
    except BaseException as e:
        report['failure']=repr(e)[:1000]
        raise
    finally:
        script.write_bytes(previous)
        target.write_bytes(installed)
        assert B.ROM.read_bytes()==target.read_bytes()==installed and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}
        save()
        print('AREA_NATIVE',report['passed'],C.H(out.read_bytes()),flush=True)
    return report


if __name__=='__main__':
    run('candidate')
