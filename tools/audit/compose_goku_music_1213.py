"""Append Goku to the real browser and route Arthur's alternate into C47."""
import component_goku_menu_1213 as Menu
import component_goku_music_1213 as G
import check_music_space_1213 as Space
import compose_quick_music_1213 as Q
from compose_quick_music_1213 import H,off,ROOT,Host,patch

OUT=ROOT/'build/goku-route-1213'
ADAPTER='''
.segment "GK"
 lda $7307
 cmp #8
 bne Play
 lda $73c9
 cmp #44
 beq Active
Legacy:
 lda #$a6
 jmp $9a06
Play:
 bit $5fe5
 bpl Legacy
Active:
 lda $6f37
 cmp #24
 bne Init
 lda $727d
 cmp #24
 beq Ready
Init:
 lda #24
 sta $6f37
 jsr $dce5
Ready:
 lda $0777
 and #1
 tay
 lda $0101
 and #$40
 bne Star
 lda $0101
 bne Frame
 lda $6fc7
 cmp #1
 bne Frame
Star:
 iny
 iny
Frame:
 lda $0101
 ldx $0102
 jsr $dda6
 lda #0
 sta $0101
 sta $0102
 sta $0103
 sta $0104
 sta $0105
 lda #$a6
 jmp $9a0c
'''

def compose(raw):
    assert H(raw)==Menu.PARENT
    out=bytearray(Menu.apply(Space.move(raw)))
    core=G.component(0xc800)
    body=core['images']['DRAGON_POWER_AUDIO']
    assert len(body)==0x16b9 and core['symbols']['GkMusicFrame']==0xdda6
    entry=0xc800+len(body)
    bridge=G.assemble(ADAPTER,{'GK':(entry,0xe000-entry)})['images']['GK']
    start=off(47,0xc800)
    assert out[start:start+6144]==Space.FF.Joint.source_music(start,6144)
    out[start:start+len(body+bridge)]=body+bridge
    dispatch=f''' cmp #24
 bne Normal
 lda #${(entry-1)>>8:02x}
 pha
 lda #${(entry-1)&255:02x}
 pha
 lda #$af
 jmp $9a0c
Normal:
 cmp #15'''
    def host(source):
        with patch.object(Host,'SOURCE',source):
            return Host.program(True)['images']['QM']
    old=host(Q.SOURCE)
    new=host(Q.SOURCE.replace(' cmp #15',dispatch,1))
    pos=off(50,Host.START)
    assert out[pos:pos+len(old)]==old
    original=Host.Selector.Dw.program()['old']['source_payload']
    i=Host.START-0xa000
    assert out[pos+len(old):pos+len(new)]==original[i+len(old):i+len(new)]
    out[pos:pos+len(new)]=new
    return bytes(out)
