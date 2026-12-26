"""Terminal isolated transport experiment, never an installable ROM."""
from pathlib import Path
from unittest.mock import patch
import json
from probe_bgm_cold_entry_1226 import observe,PIN,H
from study_bgm_burst_1226 import assemble

ASM="""
.segment "TEST"
 lda #$28
 sta $2000
 lda #0
 sta $4015
 ldy #0
Next:
 bit $2002
Wait:
 bit $2002
 bpl Wait
 lda #1
 sta $5130
 lda #$ed
 sta $512b
 lda #$1e
 sta $2006
 lda #0
 sta $2006
 lda $2007
 ldx #0
Loop:
 lda $2007
Sample:
 nop
 nop
 inx
 bpl Loop
 lda #0
 sta $5130
 lda #7
 sta $512b
 lda #$28
 sta $2000
 lda #0
 sta $2005
 sta $2005
Restored:
 iny
 jmp Next
"""
WATCH="""
local on=false
local reads,changes,frames,restores,late,blanks=0,0,0,0,0,0
local hash=2166136261
local function raster()
 local pixels=emu.getScreenBuffer()
 local h=2166136261
 for i=1,#pixels do h=hbyte(h,pixels[i])end
 return h
end
local reference=nil
local function hook(a,f)
 emu.addMemoryCallback(guarded(function(pc)
  local p=emu.convertAddress(pc)
  if p and p.memType==emu.memType.nesPrgRom and p.address//8192==14 then f() end
 end),emu.callbackType.exec,a)
end
hook(0xa40f,function() on=true end)
hook(SAMPLE,function()
 local s=emu.getState()
 hash=hbyte(hash,s['cpu.a']);reads=reads+1
end)
hook(RESTORED,function()
 local s=emu.getState()
 if s['ppu.scanline']<241 or s['ppu.scanline']>260 then late=late+1 end
 restores=restores+1
end)
emu.addEventCallback(guarded(function()
 if not on then return end
 frames=frames+1
 if hmask&24==0 then blanks=blanks+1 end
 if raster()~=reference then changes=changes+1 end
 if restores==12 then
  results[1]={reads=reads,frames=frames,restores=restores,late=late,blanks=blanks,hash=hash,changes=changes}
  finish(true,'Isolated terminal burst sample')
 end
end),emu.eventType.endFrame)
"""
def run():
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert H(raw)==PIN
    obj=assemble(ASM,{'TEST':(0xa40f,100)})
    block=obj['images']['TEST']
    at=16+14*8192+0x40f
    image=raw[:at]+block+raw[at+len(block):]
    expected=2166136261
    start=1048592+493*1024+512
    for b in raw[start:start+128]*12:
        expected=((expected^b)*16777619)&0xffffffff
    root=observe.Capture.T.B.SHARED
    script=root/'controller.lua'
    rom=root/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and rom.read_bytes()==raw
    rows=[]
    try:
        rom.write_bytes(image)
        for hero in (12,67,72):
            with patch.object(observe,'music_labels',return_value=({},{})):
                text,_=observe.controller(image,raw,(hero,))
            start=text.index('local task=coroutine.create(function()')
            end=text.index("  operation('hero'..hero..'-Dpad-away'",start)
            tail=text.index('\nemu.addEventCallback(guarded(function()\n frame=',end)
            watch=WATCH.replace('SAMPLE',str(obj['symbols']['Sample'])).replace('RESTORED',str(obj['symbols']['Restored']))
            text=text[:start]+watch+text[start:end]+"""  reference=raster()
  tap({'a'})
  wait(40)
  error('Transport never completed')
 end
end)
"""+text[tail:]
            script.write_text(text,encoding='utf-8')
            r=observe.Capture.T.B.Native.run(script,rom,Path('build/bgm-dpad-current-1225/capture'),H(image),120)
            q=r['receipt']['results'][0]
            q.update(hero=hero,expected=expected,controller=r['script_SHA256'])
            print(q,flush=True)
            rows.append(q)
    finally:
        script.write_bytes(idle)
        rom.write_bytes(raw)
    ok=all(r['reads']==1536 and r['hash']==expected and r['changes']==r['blanks']==r['late']==0 for r in rows)
    Path('docs/qa/bgm-window-native-1226.json').write_text(json.dumps(dict(
        parent=PIN,experiment=H(image),emulator=r['emulator_SHA256'],passed=ok,rows=rows,
        scope='Isolated cold-entry terminal probe. Twelve reads of the same 128-byte CHR range. No decode, playback, return or delivery.'),indent=2)+'\n')
    assert ok

if __name__=='__main__':
    run()
