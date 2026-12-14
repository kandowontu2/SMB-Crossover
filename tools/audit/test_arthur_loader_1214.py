"""Test cartridge loader across the Arthur, Celeste and legacy cache tags."""
import compose_arthur_music_1214 as A
from component_split_music_1214 import *
def test():
    raw=ROM.read_bytes()
    image,z=A.build(raw)
    m=D.Bus(image,image[CHR+743*1024:CHR+756*1024])
    pos=M.off(14,START)
    list.__setitem__(m,slice(START,END),image[pos:pos+END-START])
    m.ram[4][0x1ff0:0x1ff4]=bytes([83,89,11,3])
    m.ram[5][:],m.ram[6][:]=originals(raw)
    saved=list(map(bytes,m.ram))
    rows=[]
    for target in (7,6,7,3,7,2,1,0):
        m.ppu_reads=0
        m.ppu_pages.clear()
        c=D.NesMPU(memory=m,pc=z['Route'])
        c.a=target
        c.sp=0xd7
        c.stPushWord(0x7aff)
        for _ in range(3000000):
            if c.pc==0x7b00:break
            assert m[c.pc],hex(c.pc)
            c.step()
        else:raise AssertionError(hex(c.pc))
        assert c.sp==0xd7 and m.low==0 and m.c==4
        assert m[0xdff0]==(TAGS+(90,71))[target]
        assert all(bytes(m.ram[i])==saved[i]for i in (0,1,2,3,7))
        if target==7:
            assert m.ppu_pages=={493,421,422,423,424}
            assert bytes(m.ram[5])==A.audio()[0]
        if target==0:assert list(map(bytes,m.ram[5:7]))==saved[5:7]
        rows.append(dict(target=target,cycles=c.processorCycles,pages=sorted(m.ppu_pages)))
        print(target,c.processorCycles,flush=True)
    A.OUT.mkdir(exist_ok=True)
    (A.OUT/'loader.json').write_text(json.dumps(dict(candidate=H(image),rows=rows))+'\n')
if __name__=='__main__':test()
