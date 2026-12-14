"""Add separate Rash and Zitz rows, sharing the native Battletoads player."""
import compose_rcr_music_1213 as River
from compose_rcr_music_1213 import ROOT,ROM,H,off,JR,assemble,Menu
PARENT=River.PARENT
OUT=ROOT/'build/bt-route-1213'
TRACKS=((3,13,4,11,1,18,11,10,10,18,18,10,18,1),
        (17,1,19,15,13,18,3,10,10,18,18,10,18,11))
assert len({cue for row in TRACKS for cue in row[:5]})==8
assert all(a!=b for a,b in zip(TRACKS[0][:5],TRACKS[1][:5]))
# BIT absolute consumes the River LDA immediate as a read of fixed PRG.
# Host entry defines the accumulator and flags before any use.
GATE="""
.segment "GATE"
 lda $6002
 cmp #21
 beq River
 cmp #33
 beq Toad
 jmp $c4b7
Toad:
 lda #$8f
 .byte $2c
River:
 lda #$8e
 sta $5115
 jmp $a000
"""
def build(raw):
    assert H(raw)==PARENT
    image,r=River.build(raw)
    result,z=append(image)
    return result,{**z,**{k:v for k,v in r.items() if k.startswith('RcrMusic')}}

def append(raw):
    import component_battletoads_extra_music_1213 as Bt
    rows=list(Menu.read_rows(raw))
    assert len(rows)==54
    for v,name in enumerate(('RASH','ZITZ')):
        rows.append(rows[13]|dict(name=JR.Labels.tiles(name),raw_id=33,variant_pointer=0x5fe8,variant_value=v*32))
    menu=Menu.make(raw,rows)
    data=bytearray(Menu.apply(raw,menu['records']))
    assert list(Menu.read_rows(bytes(data)))==rows
    a=off(99,0xad80)
    assert data[a:a+320]==raw[a:a+320]
    p=Bt.component()
    for k,buf in p['images'].items():
        pc,size=p['layout'][k]
        bank=15 if pc<0xc000 else 16
        assert len(buf)<=size and (0xa0c8<=pc<pc+size<=0xb000 or 0xc000<=pc<pc+size<=0xd000)
        a=off(bank,pc)
        data[a:a+len(buf)]=buf
    z=p['symbols']
    src=''.join(f'{k}=${z[k]:04x}\n'for k in ('BtMusicInit','BtMusicCue','BtMusicTick'))
    host=River.SOURCE[River.SOURCE.index('.segment "HOST"'):].replace('$92','$90').replace('$95','$a1')
    host=host.replace('lda $5fed','lda $5fe8\n and #$20').replace('lda #0\n jsr RcrMusicCue','jsr BtMusicInit').replace('RcrMusic','BtMusic')
    src+=GATE+host+','.join(map(str,sum(TRACKS,())))+'\n'
    parts=assemble(src,{'GATE':(0xc13c,25),'HOST':(0xa000,200)})['images']
    for key,b,pc in [('GATE',50,0xc13c),('HOST',15,0xa000)]:
        a=off(b,pc)
        data[a:a+len(parts[key])]=parts[key]
    return bytes(data),z

if __name__=='__main__':
    print(H(build(ROM.read_bytes())[0]))
