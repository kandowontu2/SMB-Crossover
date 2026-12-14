"""Select the Prince player through the former Mega Man 3 music window."""
from compose_metal_music_1213 import ROOT,ROM,H,off,JR,assemble,Menu,R
import component_prince_music_1213 as Pr
import component_mm3_merge_1213 as Merge
PARENT='035fc60aa62f1f79946622b2a6925e166504ae6c16e38450e038277e7ee4a49f'
OUT=ROOT/'build/prince-route-1213'
TRACKS=(0,5,6,4,3,2,4,1,1,3,3,1,3,4)
GATE="""
.segment "GATE"
 cmp #10
 beq Ninja
 cmp #9
 bne Legacy
 jmp $c4ce
Legacy:
 jmp $c4e3
Ninja:
 lda $5fe5
 and #$44
 cmp #$40
 bne Legacy
Mount:
 lda #$8e
 sta $5115
 jmp $a140
Family:
 lda $6002
 cmp #21
 beq Mount
 cmp #33
 beq Mount
 cmp #35
 beq Mount
 cmp #38
 beq Mount
 cmp #39
 beq Mount
 jmp $c4b7
.segment "FRONT"
 lda $6002
 cmp #10
 beq Thomas
 cmp #21
 beq Local
 cmp #35
 beq Storm
 cmp #38
 beq Prince
 lda #$92
 sta $5116
 jmp $dfa0
Local:
 jmp $a000
Storm:
 lda #$90
 sta $5116
 jmp $df3c
Thomas:
 lda #$f2
 sta $5116
 jmp $de97
Prince:
 lda #$90
 sta $5116
 jmp $df05
.segment "THOMAS"
 lda #$aa
 sta $5115
 jmp $a647
.segment "PRINCE"
 lda #$8b
 sta $5115
 jmp $b400
"""
def build(raw):
    assert H(raw)==PARENT
    image=Merge.build(raw)
    assert H(image)=='ffa4482854768a9adc1db0c7688e5059b18d3f89d2d97ccb56dbcd0076320507'
    rows=list(Menu.read_rows(raw))
    assert len(rows)==59
    rows.append(rows[13]|dict(name=JR.Labels.tiles('PRINCE PERSIA'),raw_id=38,variant_pointer=0x5fe5,variant_value=16))
    data=bytearray(Menu.apply(image,Menu.make(image,rows)['records']))
    assert list(Menu.read_rows(bytes(data)))==rows
    p=Pr.component(layout={'PR_CORE':(0xa000,4984)})
    z=p['symbols']
    src=''.join(f'{k}=${z[k]:04x}\n'for k in ('PrMusicInit','PrMusicCue','PrMusicTick'))
    host=R.SOURCE[R.SOURCE.index(' lda $0777'):].replace('$95','$a6')
    host=host[:host.index('Found:')]+host[host.index('Alex:'):].replace('Alex:','Found:')
    host=host.replace('lda #0\n jsr RcrMusicCue','jsr PrMusicInit').replace('RcrMusic','PrMusic')
    # The bonus room opens with the short fanfare, then switches to a
    # sustained theme. The same fanfare on a clear must finish normally.
    host=host.replace(' beq Tick',' beq Resume').replace('Found:\n lda Tracks,x','''Found:
 stx $6fc5
 lda Tracks,x
Play:''')
    host=host.replace('Stop:\n jsr PrMusicInit','Stop:\n lda #0\n sta $6fc5\n jsr PrMusicInit')
    host=host.replace('Acquire:\n jsr PrMusicInit','Acquire:\n lda #0\n sta $6fc5\n jsr PrMusicInit')
    host=host.replace('Tracks:', '''Resume:
 lda $6fc5
 cmp #4
 bne Tick
 lda $6f8c
 ora $6f8d
 ora $6f8e
 ora $6f8f
 and #1
 bne Tick
 sta $6fc5
 lda #5
 jmp Play
Tracks:''')
    parts=assemble(src+GATE+'.segment "HOST"\n'+host+','.join(map(str,TRACKS))+'\n',
                   {'GATE':(0xc118,61),'FRONT':(0xa140,64),'HOST':(0xb400,256),'THOMAS':(0xde97,8),'PRINCE':(0xdf05,8)})
    assert len(p['images']['PR_CORE'])<=4984
    for bank,pc,blob in [(50,0xc118,parts['images']['GATE']),
                         (50,0xc4b4,b'\x4c'+parts['symbols']['Family'].to_bytes(2,'little')),
                         (14,0xa140,parts['images']['FRONT']),(114,0xde97,parts['images']['THOMAS']),
                         (16,0xdf05,parts['images']['PRINCE']),
                         (11,0xb400,parts['images']['HOST']),(11,0xa000,p['images']['PR_CORE'])]:
        a=off(bank,pc)
        data[a:a+len(blob)]=blob
    return bytes(data),z

if __name__=='__main__':print(H(build(ROM.read_bytes())[0]))
