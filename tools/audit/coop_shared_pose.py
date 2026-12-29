"""Shared four-byte native OAM reader. No placement or ROM installation."""
from coop_native_pose import READER

def source():
    tail=READER.split('sta $05',1)[1]
    restore='pla\nsta $7da1\nsta $5116\nrts'
    assert tail.count(restore)==1
    tail=tail.replace(restore,'rts').replace('sbc #$18','sbc $04')
    tail='lda ($09),y\nsta $05\n'+tail
    original='lda ($09),y\nora #$01\nsta $0202,x'
    assert tail.count(original)==1
    return tail.replace(original,"""
lda ($09),y
bit $06
bmi @nativePalette
ora $06
sta $0202,x
jmp @paletteReady
nativePalette:
and #$c3
sta $0202,x
and #$03
bne @paletteReady
inc $0202,x
paletteReady:
""")

def check():
    from random import Random
    from hashlib import sha256
    from coop_mario_kernel import assemble
    from py65.devices.mpu6502 import MPU
    tail=READER.split('sta $05',1)[1].replace('pla\nsta $7da1\nsta $5116\nrts','rts')
    native=tail.replace('ora #$01\nsta $0202,x','and #$c3\nsta $0202,x\nand #$03\nbne @palette\ninc $0202,x\npalette:')
    variants=((tail,24,1),(native,24,129),(native.replace('sbc #$18','sbc #$10'),16,129),
              (tail.replace('sbc #$18','sbc #$10').replace('ora #$01','ora $06'),16,0),
              (tail.replace('sbc #$18','sbc #$10').replace('ora #$01','ora $06'),16,1),
              (tail.replace('sbc #$18','sbc #$10').replace('ora #$01','ora $06'),16,2))
    shared=assemble(source(),0xa000)
    cpus=[MPU(memory=bytearray(65536)) for _ in range(2)]
    rng=Random(0x2c004)
    count=0
    for variant,origin,policy in variants:
        old=assemble(variant,0xa000)
        cpus[0].memory[0xa000:0xa000+len(old)]=old
        cpus[1].memory[0xa000:0xa000+len(shared)]=shared
        for i in range(600):
            initial=bytearray(rng.randbytes(0x800))
            for offset in range(0x200,0x300,4):
                initial[offset]=248 if i%4==0 or rng.randrange(3)==0 else rng.randrange(240)
            packet=bytes((rng.randrange(0,64,2),rng.choice((0,1,2,3,32,64,128,192)),rng.randrange(0,49),rng.choice((248,0,4,8,16,24,64))))*rng.randrange(1,9)
            y=rng.choice((0,16,32,128,192,223,240))
            x=rng.choice((0,1,8,120,230,240,248,255))
            outputs=[]
            for cpu in cpus:
                m=cpu.memory
                m[:0x800]=initial
                m[4],m[5],m[6],m[9],m[10]=origin,len(packet),policy,0,192
                m[0xc000]=len(packet)
                m[0xc001:0xc001+len(packet)]=packet
                m[0x5d9d],m[0x5d9e]=x,y
                cpu.pc,cpu.sp,cpu.a,cpu.x,cpu.y=0xa000,255,0,0,0
                cpu.stPushWord(0x7fff)
                for step in range(4000):
                    if cpu.pc==0x8000:break
                    cpu.step()
                assert cpu.pc==0x8000 and cpu.sp==255
                outputs.append((bytes(m[0x200:0x300]),cpu.x,cpu.y,bytes(m[:0x100]),bytes(m[0x5c00:0x6000])))
            assert outputs[0]==outputs[1],(origin,policy,i,x,y)
            count+=1
    return dict(cases=count,reader_bytes=len(shared),reader_SHA256=sha256(shared).hexdigest(),
                scope='OAM, X/Y, zero page and ExRAM equivalence. Direct reader entries. FarCall, interrupts and native runtime pending.',
                source_only=True)
