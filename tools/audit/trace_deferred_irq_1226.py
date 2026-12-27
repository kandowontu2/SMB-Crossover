"""Bounded read-only MMC5 IRQ writer trace; no candidate edits."""
from unittest.mock import patch
import qualify_deferred_observed_native_1226 as Observed
import qualify_deferred_music_native_1226 as N


def stable_menu_trial(image):
    """Private equal-size predicate trial; all other component bytes retained."""
    import component_lag_menu_irq_1226 as Gate
    original=Gate.program
    def program(code,changed=False):
        text=original(code,changed)
        if changed:
            old='lda $0771\ncmp #1\nror a'
            new='lda #7\ncmp $7307\nror a'
            if old in text:
                assert text.count(old)==1
                text=text.replace(old,new,1)
            else:
                assert text.count(new)==1
        return text
    with patch.object(Gate,'program',program):
        return Gate.candidate(image)


def verify(image,cases,receipt_name='deferred-IRQ-writers-trial-1226.json'):
    original=N.controller
    def controller(*args,**kwargs):
        text=Observed.controller(*args,**kwargs)
        anchor='local function choose(hero)'
        assert text.count(anchor)==1
        code=r'''
lazy.IRQ_trace={entries={},first_visible=nil}
local recentIRQ={}
local function irqpoint()
 local s=emu.getState();local p=emu.convertAddress(s['cpu.pc'])
 return {frame=frame,line=s['ppu.scanline'],PC=s['cpu.pc'],physical=p and p.address,
  mode=rd(0x771),hero=rd(0x73c9),menu=rd(0x7307),nmi_disable=rd(0x139),depth=depth,
  sprite0=rd(SPRITE0),disable_screen=rd(0x775)}
end
local function recentcopy()
 local out={};for _,v in ipairs(recentIRQ)do out[#out+1]=v end;return out
end
emu.addMemoryCallback(guarded(function(a,v)
 if not observed then return end
 local e=irqpoint();e.address=a;e.value=v
 if #recentIRQ>=32 then table.remove(recentIRQ,1)end;recentIRQ[#recentIRQ+1]=e
end),emu.callbackType.write,0x5203,0x5204)
emu.addMemoryCallback(guarded(function(a)
 if not observed then return end
 local p=emu.convertAddress(a)
 if p and p.memType==emu.memType.nesPrgRom and p.address//8192==126 and #lazy.IRQ_trace.entries<4 then
  lazy.IRQ_trace.entries[#lazy.IRQ_trace.entries+1]={context=irqpoint(),recent=recentcopy()}
 end
end),emu.callbackType.exec,0x8000)
emu.addMemoryCallback(guarded(function()
 if not observed or lazy.IRQ_trace.first_visible then return end
 local s=emu.getState()
 if s['ppu.scanline']>=0 and s['ppu.scanline']<240 then
  lazy.IRQ_trace.first_visible={context=irqpoint(),recent=recentcopy()}
 end
end),emu.callbackType.write,0x2005,0x2007)
'''
        symbol=N.Menu.E.W.address(N.Menu.E.W.Symbols.bundle(),'Sprite0HitDetectFlag')
        return text.replace(anchor,code.replace('SPRITE0',str(symbol))+'\n'+anchor,1)
    def wrapped(*args,**kwargs):
        with patch.object(N,'controller',original):
            return controller(*args,**kwargs)
    with patch.object(N,'controller',wrapped):
        return N.verify(image,cases,receipt_name=receipt_name)
