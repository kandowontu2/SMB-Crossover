"""Controller-only MMC5 music checks. The shared test ROM is restored in finally."""
from pathlib import Path
import json
import compose_parodius_music_1212 as C
import run_parodius_openings_1212 as Open
import run_ff_area_rooms_1212 as Rooms

H,B,one=C.H,Open.B,C.one
OUT=C.ROOT/'build/pa-rooms-1212/receipt.json'
PRG=C.Core.Native.O
PREV=B.O.G.Current.Cadence.Previous


def observer(menu=False):
    s=C.program()['pa']['symbols']
    cfg=dict(entry=s['PcHostDispatch'],endpc=s['JPaCoreReturn'],writer=s['OM23WriteApu'],
             mode=s['JMode'],arg=s['JParam'],menu=menu)
    return r'''
local cfg=@@CFG@@
local function paRead(x)return emu.read(x,emu.memType.nesDebug)end
local function paBank(pc,bank)
 local q=emu.convertAddress(pc)
 return q and q.memType==emu.memType.nesPrgRom and q.address//8192==bank
end
local function paState()
 local a={}
 for at=0x7400,0x7510 do a[#a+1]=string.format('%02x',paRead(at))end
 return table.concat(a)
end
emu.addMemoryCallback(guarded(function()
 if not paBank(cfg.entry,42)then return end
 assert(not pa.current and paBank(cfg.endpc,43),'Overlapping player or lost sample bank')
 local mode=paRead(cfg.mode)
 local q={mode=mode,arg=paRead(cfg.arg),events={},start=emu.getState()['cpu.cycleCount']}
 if mode==9 then
  assert(paRead(0x6f37)==0xf0 and paRead(0x727d)==18,'Playback owner')
  assert(paRead(0x7320)&128==0,'Pending clock consumed')
  assert(paRead(0x777)&1==0,'No source advance in pause')
  pa.ticks=pa.ticks+1
 else assert(mode==8,'Unexpected request mode')end
 pa.current=q;pa.calls[#pa.calls+1]=q;assert(#pa.calls<=5600,'Call budget')
end),emu.callbackType.exec,cfg.entry)
emu.addMemoryCallback(guarded(function()
 if not pa.current or not paBank(cfg.writer,43)then return end
 local s=emu.getState()
 local ev=pa.current.events
 ev[#ev+1]={0x4000+s['cpu.x'],s['cpu.a']}
end),emu.callbackType.exec,cfg.writer)
emu.addMemoryCallback(guarded(function()
 if not pa.current or not paBank(cfg.endpc,43)then return end
 local q=pa.current
 q.cycles=emu.getState()['cpu.cycleCount']-q.start;q.start=nil
 if not cfg.menu or #pa.calls%16==1 or q.mode==8 then q.state=paState()end
 pa.current=nil
end),emu.callbackType.exec,cfg.endpc)
emu.addMemoryCallback(guarded(function(at,value)
 if paBank(at,43)then pa.sample_reads=pa.sample_reads+1 end
end),emu.callbackType.read,0xf140,0xf640)
'''.replace('@@CFG@@',PREV.Timing.value(cfg))


FLOW=r'''
 ready(function()return ticks>=32 end)
 pad=0;frames(2)
 press(16);ready(function()return r(0x777)&1~=0 end)
 local held=pa.ticks;local heldState=paState()
 local heldDac=emu.getState()['apu.dmc.outputLevel']
 frames(20)
 assert(pa.ticks==held and heldState==paState(),'Paused driver must hold all 273 bytes')
 assert(r(0x6f37)==0xf0 and paBank(cfg.endpc,43),'Preserve paused owner')
 assert(r(0x72e5)&16==0 and r(0x72e6)&16==0,'Paused DMC must stop')
 assert(emu.getState()['apu.dmc.outputLevel']==heldDac,'Hold DAC')
 ready(function()return r(0x777)&0x80==0 end)
 press(16);ready(function()return r(0x777)&1==0 end)
 ready(function()return pa.ticks>=held+4 end)
 pa.pause={held=held,frames=20,resumed=pa.ticks,dac=heldDac}
 while true do coroutine.yield()end
'''


def controller(image,row,room):
    text=Open.controller(image,row)
    text=one(text,'local function finish(ok,why)',
             'local pa={ticks=0,calls={},sample_reads=0}\nlocal function finish(ok,why)')
    text=one(text,'audio=audio,phases=phases,','audio=audio,pa=pa,phases=phases,')
    text=one(text,'local function frames(n)',observer()+'\nlocal function frames(n)')
    text=one(text,'local row={events={}}','local row={events={},scene={r(0x753),r(0x754),r(0x746)}}')
    text=one(text,'#audio.frames<=192','#audio.frames<=320')
    if room!=0x25:
        text=one(text,'r(0x754)==5','r(0x754)==%d'%(room&31))
        text=one(text,'Ordinary 1-1 with two lives','Private first area with two lives')
        text=one(text,"for i=0,5 do assert(r(0x10+i)==0,'Enemy entered empty profile')end",
                 "assert(r(0x753)==%d and r(0x746)==%d,'Expected scene')"%(room>>5,3 if room==0x2b else 0))
    else:
        text=one(text,'if ticks>=32 then','if ticks>=32 and pa.pause then')
        text=one(text,' while true do coroutine.yield()end',FLOW)
    PREV.LuaRuntime().compile(text)
    return text


