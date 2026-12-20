"""Private startup trial. Preserve descending writes and the two state gaps."""
from py65.devices.mpu6502 import MPU
from study_prince_byte_group_1215 import assemble
import compose_gimmick_refill_only_1215 as parent

AT=16+75*8192+0x1a21
OLD=bytes.fromhex('a900a27fe0379004e03a900be03b9004e04090039d005ccae00bd0e8')
SOURCE="""
 lda #0
 ldx #64
High:
 dex
 sta $5c40,x
 bne High
 sta $5c3a
 ldx #43
Low:
 dex
 sta $5c0c,x
 bne Low
 ldx #11
 cpx #11
"""

def change(image,reverse):
    code,_=assemble(SOURCE,0xba21)
    new=bytes(code).ljust(len(OLD),b'\xea')
    before,after=(new,OLD) if reverse else (OLD,new)
    assert len(before)==len(after) and image[AT:AT+len(before)]==before
    return image[:AT]+after+image[AT+len(before):]

def compose(raw):
    return change(parent.Scheduled.compose(raw),False)

def inverse(image):
    return parent.Scheduled.inverse(change(image,True))

def check():
    class Bus(list):
        def __setitem__(self,k,v):
            writes.append((k,v))
            super().__setitem__(k,v)
    def execute(code,status):
        writes.clear()
        m=Bus([0xa5]*65536)
        list.__setitem__(m,slice(0xba21,0xba3d),code)
        cpu=MPU(memory=m,pc=0xba21)
        cpu.p=status
        cpu.y=status
        while cpu.pc!=0xba3d:
            assert 0xba21<=cpu.pc<0xba3d and cpu.processorCycles<4000
            cpu.step()
        return (cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp,list(writes)),cpu.processorCycles
    writes=[]
    raw=parent.refill.P.Binding.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image)==raw
    for status in range(256):
        x,a=execute(OLD,status)
        y,b=execute(image[AT:AT+len(OLD)],status)
        assert x==y and len(writes)==108
    print(parent.refill.P.H(image),a,b,flush=True)

if __name__=='__main__':
    check()
