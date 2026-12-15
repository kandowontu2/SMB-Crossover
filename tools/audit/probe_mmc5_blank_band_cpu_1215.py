"""Standalone CPU-driven MMC5 raster diagnostic; installed ROM untouched.

Uses original test code and a two-colour synthetic picture. The normal
controller-only native runner stays unchanged: Lua only observes CPU MMIO.
This proves mapper/render mechanics, not an actual lives-loader candidate.
"""
import argparse
import base64
import io
import json
from pathlib import Path

from PIL import Image
import trace_gb_audio_1214 as T
from compose_quick_empty_work_1214 import assemble

ROOT = Path(__file__).resolve().parents[2]


def program(header):
    code, labels = assemble('''
Reset:
 sei
 cld
 ldx #$ff
 txs
 lda #0
 sta $2000
 sta $2001
 sta $4010
 sta $4015
 sta $5204
 lda #$40
 sta $4017
 lda #3
 sta $5100
 sta $5101
 lda #$44
 sta $5105
 lda #0
 sta $5113
 sta $5128
 lda #1
 sta $5129
 lda #2
 sta $512a
 lda #3
 sta $512b
 lda #$80
 sta $5114
 lda #$81
 sta $5115
 lda #$82
 sta $5116
 lda #$ff
 sta $5117
WaitVblank1:
 bit $2002
 bpl WaitVblank1
WaitVblank2:
 bit $2002
 bpl WaitVblank2
 lda #$20
 sta $2006
 lda #0
 sta $2006
 tax
 ldy #4
ClearNametable:
 sta $2007
 inx
 bne ClearNametable
 dey
 bne ClearNametable
 lda #$20
 sta $2006
 lda #0
 sta $2006
 ldy #2
 ldx #0
 lda #1
WhitePages:
 sta $2007
 inx
 bne WhitePages
 dey
 bne WhitePages
 ldx #64
WhiteTail:
 sta $2007
 dex
 bne WhiteTail
 lda #$3f
 sta $2006
 lda #0
 sta $2006
 ldx #32
 lda #$0f
BlackPalette:
 sta $2007
 dex
 bne BlackPalette
 lda #$3f
 sta $2006
 lda #1
 sta $2006
 lda #$20
 sta $2007
 lda #0
 sta $2005
 sta $2005
 sta $02
 sta $03
 sta $04
 lda #$80
 sta $2000
WaitFrame:
 lda $02
 cmp $03
 beq WaitFrame
 sta $03
 cmp #3
 bcc WaitFrame
 php
 pla
 sta $05
PollPending:
 lda $5204
 bpl PollPending
 sta $06
 lda #0
 sta $2001
 lda #1
 sta $04
 jmp WaitFrame
NMI:
 pha
 lda #0
 sta $2005
 sta $2005
 lda #160
 sta $5203
 lda #0
 sta $5204
 lda $5204
 lda #$0a
 sta $2001
 inc $02
 pla
 rti
IRQ:
 rti
''', 0xe000)
    assert len(code) < 0x1ffa
    raw = bytearray(2097168)
    raw[:16] = header
    at = 16 + 127 * 8192
    raw[at:at + len(code)] = code
    vectors = b''.join(labels[n].to_bytes(2, 'little') for n in ('NMI', 'Reset', 'IRQ'))
    raw[16 + 1048576 - 6:16 + 1048576] = vectors
    raw[1048592 + 16:1048592 + 24] = bytes([255] * 8)
    return bytes(raw), dict(code_bytes=len(code), labels=labels)


