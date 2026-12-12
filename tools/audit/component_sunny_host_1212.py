"""Standalone Sunny crossover cue dispatcher; in-memory only, no ROM writer."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/audit"))
sys.path.insert(0, str(ROOT / "tools/reference"))
import component_sunny_native_1212 as Native

HOST_ORIGIN = 0xC43D
HOST_LIMIT = 0xC800
HOST_BYTES = HOST_LIMIT - HOST_ORIGIN
PUBLIC_ENTRY = 0xD780
SOURCE_CUE_MAP = (0, 1, 2, 3, 4, 5, 4, 5, 3, 2, 3, 1)
CROSSOVER_ROLE_NAMES = tuple(f"Crossover adaptation choice {n}" for n in range(12))


def source_text():
    """Host source labels crossover roles separately from Sunny scene naming."""
    banks = [Native.Source.CUE_BANKS[cue] for cue in SOURCE_CUE_MAP]
    indices = [Native.Source.CUE_INDICES[cue] for cue in SOURCE_CUE_MAP]
    tags = [5 if bank == 12 else 6 for bank in banks]
    return f'''
.segment "SY_HOST"
SunnyHostDispatch:
 sta $7503
 php
 pha
 txa
 pha
 tya
 pha
 lda $7503
 cmp #$0c
 bcc HostChoose
 cmp #$80
 beq HostUpdate
 cmp #$81
 beq HostStop
 jmp HostReturn
HostChoose:
 tay
 lda #$00
 ldx #$00
HostClearPage:
 sta $7400,x
 inx
 bne HostClearPage
 ldx #$00
HostClearTail:
 sta $7500,x
 inx
 cpx #$04
 bne HostClearTail
 tya
 sta $7503
 jsr HostSetFields
 lda #$17
 sta $7501
 lda #$cd
 sta $7502
 cld
 clc
 clv
 lda #$80
 ldx #$00
 ldy #$80
 jsr ${PUBLIC_ENTRY:04X}
 jsr HostSetFields
 lda #$b1
 sta $7501
 lda #$cd
 sta $7502
 cld
 clc
 clv
 lda $74f5
 ldx #$00
 ldy #$00
 jsr ${PUBLIC_ENTRY:04X}
 jmp HostReturn
HostUpdate:
 lda #$73
 sta $7501
 lda #$ce
 sta $7502
 cld
 clc
 clv
 lda #$00
 ldx #$00
 ldy #$00
 jsr ${PUBLIC_ENTRY:04X}
 jmp HostReturn
HostStop:
 lda #$73
 sta $7501
 lda #$cd
 sta $7502
 cld
 clc
 clv
 lda #$00
 ldx #$00
 ldy #$00
 jsr ${PUBLIC_ENTRY:04X}
HostReturn:
 pla
 tay
 pla
 tax
 pla
 plp
 rts
HostSetFields:
 ldx $7503
 lda HostBank,x
 sta $74f0
 sta $74f4
 lda HostSong,x
 sta $74f5
 lda HostTag,x
 sta $74f6
 rts
HostBank:
 .byte {','.join(f'${v:02x}' for v in banks)}
HostSong:
 .byte {','.join(f'${v:02x}' for v in indices)}
HostTag:
 .byte {','.join(f'${v:02x}' for v in tags)}
'''


def component():
    """Assemble the standalone host image without writing files or invoking tools."""
    source = source_text()
    assembler = Native.Mixer.Joint.Kirby.V1.assemble
    assembled = assembler(source, {"SY_HOST": (HOST_ORIGIN, HOST_BYTES)})
    image = assembled["images"]["SY_HOST"]
    assert len(image) <= HOST_BYTES
    return dict(image=image, symbols=assembled["symbols"], source=source,
        slot=(HOST_ORIGIN, len(image)), source_cue_map=SOURCE_CUE_MAP,
        crossover_role_names=CROSSOVER_ROLE_NAMES,
        banks=tuple(Native.Source.CUE_BANKS[cue] for cue in SOURCE_CUE_MAP),
        song_indices=tuple(Native.Source.CUE_INDICES[cue] for cue in SOURCE_CUE_MAP),
        score_tags=tuple(5 if Native.Source.CUE_BANKS[cue] == 12 else 6 for cue in SOURCE_CUE_MAP))