def replay(calls):
    original=PRG.SOURCE.read_bytes()
    assert H(original)==PRG.EXPECTED
    starts=[];writes=states=0;cpu=None
    for i,r in enumerate(calls):
        if r['mode']==8:
            starts.append(r['arg'])
            source=PRG.RomBus(original)
            cpu=PRG.NesMPU(memory=source)
            PRG.call(cpu,0xc542)
            events=list(source.events)
            PRG.call(cpu,0xc58d,r['arg'])
            events.extend(source.events)
        else:
            assert cpu and r['mode']==9
            events=PRG.call(cpu,0x80a2)[0]
        if 'state' in r:
            actual=bytes.fromhex(r['state'])
            expect=C.Core.Qualified.source_projection(source)
            assert actual==expect,(starts,i,[(k,x,y)for k,(x,y)in enumerate(zip(actual,expect))if x!=y][:8])
            states+=1
        assert list(events)==list(map(tuple,r['events'])),(starts,i,events,r['events'])
        writes+=len(events)
    assert writes and starts and states
    return dict(requests=starts,source_calls=len(calls),source_states=states,
                ordered_writes=writes,peak_driver_cycles=max(r['cycles'] for r in calls))


def scene(raw,role):
    room=Rooms.ROOMS[role]
    assert raw.index(Rooms.AREA_TABLE)==Rooms.POINTER
    image=raw[:Rooms.POINTER]+bytes([room])+raw[Rooms.POINTER+1:]
    if room==0x2b:
        assert image.index(bytes.fromhex('00c14c00f44f0d020242434f52c2de005ac24dc7fd'))==21448
        image=image[:21448]+b'\x50'+image[21449:]
    return image,room


def run(raw,out=OUT,roles=(0,1,2,3,4)):
    installed=B.ROM.read_bytes()
    assert H(installed)==C.PARENT
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script} and target.read_bytes()==installed
    previous=script.read_bytes()
    assert previous.startswith(b'-- Shared Mesen queue idle.')
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    roster=PREV.roster(raw)
    q=dict(passed=False,captures=0,ROM_SHA256=H(raw),cases=[],
           scope='Private cold room starts. Sky uses 1-1 entrance/timer bits. Real Start pause and resume on ground. No vine or full level traversal.',
           bindings={Path(k).name:H(Path(k).read_bytes())for k in (__file__,C.__file__,C.Core.__file__,Open.__file__,Rooms.__file__,B.Native.__file__)})
    def save():
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        for role in roles:
            image,room=scene(raw,role)
            target.write_bytes(image)
            for i,name in enumerate(C.NAMES):
                script.write_bytes(controller(image,roster[name],room).encode())
                row=dict(name=name,room=room,area=C.ROLES[role],expected=C.TRACKS[i][role])
                q['cases'].append(row)
                run=row['result']=B.Native.run(script,target,B.SHARED/'capture',H(image),120,long_no_capture=True)
                obs=run.pop('receipt')
                pa=obs['pa']
                row['requests']=[r['arg']for r in pa['calls']if r['mode']==8]
                assert run['passed']and not run['images']and not run['outputs_written'],(name,room,obs.get('reason'),obs.get('terminal'))
                assert obs['measured_Main']==32 and obs['script_RAM_writes']==0
                assert not pa.get('current') and pa['ticks']>=32
                row.update(replay(pa['calls']),sample_reads=pa['sample_reads'],pause=pa.get('pause'),lag=obs['native_lag_NMI'])
                assert row['requests'][-1]==row['expected'] and row['source_calls']==row['source_states']
                frames=obs['audio']['frames']
                assert len(frames)>=32 and all(f['scene']==[room>>5,room&31,3 if room==0x2b else 0]for f in frames[-32:])
                pitch=[[(at,v)for at,v in f['events']if 0x4000<=at<=0x400b and at%4>=2] for f in frames[:32]]
                assert sum(map(len,pitch))
                row['pitch_SHA256']=H(json.dumps(pitch,separators=(',',':')).encode())
                print(name,row['area'],row['requests'],row['lag'],row['source_calls'],row['sample_reads'],flush=True)
                save()
        for name in C.NAMES:assert len({r['pitch_SHA256']for r in q['cases']if r['name']==name})==len(roles)
        q.update(passed=True,source_calls=sum(r['source_calls']for r in q['cases']),ordered_writes=sum(r['ordered_writes']for r in q['cases']))
    except BaseException as e:
        q['failure']=repr(e)[:650]
        raise
    finally:
        script.write_bytes(previous)
        target.write_bytes(installed)
        assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==B.ROM.read_bytes()==installed and B.check(B.ROM)==guard
        save()
    return q


if __name__=='__main__':run(C.compose(C.parent()))
