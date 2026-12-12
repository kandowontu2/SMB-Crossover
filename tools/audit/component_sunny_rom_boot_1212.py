"""Cold-reset-only Sunny archive bootstrap in conditional A62 executable space."""
from pathlib import Path
from functools import lru_cache
import json
import component_chr_compact_local_1212 as Compact
import check_shared_empty_sfx_mix_1202 as Fields

ROOT,H=Compact.ROOT,Compact.H
OUT=ROOT/'build/sunny-rom-boot-1212/receipt.json'
START,END=0xa154,0xa275
SOURCE='''
.segment "SY_ROM_BOOT"
SyRomBoot:
php
sei
pha
txa
pha
tya
pha
lda CurrentBankC
pha
lda #4
sta CurrentBankC
sta $5116
lda $dff0
cmp #$53
bne SyCold
lda $dff1
cmp #$59
bne SyCold
lda $dff2
cmp #6
bne SyCold
lda $dff3
cmp #1
bne SyCold
jmp SyWarm
SyCold:
lda Mirror_PPUMASK
and #$18
beq SyColdAllowed
jmp SyWarm
SyColdAllowed:
lda $00
pha
lda $01
pha
lda Mirror_PPUCTRL
pha
lda ReloadCHRBank
pha
lda #0
sta ReloadCHRBank
lda Mirror_PPUCTRL
and #$7b
sta $2000
lda #4
sta $5113
lda #2
sta $5130
lda #$e7
sta $5127
sta $512b
jsr SyReadReset
lda #0
sta $00
lda #$78
sta $01
ldx #4
SyCopyPage:
ldy #0
SyCopyByte:
lda $2007
sta ($00),y
iny
bne SyCopyByte
inc $01
dex
bne SyCopyPage
jsr SyReadReset
lda #$78
sta $01
ldx #4
SyVerifyPage:
ldy #0
SyVerifyByte:
lda $2007
cmp ($00),y
bne SyRestore
iny
bne SyVerifyByte
inc $01
dex
bne SyVerifyPage
lda $d800
cmp #$a2
bne SyRestore
lda $d801
bne SyRestore
lda $d900
cmp #$a9
bne SyRestore
lda $d901
cmp #7
bne SyRestore
jsr $d900
SyRestore:
lda #0
sta $5113
pla
sta ReloadCHRBank
jsr X5PublishChr
bit $2002
lda HorizontalScroll
sta $2005
lda VerticalScroll
sta $2005
pla
tay
pla
sta $01
pla
sta $00
pla
sta CurrentBankC
sta $5116
tya
sta $2000
jmp SyRegisters
SyWarm:
pla
sta CurrentBankC
sta $5116
SyRegisters:
pla
tay
pla
tax
pla
plp
SyRomBootDone:
lda #0
ldx #7
SySunnyInit:
sta $5fb8,x
dex
bpl SySunnyInit
rts
SyReadReset:
bit $2002
lda #$1c
sta $2006
lda #0
sta $2006
lda $2007
rts
'''


@lru_cache(None)
def program():
    compact=Compact.program();assert compact['retired']==(START,END)
    b=Fields.W.Symbols.bundle()
    names=('CurrentBankC','Mirror_PPUCTRL','Mirror_PPUMASK','ReloadCHRBank','HorizontalScroll','VerticalScroll','X5PublishChr')
    imports={name:Fields.W.address(b,name)for name in names}
    a=Compact.Base.Prior.Compiler.Joint.Kirby.V1.assemble(
        Compact.Base.Prior.Compiler.Joint.declarations(imports)+SOURCE,{'SY_ROM_BOOT':(START,END-START)})
    assert a['symbols']['SyRomBoot']==START
    a.update(slots={'SY_ROM_BOOT':(START,END-START)},imports=imports,source=SOURCE)
    return a


def main():
    p=program();blob=p['images']['SY_ROM_BOOT']
    q=dict(passed=True,source_only=True,installed=False,allocator_grant=False,
        source_SHA256=H(Path(__file__).read_bytes()),bytes=len(blob),conditional_retired_span=[START,END],
        unused_conditional_bytes=END-START-len(blob),entry=p['symbols']['SyRomBoot'],
        done=p['symbols']['SyRomBootDone'],imports=p['imports'],
        scope='Assembled cold-reset-only bootstrap. SavescallerZP00/01,hardwareC,reload,PPUCTRL; copies/verifies1KiB and checks decoder/kernel entry bytes before call. RestoresCHR/scroll and originalSunnyGlobalInitsemantics. No CPU/IRQ/game qualification yet; only space after compactwidebody is conditional.')
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('Sunny ROM bootstrap',q['bytes'],'remaining',q['unused_conditional_bytes'])


if __name__=='__main__':main()
