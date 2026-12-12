"""Controller-only room starts with exact driver-write and channel comparison."""
from unittest.mock import patch
import run_parodius_rooms_1212 as Rooms
import compose_pit_area_1212 as C
import check_pit_core_1212 as Check

S,B,H,one=C.Core.S,Rooms.B,C.H,C.one
OUT=C.ROOT/'build/pit-rooms-1212/receipt.json'
BASE=Rooms.controller


def observer(menu=False):
    s=C.program()['symbols']
    cfg=dict(cold=s['PiCold'],tick=s['PiTick'],endpc=s['JPiReturn'],writer=s['PiWrite'],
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
 for at=0x7400,0x7460 do a[#a+1]=string.format('%02x',paRead(at))end
 return table.concat(a)
end
local function observePit(pc)
 if not paBank(pc,46)then return end
 assert(not pa.current and paBank(cfg.endpc,102)and paBank(0xe000,43),'Player maps')
 local mode=paRead(cfg.mode)
 local q={mode=mode-2,arg=1<<(paRead(cfg.arg)//15),events={},start=emu.getState()['cpu.cycleCount']}
 if mode==11 then
  assert(pc==cfg.tick and paRead(0x6f37)==0xf6 and paRead(0x727d)==6,'Pit playback owner')
  assert(paRead(0x7320)&128==0 and paRead(0x777)&1==0,'Tick in pause or pending')
  pa.ticks=pa.ticks+1
 else assert(pc==cfg.cold and mode==10,'Pit cold entry')end
 pa.current=q;pa.calls[#pa.calls+1]=q;assert(#pa.calls<=5600,'Call budget')
end
for _,pc in ipairs({cfg.cold,cfg.tick})do
 emu.addMemoryCallback(guarded(observePit),emu.callbackType.exec,pc)
end
emu.addMemoryCallback(guarded(function(a,v)
 if not pa.current then return end
 local ev=pa.current.events
 ev[#ev+1]={a,v}
end),emu.callbackType.write,0x4000,0x4017)
emu.addMemoryCallback(guarded(function()
 if not pa.current or not paBank(cfg.endpc,102)then return end
 local q=pa.current
 q.cycles=emu.getState()['cpu.cycleCount']-q.start;q.start=nil
 if not cfg.menu or #pa.calls%16==1 or q.mode==8 then q.state=paState()end
 pa.current=nil
end),emu.callbackType.exec,cfg.endpc)
'''.replace('@@CFG@@',Rooms.PREV.Timing.value(cfg))


def replay(calls):
    starts=[];writes=states=0;cpu=None
    for i,r in enumerate(calls):
        if r['mode']==8:
            starts.append(r['arg'])
            original=S.Memory(S.SOURCE.read_bytes())
            cpu=S.MPU(memory=original)
            S.invoke(cpu,0xa000)
            original[0x385]=r['arg']
            events=[]
        else:
            assert cpu and r['mode']==9
            S.invoke(cpu,0xa003)
            events=original.writes
        if 'state' in r:
            state=bytes.fromhex(r['state'])
            if r['mode']==8:
                assert state[0x4f]==2 and state[0x50]==C.Core.program()['rows'][r['arg']]['header']
            else:
                assert Check.project(state,0)==Check.project(original,0x300),(starts,i,'state')
            states+=1
        assert list(events)==list(map(tuple,r['events'])),(starts,i,events,r['events'])
        writes+=len(events)
    assert writes and starts and states
    return dict(requests=starts,source_calls=len(calls),source_states=states,
                ordered_writes=writes,peak_driver_cycles=max(r['cycles'] for r in calls))


def run(image,out=OUT,roles=(0,1,2,3,4)):
    flow=one(Rooms.FLOW,'0xf0 and paBank(cfg.endpc,43)','0xf6 and paBank(0xe000,43)').replace('273 bytes','97 bytes')
    with patch.multiple(Rooms,C=C,FLOW=flow,observer=observer,replay=replay),patch.object(Rooms.Open,'NAMES',C.NAMES):
        return Rooms.run(image,out,roles)


if __name__=='__main__':run(C.compose(C.parent()))
