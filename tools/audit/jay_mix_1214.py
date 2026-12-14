"""Compare post-mix tonal writes to Journey to Silius without frame files."""
from pathlib import Path
from music_eight_1214 import Menu, ROM, OUT, S, patch, json, levels
from silius_music_1214 import Bus, MPU, SOURCE


def original(count):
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
    call(0x8003,7)
    for _ in range(count):
        bus.events.clear()
        call(0x8000)
        yield ''.join('%02x%02x'%(a,v) for a,v in zip(*[iter(bus.events)]*2) if a<16)


def check(image):
    watch=Menu.WATCH+levels('cf')+"""
emu.addMemoryCallback(guarded(function(a,v)
 if cf.calls>0 and cf.calls<=300 then
  local key='tick'..cf.calls
  cf[key]=(cf[key] or '')..string.format('%02x%02x',a%256,v)
 end
end),emu.callbackType.write,0x4000,0x400f)
"""
    base=Menu.M.menu_controller
    with patch.object(Menu,'WATCH',watch),patch.object(Menu.M,'menu_controller',lambda *a:base(a[0],{},True)):
        row=Menu.menu(image,71,75)[0]
    bad=[i for i,s in enumerate(original(300),1) if row.get('tick'+str(i),'')!=s]
    result=dict(image=S.H(image),ticks=row['calls'],enabled=row.get('enabled15',0),
                muted=row.get('enabled0',0),compared=300,different=bad[:10],mismatches=len(bad))
    print(result,flush=True)
    return result


if __name__=='__main__':
    result=check(ROM.read_bytes())
    assert result['enabled']>=300 and result['mismatches']<=1 and result['different'] in ([1],[])
    (OUT/'jay-mix.json').write_text(json.dumps(result,indent=2)+'\n')
