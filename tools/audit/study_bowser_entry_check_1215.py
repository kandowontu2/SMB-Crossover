"""Private four-byte header check in the original Bowser routine."""
import compose_bowser_warm_header_1214 as old
from study_prince_byte_group_1215 import assemble
from verify_native_relocation import NesMPU as MPU
import compose_gimmick_refill_only_1215 as cache

SOURCE="""
 php
 pha
 lda $7da1
 pha
 lda $6002
 cmp #27
 bne Bad
 lda #3
 sta $7da1
 sta $5116
 lda $dfe3
 eor #5
 ora $dfe2
 bne Bad
 lda $dfe1
 cmp #27
 bne Bad
 lda $dfe0
 cmp #$a7
 beq Restore
Bad:
 clc
Restore:
 pla
 sta $7da1
 sta $5116
 pla
 bcc Failed
 plp
 sec
 rts
Failed:
 plp
 clc
 rts
"""

def pair():
    before=bytearray(old.OLD)
    before[old.CHANGE-old.START]=3
    after=bytes(assemble(SOURCE,old.START)[0]).ljust(len(before),b'\xea')
    assert len(before)==len(after)
    return bytes(before),after

def change(raw,reverse):
    a,b=pair()
    if reverse:a,b=b,a
    off=old.off(old.START)
    assert raw[off:off+len(a)]==a
    assert raw[old.off(0xb598):old.off(0xb598)+16]==old.HEADER
    return raw[:off]+b+raw[off+len(a):]

def compose(raw):
    return change(cache.Scheduled.compose(raw),False)

def inverse(image):
    return cache.Scheduled.inverse(change(image,True))

if __name__=='__main__':
    raw=cache.refill.P.Binding.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image)==raw
    def execute(code,status,owner,header):
        c=MPU(pc=old.START)
        m=c.memory
        m[old.START:old.END]=code
        m[0xb598:0xb5a8]=old.HEADER
        m[0xdfe0:0xdfe4]=header
        m[0x6002]=owner
        m[0x7da1]=m[0x5116]=status
        c.p=status
        c.a,c.x,c.y=status^255,status,0x37
        c.sp=210
        c.stPushWord(0x5aff)
        while c.pc!=0x5b00:
            assert old.START<=c.pc<old.END and c.processorCycles<300
            c.step()
        return (c.a,c.x,c.y,c.p,c.sp,m[0x7da1],m[0x5116]),c.processorCycles
    original,trial=pair()
    def compare(status,owner,header):
        x,a=execute(original,status,owner,header)
        y,b=execute(trial,status,owner,header)
        assert x==y,(x,y)
        return a,b
    for i in range(256):
        hit=compare(i,27,old.HEADER[:4])
        compare(i,i,old.HEADER[:4])
        for pos in range(4):
            bad=bytearray(old.HEADER[:4])
            bad[pos]=i
            compare(i,27,bad)
    print(old.H(image),hit)
