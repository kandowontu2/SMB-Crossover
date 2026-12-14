"""Metal Storm uses the upper half of the newly consolidated PRG16."""
from compose_bubble_music_1213 import ROOT,ROM,H,off,JR,assemble,Menu,R
import component_metal_storm_music_1213 as MS
PARENT='a1609d86b8653ed3ddcb7bf8b2830095b396e4b66b8eb2529ed871e721df6789'
OUT=ROOT/'build/metal-route-1213'
TRACKS=(48,49,50,51,53,60,55,60,56,57,57,56,57,55)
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
 lda #$aa
 sta $5115
 jmp $a642
Family:
 lda $6002
 cmp #21
 beq Mount
 cmp #33
 beq Mount
 cmp #35
 beq Mount
 cmp #39
 beq Mount
 jmp $c4b7
Mount:
 lda #$8e
 sta $5115
 jmp $a140
.segment "FRONT"
 lda $6002
 cmp #21
 beq Local
 cmp #35
 beq Storm
 lda #$92
 sta $5116
 jmp $dfa0
Local:
 jmp $a000
Storm:
 lda #$90
 sta $5116
 jmp $df3c
"""
def build(raw):
    assert H(raw)==PARENT
    rows=list(Menu.read_rows(raw))
    assert len(rows)==58
    rows.append(rows[13]|dict(name=JR.Labels.tiles('METAL STORM'),raw_id=35,variant_pointer=0x5fe5,variant_value=2))
    data=bytearray(Menu.apply(raw,Menu.make(raw,rows)['records']))
    assert list(Menu.read_rows(bytes(data)))==rows
    p=MS.component()
    assert set(TRACKS)==set(MS.SONGS)
    z=p['symbols']
    src=''.join(f'{k}=${z[k]:04x}\n'for k in ('MsMusicInit','MsMusicCue','MsMusicTick'))
    host=R.SOURCE[R.SOURCE.index(' lda $0777'):].replace('$95','$a3')
    host=host[:host.index('Found:')]+host[host.index('Alex:') :].replace('Alex:','Found:')
    host=host.replace('lda #0\n jsr RcrMusicCue','jsr MsMusicInit').replace('RcrMusic','MsMusic')
    parts=assemble(src+GATE+'.segment "HOST"\n'+host+','.join(map(str,TRACKS))+'\n',
                   {'GATE':(0xc118,61),'FRONT':(0xa140,64),'HOST':(0xdf3c,196)})
    a=off(50,0xc4c6)
    assert data[a:a+8]==bytes.fromhex('4c18c1eac909d015')
    assert len(parts['images']['GATE'])==61
    assert len(p['images']['MS_IMAGE'])<=3900
    for bank,pc,blob in [(50,0xc118,parts['images']['GATE']),
                         (50,0xc4c6,bytes.fromhex('c90ff01e4c18c1ea')),
                         (50,0xc4b4,b'\x4c'+parts['symbols']['Family'].to_bytes(2,'little')),
                         (14,0xa140,parts['images']['FRONT']),
                         (16,0xdf3c,parts['images']['HOST']),(16,0xd000,p['images']['MS_IMAGE'])]:
        a=off(bank,pc)
        data[a:a+len(blob)]=blob
    return bytes(data),z

if __name__=='__main__':print(H(build(ROM.read_bytes())[0]))
