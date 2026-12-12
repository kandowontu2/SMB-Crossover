"""Provisional private cache: normal boot, fresh-game warm return and PPU census."""
from pathlib import Path
import json
import compose_sunny_cache_1212 as C
import run_parodius_openings_1212 as Open

B,H=Open.B,C.H
OUT=C.ROOT/'build/sunny-cache-native-1212/receipt.json'
NAMES=('MARIO','SUNNY','CELESTE MARIO','MINI MARIO','QUICK MAN','HULK HOGAN')


def controller(image,row):
    text=Open.controller(image,row)
    p=C.RomBoot.program();entry=p['symbols']['SyRomBoot'];done=p['symbols']['SyRomBootDone']
    extra=r'''
local cache={calls={},active=nil,foreign_tail_reads=0,foreign_private_writes=0}
local function bootPC(pc)
 local v=emu.convertAddress(pc)
 return v and v.memType==emu.memType.nesPrgRom and v.address//8192==62
end
emu.addMemoryCallback(function()
 if not bootPC(@@ENTRY@@)then return end
 assert(not cache.active,'Overlapping Sunnyboot')
 local s=emu.getState()
 cache.active={start=s['cpu.cycleCount'],PPUDATA_reads=0,tail_reads=0,private_writes=0,
   input={s['cpu.a'],s['cpu.x'],s['cpu.y'],s['cpu.ps'],s['cpu.sp']}}
end,emu.callbackType.exec,@@ENTRY@@)
emu.addMemoryCallback(function()
 if not bootPC(@@DONE@@)then return end
 local row=assert(cache.active,'Sunnybootdone outsideentry');local s=emu.getState()
 row.cycles=s['cpu.cycleCount']-row.start;row.start=nil
 row.output={s['cpu.a'],s['cpu.x'],s['cpu.y'],s['cpu.ps'],s['cpu.sp']}
 row.cookie={}
 for i=0,3 do row.cookie[#row.cookie+1]=emu.read(4*8192+0x1ff0+i,emu.memType.nesWorkRam)end
 assert(row.cookie[1]==0x53 and row.cookie[2]==0x59 and row.cookie[3]==6 and row.cookie[4]==1,'Sunnycachecookie')
 cache.calls[#cache.calls+1]=row;cache.active=nil
end,emu.callbackType.exec,@@DONE@@)
emu.addMemoryCallback(function()
 if cache.active then cache.active.PPUDATA_reads=cache.active.PPUDATA_reads+1 end
end,emu.callbackType.read,0x2007)
emu.addMemoryCallback(function()
 if cache.active then cache.active.tail_reads=cache.active.tail_reads+1
 else cache.foreign_tail_reads=cache.foreign_tail_reads+1 end
end,emu.callbackType.read,743*1024,756*1024-1,emu.cpuType.nes,emu.memType.nesChrRom)
emu.addMemoryCallback(function()
 if cache.active then cache.active.private_writes=cache.active.private_writes+1
 else cache.foreign_private_writes=cache.foreign_private_writes+1 end
end,emu.callbackType.write,4*8192,7*8192-1,emu.cpuType.nes,emu.memType.nesWorkRam)
'''.replace('@@ENTRY@@',str(entry)).replace('@@DONE@@',str(done))
    for before,after in(('local function finish(ok,why)',extra+'\nlocal function finish(ok,why)'),
        ('audio=audio,phases=phases,','cache=cache,audio=audio,phases=phases,')):
        assert text.count(before)==1;text=text.replace(before,after,1)
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def main():
    raw=B.ROM.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert C.inverse(image)==raw
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes();guard=B.check(B.ROM)
    assert target.read_bytes()==raw and set(B.SHARED.iterdir())=={target,script}and not guard['matching_patch_files']
    q=dict(passed=False,installed=False,allocation_granted=False,parent_SHA256=H(raw),candidate_SHA256=H(image),rows=[],captures=0,
        scope='Private provisional archive. Real controller boot/freshgame/opening, sourceColdCookie and PPU/privateWRAM census. No music ingress, global art lease or full-stage qualification.')
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        target.write_bytes(image);roster=B.O.G.Current.Cadence.Previous.roster(image)
        for name in NAMES:
            script.write_text(controller(image,roster[name]),encoding='utf8')
            result=B.Native.run(script,target,B.SHARED/'capture',H(image),120,long_no_capture=True)
            obs=result.pop('receipt');assert result['passed']and not result['images']and not result['outputs_written'],(name,obs.get('reason'),obs.get('cache'))
            cache=obs['cache'];assert obs['script_RAM_writes']==0 and len(cache['calls'])>=2,(name,cache)
            assert cache['calls'][0]['PPUDATA_reads']>1024 and all(v['PPUDATA_reads']==0 for v in cache['calls'][1:]),(name,cache)
            assert cache['foreign_tail_reads']==cache['foreign_private_writes']==0,(name,cache)
            q['rows'].append(dict(name=name,Main=obs['measured_Main'],lag=obs['native_lag_NMI'],cache=cache,result=result));save()
            print('Sunny cache',name,'bootcycles',cache['calls'][0]['cycles'],'warmcycles',[r['cycles']for r in cache['calls'][1:]],flush=True)
        q.update(passed=True,source_SHA256=H(Path(__file__).read_bytes()),constructor_SHA256=H(Path(C.__file__).read_bytes()))
    except BaseException as e:q['failure']=repr(e)[:1600];raise
    finally:
        target.write_bytes(raw);script.write_bytes(idle)
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        save()


if __name__=='__main__':main()
