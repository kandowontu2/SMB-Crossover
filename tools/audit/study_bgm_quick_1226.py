"""Measure refactored dispatch, fragment lengths and literal handling."""
import study_bgm_layout_1226 as base
import install_bgm_visible_1226 as installed
from unittest.mock import patch
from pathlib import Path

def refactor(t):
    def cut(a,b,s):
        nonlocal t
        i=t.index(a)
        j=t.index(b,i)
        t=t[:i]+s+t[j:]
    # The caller's Y holds the tag through the entire bootstrap.
    cut('Dispatch:\n',' lda #248\n','''Dispatch:
 stx $04
 stx $da26
 stx $da27
 tya
 tax
''')
    # A two-byte immediate dispatch keeps linear and fragmented readers apart.
    cut('Legacy:\n',' lda #0\n sta $da2b','''Legacy:
 lda #$38
 sta Fetch
''')
    t=t.replace('Fetch:\n','Fetch:\n clc\n bcs Direct\n').replace(' dec $da26\n jmp Byte',' dec $da26\nDirect:\n jmp Byte')
    # Store the physical 128-byte chunk index directly in the split table.
    t=t.replace(' lda High-3,x\n asl\n ora #248\n',' lda High-3,x\n')
    t=t.replace('High: .byte 2,0,2','High: .byte 253,248,252')
    t=t.replace('Low: .byte 169,35,58','Low: .byte 169,163,186')
    t=t.replace(' jsr Offset\n jmp Score',' sta $01\n jmp Score')
    cut('Offset:\n','Fetch:\n','')
    cut(' lda Meta,x\n lsr',' cpx #16',''' lda Meta,x
 lsr
 lsr
 lsr
 lsr
 ora #248
 sta $02
 lda Meta,x
 asl
 asl
 asl
 and #224
 pha
 ora #128
 sta $01
 pla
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
''')
    t=t.replace(' tax\nLit:\n',''' tax
 cmp $da26
 bcs Lit
 adc $01
 bmi Lit
 bcs Lit
 sta Last+1
 txa
 eor #255
 adc $da26
 sta $da26
 ldx $01
Fast:
 lda $3000,x
 sta ($04),y
 iny
Last:
 cpx #0
 inx
 bcc Fast
 stx $01
 bcs Advance
Lit:
''')
    t=t.replace(' cmp #2\n beq Loaded\n cmp #1\n beq Score',' cmp #2\n beq Loaded\n bcc Score')
    t=t.replace(' ldy #0\n sty $d8cb',' sty $d8cb')
    t=t.replace(' lda #2\n sta $da2b',' inc $da2b')
    cut(' lda #0\n sta $da2b','Core:\n',''' lda #52
 cpx #1
 beq Core
 lda #220
 cpx #2
 bne Core
 dec $da2b
 lda #111
''')
    t=t.replace(' tya\n tax\n lda #248',' lda #248').replace(' cpx #6\n bcc LowTags\n jmp Extended\nLowTags:\n cpx #0\n bne Legacy',' tya\n tax\n beq Sunny\n cmp #6\n bcc Legacy\n jmp Extended\nSunny:')
    t=t.replace(' sta $01\n jmp Score',' sta $01\n bmi Score').replace(' sta $d8ab\n jmp Loaded',' sta $d8ab\n bmi Loaded')
    i=t.index('Original:\n');j=t.index('Legacy:\n',i)
    original=t[i:j]
    t=t[:i]+t[j:]
    t=t.replace('Lower: .byte',original+'Lower: .byte')
    t=t.replace(' bcc Legacy\n jmp Extended\nSunny:', ' bcs Extended\n bcc Legacy\nSunny:')
    t=t.replace(' sta Fetch\n',' sta Fetch\n sta LitLimit+1\n').replace(' tax\n cmp $da26',' tax\nLitLimit:\n cmp $da26')
    t=t.replace(' cpx #1\n beq Core',' dex\n beq Core').replace(' cpx #2\n bne Core',' dex\n bne Core')
    if '$df68,x' in base.SOURCE:
        t=t.replace('$3000,x','$df68,x')
    return t


def plan(raw):
    text=refactor(base.SOURCE)
    with patch.object(base,'SOURCE',text):
        result=base.plan(raw)
    # The legacy literal-limit operand points to the immutable A9 opcode
    # at DA38. Any token 0..127 is less than A9. The chained paths always
    # remount the pristine reader and use the live fragment count instead.
    assert result['images']['EXT'][0x38-0x2c]==0xa9
    assert len(result['images']['EXT'])==466
    return result


def candidate(raw):
    parent=installed.inverse(raw)
    saved=base.plan
    def swap(r):
        with patch.object(base,'plan',saved):
            return plan(r)
    with patch.object(base,'plan',swap):
        image,z=installed.private.trial(parent)
    start=1048592+493*1024+512
    assert image[:start]==raw[:start] and image[start+510:]==raw[start+510:]
    return image,z


if __name__=='__main__':
    raw=installed.ROM.read_bytes()
    print(base.H(candidate(raw)[0]))
