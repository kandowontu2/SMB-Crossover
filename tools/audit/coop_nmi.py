"""Private co-op lag audio guard. FF is busy Main, FE is lag service."""
from coop_mario_kernel import assemble, DISPATCH

BANKS=(43,109,110,119,120,125,127)


def install(image):
    spans=[]
    def put(bank,pc,old,new):
        start=16+8192*bank+(pc&8191)
        assert image[start:start+len(old)]==old,(bank,hex(pc))
        assert len(new)==len(old),(hex(pc),len(new),len(old))
        image[start:start+len(old)]=new
        spans.append((bank,pc&8191,len(old)))
    # The first $8519 call already relies on X returning as 1. The next
    # routine $A313 begins by setting X=8. Preserve the two $0D stores.
    # The discarded $0144 store/load only preserved A until LDA $013B.
    original=bytes.fromhex('a201860d201985ca860d2019852013a3208fab20d58520518620dfbf8d4401688d45018d1551ad4401')
    old=original+assemble(DISPATCH,0x841a).ljust(45,b'\xea')
    assert image[16+0x313:16+0x315]==bytes.fromhex('a208')
    code=assemble("""
ldx #$01
objects:
stx $0d
jsr $8519
dex
bpl @objects
jsr $a313
jsr $ab8f
jsr $85d5
jsr $8651
jsr $bfdf
pla
sta $0145
sta $5115
"""+DISPATCH+"""
beq @resume
; Only Mario variants 0 and 1 refresh CHR during lag.
lda $730a
lsr a
ora $6002
jmp $e374
resume:
""",0x83f1)
    put(126,0x83f1,old,code)
    # X was loaded from NmiDisable before arming the IRQ. IRQ saves X.
    # A nested NMI still resets scroll and counts a skipped frame, but
    # must not remap the suspended worker's windows or tick audio twice.
    gate=assemble("""
inx
beq @first
jmp $e403
first:
dec $0139
jmp $843d
""",0x85a5)
    put(126,0x85a5,bytes.fromhex('ad0260d006ad0a73c902603860'),gate.ljust(13,b'\xea'))
    # Compress four sequential CHR stores. CPX supplies clear carry on
    # each taken loop branch. The following code overwrites A and X.
    before=bytes.fromhex('aa8e4f01e88e5001e88e5101e88e5201a20ba9009de073cad0faa206bdc7e09d4801ca10f7a21aeaeaeaeaeaea')
    after=assemble("""
ldx #$00
clc
page:
sta $014f,x
adc #$01
inx
cpx #$04
bne @page
""",0x8a53)+before[16:-6]
    # Branch over the entire return stub to the original INC $0146.
    after=after+bytes.fromhex('d007ee39014c03e4ea')
    put(126,0x8a53,before,after)
    for bank in BANKS:
        # Normal NMI also runs audio with an unshadowed A window. Hold FE
        # through that call, or a second NMI can replace A29 under the driver.
        # Buffer 6 uses offset $55 and all others use 0. Keep the CMP carry
        # and share the lag path's audio call and marker restore.
        assert image[16+126*8192+0x150:16+126*8192+0x152]==bytes([0,0x55])
        put(bank,0xe3e6,bytes.fromhex('a000ae7407e006d001c8be5081a9009dae049daf048d7407205df04868'),
            assemble("""
ldx #$55
lda $0774
cmp #$06
beq @reset
ldx #$00
reset:
lda #$00
sta $04ae,x
sta $04af,x
sta $0774
dec $0139
jmp $e379
nop
""",0xe3e6))
        put(bank,0xe345,bytes.fromhex('ad3901'),bytes.fromhex('ae3901'))
        put(bank,0xe371,bytes.fromhex('20a585b003'),bytes.fromhex('4ca585d003'))
        put(bank,0xe37c,bytes.fromhex('4c03e4'),bytes.fromhex('4c798a'))
    return spans


def check_chr(parent,image):
    """Compare writes and live registers for every possible starting page."""
    from py65.devices.mpu6502 import MPU
    machines=[]
    for data in (parent,image):
        c=MPU(memory=bytearray(65536))
        c.memory[0x8000:0xa000]=data[16+126*8192:16+127*8192]
        c.memory[0xe0c7:0xe0ce]=bytes(range(7))
        machines.append(c)
    assert machines[1].memory[0x8a87:0x8a8b]==bytes((0,4,8,12))
    # GetAreaType clears carry before computing the offset. LoadAreaPointer
    # callers update counters, set mode or call ChgAreaMode. The split path
    # at $87CF tests BIT's V and then LSR's C. No caller uses returned C.
    # Check exact flag effects separately, including synthetic page $7C
    # whose last increment crosses signed 127.
    for first in range(256):
        states=[]
        for c in machines:
            m=c.memory
            m[0x146:0x153]=bytes([first])*13
            m[0x73e0:0x73ec]=bytes([255])*12
            c.a,c.pc,c.p=first,0x8a53,0x30|(first&1)
            for _ in range(150):
                if c.pc==0x8a86:break
                c.step()
            assert c.pc==0x8a86
            states.append((c.a,c.x,c.y,c.p,m[0x146:0x153],m[0x73e0:0x73ec]))
        a,x,y,p,chr_pages,upper=states[0]
        expected=(p&~0x41)|1|(0x40 if first==124 else 0)
        assert states[1]==(a,x,y,expected,chr_pages,upper),(first,states)
    return 256


def verify(parent,image):
    from itertools import product
    import qualify_lag_menu_irq_1226 as lag
    ordinary=nested=0
    for bank,menu,disabled in product(BANKS,range(9),(0,1)):
        for busy in (0,255):
            before,a=lag.vector(parent,bank,menu,busy,disabled,255)
            after,b=lag.vector(image,bank,menu,busy,disabled,255)
            assert len(a['audio'])==len(b['audio'])==1
            assert lag.effective_io(before)==lag.effective_io(after),(bank,menu,busy,disabled)
            assert lag.N._persistent(before,0xc8)==lag.N._persistent(after,0xc8)
            ordinary+=1
        # Recreate the suspended A29 worker and stale A24 foreground shadow.
        m=lag.base_machine(image,bank,menu)
        m[0x139],m[0x775],m[0x13a]=254,disabled,255
        m.maps[1],m[0x145],m[0x6002]=0x9d,0x98,26
        m.maps[2]=m[0x7da1]=0xc9
        m.clear()
        cpu=lag.N.machine(m,0xaacc,sp=0xbc)
        state=lag.N.regs(cpu)
        cpu.nmi()
        for _ in range(100):
            if cpu.pc==0xaacc:break
            assert cpu.pc!=0xf05d
            cpu.step()
        assert cpu.pc==0xaacc and lag.N.regs(cpu)==state
        assert m.maps[1:3]==[0x9d,0xc9] and m[0x145]==0x98
        assert m[0x139]==254 and m[0x13a]==0
        assert not any(addr==0x5115 for addr,value in m.IO)
        assert [v for addr,v in m.IO if addr==0x5204]==([] if disabled else [3 if menu==8 else 131])
        nested+=1
    return dict(ordinary=ordinary,nested=nested,chr_cases=check_chr(parent,image))
