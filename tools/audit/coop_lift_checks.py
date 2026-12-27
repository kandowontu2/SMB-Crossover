"""Independent second-controller lift checks on the assembled cartridge."""
from py65.devices.mpu6502 import MPU
from coop_menu_matrix import PARTNERS


def check(image):
    cpu=MPU(memory=bytearray(65536))
    m=cpu.memory
    for bank,addr in ((43,0xa000),(78,0xc000)):
        at=16+8192*bank
        m[addr:addr+8192]=image[at:at+8192]
    def tick(pad=0):
        m[0xdd]=pad
        cpu.pc,cpu.sp=0xa880,255
        actor=bytes(m[0x10:0x25]+m[0x5d:0x63]+m[0x76:0x7c]+m[0xbe:0xc4])
        for _ in range(1800):
            if cpu.pc==0x15a:break
            cpu.step()
        assert cpu.pc==0x15a and not m[0x5dab]
        assert actor==m[0x10:0x25]+m[0x5d:0x63]+m[0x76:0x7c]+m[0xbe:0xc4]
        return m[0x5d9e]
    count=0
    for partner in sorted(set(PARTNERS.values())):
        for form in range(3):
            for i,kind in enumerate((0x25,0x26,0x27,0x28,0x29,0x2a)):
                m[:0x800]=bytes(2048)
                m[15],m[0x768],m[0x71f]=8,partner,224
                m[0x10+i],m[0x17+i],m[0xa5+i],m[0x646+i]=1,kind,1,6
                m[0x5d+i],m[0x76+i],m[0xbe+i]=0,252,130
                m[0x5d9c:0x5dbd]=bytes([194,48,110,5])+bytes(29)
                m[0x5daa],m[0x5da1]=form,224
                assert tick()==114,(partner,form,kind,m[0x5d9e])
                for dy in (-1,-1,0,1,1):
                    m[0xbe+i]+=dy
                    assert tick()==m[0xbe+i]-16
                tick(128)
                assert tick(128)<114
                m[0x5d9e],m[0x5d9f]=116,253
                assert tick(128)<116 and m[0x5d9f]>=128
                m[0x5d9e],m[0x5d9f],m[0x5d9d]=114,4,77
                assert tick()>114
                m[0x5d+i],m[0x5d9e],m[0x5d9f],m[0x5d9d]=1,114,4,48
                assert tick()>114
                m[0x5d+i]=0
                for width,box,state in ((16,5,0x60),(32,5,0),(48,6,0)):
                    m[0x646+i],m[0x1f+i]=box,state
                    for delta in (-13,-12,width-2,width-1):
                        m[0x5d9d],m[0x5d9e],m[0x5d9f]=28+delta,114,4
                        assert (tick()==114)==(-12<=delta<=width-2),(kind,width,delta)
                count+=1
    return count
