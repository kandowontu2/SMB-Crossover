"""Play the seven full intro + loop lengths in Audio Test, with DMC bounds."""
from pathlib import Path
import json
import run_parodius_playlist_1212 as Short

B,C,H,one=Short.B,Short.C,Short.H,Short.one
OUT=C.ROOT/'build/pa-loops-1212/receipt.json'


def controller(raw,counts):
    text=Short.controller(raw)
    head=text.index('local cfg=')
    end=text.index('local function wait(n)',head)
    # Keep results constant-size. Only counters and the peak cycle cost leave Lua.
    text=text[:head]+r'''
local function paRead(x)return emu.read(x,emu.memType.nesDebug)end
local function paBank(pc,bank)
 local q=emu.convertAddress(pc)
 return q and q.memType==emu.memType.nesPrgRom and q.address//8192==bank
end
local counts=@@LENGTHS@@
local nCalls,req,reads,swaps=0,0,0,0
emu.addMemoryCallback(guarded(function()
 if not paBank(0xf6b5,43)then return end
 local mode=paRead(0x7380)
 if mode==8 then req=paRead(0x731f)else assert(mode==9,'Unknown call mode')end
 nCalls=nCalls+1
end),emu.callbackType.exec,0xf6b5)
emu.addMemoryCallback(guarded(function(_,v)
 if v~=0xab then return end
 local s=emu.getState()
 assert(s['apu.dmc.bytesRemaining']==0 and s['apu.dmc.disableDelay']==0 and
        s['apu.dmc.transferStartDelay']==0,'Retire DMC before E43')
 swaps=swaps+1
end),emu.callbackType.write,0x5117)
emu.addMemoryCallback(guarded(function(a,v)
 if paBank(a,43)then reads=reads+1 end
end),emu.callbackType.read,0xf140,0xf640)
'''.replace('@@LENGTHS@@',Short.Rooms.PREV.Timing.value(counts))+text[end:]
    text=one(text,'for cue=0,4 do','for cue=0,(hero==30 and 4 or 0)do')
    text=one(text,'local start=#pa.calls','local start=nCalls;local oldReads=reads')
    text=one(text,"active=true;press('a');wait(240)","active=true;press('a');wait(counts[#results+1])")
    text=one(text,'local last=#pa.calls','local last=nCalls')
    text=one(text,'results[#results].index=cue;results[#results].hero=hero',
        'results[#results].request=req;results[#results].reads=reads-oldReads;results[#results].swaps=swaps')
    text=one(text,"if cue<4 then press('right')","if hero==30 and cue<4 then press('right')")
    text=one(text,'frame<16000','frame<30000')
    text=text.replace('Controller-only 15 Parodius area','Controller-only 7 full Parodius').replace(
        'Three ships with five area themes each','Complete intro and loop timing')
    Short.Rooms.PREV.LuaRuntime().compile(text)
    return text


def main():
    raw=C.parent()
    image=C.compose(raw)
    requests=(*C.TRACKS[0],C.TRACKS[1][0],C.TRACKS[2][0])
    tracks=C.Core.authority()['tracks']
    counts=[tracks[str(k)]['frames']for k in requests]
    assert sum(counts)<26000
    script,target=B.SHARED/'controller.lua',B.SHARED/'candidate.nes'
    prev=script.read_bytes()
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']and prev.startswith(b'-- Shared Mesen queue idle.')
    assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==B.ROM.read_bytes()==raw
    q=dict(passed=False,ROM_SHA256=H(image),captures=0,minimum_calls=counts,scope='Full intro and one loop in the actual Audio Test for each admitted score. Timing and sample-bank changes, no waveform capture.',
           bindings={Path(k).name:H(Path(k).read_bytes())for k in (__file__,C.__file__,Short.__file__,Short.Rooms.__file__)})
    try:
        target.write_bytes(image)
        script.write_bytes(controller(image,counts).encode())
        run=q['result']=B.Native.run(script,target,B.SHARED/'capture',H(image),360,long_no_capture=True)
        obs=run.pop('receipt')
        q['rows']=obs['results']
        assert run['passed']and not run['images']and not run['outputs_written'],(obs.get('reason'),len(obs['results']))
        assert len(q['rows'])==7
        for i,(r,req,n)in enumerate(zip(q['rows'],requests,counts)):
            assert r['request']==req and r['last']-r['first']>=n
            assert r['ticks']==r['nmis'] and r['max_NMI_cycles']<29780 and r['swaps']==i+1
            assert r['reads'] and r['static_frames']==30
            print(req,r['ticks'],r['reads'],r['max_NMI_cycles'],flush=True)
        q.update(passed=True,max_NMI_cycles=max(r['max_NMI_cycles']for r in q['rows']),
                 total_ticks=sum(r['ticks']for r in q['rows']))
    except BaseException as e:
        q['failure']=repr(e)[:460]
        raise
    finally:
        script.write_bytes(prev)
        target.write_bytes(raw)
        assert target.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
