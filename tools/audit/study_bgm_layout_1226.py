"""Unallocated design. Assembly size experiment only, no ROM output."""
from study_bgm_burst_1226 import assemble
from pathlib import Path
from check_bgm_bank_fit_1226 import H,PIN
import json
# Virtual cache address used solely to measure absolute addressing.
SOURCE="""
.segment "LOAD"
LoadIfNeeded:
 php
 sei
 pha
 txa
 pha
 tya
 pha
 lda $7da1
 pha
 lda #4
 jsr $80c2
 lda $dff1
 cmp #$59
 bne Restore
 lda $dff2
 cmp #11
 bne Restore
 tsx
 ldy $0104,x
 lda $dff0
 cmp Tags,y
 bne Cold
Restore:
 pla
 jsr $80c2
 pla
 tay
 pla
 tax
 pla
 plp
 rts
Cold:
 lda $0779
 and #$7b
 sta $2000
 ldx #7
SaveZ:
 lda $00,x
 pha
 dex
 bpl SaveZ
 inx
 stx $4015
 lda $7307
 eor #8
 ora $0771
 sta $00
 beq Visible
 stx $2001
Visible:
 tya
 jsr Route
 tax
PopZ:
 pla
 sta $00,x
 inx
 cpx #8
 bne PopZ
 lda $0146
 pha
 lda #1
 sta $0146
 jsr $8092
 pla
 sta $0146
 bit $2002
 jsr Wait
 lda $0742
 sta $2005
 lda $0743
 sta $2005
 lda $0771
 bne SkipDMA
 sta $2003
 lda #2
 sta $4014
SkipDMA:
 lda $077a
 sta $2001
 lda $0779
 sta $2000
 jmp Restore
Tags: .byte 83,67,77,49,50,51,90,71,97,98,99,100,101,102,103,104
Route:
 pha
 stx $dff0
 lda #1
 sta $da2b
 lda #237
 sta $da2a
 lda #252
 sta $02
 lda #128
 sta $01
PageOne:
 jsr Byte
 sta $da2c,x
 inx
 bne PageOne
 ldx #46
PageTwo:
 jsr Byte
 sta $dafe,x
 inx
 bne PageTwo
 ldx #44
PageMeta:
 jsr Byte
 cpx #20
 bcc SplitStore
 sta $d753,x
 bcs MetaDone
SplitStore:
 sta $d942,x
MetaDone:
 dex
 bne PageMeta
 jmp Dispatch
Wait:
 bit $2002
 bpl Wait
 rts
.segment "SUN"
Byte:
 stx $03
 ldx $01
 bpl Cached
 bit $2002
 lda $da2b
 sta $5130
 lda $da2a
 ldx $00
 bne Both
 jsr Wait
 bmi BGOnly
Both:
 sta $5127
BGOnly:
 sta $512b
 lda $02
 lsr
 and #31
 sta $2006
 lda #0
 tax
 ror
 sta $2006
 lda $2007
Copy:
 lda $2007
 sta $3000,x
 inx
 bpl Copy
 lda #0
 sta $5130
 sta $2005
 sta $2005
 lda #7
 sta $512b
 lda #$28
 sta $2000
 inc $02
 bne Same
 lda #248
 sta $02
 inc $da2a
Same:
 txa
 eor $01
 tax
Cached:
 lda $3000,x
 inx
 stx $01
 ldx $03
 rts
.segment "EXT"
Dispatch:
 pla
 pha
 tax
 lda #0
 sta $da26
 sta $da27
 sta $04
 lda #248
 sta $02
 lda #128
 sta $01
 cpx #6
 bcc LowTags
 jmp Extended
LowTags:
 cpx #0
 bne Legacy
 lda #234
 sta $da2a
 lda #2
 sta $da2b
 lda #252
 sta $02
 lda #227
 sta $01
 lda #$4c
 sta $d8ab
 lda #<Byte
 sta $d8ac
 lda #>Byte
 sta $d8ad
 lda #5
 jsr Original
 lda #6
 jsr Original
 lda #$ad
 sta $d8ab
 jmp Loaded
Original:
 sta $5113
 lda #$60
 sta $d8cc
 lda #$20
 sta $d8e8
 ldy #0
 sty $d8cb
 sty $d8e7
 jmp $d800
Legacy:
 lda #$4c
 sta Fetch
 lda #<Byte
 sta Fetch+1
 lda #>Byte
 sta Fetch+2
 lda #0
 sta $da2b
 lda #111
 cpx #2
 beq Core
 inc $da2b
 lda #52
 cpx #1
 beq Core
 lda #220
Core:
 sta $da2a
 lda #5
 jsr Decode
 pla
 pha
 cmp #2
 beq Loaded
 cmp #1
 beq Score
 tax
 lda Pages-3,x
 sta $da2a
 lda High-3,x
 asl
 ora #248
 sta $02
 lda Low-3,x
 jsr Offset
 jmp Score
Extended:
 lda Starts-6,x
 pha
 and #127
 sta Index+1
 lda #5
 jsr Decode
 pla
 bpl Loaded
Score:
 lda #6
 jsr Decode
Loaded:
 pla
 tax
 lda Tags,x
 sta $dff0
 lda #0
 sta $5113
 rts
Offset:
 pha
 ora #128
 sta $01
 pla
 bpl Even
 inc $02
Even:
 rts
Fetch:
 lda $da26
 bne Read
 lda $da27
 beq Refill
 dec $da27
Read:
 dec $da26
 jmp Byte
Refill:
 txa
 pha
Index:
 ldx #0
 lda Meta,x
 and #3
 sta $da2b
 lda Lower,x
 sta $da2a
 lda Meta,x
 lsr
 lsr
 lsr
 lsr
 lsr
 asl
 ora #248
 sta $02
 lda Meta,x
 and #28
 asl
 asl
 asl
 jsr Offset
 eor #255
 clc
 adc #1
 sta $da26
 php
 lda $02
 lsr
 eor #127
 plp
 adc #0
 sta $da27
 cpx #16
 bcc Prior
 jsr Byte
 sta $da26
 jsr Byte
 sta $da27
 jsr Byte
 sta Lower,x
 jsr Byte
 sta Meta,x
 jmp Ready
Prior:
 inc Index+1
Ready:
 pla
 tax
 jmp Fetch
Decode:
 sta $5113
 lda #$60
 sta $05
Next:
 ldy #0
 jsr Fetch
 ora #0
 bmi Match
 tax
Lit:
 jsr Fetch
 sta ($04),y
 iny
 dex
 bpl Lit
 bmi Advance
Match:
 tax
 ora #$f0
 sta $07
 jsr Fetch
 clc
 adc $04
 sta $06
 lda $07
 adc $05
 sta $07
 txa
 lsr
 lsr
 lsr
 lsr
 sec
 sbc #5
 cmp #10
 bne Short
 jsr Fetch
Short:
 tax
Back:
 lda ($06),y
 sta ($04),y
 iny
 dex
 bne Back
Advance:
 tya
 clc
 adc $04
 sta $04
 bcc Next
 inc $05
 lda $05
 cmp #$80
 bne Next
 rts
Lower: .byte LOWER
.segment "AUX"
Meta: .byte META
.segment "SPLIT"
Starts: .byte STARTS
Pages: .byte 225,230,233
High: .byte 2,0,2
Low: .byte 169,35,58
"""
def plan(raw):
    assert H(raw)==PIN
    at=1048592+493*1024+512
    ext=raw[at:at+512]
    text=SOURCE
    for name,values in [('LOWER',ext[210:234]),('META',ext[467:491][::-1]),('STARTS',ext[500:510][::-1])]:
        text=text.replace(name,','.join(map(str,values)))
    obj=assemble(text,dict(LOAD=(0xa3e5,250),SUN=(0xa4f6,105),EXT=(0xda2c,466),AUX=(0xd767,25),SPLIT=(0xd943,22)))
    print({k:len(v) for k,v in obj['images'].items()})
    return obj

if __name__=='__main__':
    plan((Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes())
