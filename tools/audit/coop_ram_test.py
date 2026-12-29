"""Boot a standalone MMC5 RAM exercise, with no assets from the game."""
from hashlib import sha256
from pathlib import Path
import json

from coop_mario_kernel import assemble
from run_stdout_mesen_1110 import run


def synthetic_rom(size):
    assert size in (10,11)
    header=bytearray.fromhex('4e45531a4080510800000a0000000000')
    header[10]=size
    code=assemble("""
sei
cld
ldx #$ff
txs
inx
stx $2000
stx $2001
stx $00
stx $05
lda #$40
sta $4017
lda #$03
sta $5100
lda #$02
sta $5102
lda #$01
sta $5103
clear:
lda #$00
sta $10,x
inx
cpx #$40
bne @clear
; Write all 16 banks first. An alias changes the earlier sentinel.
ldx #$00
writeBank:
stx $5115
stx $02
lda #$a0
sta $01
ldy #$00
writePage:
tya
eor $01
eor $02
sta ($00),y
iny
bne @writePage
inc $01
lda $01
cmp #$c0
bne @writePage
inx
cpx #$10
bne @writeBank
; Independently read back each of four register/window pairs.
ldx #$00
readBank:
txa
and #$0f
sta $02
txa
lsr a
lsr a
lsr a
lsr a
tay
lda $02
sta $5113,y
tya
asl a
asl a
asl a
asl a
asl a
clc
adc #$60
sta $01
lda #$a0
sta $03
ldy #$00
readPage:
tya
eor $03
eor $02
cmp ($00),y
beq @next
lda #$01
sta $10,x
next:
iny
bne @readPage
inc $01
inc $03
lda $03
cmp #$c0
bne @readPage
inx
cpx #$40
bne @readBank
lda #$a5
sta $05
halt:
jmp @halt
""",0xe000)
    image=header+bytearray(2*1024*1024)
    at=16+127*8192
    image[at:at+len(code)]=code
    image[at+8186:at+8192]=bytes.fromhex('00e000e000e0')
    return bytes(image)


def test():
    report={}
    out=Path('build/coop-ram-test')
    out.mkdir(exist_ok=True)
    path=out/'bank-probe.nes'
    assert path.resolve().parent==Path.cwd()/out and not path.exists() and not path.is_symlink()
    for size in (10,11):
        data=synthetic_rom(size)
        digest=sha256(data).hexdigest()
        try:
            path.write_bytes(data)
            result=run(Path(__file__).with_suffix('.lua'),path,out/'capture',digest,90)
            receipt=result['receipt']
            print(size,receipt,flush=True)
            assert result['passed'] and not result['images']
            assert receipt['mismatch']==('1111111100000000' if size==10 else '0'*16)*4
            report[str(64 if size==10 else 128)]=dict(receipt=receipt,
                runner=result['emulator_SHA256'],observer=result['script_SHA256'])
        finally:
            if path.exists() and path.read_bytes()==data:
                path.unlink()
    report.update(scope='Synthetic MMC5 cartridge, no game changes. Write all 16 banks via $5115. Read each byte via $5113, $5114, $5115 and $5116. A one indicates a bank mismatch. No physical EverDrive qualification.',
                  written_per_run=131072,compared_per_run=524288)
    Path('docs/qa/coop-ram-test.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    test()