def controller(installed, image):
    template = T.Q.controller(installed, T.Q.R.PREV.roster(installed)['MARIO'], 0x25)
    start = template.index('local function json(v)')
    end = template.index('local audio=', start)
    codec = template[start:end]
    donor = (ROOT / 'tools/playthroughs/ff_full_stage_stdout_1110_v5.lua').read_text()
    begin = donor.index("local alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    codec += donor[begin:donor.index("guarded('setup'", begin)]
    return "local pin='" + T.H(image) + "';assert(os.getenv('SMB_STDOUT_ROM_SHA')==pin)\n" + codec + '''
local frame,done=0,false
local q={mask_writes={},pending_line=-1}
local function r(a)return emu.read(a,emu.memType.nesDebug)end
local function finish(ok,why)
 if done then return end;done=true
 q.frames=frame;q.cpu_status=r(5);q.observed_pending_status=r(6)
 print('SMB_NATIVE_RECEIPT '..json({passed=ok,reason=why,ROM_SHA256=pin,
  controller_only=false,script_RAM_writes=false,standalone_diagnostic=true,diagnostic=q}))
 emu.stop(ok and 0 or 1)
end
local function guarded(fn)return function(...)
 if done then return end;local ok,why=pcall(fn,...);if not ok then finish(false,tostring(why))end
end end
emu.addMemoryCallback(guarded(function(a,v)
 local s=emu.getState()
 q.mask_writes[#q.mask_writes+1]={value=v,scanline=s['ppu.scanline'],cycle=s['cpu.cycleCount'],cpu_frame=r(2)}
 if v==0 and r(2)>=3 then q.pending_line=s['ppu.scanline']end
end),emu.callbackType.write,0x2001)
emu.addEventCallback(guarded(function()
 frame=frame+1
 if r(2)==2 and not q.before then
  q.before=true;print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))
 end
 if r(2)>=3 and r(4)==1 then
  print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))
  finish(q.before and r(5)&4~=0 and r(6)&128~=0,'CPU I=1 polled disabled MMC5 IRQ pending and blanked synthetic black lower band');return
 end
 assert(frame<20,'Standalone raster diagnostic frame bound')
end),emu.eventType.endFrame)
'''


def run():
    installed = T.B.ROM.read_bytes()
    image, layout = program(installed[:16])
    script, target = T.B.SHARED / 'controller.lua', T.B.SHARED / 'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == installed
    try:
        target.write_bytes(image)
        script.write_text(controller(installed, image), encoding='utf8')
        response = T.B.Native.run(script, target, T.B.SHARED / 'capture', T.H(image), 120)
        pictures = response['images']
        assert response['passed'] and len(pictures) == 2, response['receipt']
        decoded = [Image.open(io.BytesIO(base64.b64decode(im['base64']))).convert('RGB') for im in pictures]
        changed = sum(a != b for a, b in zip(decoded[0].getdata(), decoded[1].getdata()))
        q = response['receipt']['diagnostic']
        record = dict(passed=changed == 0 and 159 <= q['pending_line'] <= 162,
            standalone_homebrew=True, installed_unchanged=T.B.ROM.read_bytes() == installed,
            source_SHA256=T.H(Path(__file__).read_bytes()), diagnostic_ROM_SHA256=T.H(image),
            installed_SHA256=T.H(installed), layout=layout, changed_pixels=changed, diagnostic=q,
            images=pictures, native_execution={k: response[k] for k in
                ('ROM_SHA256', 'script_SHA256', 'emulator_SHA256', 'seconds', 'returncode')},
            scope='Synthetic original-code MMC5 diagnostic only. Lua performs no emulated writes. Confirms pending polling while IRQ disabled/I1 and pixel-equivalent lower blanking; not early lives presentation, PPU source transport or coroutine qualification.')
        path = ROOT / 'build/global-lag-1214/dispatch.json'
        aggregate = json.loads(path.read_bytes())
        aggregate['MMC5_blank_band_CPU_diagnostic_1215'] = record
        path.write_text(json.dumps(aggregate))
        print(json.dumps({k: record[k] for k in ('passed', 'installed_unchanged', 'changed_pixels', 'diagnostic')}), flush=True)
    finally:
        script.write_bytes(idle)
        target.write_bytes(installed)


if __name__ == '__main__':
    argparse.ArgumentParser().parse_args()
    run()
