"""Run the assembled A14 decoder across all six music cache tags."""
from compose_cv3_loader_1214 import *
def decode(raw,page,count):
    source=iter(raw[CHR+page*1024:])
    out=[]
    for _ in range(count):
        bank=bytearray()
        while len(bank)<8192:
            v=next(source)
            if v<128:
                bank.extend(next(source) for _ in range(v+1))
            else:
                delta=((v&15)<<8)+next(source)-4096
                size=3+((v>>4)&7)
                if size==10:size=next(source)
                for _ in range(size):bank.append(bank[delta])
        assert len(bank)==8192
        out.append(bytes(bank))
    return out
def test():
    raw=ROM.read_bytes()
    image,z,banks=compose(raw)
    original=originals(raw)
    sets=[original,decode(raw,308,2),decode(raw,111,1)]+[[banks[0],x]for x in banks[1:]]
    m=D.Bus(image,image[CHR+743*1024:CHR+756*1024])
    pos=M.off(14,START)
    list.__setitem__(m,slice(START,END),image[pos:pos+END-START])
    m.ram[4][0x1ff0:0x1ff4]=bytes([83,89,11,3])
    m.ram[5][:],m.ram[6][:]=original
    saved=list(map(bytes,m.ram))
    rows=[]
    for target in (3,4,5,2,3,1,4,0):
        before=bytes(m.ram[6])
        m.ppu_reads=0
        m.ppu_pages.clear()
        c=D.NesMPU(memory=m,pc=z['Route'])
        c.a=target
        c.sp=0xd7
        c.stPushWord(0x7aff)
        for count in range(3000000):
            if c.pc==0x7b00:break
            assert m[c.pc],hex(c.pc)
            c.step()
        else:raise AssertionError(hex(c.pc))
        assert c.sp==0xd7 and m.low==0 and m.c==4
        assert m[0xd8ab]==0xad and m[0xdff0]==TAGS[target]
        for i,bank in enumerate(sets[target],5):
            assert bytes(m.ram[i])==bank,(target,i)
        if target==2:assert bytes(m.ram[6])==before
        assert all(bytes(m.ram[i])==saved[i]for i in (0,1,2,3,7))
        assert all(m.ram[4][i]==v for i,v in enumerate(saved[4]) if not(0x1800<=i<0x1900 or 0x1a26<=i<0x1a2c or i==0x1ff0))
        if target>=3:assert m.ppu_pages<=set(range(476,494))
        rows.append(dict(target=target,reads=m.ppu_reads,cycles=c.processorCycles,pages=sorted(m.ppu_pages)))
        print(target,c.processorCycles,flush=True)
    out=ROOT/'build/cv3-loader-1214'
    out.mkdir(exist_ok=True)
    (out/'proof.json').write_text(json.dumps(dict(passed=True,parent=H(raw),candidate=H(image),rows=rows,
        scope='CPU decoder with initialized WRAM4. Direct Route entries only.'),indent=2)+'\n')
if __name__=='__main__':test()
