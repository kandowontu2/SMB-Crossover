"""Stream two compressed music banks directly from CHR through the installed decoder.
Entry assumes forced blank, NMI/IRQ disabled, PRG14 in A and WRAM4 in C.
Caller restores PPU state. Bank 7 (Zelda) must remain untouched.
"""
from compact_z2_music_pages_1214 import ROOT,ROM,START,END,CHR,H,build
from component_music_archive_1213 import assemble,Codec
from check_zelda2_archive_1213 import Bus as InstalledBus,NesMPU
import study_contra_force_music_1213 as CF
import json
OUT=ROOT/'build/direct-music-1214'
ORIGIN=0xa2ec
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
 lda #$4c
 sta $d8ab
 lda #$e1
 sta $d8ac
 lda #$d9
 sta $d8ad
 lda #5
 jsr Decode
 lda #6
 jsr Decode
 lda #$ad
 sta $d8ab
 lda #0
 sta $5113
 rts
Decode:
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
def code():
    return bytes(assemble(SOURCE,{'STREAM':(ORIGIN,1167)})['images']['STREAM'])

class Bus(InstalledBus):
    def physical(self,k):
        if 0xa000<=k<0xc000:return None
        return super().physical(k)

def prove(banks):
    assert len(banks)==2 and all(len(b)==8192 for b in banks)
    parts=[Codec.encode(b) for b in banks]
    archive=b''.join(parts)
    assert len(archive)<=END-START, list(map(len,parts))
    raw,_=build(ROM.read_bytes(),archive.ljust(END-START,b'\0'))
    m=Bus(raw,raw[CHR+743*1024:CHR+756*1024])
    blob=code()
    list.__setitem__(m,slice(ORIGIN,ORIGIN+len(blob)),blob)
    # Simulate dirty decoder operands left by other loads, including the PPU pointer.
    m.ram[4][0x18ac:0x18ae]=bytes.fromhex('347a')
    m.ram[4][0x1ff0:0x1ff4]=bytes([83,89,11,3])
    saved=list(map(bytes,m.ram))
    c=NesMPU(memory=m,pc=ORIGIN)
    c.sp=0xd7;c.stPushWord(0x7aff)
    low=c.sp
    for count in range(3000000):
        if c.pc==0x7b00:break
        assert m[c.pc],hex(c.pc)
        c.step()
        low=min(low,c.sp)
    else:raise AssertionError(hex(c.pc))
    assert c.sp==0xd7 and m.low==0 and m.c==4
    assert m[0xd8ab]==0xad and m[0xdff0]==0
    assert all(bytes(m.ram[i])==saved[i] for i in (0,1,2,3,7))
    assert all(m.ram[4][i]==v for i,v in enumerate(saved[4]) if not(0x1800<=i<0x1900 or 0x1a26<=i<0x1a2c or i==0x1ff0))
    assert bytes(m.ram[5])==banks[0] and bytes(m.ram[6])==banks[1]
    assert m.ppu_pages==set(range(308,308+(len(archive)+1023)//1024))
    assert m.ppu_reads==len(archive)+len(m.ppu_pages)
    return dict(passed=True,compressed=list(map(len,parts)),pages=sorted(m.ppu_pages),reads=m.ppu_reads,
        cycles=c.processorCycles,minimum_sp=low,bytes=len(blob),bank_hashes=[H(b)for b in banks])
if __name__=='__main__':
    source=CF.SOURCE.read_bytes()
    assert H(source)==CF.SOURCE_SHA
    fixtures=[source[i:i+5200].ljust(8192,b'\0')for i in (0x10010,0x12010)]
    q=prove(fixtures)
    q.update(parent=H(ROM.read_bytes()),scope='Decoder exercise with two padded donor prefixes. No playback or forced-blank ingress claim.')
    print(q)
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(q,indent=2)+'\n')
