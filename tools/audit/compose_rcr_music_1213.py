"""Map the River City Ransom player only for Alex and Ryan."""
from compose_thomas_music_1213 import ROOT,ROM,H,off,JR,assemble,Menu
PARENT='797bde6e112f138dacc45ff92c448ba5c2378cf653879bd017d9dc01de83e813'
OUT=ROOT/'build/rcr-route-1213'
TRACKS=((2,7,4,6,8,14,13,16,19,15,14,19,15,9),
        (5,3,1,10,11,14,18,16,19,15,14,19,15,17))
assert len({cue for row in TRACKS for cue in row[:5]})==10
SOURCE="""
.segment "GATE"
 lda $6002
 cmp #21
 beq River
 jmp $c4b7
River:
 lda #$8e
 sta $5115
 jmp $a000
.segment "HOST"
 lda #$92
 sta $5116
 lda $0777
 and #1
 bne Restore
 lda $6f37
 cmp #$95
 bne Acquire
 cmp $727d
 beq Running
Acquire:
 jsr RcrMusicInit
 lda #$95
 sta $6f37
 sta $727d
Running:
 lda $0101
 ora $0102
 bmi Stop
 lda $0102
 bne Event
 lda $0101
 beq Tick
 ldx #0
 beq Find
Event:
 ldx #7
Find:
 lsr a
 bcs Found
 inx
 bne Find
Found:
 lda $5fed
 beq Alex
 txa
 clc
 adc #14
 tax
Alex:
 lda Tracks,x
 pha
 lda #0
 jsr RcrMusicCue
 lda #15
 jsr $eceb
 pla
 jsr RcrMusicCue
Tick:
 jsr RcrMusicTick
 jmp Done
Stop:
 lda #0
 jsr RcrMusicCue
 lda #0
 jsr $eceb
Done:
 lda #0
 sta $0101
 sta $0102
 sta $0103
 sta $0104
 sta $0105
Restore:
 lda #$a6
 jmp $9a0c
Tracks:
.byte """
def base(raw):
    assert H(raw)==PARENT
    rows=list(Menu.read_rows(raw))
    assert len(rows)==52
    for v,name in enumerate(('ALEX','RYAN')):
        rows.append(rows[13]|dict(name=JR.Labels.tiles(name),raw_id=21,variant_pointer=0x5fed,variant_value=v))
    menu=Menu.make(raw,rows)
    data=bytearray(Menu.apply(raw,menu['records']))
    assert list(Menu.read_rows(bytes(data)))==rows
    a=off(99,0xad80)
    assert data[a:a+320]==raw[a:a+320]
    a=off(50,0xc4b4)
    assert data[a:a+5]==bytes.fromhex('ad0260c914')
    data[a:a+3]=bytes.fromhex('4c3cc1')
    return data

def host(data,z):
    src=''.join(f'{k}=${z[k]:04x}\n' for k in ('RcrMusicInit','RcrMusicCue','RcrMusicTick'))
    src+=SOURCE+','.join(map(str,sum(TRACKS,())))+'\n'
    parts=assemble(src,{'GATE':(0xc13c,25),'HOST':(0xa000,384)})['images']
    for key,b,pc in [('GATE',50,0xc13c),('HOST',14,0xa000)]:
        a=off(b,pc)
        data[a:a+len(parts[key])]=parts[key]
    return bytes(data)

def build(raw):
    import component_rcr_music_1213 as R
    data=base(raw)
    p=R.component()
    for key,b,pc,limit in [('DATA_A',14,0xa2b6,0xc000),('DATA_C',18,0xc000,0xd800),
                           ('CORE',18,0xd800,0xe000),('HELPERS',14,0xa180,0xa200),('API',14,0xa200,0xa2b6)]:
        buf=p['images']['RCR_'+key]
        assert pc+len(buf)<=limit
        a=off(b,pc)
        data[a:a+len(buf)]=buf
    return host(data,p['symbols']),p['symbols']

if __name__=='__main__':
    print(H(build(ROM.read_bytes())[0]))
