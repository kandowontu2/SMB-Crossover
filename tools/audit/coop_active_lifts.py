"""P2-only contact with a native drop or initially stationary right lift."""



def check(image):
    from py65.devices.mpu6502 import MPU
    from coop_menu_matrix import PARTNERS
    cpu=MPU(memory=bytearray(65536))
    m=cpu.memory
    for bank,address in ((126,0x8000),(43,0xa000),(78,0xc000)):
        start=16+8192*bank
        m[address:address+8192]=image[start:start+8192]
    assert m[0x8cdb:0x8cf1]==bytes.fromhex('a07fd002a00fa902d004a01ca9038403e820f88ba60d')
    def step():
        cpu.pc,cpu.sp=0xa880,255
        for _ in range(2000):
            if cpu.pc==0x15a:return
            cpu.step()
        raise AssertionError(hex(cpu.pc))
    tests=0
    for partner in set(PARTNERS.values()):
        for slot in range(6):
            for kind in (41,42):
                for mode in ('active','paused','outside','rising','shared','floor'):
                    m[:0x800]=bytes(2048)
                    m[15],m[0x768],m[0x74a]=8,partner,int(mode=='paused')
                    m[16+slot],m[23+slot],m[0xa5+slot],m[0x646+slot]=1,kind,1,6
                    m[0x566+slot]=slot if mode=='shared' else 255
                    m[0x76+slot],m[0xbe+slot]=80,144
                    m[0x5d9c:0x5dbd]=bytes([194,154 if mode=='outside' else 88,128,253 if mode=='rising' else 0])+bytes(29)
                    m[0x75],m[0xbd],m[0xd]=29,176,5-slot
                    if mode=='floor':
                        m[0x380:0x390]=bytes([0x51])*16
                    for i in range(14 if mode=='floor' else 9):
                        if i and kind==42:m[0x76+slot]+=m[0x47+slot]//16
                        step()
                        assert (m[0x75],m[0xbd],m[0xd])==(29,176,5-slot)
                        if mode=='active':
                            assert m[0x5d9e]+16==m[0xbe+slot],(partner,slot,i,m[0x5d9e],m[0xbe+slot])
                            assert m[0x5d9d]==m[0x76+slot]+8
                        if mode=='floor' and kind==41:assert m[0x5d9e]<=144
                        if mode=='rising':break
                    if kind==41:
                        assert (m[0xbe+slot]>144)==(mode in ('active','floor')),(partner,slot,mode,m[0xbe+slot])
                    else:
                        assert m[0x47+slot]==(16 if mode in ('active','shared','floor') else 0)
                    tests+=1
    return tests


