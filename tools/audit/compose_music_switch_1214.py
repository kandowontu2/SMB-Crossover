"""Private constructor hooks. Host tests use padded fixture banks, never distributed."""
import component_fast_music_1214 as F
import component_music_switch_1214 as S
from compact_z2_music_pages_1214 import build,ROM,START,END,H,ROOT
from component_music_archive_1213 import off,assemble
OUT=ROOT/'build/switch-native-1214'
# Route existing far calls through a tail call which preserves caller A.
# While the direct loader runs no other bank client may preempt the RAM window.
SOURCE="""
.segment "HOOK"
Browser:
 pha
 lda $7308
 and #$90
 cmp #$80
 bne ButtonDone
 lda $73ca
 bne ButtonDone
 lda $73c9
 cmp #42
 beq NeedSunny
 cmp #FirstRow
 bcc ButtonDone
 cmp #PastRow
 bcs ButtonDone
 lda #1
 bne Prep
NeedSunny:
 lda #0
Prep:
 jsr LoadIfNeeded
ButtonDone:
 pla
 sta $016a
 lda #$3e
 sta $016c
 lda #$a1
 sta $016d
 lda #$e3
 jmp $015a
Game:
 pha
 lda $6002
 cmp #23
 beq GameSunny
 cmp #31
 bne Confirm
 lda #1
 bne GameLoad
GameSunny:
 lda #0
GameLoad:
 jsr LoadIfNeeded
Confirm:
 pla
 sta $016a
 lda #$58
 sta $016c
 lda #$be
 sta $016d
 lda #$94
 jmp $015a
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
 sta $7da1
 sta $5116
 lda $dff1
 cmp #$59
 bne CacheExit
 lda $dff2
 cmp #11
 bne CacheExit
 tsx
 lda $0104,x
 tay
 lda $dff0
 cmp Tags,y
 bne Cold
CacheExit:
 jmp Restore
Cold:
 lda $0779
 and #$7b
 sta $2000
 lda #0
 sta $2001
 sta $4015
 lda $00
 pha
 lda $01
 pha
 lda $02
 pha
 lda $03
 pha
 tya
 jsr $a2ec
 pla
 sta $03
 pla
 sta $02
 pla
 sta $01
 pla
 sta $00
 lda $0146
 pha
 lda #0
 sta $0146
 sta $016a
 lda #$3d
 sta $016c
 lda #$a0
 sta $016d
 lda #$be
 jsr $015a
 pla
 sta $0146
 bit $2002
Vblank:
 bit $2002
 bpl Vblank
 lda $0742
 sta $2005
 lda $0743
 sta $2005
 lda $077a
 sta $2001
 lda $0779
 sta $2000
Restore:
 pla
 sta $7da1
 sta $5116
 pla
 tay
 pla
 tax
 pla
 plp
 rts
Tags:
 .byte $53,$43
"""
def mount(raw,banks,first,past):
    payload=b''.join(map(F.encode,banks))
    assert len(payload)<=END-START,len(payload)
    data,_=build(raw,payload.ljust(END-START,b'\0'))
    data=bytearray(data)
    stream=S.component()['images']['STREAM']
    assert len(stream)<=0xa430-0xa2ec
    q=assemble(f'FirstRow={first}\nPastRow={past}\n'+SOURCE,{'HOOK':(0xa430,0xa77b-0xa430)})
    for pc,blob in [(0xa2ec,stream),(0xa430,q['images']['HOOK'])]:
        at=off(14,pc)
        data[at:at+len(blob)]=blob
    for pc,label,expected in [(0xa778,'Browser','a93e8d6c01a9a18d6d01a9e3205a01'),(0xa81b,'Game','a9588d6c01a9be8d6d01a994205a01')]:
        at=off(66,pc)
        assert data[at:at+15]==bytes.fromhex(expected)
        target=q['symbols'][label]
        data[at+1]=target&255
        data[at+6]=target>>8
        data[at+11]=0x8e
    return bytes(data),q['symbols']
def fixture():
    src=F.D.CF.SOURCE.read_bytes()
    assert H(src)==F.D.CF.SOURCE_SHA
    return mount(ROM.read_bytes(),[src[i:i+5200].ljust(8192,b'\0')for i in (0x10010,0x12010)],60,61)
if __name__=='__main__':
    image,symbols=fixture()
    print(H(image),symbols)
