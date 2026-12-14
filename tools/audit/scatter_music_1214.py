"""Two bytes per CHR suffix for the cold music reader. No new allocation."""
import json
from shared_decode_music_1214 import S,A,share,PIN,OUT,compare

def table(entries):
    assert 0<len(entries)<=256
    # Separate streams may begin on the same page. The packer must check
    # each compressed extent before writing the page.
    assert len(set(entries))==len(entries)
    meta=[]
    for p,start in entries:
        assert 0<=p<1024 and 0<=start<1024 and start%32==0
        meta.append((p>>8)|((start>>5)<<2))
    return ('Meta: .byte '+','.join(map(str,meta))+'\nLower: .byte '+
            ','.join(str(p&255) for p,_ in entries)+'\n')

def reader(src,entries):
    head,tail=src.split(' lda Upper,x')
    _,tail=tail.split(' pla\n tax\nRead:')
    mid,tail=tail.split('Offset: .byte ')
    _,tail=tail.split('LegacyRoute:')
    return head+""" lda Meta,x
 and #3
 sta $5130
 lda Lower,x
 sta $5127
 sta $512b
 bit $2002
 lda Meta,x
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 pha
 ora #$1c
 sta $2006
 lda Meta,x
 and #$1c
 asl a
 asl a
 asl a
 sta $2006
 eor #$ff
 clc
 adc #1
 sta $da26
 pla
 eor #3
 adc #0
 sta $da27
 lda $2007
 inc Index
 pla
 tax
Read:"""+mid+table(entries)+'LegacyRoute:'+tail

def compatible(src):
    return reader(share(A.extend(src)),list(S.STARTS.items()))

def boundaries(raw):
    # Synthetic pages span all four CHR quadrants. Never publish this fixture.
    entries=[((i%4)*256+i,i*32) for i in range(32)]
    obj=S.assemble(extend=lambda src:reader(share(A.extend(src)),entries))
    data=bytearray(raw)
    expected=bytearray()
    for p,start in entries:
        a=S.CHR+p*1024
        page=bytes((p*13+(p>>8)+i*17+(i>>8))&255 for i in range(1024))
        data[a:a+1024]=page
        expected.extend(page[start:])
    m=S.D.Bus(bytes(data),raw[S.CHR+743*1024:S.CHR+756*1024])
    ext=obj['images']['EXT']
    m.ram[4][0x1c00:0x1c00+len(ext)]=ext
    m[0xda26]=m[0xda27]=0
    c=S.D.NesMPU(memory=m,pc=obj['symbols']['Fetch'])
    c.sp=0xd7
    for i,v in enumerate(expected):
        c.pc=obj['symbols']['Fetch']
        c.x=i&255
        c.y=(i>>8)&255
        c.stPushWord(0x7aff)
        for _ in range(100):
            if c.pc==0x7b00:break
            c.step()
        assert (c.pc,c.a,c.x,c.y,c.sp)==(0x7b00,v,i&255,i>>8,0xd7),i
    assert m.ppu_reads==len(expected)+32
    assert m.ppu_pages==set(p for p,_ in entries)
    assert m[0xda26]==m[0xda27]==0
    return dict(offsets=32,bytes_read=len(expected),reads=m.ppu_reads)

if __name__=='__main__':
    raw=S.ROM.read_bytes()
    assert S.H(raw)==PIN
    fixture=boundaries(raw)
    proof=compare(raw,compatible)
    proof['fixture']=fixture
    print(proof['new_size'])
    OUT.mkdir(exist_ok=True)
    (OUT/'scatter.json').write_text(json.dumps(proof,indent=2)+'\n')
