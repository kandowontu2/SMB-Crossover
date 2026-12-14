"""Route Karnov through the free part of the Metroid music window."""
import compose_prince_music_1213 as Prev
from compose_prince_music_1213 import ROOT,ROM,H,off,JR,assemble,Menu,R
PARENT='e958fa4d37d55601a73145e65d6dbcb4176c57747a3008209181e1e112a454e5'
OUT=ROOT/'build/karnov-route-1213'
TRACKS=(28,30,34,30,34,28,30,34,30,30,34,30,34,34)
GATE=Prev.GATE.replace(' cmp #33\n beq Mount',' cmp #33\n beq Mount\n cmp #34\n beq Mount')
GATE=GATE.replace(' cmp #10\n beq Thomas',' cmp #10\n beq Thomas\n cmp #34\n beq Thomas')
GATE=GATE.replace(' lda #$f2\n sta $5116',' ldx #$f2\n stx $5116')
GATE=GATE.replace('.segment "THOMAS"\n lda #$aa','''.segment "THOMAS"
 cmp #34
 bne OldThomas
 lda #$91
 sta $5115
 jmp $a22b
OldThomas:
 lda #$aa''')
def build(raw):
    assert H(raw)==PARENT
    rows=list(Menu.read_rows(raw))
    assert len(rows)==60
    rows.append(rows[13]|dict(name=JR.Labels.tiles('KARNOV'),raw_id=34,variant_pointer=0x5fe5,variant_value=1))
    data=bytearray(Menu.apply(raw,Menu.make(raw,rows)['records']))
    assert list(Menu.read_rows(bytes(data)))==rows
    import component_karnov_music_1213 as Ka
    p=Ka.component()
    z=p['symbols']
    src=''.join(f'{k}=${z[k]:04x}\n'for k in ('KaMusicInit','KaMusicCue','KaMusicTick'))
    host=R.SOURCE[R.SOURCE.index(' lda $0777'):].replace('$95','$a2')
    host=host[:host.index('Found:')]+host[host.index('Alex:') :].replace('Alex:','Found:')
    host=host.replace('lda #0\n jsr RcrMusicCue','jsr KaMusicInit').replace('RcrMusic','KaMusic')
    # Initialize once per request. Leave the first parser tick to the next NMI.
    host=host[:host.index(' lda $6f37')]+host[host.index('Running:'):]
    host=host.replace(' jsr KaMusicCue\nTick:', ''' jsr KaMusicCue
 lda #$a2
 sta $6f37
 sta $727d
 bne Done
Tick:
 lda $6f37
 cmp #$a2
 bne Done
 cmp $727d
 bne Done''')
    host=host.replace('Stop:\n jsr KaMusicInit\n lda #0','Stop:\n lda #0\n sta $6f37')
    parts=assemble(src+GATE+'.segment "HOST"\n'+host+','.join(map(str,TRACKS))+'\n',
                   {'GATE':(0xc118,61),'FRONT':(0xa140,64),'HOST':(0xa22b,126),'THOMAS':(0xde97,21),'PRINCE':(0xdf05,8)})
    blobs=[(50,0xc118,parts['images']['GATE']),
           (14,0xa140,parts['images']['FRONT']),(114,0xde97,parts['images']['THOMAS']),
           (17,0xa22b,parts['images']['HOST'])]
    for name,blob in p['images'].items():
        pc=p['layout'][name][0]
        bank,end={0xa48b:(17,0xb000),0xa2a9:(17,0xa300),0xdeac:(114,0xdf2c)}[pc]
        assert pc+len(blob)<=end
        blobs.append((bank,pc,blob))
    for bank,pc,blob in blobs:
        a=off(bank,pc)
        data[a:a+len(blob)]=blob
    return bytes(data),z

if __name__=='__main__':print(H(build(ROM.read_bytes())[0]))
