"""Check stale variant isolation and compare pause APU state to the parent."""
from compose_celeste_host_1214 import S,OUT,build,json
from test_split_music_1214 import check_front
def load(image,bank,base,mem):
    a=S.M.off(bank,base)
    mem[base:base+8192]=image[a:a+8192]
def run(mem,pc,stop):
    c=S.D.NesMPU(memory=mem,pc=pc)
    c.sp=0xdc
    c.stPushWord(0x7aff)
    for i in range(300):
        if c.pc in stop:return c
        assert mem[c.pc],hex(c.pc)
        c.step()
    raise AssertionError(hex(c.pc))
def check(raw,image):
    mem=bytearray(65536)
    for bank in (43,109,110,119,120,125,127):
        load(image,bank,0xe000,mem)
        load(image,63,0xa000,mem)
        for owner in range(64):
            for alt in (0,1,2,3,4,5,6,7,8,255):
                mem[0x730a]=alt
                mem[0x6002]=owner
                mem[0x5015]=3
                c=run(mem,0xb565,{0xaa23})
                assert mem[0x5115]==0x85 and mem[0x5015]==(3 if owner==0 and alt==4 else 0)
        mem[0xaa23]=0x60
        mem[0x145]=0xbf
        c=run(mem,0xb565,{0x7b00})
        assert mem[0x5115]==0xbf and c.sp==0xdc
    load(image,5,0xa000,mem)
    for owner in range(64):
        for alt in range(16):
            mem[0x730a]=alt
            mem[0x6002]=owner
            mem[0x5116]=4
            c=run(mem,0xbb92,{0xdb00,0xae22})
            assert (c.pc,mem[0x5116])==((0xdb00,6) if owner==0 and alt==4 else (0xae22,4))
    a,b=bytearray(65536),bytearray(65536)
    for rom,m in ((raw,a),(image,b)):
        load(rom,5,0xa000,m)
        m[0x771]=1
        m[0x5015]=3
    for cmd in [1]+[0]*60+[2]+[0]*41:
        for m in (a,b):
            m[0x100]=cmd
            c=run(m,0xaa23,{0x7b00})
            assert c.sp==0xdc
        assert a[:0x100]==b[:0x100] and a[0x100:0x1c0]==b[0x100:0x1c0]
        assert a[0x200:0x5015]==b[0x200:0x5015] and b[0x5015]==0
    assert not b[0x7c7]
if __name__=='__main__':
    raw=S.ROM.read_bytes()
    image,z=build(raw)
    check_front(image,z)
    check(raw,image)
    print('PASS',S.H(image))
    (OUT/'gate.json').write_text(json.dumps(dict(candidate=S.H(image),gate=1024,fixed=4480,pause=103))+'\n')
