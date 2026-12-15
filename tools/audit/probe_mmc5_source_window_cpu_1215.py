"""CPU-driven255-byte CHR FIFO fill in a synthetic lower blank band.

Reuses the original-code raster diagnostic. No installed game or controller
runner is modified, and Lua makes no writes to emulated state.
"""
import argparse
import base64
import io
import json
from pathlib import Path

from PIL import Image
import probe_mmc5_blank_band_cpu_1215 as Base

T, ROOT = Base.T, Base.ROOT


def program(header):
    old, layout = Base.program(header)
    labels = layout['labels']
    begin = labels['NMI'] - 12
    at = 16 + 127 * 8192 + (begin & 8191)
    expected = bytes.fromhex('a9008d0120a90185044c') + labels['WaitFrame'].to_bytes(2, 'little')
    assert old[at:at + 12] == expected
    helper, helper_labels = Base.assemble('''
Pump:
 lda #0
 sta $2001
 lda #2
 sta $5102
 lda #1
 sta $5103
 lda #8
 sta $5120
 sta $5128
 bit $2002
 lda #0
 sta $2006
 sta $2006
 lda $2007
 ldx #0
Fill:
 lda $2007
 sta $6000,x
 inx
 cpx #255
 bne Fill
 lda #0
 sta $5120
 sta $5128
 lda #$20
 sta $2006
 lda #0
 sta $2006
 sta $2005
 sta $2005
 lda #1
 sta $04
 rts
''', 0xe200)
    branch, _ = Base.assemble('jsr $e200\njmp $%04x' % labels['WaitFrame'], begin)
    raw = bytearray(old)
    raw[at:at + 12] = branch.ljust(12, b'\xea')
    code_at = 16 + 127 * 8192 + 0x200
    raw[code_at:code_at + len(helper)] = helper
    source_at = 1048592 + 8 * 1024
    raw[source_at:source_at + 256] = bytes(i ^ 0xa5 for i in range(256))
    layout.update(pump_code_bytes=len(helper), pump_labels=helper_labels,
        source_physical_CHR=8, FIFO_CPU=[0x6000, 0x60ff], FIFO_capacity=255)
    return bytes(raw), layout


def controller(installed, image):
    text = Base.controller(installed, image)
    marker = 'emu.addEventCallback(guarded(function()\n frame=frame+1'
    observer = '''
q.source_reads={count=0,min_line=999,max_line=-1}
emu.addMemoryCallback(guarded(function()
 if r(2)<3 then return end
 local line=emu.getState()['ppu.scanline'];local s=q.source_reads
 s.count=s.count+1;s.min_line=math.min(s.min_line,line);s.max_line=math.max(s.max_line,line)
end),emu.callbackType.read,0x2007)
'''
    assert text.count(marker) == 1
    text = text.replace(marker, observer + marker, 1)
    old = "finish(q.before and r(5)&4~=0 and r(6)&128~=0,'CPU I=1 polled disabled MMC5 IRQ pending and blanked synthetic black lower band');return"
    new = """q.source_mismatches=0
  for i=0,254 do if r(0x6000+i)~=(i~0xa5)then q.source_mismatches=q.source_mismatches+1 end end
  finish(q.before and r(5)&4~=0 and r(6)&128~=0 and q.source_mismatches==0 and q.source_reads.count==256,
   'CPU filled255-byte FIFO from CHR8 only after blanking, restored display mapping/cursor, IRQdisabled/I1');return"""
    assert text.count(old) == 1
    return text.replace(old, new, 1)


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
        frames = [Image.open(io.BytesIO(base64.b64decode(im['base64']))).convert('RGB') for im in pictures]
        pixels_equal = frames[0].tobytes() == frames[1].tobytes()
        observed = response['receipt']['diagnostic']
        span = observed['source_reads']
        record = dict(passed=pixels_equal and span['count'] == 256 and span['min_line'] >= 160 and span['max_line'] < 241,
            standalone_homebrew=True, installed_unchanged=T.B.ROM.read_bytes() == installed,
            source_SHA256=T.H(Path(__file__).read_bytes()), base_source_SHA256=T.H(Path(Base.__file__).read_bytes()),
            installed_SHA256=T.H(installed), diagnostic_ROM_SHA256=T.H(image), layout=layout,
            images_identical=pixels_equal, diagnostic=observed, images=pictures,
            native_execution={k: response[k] for k in ('ROM_SHA256', 'script_SHA256', 'emulator_SHA256', 'seconds', 'returncode')},
            scope='Synthetic standalone CPU-program test only: actual255-byte CHR read/store FIFO and display restoration in black lower band, no Lua writes. Does not establish all-game mapper state restoration, a granted real-game helper span or coroutine timing.')
        path = ROOT / 'build/global-lag-1214/dispatch.json'
        aggregate = json.loads(path.read_bytes())
        aggregate['MMC5_source_window_CPU_diagnostic_1215'] = record
        path.write_text(json.dumps(aggregate))
        print(json.dumps({k: record[k] for k in ('passed', 'installed_unchanged', 'images_identical', 'diagnostic')}), flush=True)
    finally:
        script.write_bytes(idle)
        target.write_bytes(installed)


if __name__ == '__main__':
    argparse.ArgumentParser().parse_args()
    run()
