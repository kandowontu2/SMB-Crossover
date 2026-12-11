"""Controller-only native music route adapter; root owns launch/install.

Reuses the established real menu/input/Main clock and ordered-APU recorder.
No game-state writes, ROM output, emulator process or queue mutation.
"""
import json
from pathlib import Path

import compose_mario_native_music_1211 as Mini
import run_music_current_native_1204 as Base

NAMES=('MINI MARIO','SMB1 BOWSER','SMB3 BOWSER','ROGUE DAWN')


def once(text,before,after):
    assert text.count(before)==1,before
    return text.replace(before,after,1)


def controller(raw,row,pin,*,shooting=False):
    assert row['name'] in NAMES
    assert Mini.H(raw)==pin
    p=Mini.program();at=Mini.off(Mini.START)
    assert raw[at:at+Mini.END-Mini.START]==p['new'], 'Exact final native-music component'
    b=Mini.T.W.Symbols.bundle()
    native_pc=Mini.T.W.address(b,'SoundEngine')
    native_at=Mini.T.W.location(b,'SoundEngine')
    native_bank=(native_at-16)//8192
    assert (native_pc,native_bank)==(0xaa23,5)
    text=Base.controller(raw,row,pin)
    target=row['name'] in ('MINI MARIO','SMB1 BOWSER')
    # Lua config is rendered by the same scalar/table encoder as the base.
    cfg=Base.O.G.Current.Cadence.Previous.Timing.value(dict(
        name=row['name'],target=target,shooting=shooting,component_SHA256=Mini.H(p['new'])))
    text=once(text,'local function finish(ok,why)',
        'local musicRoute={native_entries=0,expanded_entries=0,rogue_context_entries=0,queue_writes={},'
        'config='+cfg+'}\nlocal function finish(ok,why)')
    text=once(text,'audio=audio,phases=phases,','audio=audio,music_route=musicRoute,phases=phases,')
    hooks=r'''
local function physicalBank(pc,bank)
 local q=emu.convertAddress(pc)
 return q and q.memType==emu.memType.nesPrgRom and q.address//8192==bank
end
emu.addMemoryCallback(guarded(function()
 if not audio.active or not physicalBank(@NATIVE@,@NATIVE_BANK@)then return end
 musicRoute.native_entries=musicRoute.native_entries+1
 audio.active.native_SMB=true
 assert(r(0x6002)==@RAW@,'Actual native SMB music identity retained')
 if @SMB1_BOWSER@ then assert(r(0x5fe5)&8~=0,'Actual SMB1 Bowser alternate')end
end),emu.callbackType.exec,@NATIVE@)
emu.addMemoryCallback(guarded(function()
 if not audio.active or not physicalBank(0xc854,38)then return end
 musicRoute.expanded_entries=musicRoute.expanded_entries+1
 audio.active.expanded=true
end),emu.callbackType.exec,0xc854)
emu.addMemoryCallback(guarded(function()
 if not audio.active or not physicalBank(@CONTEXT@,63)then return end
 musicRoute.rogue_context_entries=musicRoute.rogue_context_entries+1
 assert(r(0x6002)==2 and r(0x5fee)==1,'Actual Rogue original music context')
end),emu.callbackType.exec,@CONTEXT@)
emu.addMemoryCallback(guarded(function(address,value)
 if not started or not live or not live.observe or value==0 then return end
 local q=musicRoute.queue_writes
 assert(#q<256,'Bounded native queue observations')
 q[#q+1]={address,value}
end),emu.callbackType.write,0x105,0x107)
'''
    replacements={'@NATIVE@':hex(native_pc),'@NATIVE_BANK@':str(native_bank),
                  '@RAW@':str(row['raw']),'@CONTEXT@':hex(p['symbols']['CommitContext']),
                  '@SMB1_BOWSER@':'true' if row['name']=='SMB1 BOWSER' else 'false'}
    for before,after in replacements.items():hooks=hooks.replace(before,after)
    text=once(text,'local function frames(n)',hooks+'\nlocal function frames(n)')
    if shooting:
        assert target,'Shooting phase is only requested for the two changed identities'
        text=once(text,"name='Right16'","name='B16'")
        text=once(text,'pad=1 end','pad=64 end')
        text=once(text,"phases[2].after.x>phases[2].before.x,'Right moves through the empty opening'",
                  "phases[2].after.x==phases[2].before.x,'Native B probe stays in empty opening'")
        text=once(text,'right=pad&1~=0,down=pad&4~=0,','right=pad&1~=0,b=pad&64~=0,down=pad&4~=0,')
    Base.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def validate(receipt,name):
    assert name in NAMES and receipt['passed']
    route=receipt['music_route'];frames=receipt['audio']['frames']
    assert route['config']['name']==name
    assert route['config']['component_SHA256']==Mini.H(Mini.program()['new'])
    assert isinstance(frames,list) and len(frames)>=32
    assert sum(len(q['events']) for q in frames)>0
    if name in ('MINI MARIO','SMB1 BOWSER'):
        assert route['native_entries']>=32 and route['expanded_entries']==0
    elif name=='SMB3 BOWSER':
        assert route['native_entries']==0 and route['expanded_entries']>=32
    else:
        assert route['native_entries']==0 and route['rogue_context_entries']>=32
    return dict(passed=True,name=name,native_entries=route['native_entries'],
                expanded_entries=route['expanded_entries'],rogue_context_entries=route['rogue_context_entries'],
                actual_APU_frames=len(frames),queue_write_count=len(route['queue_writes']),
                ordered_APU_SHA256=Mini.H(json.dumps(frames,separators=(',',':')).encode()),
                shooting=route['config']['shooting'],
                scope='Real menu/controller opening and reached source music path; no earned flower, full tune or full stage claim.')


if __name__=='__main__':
    raw=Mini.load_parent()
    image=Mini.compose(raw)
    rows=Base.O.G.Current.Cadence.Previous.roster(raw)
    results=[]
    for name in NAMES:
        text=controller(image,rows[name],Mini.H(image))
        results.append(dict(name=name,bytes=len(text.encode()),SHA256=Mini.H(text.encode())))
    for name in ('MINI MARIO','SMB1 BOWSER'):
        text=controller(image,rows[name],Mini.H(image),shooting=True)
        results.append(dict(name=name,shooting=True,bytes=len(text.encode()),SHA256=Mini.H(text.encode())))
    print('MARIO_NATIVE_CONTROLLERS '+json.dumps(dict(passed=True,ROM_files=0,Mesen=False,
          image_SHA256=Mini.H(image),controllers=results,adapter_SHA256=Mini.H(Path(__file__).read_bytes())),separators=(',',':')),flush=True)
