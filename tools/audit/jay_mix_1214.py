"""Compare post-mix tonal writes to Journey to Silius without frame files."""
from pathlib import Path
from music_eight_1214 import Menu, ROM, OUT, S, patch, json, levels
from silius_music_1214 import Bus, MPU, SOURCE


def original(count,bass,song=7):
    src=Path('C:/NES/Journey to Silius (USA).nes').read_bytes()
    assert S.H(src)==SOURCE
    prg=src[16:16+16384*src[4]]
    bus=Bus([0]*65536)
    cpu=MPU(memory=bus)
    bus[32768:]=prg[81920:98304]+prg[-16384:]
    bus.events=bytearray()
    def call(pc,a=0):
        cpu.pc=pc
        cpu.a=a
        cpu.stPushWord(0x5fff)
        while cpu.pc!=0x6000:
            cpu.step()
    call(0x8006)
    call(0x8003,song)
    from jay_bass_1214 import PERIODS,cycles
    bits={slot:cycles(src,slot) for slot in range(176,256,16)}
    for tick in range(1,count+1):
        bus.events.clear()
        call(0x8000)
        writes=dict(zip(*[iter(bus.events)]*2))
        if writes.get(18) in bits:
            n=bits[writes[18]]*PERIODS[writes[16]]
            while n>32768:n/=2
            bass[str(tick)]=round(n/16)-1
        yield ''.join('%02x%02x'%(a,v) for a,v in zip(*[iter(bus.events)]*2) if a<16)


def check(image):
    watch=Menu.WATCH+levels('cf')+"""
emu.addMemoryCallback(guarded(function(a,v)
 if cf.calls>0 and cf.calls<=300 then
  local key='tick'..cf.calls
  cf[key]=(cf[key] or '')..string.format('%02x%02x',a%256,v)
 end
end),emu.callbackType.write,0x4000,0x400f)
local lo=0
emu.addMemoryCallback(guarded(function(a,v)
 if cf.calls<1 or cf.calls>300 then return end
 if a==0x5006 then lo=v end
 if a==0x5007 then cf['bass'..cf.calls]=lo+256*(v%8) end
 if a==0x5015 and v%4<2 then cf.cuts=(cf.cuts or 0)+1 end
end),emu.callbackType.write,0x5004,0x5015)
"""
    base=Menu.M.menu_controller
    with patch.object(Menu,'WATCH',watch),patch.object(Menu.M,'menu_controller',lambda *a:base(a[0],{},True)):
        row=Menu.menu(image,71,75)[0]
    bass={}
    bad=[i for i,s in enumerate(original(300,bass),1) if row.get('tick'+str(i),'')!=s]
    played={k[4:]:v for k,v in row.items() if k.startswith('bass')}
    assert played==bass and bass and not row.get('cuts'),(played,bass,row.get('cuts'))
    result=dict(image=S.H(image),ticks=row['calls'],enabled=row.get('enabled15',0),
                muted=row.get('enabled0',0),compared=300,different=bad[:10],mismatches=len(bad))
    result.update(bass_attacks=len(bass),bass_pitches=len(set(bass.values())),cuts=0)
    print(result,flush=True)
    return result


if __name__=='__main__':
    result=check(ROM.read_bytes())
    assert result['enabled']>=300 and result['mismatches']<=1 and result['different'] in ([1],[])
    (OUT/'jay-mix.json').write_text(json.dumps(result,indent=2)+'\n')
