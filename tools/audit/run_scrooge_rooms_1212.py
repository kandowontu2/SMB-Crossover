"""Controller-only room starts. Compare state and music writes with the supplied player."""
from unittest.mock import patch
from types import SimpleNamespace
import run_parodius_rooms_1212 as Rooms
import compose_scrooge_area_1212 as C

H,B,one,S=C.H,Rooms.B,C.one,C.Host.Source
OUT=C.ROOT/'build/scrooge-rooms-1212/receipt.json'
BASE=Rooms.observer


def observer(menu=False):
    s=C.program()['symbols']
    cfg=dict(entry=s['JScCall'],endpc=s['JScReturn'],writer=0xf641,
             mode=s['JMode'],arg=s['JParam'],menu=menu)
    text=BASE(menu)
    text=one(text,text[text.index('local cfg='):text.index('local function paRead')],'local cfg='+Rooms.PREV.Timing.value(cfg)+'\n')
    text=one(text,'for at=0x7400,0x7510 do',"""for at=0x7400,0x7416 do a[#a+1]=string.format('%02x',paRead(at))end
 for at=0x7470,0x74ed do""")
    text=one(text,'paBank(cfg.entry,42)','paBank(cfg.entry,43)')
    text=one(text,'local mode=paRead(cfg.mode)','local mode=paRead(cfg.mode)-4')
    text=one(text,'==0xf0 and paRead(0x727d)==18','==0xf7 and paRead(0x727d)==12')
    text=one(text,'local q=pa.current',"""assert(paBank(0xc000,49) and paBank(0xa000,102),'Return mappings')
 local q=pa.current""")
    return text[:text.index('emu.addMemoryCallback(guarded(function(at,value)')]


def replay(calls):
    raw=S.SOURCE.read_bytes()
    assert H(raw)==S.EXPECTED
    starts=[];writes=states=0;cpu=None
    stats=dict(code={},minimum_sp=255,calls=0)
    for i,r in enumerate(calls):
        if r['mode']==8:
            starts.append(r['arg'])
            bus=S.Bus(raw)
            cpu=S.NesMPU(memory=bus)
            events,_=S.invoke(cpu,0x8003,r['arg'],stats)
        else:
            assert cpu and r['mode']==9
            events,_=S.invoke(cpu,0x8000,profile=stats)
        if 'state'in r:
            data=bytearray.fromhex(r['state'])
            if data[13]>=0x71:data[13]-=0x71
            orig=bytes(bus[0xd0:0xe7])+bytes(bus[0x370:0x3ee])
            assert len(data)==149 and data==orig,(i,starts,[(k,x,y)for k,(x,y)in enumerate(zip(data,orig))if x!=y][:10])
            states+=1
        assert list(events)==list(map(tuple,r['events'])),(starts,i,events,r['events'])
        writes+=len(events)
    assert writes and starts and states and stats['calls']==len(calls)
    return dict(requests=starts,source_calls=len(calls),source_states=states,
                ordered_writes=writes,peak_driver_cycles=max(r['cycles']for r in calls))


def run(image,out=OUT,roles=(0,1,2,3,4)):
    flow=one(Rooms.FLOW,'0xf0 and paBank(cfg.endpc,43)','0xf7 and paBank(0xe000,43)').replace('273 bytes','149 bytes')
    info=SimpleNamespace(NAMES=(C.NAME,),TRACKS=(C.TRACKS,),ROLES=C.ROLES,Core=C.Core,__file__=C.__file__,
                         PARENT=C.PARENT,program=Rooms.C.program)
    with patch.multiple(Rooms,C=info,FLOW=flow,observer=observer,replay=replay),patch.object(Rooms.Open,'NAMES',info.NAMES):
        return Rooms.run(image,out,roles)


if __name__=='__main__':run(C.compose(C.parent()))
