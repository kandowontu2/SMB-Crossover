"""Bounded actual-code DK menu decoder/cursor component qualification.

No ROM output, Mesen, native phase model, whole pending Main or installation.
Interrupt cuts are explicitly forced source diagnostics, not physical timing.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
from verify_native_relocation import NesMPU
import compose_dk_roster_spacing_1225 as Child

ROOT=Path(__file__).resolve().parents[2]
KEY='DK_roster_spacing_CPU_v3_1225'
H=lambda b:sha256(b).hexdigest()
off=lambda b,p:16+b*8192+(p&8191)


class Bus(list):
    def __init__(self,raw,bank=66):
        super().__init__([0]*65536);self.raw=raw;self.tags=[0xfe,bank|128,0xf4,0xff];self.low=0
        self.ram=[bytearray(8192)for _ in range(8)];self.vram=bytearray(16384);self.ppu=0;self.t=0;self.w=0;self.ctrl=0x80
        self.output=[];self.source=[];self.io=[];self.stack_floor=255
        for a,v in {0x145:bank|128,0x139:255,0x775:1,0x771:0,0x7307:2,0x6002:39,0x72da:255,0x727d:255,
            0x6f37:255,0x7da1:0xf4,0x779:0x80}.items():self[a]=v
        list.__setitem__(self,slice(0x15a,0x17b),raw[8208:8241]);self.io=[]

    def __getitem__(self,a):
        if not isinstance(a,int):return list.__getitem__(self,a)
        if a>=0x8000:
            tag=self.tags[(a-0x8000)//8192]
            if tag&128:
                if tag==0xc2 and 0xae1b<=a<0xafd3:self.source.append(a)
                return self.raw[off(tag&127,a)]
            return self.ram[tag&7][a&8191]
        if 0x6000<=a<0x8000:return self.ram[self.low][a&8191]
        if a==0x2002:self.w=0;return 0
        if a in(0x4015,0x5204):return 0
        return list.__getitem__(self,a)

    def __setitem__(self,a,v):
        if not isinstance(a,int):return list.__setitem__(self,a,v)
        v&=255
        if a>=0x8000:
            tag=self.tags[(a-0x8000)//8192];assert not tag&128,('ROM write',a);self.ram[tag&7][a&8191]=v;return
        if 0x6000<=a<0x8000:self.ram[self.low][a&8191]=v;return
        if 0x100<=a<0x200:self.stack_floor=min(self.stack_floor,a&255)
        if a>=0x2000:self.io.append((a,v))
        if a==0x2000:self.ctrl=v;self.t=(self.t&0xf3ff)|((v&3)<<10)
        elif a==0x2006:
            if self.w==0:self.t=(self.t&255)|((v&63)<<8)
            else:self.t=(self.t&0x7f00)|v;self.ppu=self.t
            self.w^=1
        elif a==0x2005:
            if self.w==0:self.t=(self.t&0x7fe0)|(v>>3)
            else:self.t=(self.t&0x0c1f)|((v&7)<<12)|((v&248)<<2)
            self.w^=1
        elif a==0x2007:
            self.vram[self.ppu&0x3fff]=v;self.output.append((self.ppu&0x3fff,v));self.ppu=(self.ppu+(32 if self.ctrl&4 else 1))&0x7fff
        elif 0x5114<=a<=0x5117:self.tags[a-0x5114]=v
        elif a==0x5113:self.low=v&7
        list.__setitem__(self,a,v)

    def state(self):
        return(bytes(list.__getitem__(self,slice(0,0x6000))),tuple(bytes(r)for r in self.ram),tuple(self.tags),self.low,
            self.ppu,self.t,self.w,self.ctrl)


def registers(c):return(c.pc,c.a,c.x,c.y,c.p,c.sp)


def call(m,pc,a=0,x=71,y=0,p=0x31):
    c=NesMPU(memory=m,pc=pc);c.a,c.x,c.y,c.p,c.sp=a,x,y,p,210;c.stPushWord(0x7aff)
    for _ in range(1000):
        if c.pc==0x7b00:break
        assert m[c.pc],('BRK',hex(c.pc),m.tags);c.step()
    else:raise AssertionError(('Call bound',hex(c.pc)))
    assert c.sp==210
    return c


def initializer(raw,p,interrupts=False):
    m=Bus(raw);m.ppu=0x2bcd;m.t=0x2bcd;m.w=1;m.output=[];m.source=[];m.io=[]
    c=NesMPU(memory=m,pc=0xa588);c.a,c.x,c.y,c.p,c.sp=0xae,71,0,p,210
    seen=set();cuts=[]
    for _ in range(20000):
        if c.pc==0xa5b9:break
        if interrupts and c.pc not in seen:
            seen.add(c.pc)
            before=registers(c);scratch=bytes(m[:11]);smc=bytes(m[0x15a:0x17b]);maps=(tuple(m.tags),m.low)
            cursor=(m.ppu,m.t,m.w,m.ctrl);start=c.processorCycles
            c.nmi()
            for _ in range(5000):
                if registers(c)==before:break
                assert m[c.pc],('NMI BRK',hex(c.pc),m.tags);c.step()
            else:raise AssertionError(('NMI bound',hex(c.pc),before))
            assert scratch==bytes(m[:11])and smc==bytes(m[0x15a:0x17b])and maps==(tuple(m.tags),m.low)
            after_cursor=(m.ppu,m.t,m.w,m.ctrl)
            assert cursor==after_cursor,('Busy NMI changed loader PPU cursor',hex(before[0]),cursor,after_cursor)
            cuts.append(dict(kind='NMI',PC=f'{before[0]:04X}',cycles=c.processorCycles-start,
                PPU_before=cursor,PPU_after=after_cursor))
            before=registers(c);start=c.processorCycles;c.irq();accepted=c.pc!=before[0]
            if accepted:
                for _ in range(128):
                    if registers(c)==before:break
                    assert m[c.pc];c.step()
                else:raise AssertionError('IRQ bound')
                assert scratch==bytes(m[:11])and maps==(tuple(m.tags),m.low)
            cuts.append(dict(kind='IRQ',PC=f'{before[0]:04X}',accepted=accepted,cycles=c.processorCycles-start))
        assert m[c.pc],('Decoder BRK',hex(c.pc));c.step()
    else:raise AssertionError('Decoder bound')
    expected,consumed=Child.decode(raw[Child.STREAM_AT:Child.STREAM_AT+440])
    assert consumed==440 and bytes(m.vram[0x2000:0x2400])==expected
    assert m.output==list(enumerate(expected,0x2000))
    assert m.source==list(range(0xae1b,0xafd3))
    assert registers(c)==(0xa5b9,0,0,0xa4,(p|0x30)&~0x80|2,210)
    return m,c,cuts


def initializer_equivalence(old,new):
    cycles=[];digest=sha256()
    for p in range(256):
        a,ca,_=initializer(old,p);b,cb,_=initializer(new,p)
        assert registers(ca)==registers(cb)and a.state()==b.state()
        assert a.io[:6]==b.io[:6]
        digest.update(bytes((p,ca.a,ca.x,ca.y,ca.p,ca.sp)))
        cycles.append((ca.processorCycles,cb.processorCycles))
    forced=[]
    for raw in(old,new):
        _,_,cuts=initializer(raw,0x31,True);forced.append(cuts)
    return dict(passed=True,all256_P=True,continuation='A66:A5B9 after actualA588 JMP/AFD3 PHP/SEI andB028 PLP',
        exact_AXYP_SP_native_RAM_8banks_maps=True,exact1024_ordered_native_PPUDATA_writes=True,exact440_ordered_source_reads=True,
        old_cycles=sorted({a for a,b in cycles}),new_cycles=sorted({b for a,b in cycles}),ABI_SHA256=digest.hexdigest(),
        forced_interrupts=forced,interrupt_scope='Actual native CPU.nmi/irq at each first reached instruction head; source diagnostics only. Busy gate139FF/screenoff1/Mode0/menu2/raw39. IRQ acceptance follows actual I, no field repair.')


def cursors(old,new):
    cases=0;integration=[];expected_nt=Child.decode(new[Child.STREAM_AT:Child.STREAM_AT+440])[0]
    changed_indices={1,2} # two command address bytes, relative to offset
    for slot in range(33):
        for p in range(256):
            for value in(0xfd,36):
                for queue in(0,60):
                    buses=[];cpus=[]
                    for raw in(old,new):
                        m=Bus(raw,124);m[0x7309]=slot;m[0x4ae]=queue;m.io=[]
                        c=call(m,0xaca5,value,p=p);assert m[0x4ae]==queue+4
                        buses.append(m);cpus.append(c)
                    assert registers(cpus[0])==registers(cpus[1])
                    a,b=buses
                    native_a=bytearray(a.state()[0]);native_b=bytearray(b.state()[0])
                    # Only exact command destination bytes may differ.
                    for j in(0,1):
                        i=0x4af+queue+j;native_a[i]=native_b[i]
                    assert native_a==native_b and a.state()[1:]==b.state()[1:]
                    cases+=1
        for header in(0,0x81):
            m=Bus(new,124);m.vram[0x2000:0x2400]=expected_nt;m[0x7309]=slot;m[0x146]=header
            target=int(Child.cursor_rows(new,expected_nt)[slot]['address'],16)
            for value in(0xfd,36):
                m[0x4ae]=0;m.output=[];call(m,0xaca5,value)
                assert bytes(m[0x4af:0x4b4])==bytes((target>>8,target&255,1,value,0))
                m[0]=0xaf;m[1]=4;call(m,0x8082)
                assert m.output==[(target,value)]
                expected=bytearray(expected_nt);expected[target-0x2000]=value
                assert m.vram[0x2000:0x2400]==expected
            assert m.vram[0x2000:0x2400]==expected_nt
            integration.append(dict(slot=slot,header=header,target=f'{target:04X}',arrow_then_clear_full_NT_restored=True))
    return dict(passed=True,leaf_cases=cases,all33_slots=True,all256_P=True,arrow_and_blank=True,queue_offsets=[0,60],
        exact_unmasked_AXYP_SP=True,exact_native_RAM_8banks_maps=True,
        queue_projection='Only the two exact current command destination bytes. Payload/length/offset/terminator and all other state remain strict.',
        actual_native_writer='PRG126:8082 UpdateScreen through unchangedC116:CE5B header andC999 FastNmiVramCopy',integration=integration)


def save(path,value):
    old=path.read_bytes();text=old.decode();assert KEY not in json.loads(old);end=text.rfind('}')
    addition=(','if json.loads(old)else'')+json.dumps(KEY)+':'+json.dumps(value,separators=(',',':'))
    temp=path.with_name('receipt.dk-cpu.tmp');temp.write_bytes((text[:end]+addition+text[end:]).encode())
    assert path.read_bytes()==old;temp.replace(path)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==Child.PARENT
    image=Child.compose(raw);assert H(image)==Child.CANDIDATE and Child.inverse(image)==raw
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,installed=False,new_allocation=False,
        source_SHA256=H(Path(__file__).read_bytes()),adapter_SHA256=H(Path(Child.__file__).read_bytes()),
        CPU_model_SHA256=H((ROOT/'tools/audit/verify_native_relocation.py').read_bytes()),
        parent_SHA256=H(raw),candidate_SHA256=H(image),exact_inverse=True)
    try:
        q['initializer']=initializer_equivalence(raw,image);q['cursors']=cursors(raw,image);q['passed']=True
    except Exception as e:
        q['counterexample']=repr(e);save(a.output/'receipt.json',q);raise
    save(a.output/'receipt.json',q)
    print('DK_SPACING_CPU',q['passed'],q['cursors']['leaf_cases'],H(json.dumps(q,separators=(',',':')).encode()),flush=True)


if __name__=='__main__':main()
