"""In-memory inventory clear trial preserving the original boundary registers."""
from py65.devices.mpu6502 import MPU
import study_lives_reset_parallel_1215 as Reset

AT=16+59*8192+0x200
OLD=bytes.fromhex('a9368503a97c8504a000989103e603d002e604a603e0a1d0f2a604e07dd0ec')

def program():
    code,_=Reset.Old.assemble('''lda #0
 ldy #120
Clear:
 sta $7c36,y
 sta $7caf,y
 sta $7d28,y
 dey
 bpl Clear
 iny
 ldx #161
 stx $03
 ldx #125
 stx $04
 cpx #125''',0xa200)
    assert len(code)<=len(OLD)
    return code.ljust(len(OLD),b'\xea')

def transform(raw,reverse):
    old,new=OLD,program()
    if reverse:old,new=new,old
    assert raw[AT:AT+len(old)]==old
    return raw[:AT]+new+raw[AT+len(old):]

def compose(raw):return transform(raw,False)
def inverse(image):return transform(image,True)

def test(code,flags):
    writes=[]
    class Bus(list):
        def __setitem__(self,i,v):
            if isinstance(i,int):writes.append(i)
            super().__setitem__(i,v)
    m=Bus([165]*65536)
    m[0xa200:0xa21f]=code
    c=MPU(memory=m,pc=0xa200)
    c.p=flags
    while c.pc!=0xa21f:
        assert 0xa200<=c.pc<0xa21f and c.processorCycles<15000
        c.step()
    assert set(writes)=={3,4,*range(0x7c36,0x7da1)}
    assert sum(i>4 for i in writes)==363
    return (c.a,c.x,c.y,c.p,c.sp,m[:0x8000]),c.processorCycles

if __name__=='__main__':
    raw=Reset.Old.C.Lives.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image)==raw
    for p in range(256):
        left,a=test(OLD,p)
        right,b=test(program(),p)
        assert left==right and a>b
    print(a,b,Reset.Old.C.H(image))
