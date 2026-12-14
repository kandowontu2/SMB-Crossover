"""Mount original Zelda II score and driver in the post-Sunny cold cache."""
import component_music_archive_1213 as A
import component_music_carriers_1213 as Carriers
import check_music_blanks_1213 as Blanks
import component_zelda2_music_1213 as Z
from compose_dkjr_music_1213 import H,off,ROOT,ROM,extend,assemble
PARENT='60a46a2b1d3ece2bb4fa1e19e7d4c768a90fdda3e4b0d0524e74ae82fe9b0adf'
OUT=ROOT/'build/zelda2-route-1213'
TRACKS=(2,4,14,12,7,5,15,24,24,6,17,24,6,15)
INDICES=tuple(Z.TRACKS.index(t) for t in TRACKS)
GATE='''
.segment "GATE"
 lda $73f8
 beq Classic
 lda #4
 sta $5115
 jmp $ac8f
Classic:
 lda #4
 cmp $727d
 beq Load
 sta $727d
 lda #0
 sta $727e
 sta $727f
 tax
ClearClassic:
 sta $6f3d,x
 sta $703d,x
 sta $704e,x
 inx
 bne ClearClassic
Load:
 ldy #16
Borrow:
 ldx $dd21,y
 lda $00,x
 sta $71dd,y
 lda $713d,y
 sta $00,x
 dey
 bpl Borrow
 lda #0
 sta $7280
 sta $e0
 lda $0771
 beq Silent
 lda $0777
 lsr a
 bcc Normal
Silent:
 jmp $dce2
Normal:
'''
HOST='''
.segment "ZHOST"
 lda #7
 sta $5116
 lda $0777
 and #1
 bne Restore
 lda $0101
 ora $0102
 bmi Stop
 lda $0102
 bne Event
 lda $0101
 bne Area
 lda $727d
 cmp #$84
 bne Ground
 lda $727f
 bne Clear
 beq Tick
Ground:
 lda #1
Area:
 ldx #0
 beq Find
Event:
 ldx #7
Find:
 lsr a
 bcs Select
 inx
 bne Find
Select:
 lda #$84
 sta $727d
 lda #0
 sta $727f
 lda Songs,x
 jsr Z2MusicInit
Tick:
 jsr Z2MusicTick
 jmp Clear
Stop:
 jsr Z2MusicStop
 lda #1
 sta $727f
Clear:
 lda #0
 sta $0101
 sta $0102
 sta $0103
 sta $0104
 sta $0105
Restore:
 lda #$9a
 jmp $9a0c
Songs:
'''

def build(raw):
    assert H(raw)==PARENT
    z=Z.split_component(dict(GuestFrameCounterSTA='Z2CallbackNoop1',GuestDmcInitSTA00X='Z2CallbackNoop2'))
    declarations=''.join(f'{k}=${v:04x}\n' for k,v in z['exports'].items())
    program=assemble(declarations+GATE+HOST+'.byte '+','.join(map(str,INDICES))+'\n',
        {'GATE':(0xdc00,85),'ZHOST':(0xac8f,136)})
    gate=bytes(program['images']['GATE']).ljust(85,b'\xea')
    chunks=z['chunks']+[dict(physical_bank=4,origin=0xac8f,data=bytes(program['images']['ZHOST']))]
    parts=A.prepare_parts(chunks)
    menu=extend(raw,'ZELDA II LINK',4,0x73f8,1)
    start=off(26,0xdc00)
    assert raw[start:start+6]==bytes.fromhex('ad0260cd7d72')
    menu[start:start+85]=gate
    aliases=Carriers.compose(Blanks.apply(bytes(menu)))
    return A.apply(aliases,parts),z,parts

if __name__=='__main__':
    image,z,parts=build(ROM.read_bytes())
    print(H(image),[(hex(pc),len(data)) for pc,data in parts],len(A.archive(parts)[1]))
