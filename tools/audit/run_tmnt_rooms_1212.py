"""Hardware-register and driver-state checks using only controller input in Mesen."""
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
import json

import compose_tmnt_joint_1212 as C
import run_parodius_rooms_1212 as Rooms
import run_tmnt_openings_1212 as Opening

OUT=C.ROOT/'build/tmnt-rooms-1212/receipt.json'
B,H,PREV,one,T=Rooms.B,C.H,Rooms.PREV,Rooms.one,C.Packed.M.T
NAMES=C.TURTLES
ROLES=C.Host.ROLES
TRACKS=(tuple(x-1 for x in C.Host.TRACKS),)*4


def observer(menu=False):
    p=C.program()
    s=p['symbols']
    fields=p['player']['fields']
    cfg=dict(init=s['TnNativeInit'],play=s['TnNativePlay'],finish=s['TnHostReturn'],
             apu=fields['GuestNativeApu'],enable=fields['GuestNativeEnable'],
             combined=fields['GuestCombinedEnable'],menu=menu)
    return r'''
local cfg=@@CFG@@
local function paRead(x)return emu.read(x,emu.memType.nesDebug)end
local function paBank(pc,bank)
 local q=emu.convertAddress(pc)
 return q and q.memType==emu.memType.nesPrgRom and q.address//8192==bank
end
local function paState()
 local a={}
 for at=0x7400,0x74bb do a[#a+1]=string.format('%02x',paRead(at))end
 return table.concat(a)
end
local function tnBegin(at)
 if not paBank(at,50)then return end
 assert(not pa.current and paBank(0xe000,110),'Reentry or sample mapping')
 local mode=at==cfg.init and 8 or 9
 local s=emu.getState()
 if mode==9 then
  assert(paRead(0x6f37)==0xf8 and paRead(0x727d)==19,'TMNT owner')
  if not cfg.menu then assert(paRead(0x777)&1==0,'Advancing in pause')end
  pa.ticks=pa.ticks+1
 end
 local q={mode=mode,arg=s['cpu.a'],events={},start=s['cpu.cycleCount']}
 pa.current=q;pa.calls[#pa.calls+1]=q
 assert(#pa.calls<=6000,'TMNT call bound')
end
emu.addMemoryCallback(guarded(tnBegin),emu.callbackType.exec,cfg.init)
emu.addMemoryCallback(guarded(tnBegin),emu.callbackType.exec,cfg.play)
emu.addMemoryCallback(guarded(function()
 if not pa.current or not paBank(cfg.finish,50)then return end
 local q=pa.current
 q.cycles=emu.getState()['cpu.cycleCount']-q.start;q.start=nil
 if not cfg.menu or #pa.calls%16==1 or q.mode==8 then q.state=paState()end
 assert(paBank(0x8000,126) and paBank(0xa000,107),'Unexpected player return mapping')
 pa.current=nil
end),emu.callbackType.exec,cfg.finish)
local function tnWrite(at,v)
 if not pa.current then return end
 local e=pa.current.events
 if at==cfg.enable then at=0x4015
 elseif at>=cfg.apu and at<cfg.apu+16 then at=0x4000+at-cfg.apu
 elseif at==0x4012 then v=(v-0xf2)&255 end
 e[#e+1]={at,v}
end
emu.addMemoryCallback(guarded(tnWrite),emu.callbackType.write,cfg.apu,cfg.apu+15)
emu.addMemoryCallback(guarded(tnWrite),emu.callbackType.write,cfg.enable)
emu.addMemoryCallback(guarded(tnWrite),emu.callbackType.write,0x4010,0x4013)
emu.addMemoryCallback(guarded(function(at,value)
 if paBank(at,110)then pa.sample_reads=pa.sample_reads+1 end
end),emu.callbackType.read,0xfcc0,0xfd40)
'''.replace('@@CFG@@',PREV.Timing.value(cfg))


def replay(calls):
    data=T.original()[2]
    starts=[];writes=states=0
    source=None
    for i,r in enumerate(calls):
        if r['mode']==8:
            starts.append(r['arg'])
            source=T.Memory(data)
            T.call(source,0xc000,r['arg'])
        else:
            assert source and r['mode']==9 and r['arg']==0
            T.call(source,0x8644)
        if 'state'in r:
            actual=bytes.fromhex(r['state'])
            expected=T.projected(source)
            assert actual==expected,(starts,i,[(k,x,y)for k,(x,y)in enumerate(zip(actual,expected))if x!=y][:10])
            states+=1
        assert source.events==list(map(tuple,r['events'])),(starts,i,source.events,r['events'])
        writes+=len(source.events)
    assert writes and starts and states
    return dict(requests=starts,source_calls=len(calls),source_states=states,
                ordered_writes=writes,peak_driver_cycles=max(r['cycles']for r in calls))


def run(image,out=OUT,roles=(0,1,2,3,4)):
    assert H(image)==Opening.PIN
    flow=Rooms.FLOW.replace('273 bytes','188 bytes').replace('==0xf0 and paBank(cfg.endpc,43)',
        '==0xf8 and paBank(0xe000,110)').replace('r(0x72e5)','r(cfg.enable)').replace('r(0x72e6)','r(cfg.combined)')
    with ExitStack()as stack:
        stack.enter_context(patch.multiple(Rooms,observer=observer,replay=replay,FLOW=flow))
        stack.enter_context(patch.multiple(Rooms.C,PARENT=C.PARENT,ROLES=ROLES,TRACKS=TRACKS,NAMES=NAMES))
        # The stock 32-update recorder uses its first three names.
        stack.enter_context(patch.object(Rooms.Open,'NAMES',NAMES))
        original=Rooms.Open.controller
        def opening(img,row):
            with patch.object(Rooms.Open,'NAMES',(row['name'],)):
                return original(img,row)
        stack.enter_context(patch.object(Rooms.Open,'controller',opening))
        q=Rooms.run(image,out,roles)
    q['bindings']={Path(k).name:H(Path(k).read_bytes())for k in (__file__,C.__file__,Rooms.__file__,Rooms.Open.__file__,B.Native.__file__,T.__file__)}
    q['area_track_numbers']=C.Host.TRACKS[:5]
    q['requests_are_zero_based']=True
    out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    return q


if __name__=='__main__':run(C.compose(C.parent()))
