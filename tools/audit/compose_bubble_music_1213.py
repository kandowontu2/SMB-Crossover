"""Bubble Bobble shares physical bank 15 with the Battletoads player."""
import compose_thomas_music_1213 as Thomas
import compose_rcr_music_1213 as R
from compose_thomas_music_1213 import ROOT,ROM,H,off,JR,assemble,Menu
import component_bubble_music_1213 as BB
PARENT='628ad089935a946cec4f77a37324abff123339550868633cc01c9919da13124b'
OUT=ROOT/'build/bb-route-1213'
TRACKS=((28,29,30,31,34,33,31,32,32,33,32,32,34,31),
        (31,30,34,28,29,33,28,32,32,33,32,32,34,28))
# The non-Thomas raw 10 case always failed CMP #9 and went directly to C4E3.
GATE=Thomas.GATE.split('.segment "HOST"')[0].replace(' lda #10\n jmp $c4ca',' jmp $c4e3')+"""
Family:
 lda $6002
 cmp #21
 beq Mount
 cmp #33
 beq Mount
 cmp #39
 beq Mount
 jmp $c4b7
Mount:
 lda #$8e
 sta $5115
 jmp $a140
.segment "BRIDGE"
 lda #$8f
 sta $5115
 lda $6002
 cmp #33
 beq Toad
 jmp $b000
Toad:
 jmp $a000
"""
def compose(raw):
    rows=list(Menu.read_rows(raw))
    assert len(rows)==56
    for v,name in enumerate(('BUB','BOB')):
        rows.append(rows[13]|dict(name=JR.Labels.tiles(name),raw_id=39,variant_pointer=0x5fe8,variant_value=v*128))
    data=bytearray(Menu.apply(raw,Menu.make(raw,rows)['records']))
    assert list(Menu.read_rows(bytes(data)))==rows
    p=BB.component()
    z=p['symbols']
    src=''.join(f'{k}=${z[k]:04x}\n'for k in ('BbMusicInit','BbMusicCue','BbMusicTick','BbMusicStop'))
    host=R.SOURCE[R.SOURCE.index(' lda $0777'):].replace('$95','$a7').replace('lda $5fed\n beq Alex','lda $5fe8\n bpl Alex')
    host=host.replace('lda #0\n jsr RcrMusicCue','jsr BbMusicStop').replace('RcrMusic','BbMusic')
    # C18 remains resident for the Bubble player. Store only timed area
    # cues for restart, never the event jingles or the stop command.
    host=host.replace('Tracks:', '.segment "BRIDGE"\nTracks:')
    host=host.replace(' lda Tracks,x',''' lda Tracks,x
 sta $6f79
Replay:''').replace('Stop:\n jsr BbMusicStop','Stop:\n lda #0\n sta $6f79\n jsr BbMusicStop')
    host=host.replace(' beq Tick',' bne Area\n jmp Resume\nArea:')
    host=host.replace(' jsr BbMusicInit',' jsr BbMusicInit\n lda #0\n sta $6f79')
    # Re-use the installed RCR host with its original absolute references.
    a=off(14,0xa000)
    assert data[a:a+5]==bytes.fromhex('a9928d1651')
    src+=GATE+'.segment "HOST"\n'+host+','.join(map(str,sum(TRACKS,())))+"""
Resume:
 lda $6f4d
 ora $6f57
 ora $6f61
 ora $6f6a
 bne Continue
 lda $6f79
 cmp #29
 beq Again
 cmp #30
 bne Continue
Again:
 jmp Replay
Continue:
 jmp Tick
"""
    src+="""
.segment "FRONT"
 lda $6002
 cmp #21
 beq Local
 lda #$92
 sta $5116
 jmp $dfa0
Local:
 jmp $a000
"""
    parts=assemble(src,{'GATE':(0xc118,61),'BRIDGE':(0xdfa0,96),'FRONT':(0xa140,64),'HOST':(0xb000,150)})
    gate=parts['images']['GATE']
    assert gate[-3:]==bytes.fromhex('4c40a1')
    for bank,pc,blob in [(50,0xc118,gate),
                         (50,0xc4b4,b'\x4c'+parts['symbols']['Family'].to_bytes(2,'little')),
                         (14,0xa140,parts['images']['FRONT']),(18,0xdfa0,parts['images']['BRIDGE']),
                         (15,0xb000,parts['images']['HOST']),(15,0xb096,p['images']['BB_CORE'])]:
        a=off(bank,pc)
        assert bank!=15 or pc+len(blob)<=0xc000
        data[a:a+len(blob)]=blob
    return bytes(data),z

def build(raw):
    import component_metroid_merge_1213 as M
    assert H(raw)==PARENT
    return compose(M.build(raw))

if __name__=='__main__':print(H(build(ROM.read_bytes())[0]))
