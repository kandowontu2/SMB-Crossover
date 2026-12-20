"""Private decoder experiment. Keep the packet, row lengths and history intact."""
from hashlib import sha256
import study_jay_raw_pages_1215 as pages
import qualify_jay_output_tail_1215 as test

OLD=bytes.fromhex('aa102014a790142647da45d9d7d4ec09')
FETCH="""
 lda $2007
 inc $0a
 beq Wrap
 ora #0
 rts
Wrap:
 pha
 inc $b837
 lda $b837
 cmp #4
 bne Done
 inc $07
 sty $b837
 lda $07
 cmp #9
 bne Map
 lda #$c0
 sta $0a
Map:
 jsr $ba36
Done:
 pla
 rts
"""
# Round the high byte up once per row. A low byte of zero takes 256
# decrements, so exact multiples must keep the original high byte.
COUNT="""
 lda $bb32,x
 sta $05
 cmp #1
 lda $bb33,x
 adc #0
 sta $06
 txa
 clc
 adc #5
 sta $b838
 rts
 nop
 dec $05
 bne Return
 dec $06
 bne Return
 jmp $ba91
Return:
 rts
"""

def transform(raw,reverse=False):
    data=bytearray(pages.P.P.carrier(raw))
    def block(addr,original,src):
        old=bytes.fromhex(original)
        new=bytes(pages.tail.Build.B.Assemble.assemble(src,addr)[0])
        assert len(new)<=len(old)
        return addr-0xb800,old,new.ljust(len(old),b'\xea')
    changes=[
        block(0xba0c,'ad072048e60ad020ee37b8ad37b8c904f002d014e607a9008d37b8a507c909d004a9c0850a2036ba6860',FETCH),
        block(0xba8c,'4cbeba',' jmp $bac2'),
        block(0xbaab,'bd32bb8505bd33bb85068a1869058d38b860ea18a505d002c606c605d002a506b005d0034c91ba60',COUNT)]
    assert changes[-1][2][23:25]==b'\xc6\x05'
    # The caller samples the original two bytes preceding the bit buffer.
    i,a,b=changes[-1]
    changes[-1]=(i,a,b[:-2]+a[-2:])
    cookie=OLD[:4]+sha256(OLD+b''.join(c for _,_,c in changes)).digest()[:12]
    assert all(raw[i:i+16]==(cookie if reverse else OLD) for i in pages.P.P.COOKIE_SITES)
    for i,a,b in changes+[(0x39d,OLD,cookie)]:
        if reverse:a,b=b,a
        assert data[i:i+len(a)]==a
        data[i:i+len(a)]=b
    return pages.P.mount(raw,data,OLD if reverse else cookie)

def compose(raw):
    return transform(raw)

def inverse(image):
    return transform(image,True)

if __name__=='__main__':
    raw=test.S.T.ROM.read_bytes()
    image=transform(raw)
    assert transform(image,True)==raw
    cookie=pages.P.P.carrier(image)[0x39d:0x3ad]
    print(test.H(image),flush=True)
    for name in ('JAY MCCRAY','STEVE HERMANN'):
        a,x=test.S.cold(raw,name)
        b,y=test.S.cold(image,name)
        assert x['returns']==y['returns'] and a.ppu_reads==b.ppu_reads, (x['returns'],y['returns'],a.ppu_reads,b.ppu_reads)
        test.Q.equal(a,b,OLD,cookie)
        print(name,x['total_CPU']-y['total_CPU'],flush=True)
