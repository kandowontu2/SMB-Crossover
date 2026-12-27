"""Verify original solo poses and partner OAM under clipping and slot pressure."""
from itertools import product
from py65.devices.mpu6502 import MPU


def check(base,image):
    cpu=MPU()
    m=cpu.memory
    def map_bank(data,bank,addr):
        start=16+bank*8192
        m[addr:addr+8192]=data[start:start+8192]
    def poses(data):
        map_bank(data,62,0xa000)
        map_bank(data,70,0xc000)
        result=[]
        for alt,pose,left in product(range(2),range(15),range(2)):
            m[0x5fec],cpu.x,m[0x53e]=alt,pose,1+left
            cpu.pc=0xa8d3
            for _ in range(100):
                if cpu.pc==0xa95f:break
                cpu.step()
            assert cpu.pc==0xa95f and cpu.sp==255
            result.append((*m[0x6b06:0x6b09],m[0x5c0b]))
        return result
    original=poses(base)
    assert original==poses(image)
    map_bank(image,125,0xa000)
    count=0
    for i,pose,left,x,free in product(range(2),range(8),(0,1),(0,120,252),(0,3,48)):
        m[0x200:0x300]=[42]*256
        slots=[0x210+4*j for j in range(60) if j%5][:free]
        for slot in slots:m[slot]=248
        m[0x768]=29+2*i
        m[0x5d9d],m[0x5d9e],m[0x5da2]=x,192,left*64
        m[0x7da1]=m[0x5116]=0x93
        m[0x146]=0
        m[0xdd]=(0,1,1,1,1,64,64,64)[pose]
        m[0x5d9f]=252 if pose==4 else 0
        m[0x5da3]=pose*4&255
        m[0x5dac]=(0,0,0,0,0,12,6,3)[pose]
        cpu.pc=0xa880
        for _ in range(3000):
            if cpu.pc==0x15a:break
            cpu.step()
        assert cpu.pc==0x15a and cpu.sp==255 and m[0x5116]==m[0x7da1]==0x93
        idx=i*30+(0,2,4,6,12,20,18,14)[pose]+left
        lo,hi,page,index=original[idx]
        assert index==idx
        p=lo+256*hi
        assert (m[0x73e7],m[0x14e],m[0x73ee],m[0x146])==(130,page,1,1)
        assert 0xc434<=p<0xe000 and 0<m[p]<=44 and m[p]%4==0
        expected=m[512:768]
        for slot,j in zip(slots,range(p+1,p+1+m[p],4)):
            tile,attr,dy,dx=m[j:j+4]
            assert tile<64
            sx=x+((dx+128)%256-128)
            expected[slot-512:slot-508]=[(176+dy)%256 if 0<=sx<256 else 248,tile|193,attr|(1+i),sx if 0<=sx<256 else 248]
        assert m[512:768]==expected,(i,pose,left,x,free,m[p:p+30],m[528:564],expected[16:52])
        count+=1
    return len(original),count
