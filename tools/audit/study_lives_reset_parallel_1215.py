"""Private grouped native reset, preserving $DE..$EB and live stack."""
import study_lives_reset_1215 as Old
from py65.devices.mpu6502 import MPU

def program():
    code,_=Old.assemble('''lda #0
 tax
High:
 sta $0700,y
 dey
 cpy #255
 bne High
Pages:
 sta $0300,x
 sta $0400,x
 sta $0500,x
 sta $0600,x
 inx
 bne Pages
 ldy #74
Across:
 sta $00ec,y
 dey
 bpl Across
 ldx #222
Low:
 dex
 sta $00,x
 bne Low
 dex
 lda #0
 rts''',0xe410)
    assert len(code)<=45 and bytes.fromhex('99ec00') in code,(len(code),code.hex())
    return code.ljust(45,b'\xea')

def transform(raw,reverse=False):
    a,b=Old.program(),program()
    if reverse:a,b=b,a
    at=Old.AT
    assert raw[at:at+45]==a
    return raw[:at]+b+raw[at+45:]

def compose(raw):return transform(raw)
def inverse(image):return transform(image,True)

def test(y):
    writes=[]
    class Bus(list):
        def __setitem__(self,i,value):
            if isinstance(i,int):writes.append((i,value))
            super().__setitem__(i,value)
    m=Bus([165]*65536)
    m[0xe410:0xe43d]=program()
    m[0x1de:0x1e0]=[0xc6,0x87]
    c=MPU(memory=m,pc=0xe410)
    c.sp=0xdd;c.p=y;c.y=y
    while c.pc!=0x87c7:
        assert 0xe410<=c.pc<0xe43d and c.processorCycles<30000
        c.step()
    assert sorted(writes)==[(i,0) for i in range(0x701+y)
                           if not (0xde<=i<0xec or 0x137<=i<0x300)]
    expected,cycles=Old.test(Old.program(),y)
    assert (c.a,c.x,c.y,c.sp,c.p,m[:2048])==expected,y
    return cycles,c.processorCycles

if __name__=='__main__':
    raw=Old.C.Lives.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image)==raw
    costs=[test(y) for y in range(256)]
    print(Old.C.H(image),costs[76],costs[112],costs[-1])
