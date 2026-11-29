"""069a shared renderer: keep hot X branches within one page.

The cold clipped-cell loop follows the return tail. Its relocation funds the
exact signed-negative-Y check without moving the positive-X branch across a
CPU page. No palette, OAM or caller state changes; no extra allocation.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import compose_shared_metasprite_loop_1129 as Base

PARENT=Base.PARENT
CANDIDATE='946474d0f46be85aab7c1587f8985314a2d401fa576ef31e1596291bd67bb892'
H=lambda b:sha256(b).hexdigest()


def worker():
    text='''
 ldx $06de
 ldy #0
 lda ($03),y
 bne Header
 clc
 rts
Header:
 tay
 and #3
 beq Valid
Rejected:
 tya
 ldy #0
 ora #0
 clc
 rts
Valid:
 tya
 clc
 adc $06de
 bcs Rejected
 lda $6c0b
 beq RotationReady
 txa
 adc $6c08
 tax
RotationReady:
 tya
 bmi Skip4
RenderLoop:
 clc
 lda ($03),y
 bpl PositiveX
 adc $07
 sta $0203,x
 lda $08
 adc #$ff
 beq ContinueX
 bne Skip4
PositiveX:
 adc $07
 sta $0203,x
 lda $08
 adc #0
 bne Skip4
ContinueX:
 dey
 clc
 lda ($03),y
 bpl PositiveY
 adc $09
 sta $0200,x
 lda $0a
 adc #$fe
 beq ContinueY
 cmp #$7f
 bne Skip3
 clv
 beq Skip3
PositiveY:
 adc $09
 sta $0200,x
 lda $0a
 adc #0
 cmp #1
 bne Skip3
ContinueY:
 dey
 lda ($03),y
 bit PaletteMask
 beq AllowPalette
 lda $06
 and #$fc
 ora ($03),y
 bne WritePalette
AllowPalette:
 ora $06
WritePalette:
 and #$f3
 sta $0202,x
 dey
 lda ($03),y
 sta $0201,x
 inx
 inx
 inx
 inx
 dey
 bne RenderLoop
LoopEnded:
 txa
 ldy $6c0b
 beq StoreCursor
 sec
 sbc $6c08
 ldy #0
StoreCursor:
 sta $06de
 sec
 rts
Skip4:
 dey
Skip3:
 dey
 dey
 lda #$f8
 sta $0200,x
 inx
 inx
 inx
 inx
 dey
 beq LoopEnded
 jmp RenderLoop
'''
    code,labels=Base.Asm.assemble(text,Base.START,{'PaletteMask':Base.END-1})
    assert len(code)<=len(Base.OLD)-1
    code+=b'\xea'*(len(Base.OLD)-1-len(code))+b'\x20'
    assert len(code)==len(Base.OLD)
    # BPL follows CLC/LDA(offset). Its source and target pages must agree.
    x_branch=labels['RenderLoop']+3
    assert (x_branch+2)//256==labels['PositiveX']//256
    y_branch=labels['ContinueX']+4
    assert (y_branch+2)//256==labels['PositiveY']//256
    return code,labels,dict(bytes=len(code),worker_SHA256=H(code),
        source_SHA256=H(text.encode()),labels=labels,new_RAM=0,new_PRG_or_CHR_bytes=0,
        positive_X_BPL_PC=x_branch,positive_X_BPL_no_page_cross=True,
        positive_Y_BPL_PC=y_branch,positive_Y_BPL_no_page_cross=True,
        visible_negative_Y_saving=2,positive_Y_math_unchanged=True,
        header_saving=1,nonrotated_return_saving=2,
        nonfinal_clipped_cell_extra_cycles=2,last_clipped_cell_saving=2,
        full_V_overflow_preserved=True)


def transform(raw,reverse=False):
    new=worker()[0]
    before,after=(new,Base.OLD)if reverse else(Base.OLD,new)
    assert len(raw)==2097168 and raw[Base.OFFSET:Base.OFFSET+len(before)]==before
    return raw[:Base.OFFSET]+after+raw[Base.OFFSET+len(before):]


def compose(raw):
    assert H(raw)==PARENT
    image=transform(raw)
    if CANDIDATE:assert H(image)==CANDIDATE
    return image


def inverse(image):
    raw=transform(image,True)
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def check(parent,image):
    with patch.object(Base,'inverse',inverse):proof=Base.check(parent,image)
    return proof


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    parent=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    image=compose(parent)
    proof=check(parent,image)
    proof.update(parent_SHA256=H(parent),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),base_check_source_SHA256=H(Path(Base.__file__).read_bytes()),
        native_worker=worker()[2],patch=dict(physical_PRG=Base.BANK,CPU_half_open=[Base.START,Base.END],
            file_offset=Base.OFFSET,before=Base.OLD.hex(),after=worker()[0].hex()),
        outputs=2,installed=False)
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('SHARED_RENDERER_REFLOW '+json.dumps({k:v for k,v in proof.items()if k not in('native_worker','patch')}),flush=True)
