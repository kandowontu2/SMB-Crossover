"""Switch physical WRAM 5/6 between an 11 KiB CHR archive and Sunny.
CPU-only constructor. Requires previous cold boot, A14, C4, forced blank,
NMI and IRQ off. Borrows ZP 00..03. Caller owns PPU and mapping restoration.
"""
from component_fast_music_1214 import D,encode,SOURCE,ROOT,ROM,START,END,CHR,H,build
import study_sunny_native_driver_1212 as Sunny
import json,struct
OUT=ROOT/'build/music-switch-1214'
# Stream only the two original score banks. Never touch RAM7, which also
# contains Zelda music. D8AB is the installed per-byte fetch entry.
RESTORE="""
RestoreSunny:
 lda #0
 sta $dff0
 sta $da26
 sta $da27
 lda #$ea
 sta $da2a
 lda #2
 sta $da2b
 ldx #2
 ldy #0
SkipPage:
 jsr $d9e1
 iny
 bne SkipPage
 dex
 bne SkipPage
 ldy #99
SkipTail:
 jsr $d9e1
 dey
 bne SkipTail
 lda #$4c
 sta $d8ab
 lda #$e1
 sta $d8ac
 lda #$d9
 sta $d8ad
 lda #5
 jsr Original
 lda #6
 jsr Original
 lda #$ad
 sta $d8ab
 lda #$53
 sta $dff0
 lda #0
 sta $5113
 rts
Original:
 sta $5113
 lda #$60
 sta $d8cc
 lda #$20
 sta $d8e8
 lda #0
 sta $d8cb
 sta $d8e7
 jmp $d800
"""
def component():
    # Cache select A=0 for original, A=1 for the extra score package.
    # Preserve the warm-boot cookie only when the original data is resident.
    head="""
.segment "STREAM"
 cmp #1
 beq New
 lda $dff0
 cmp #$53
 beq Ready
 jmp RestoreSunny
New:
 lda $dff0
 cmp #$43
 beq Ready
 jsr Replace
 lda #$43
 sta $dff0
Ready:
 rts
Replace:
"""
    return D.assemble(head+SOURCE.split('.segment "STREAM"')[1]+RESTORE,{'STREAM':(D.ORIGIN,1167)})
def originals(raw):
    base=CHR+743*1024
    assert H(raw[base:base+13243])==H(ROM.read_bytes()[base:base+13243])
    rows=[struct.unpack_from('<HHHB',raw,base+0x22d+i*7) for i in range(8)]
    assert 0x265+sum(r[2]for r in rows[:5])==3*1024+2*256+99
    assert [r[3] for r in rows[5:]]==[5,6,7]
    t=Sunny.ROM_PATH.read_bytes()
    assert H(t)==Sunny.EXPECTED_ROM_SHA
    return [t[16+8192*b:16+8192*(b+1)]for b in (12,11)]
def prove(banks):
    raw=ROM.read_bytes()
    original=originals(raw)
    packed=b''.join(map(encode,banks))
    image,_=build(raw,packed.ljust(END-START,b'\0'))
    m=D.Bus(image,image[CHR+743*1024:CHR+756*1024])
    code=component()['images']['STREAM']
    list.__setitem__(m,slice(D.ORIGIN,D.ORIGIN+len(code)),code)
    m.ram[4][0x1ff0:0x1ff4]=bytes([83,89,11,3])
    m.ram[5][:],m.ram[6][:]=original
    saved=list(map(bytes,m.ram))
    results=[]
    for target in (0,1,1,0,0,1,0):
        m.ppu_reads=0;m.ppu_pages.clear()
        c=D.NesMPU(memory=m,pc=D.ORIGIN)
        c.a=target;c.sp=0xd7;c.stPushWord(0x7aff)
        for count in range(3000000):
            if c.pc==0x7b00:break
            assert m[c.pc],hex(c.pc)
            c.step()
        else:raise AssertionError(hex(c.pc))
        assert c.sp==0xd7 and m.low==0 and m.c==4
        assert m[0xd8ab]==0xad and m[0xdff0]==(0x43 if target else 0x53)
        expected=banks if target else original
        for i in (5,6):assert bytes(m.ram[i])==expected[i-5],(target,i)
        assert all(bytes(m.ram[i])==saved[i]for i in (0,1,2,3,7))
        assert all(m.ram[4][i]==v for i,v in enumerate(saved[4]) if not(0x1800<=i<0x1900 or 0x1a26<=i<0x1a2c or i==0x1ff0))
        assert (not m.ppu_reads)==(target==(results[-1]['target'] if results else 0))
        row=dict(target=target,reads=m.ppu_reads,cycles=c.processorCycles,pages=sorted(m.ppu_pages))
        print(row,flush=True);results.append(row)
    return dict(passed=True,parent=H(raw),constructor_bytes=len(code),results=results,
        source_hashes=[H(d)for d in original],fixture_hashes=[H(d)for d in banks],
        scope='CPU cache switch with original Sunny and two padded donor prefixes. No live menu or gameplay hooks.')
if __name__=='__main__':
    source=D.CF.SOURCE.read_bytes()
    assert H(source)==D.CF.SOURCE_SHA
    q=prove([source[i:i+5200].ljust(8192,b'\0')for i in (0x10010,0x12010)])
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(q,indent=2)+'\n')
