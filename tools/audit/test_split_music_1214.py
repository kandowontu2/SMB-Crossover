"""Compare the extended loader's RAM across the installed scores and Celeste."""
from component_split_music_1214 import *
import pack_celeste_music_1214 as Cel
from unittest.mock import patch
OUT=ROOT/'build/split-test-1214'
def check_front(image,z):
    mem=list(bytearray(65536))
    a=M.off(99,0xa000)
    mem[0xa000:0xc000]=image[a:a+8192]
    def run(pc,x=0):
        cpu=D.NesMPU(memory=mem,pc=pc)
        cpu.x=x
        cpu.sp=0xe0
        cpu.stPushWord(0x7aff)
        for _ in range(80):
            if cpu.pc in (0x7b00,0x015a,z['LoadIfNeeded']):return cpu
            cpu.step()
        raise AssertionError(hex(cpu.pc))
    menu=M.Menu
    for i,row in enumerate(menu.read_rows(image)):
        c=run(menu.word(image,0xa1f9),i)
        assert c.a*256+mem[menu.word(image,0xa203)+c.x]==row['variant_pointer'],i
        assert run(menu.VALUE_HELPER).a==row['variant_value'],i
    a=M.off(14,START)
    mem[START:END]=image[a:a+END-START]
    for i in range(67):
        mem[0x7308]=128
        mem[0x73c9]=i
        for kind in (0,1):
            mem[0x73ca]=kind
            c=run(z['Browser'])
            assert (c.pc==z['LoadIfNeeded'] and c.a==6)==(i==66),i
    for raw in range(64):
        for variant in range(16):
            mem[0x6002]=raw
            mem[0x730a]=variant
            c=run(z['Game'])
            assert (c.pc==z['LoadIfNeeded'] and c.a==6)==(raw==0 and variant==4)

def test():
    audit=json.loads((ROOT/'docs/qa/celeste-tails-1214.json').read_bytes())
    assert audit['parent']==PIN and len(audit['reads'])==101
    assert set(PAGES)<=set(audit['pages'])
    assert audit['starts']==[STARTS[p] for p in audit['pages']]
    assert all(not row.get(str(p)) for row in audit['reads'].values() for p in PAGES)
    raw=ROM.read_bytes()
    import compose_celeste_host_1214 as Host
    actual=[]
    with patch.object(Host,'OUT',OUT):
        image,z=Host.build(raw,capture=actual)
    check_front(image,z)
    def unpack(offset):
        return decode(raw[:CHR]+raw[CHR+476*1024+offset:],0,1)[0]
    banks=[unpack(sum(PARTS[:j])) for j in range(4)]
    original=originals(raw)
    sets=[original,decode(raw,308,2),decode(raw,111,1)]+[[banks[0],x]for x in banks[1:]]+[actual]
    m=D.Bus(image,image[CHR+743*1024:CHR+756*1024])
    pos=M.off(14,START)
    list.__setitem__(m,slice(START,END),image[pos:pos+END-START])
    m.ram[4][0x1ff0:0x1ff4]=bytes([83,89,11,3])
    m.ram[5][:],m.ram[6][:]=original
    saved=list(map(bytes,m.ram))
    rows=[]
    for target in (6,3,6,4,5,2,6,1,0):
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
        assert m[0xd8ab]==0xad and m[0xdff0]==(TAGS+(90,))[target]
        for i,bank in enumerate(sets[target],5):
            assert bytes(m.ram[i])==bank,(target,i)
        if target==2:assert bytes(m.ram[6])==before
        assert all(bytes(m.ram[i])==saved[i]for i in (0,1,2,3,7))
        assert all(m.ram[4][i]==v for i,v in enumerate(saved[4]) if not(0x1800<=i<0x1900 or 0x1a26<=i<0x1a2c or 0x1c00<=i<0x1e00 or i==0x1ff0))
        if target==6:
            size=sum(len(encode(x))for x in actual)
            n=0
            while sum(1024-STARTS[p] for p in PAGES[:n])<size:
                n+=1
                assert n<=len(PAGES)
            assert m.ppu_pages=={493,*PAGES[:n]}
            assert m.ppu_reads==513+size+n
        elif target>=3:assert m.ppu_pages<=set(range(476,494))
        rows.append(dict(target=target,reads=m.ppu_reads,cycles=c.processorCycles,pages=sorted(m.ppu_pages)))
        print(target,c.processorCycles,flush=True)
    out=OUT
    out.mkdir(exist_ok=True)
    (out/'proof.json').write_text(json.dumps(dict(passed=True,parent=H(raw),candidate=H(image),rows=rows,
        scope='CPU variant and browser routing for 67 rows, 1024 game tuples up to LoadIfNeeded. Direct Route with initialized WRAM4. No playback or installation.'),indent=2)+'\n')
if __name__=='__main__':test()
