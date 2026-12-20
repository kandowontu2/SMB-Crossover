"""Private clear-speed trial. Requires caller liveness and ISR review."""
import study_lives_clear_1215 as C
from py65.devices.mpu6502 import MPU

def blocks():
    # Both clear callers. Redirect the native bypass to the shared RTS.
    first=C.AT-9
    loop,_=C.assemble('''beq Done
 jsr Clear
 jmp $a264
Clear:
 lda #0
 tay
 sta $6005
Page:
 sta $6007,y
 sta $6107,y
 sta $6207,y
 sta $6307,y
 sta $6407,y
 sta $6507,y
 sta $6607,y
 sta $6707,y
 sta $67d4,y
 iny
 bne Page
Done:
 rts''',0xa237)
    assert len(loop)==45 and loop[-1]==0x60
    roster,_=C.assemble('''lda #0
 tay
Page:
 sta $6c06,y
 sta $6d06,y
 sta $6e06,y
 sta $6e37,y
 iny
 bne Page
 ldx #111
 stx $04
 ldx #55
 stx $03
 cpx #55''',0xb4af)
    assert len(roster)<=32
    return [(C.AT-0x2f,bytes.fromhex('2040a2'),bytes.fromhex('203fa2')),
            (first,bytes.fromhex('f0062040a24c64a260')+C.program(),loop),
            (C.SECOND,C.program(True),roster.ljust(32,b'\xea'))]

def transform(raw,reverse=False):
    data=bytearray(raw)
    for at,old,new in blocks():
        assert len(old)==len(new)
        assert data[at:at+len(old)]==(new if reverse else old),(hex(at),data[at:at+3].hex())
        data[at:at+len(old)]=old if reverse else new
    return bytes(data)

def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)

def trial(roster,p):
    _,old,new=blocks()[1+roster]
    start=0xb4af if roster else 0xa237
    results=[]
    for which,code in enumerate((old,new)):
        written=set()
        class Bus(list):
            def __setitem__(self,i,v):
                if isinstance(i,int):
                    written.add(i)
                    if i>4:assert v==0
                super().__setitem__(i,v)
        m=Bus([0xa5]*65536)
        m[start:start+len(code)]=code
        m[0x1de:0x1e0]=[0x13,0xa2]
        c=MPU(memory=m,pc=start if roster else 0xa240-which)
        c.sp=0xdd;c.p=p;c.x=35;c.y=87;c.a=14
        stop=start+len(code) if roster else 0xa214
        while c.pc!=stop:
            assert start<=c.pc<start+len(code) and c.processorCycles<30000
            c.step()
        expected=set(range(0x6c06,0x6f37)) if roster else {0x6005,*range(0x6007,0x68d4)}
        assert written-{3,4}==expected
        results.append(((c.a,c.x,c.y,c.p,c.sp,m[3],m[4]),c.processorCycles))
    if roster:assert results[0][0]==results[1][0]
    return results

if __name__=='__main__':
    raw=C.Lives.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image)==raw
    for roster in (False,True):
        for p in (0,1,36,100,255):result=trial(roster,p)
        print(result)
    print(C.H(image))
