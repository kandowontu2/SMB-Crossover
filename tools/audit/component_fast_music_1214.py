"""Two 8 KiB music banks, byte-aligned LZ tokens and a direct PPU reader."""
from collections import defaultdict
import json
import component_direct_music_1214 as D
from compact_z2_music_pages_1214 import ROOT,ROM,START,END,CHR,H,build
OUT=ROOT/'build/fast-music-1214'
def encode(data):
    assert len(data)==8192
    positions=defaultdict(list)
    match=[]
    for i in range(len(data)):
        key=data[i:i+3]
        limit=min(255,len(data)-i)
        best=(0,0)
        for at in reversed(positions[key]):
            if i-at>4096:break
            # Equal lengths retain the nearest match. Reject tied or shorter
            # prefixes in C before walking the rest of a long run in Python.
            n=max(3,best[0]+1)
            if n>3 and data[at:at+n]!=data[i:i+n]:continue
            while n<limit and data[i+n]==data[at+n]:n+=1
            if n>best[0]:best=(n,at-i)
            if n==limit:break
        positions[key].append(i)
        match.append(best)
    cost=[0]*(len(data)+1)
    step=[0]*len(data)
    for i in reversed(range(len(data))):
        v,n=min((1+j+cost[i+j],-j) for j in range(1,min(128,len(data)-i)+1))
        for size in range(3,match[i][0]+1):
            a=2+(size>=10)+cost[i+size]
            if a<=v:v,n=a,size
        cost[i]=v;step[i]=n
    out=bytearray()
    i=0
    while i<len(data):
        n=step[i]
        if n<0:
            out.append(-n-1);out.extend(data[i:i-n])
        else:
            delta=match[i][1]
            out.extend((0x80|(min(7,n-3)<<4)|((delta>>8)&15),delta&255))
            if n>=10:out.append(n)
        i+=abs(n)
    assert len(out)==cost[0]
    return bytes(out)
SOURCE="""
.segment "STREAM"
 lda #0
 sta $dff0
 sta $da26
 sta $da27
 lda #52
 sta $da2a
 lda #1
 sta $da2b
 lda #5
 jsr Decode
 lda #6
 jsr Decode
 lda #0
 sta $5113
 rts
Decode:
 sta $5113
 lda #0
 sta $00
 lda #$60
 sta $01
Next:
 ldy #0
 jsr $d9e1
 cmp #$80
 bcs Match
 tax
 inx
Lit:
 jsr $d9e1
 sta ($00),y
 iny
 dex
 bne Lit
 beq Advance
Match:
 pha
 ora #$f0
 sta $03
 jsr $d9e1
 clc
 adc $00
 sta $02
 lda $03
 adc $01
 sta $03
 pla
 lsr a
 lsr a
 lsr a
 lsr a
 sec
 sbc #5
 cmp #10
 bne Short
 jsr $d9e1
Short:
 tax
Copy:
 lda ($02),y
 sta ($00),y
 iny
 dex
 bne Copy
Advance:
 tya
 clc
 adc $00
 sta $00
 bcc Next
 inc $01
 lda $01
 cmp #$80
 bne Next
 rts
"""
def code():
    return bytes(D.assemble(SOURCE,{'STREAM':(D.ORIGIN,1167)})['images']['STREAM'])
def prove(banks):
    parts=list(map(encode,banks))
    packed=b''.join(parts)
    assert len(packed)<=END-START,list(map(len,parts))
    raw,_=build(ROM.read_bytes(),packed.ljust(END-START,b'\0'))
    m=D.Bus(raw,raw[CHR+743*1024:CHR+756*1024])
    blob=code()
    list.__setitem__(m,slice(D.ORIGIN,D.ORIGIN+len(blob)),blob)
    m.ram[4][0x1ff0:0x1ff4]=bytes([83,89,11,3])
    before=list(map(bytes,m.ram))
    cpu=D.NesMPU(memory=m,pc=D.ORIGIN);cpu.sp=0xd7;cpu.stPushWord(0x7aff)
    minsp=cpu.sp
    for i in range(1500000):
        if cpu.pc==0x7b00:break
        assert m[cpu.pc],hex(cpu.pc)
        cpu.step()
        minsp=min(cpu.sp,minsp)
    else:raise AssertionError(hex(cpu.pc))
    assert cpu.sp==0xd7 and m.low==0 and m.c==4
    for i in range(8):
        if i in (5,6):assert bytes(m.ram[i])==banks[i-5]
        elif i==4:assert all(v==before[4][a] or 0x1a26<=a<0x1a2c or a==0x1ff0 for a,v in enumerate(m.ram[4]))
        else:assert bytes(m.ram[i])==before[i]
    assert m.ppu_pages==set(range(308,308+(len(packed)+1023)//1024))
    assert m.ppu_reads==len(packed)+len(m.ppu_pages)
    return dict(passed=True,packed=list(map(len,parts)),pages=sorted(m.ppu_pages),cycles=cpu.processorCycles,
                minimum_sp=minsp,loader_bytes=len(blob),bank_hashes=[H(b) for b in banks])
if __name__=='__main__':
    source=D.CF.SOURCE.read_bytes()
    assert H(source)==D.CF.SOURCE_SHA
    fixtures=[source[i:i+5200].ljust(8192,b'\0')for i in (0x10010,0x12010)]
    q=prove(fixtures)
    assert q['bank_hashes']==json.loads((ROOT/'docs/qa/direct-music-1214.json').read_bytes())['bank_hashes']
    q.update(parent=H(ROM.read_bytes()),scope='Byte LZ decoder with identical padded donor prefixes. No playback or forced-blank ingress claim.')
    print(q)
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(q,indent=2)+'\n')
