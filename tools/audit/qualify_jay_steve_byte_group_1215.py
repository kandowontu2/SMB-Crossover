"""Current initialized Jay/Steve byte-group runtime and caller gates.

One aggregate; actual cold, warm scene and real current busy-NMI vectors.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json
import compose_jay_steve_byte_group_1215 as C
import inspect_shared_header_pair_1130 as Headers
import qualify_lives_portrait_isr_1214 as Clone
import check_shared_tail_residency_1130 as Residency

S=C.Build.Current;T,N,W=S.T,S.N,S.W
H=lambda b:sha256(b).hexdigest()
SPAN=(0xb800,0xbc00)

def header_leaf(raw,headers):
    m=Headers.Memory(raw);m.tag=2;m[0x7da1]=2;m[8]=0x28;m[9]=0xa7
    for bank,value in zip((2,3),headers):m.banks[bank][0x1fe0:0x1ff0]=value
    c=Headers.NesMPU(memory=m,pc=0xaf23);c.a,c.x,c.y,c.p,c.sp=83,71,109,0x71,224;c.stPushWord(0x5aff)
    for _ in range(2000):
        if(c.pc,c.sp)==(0x5b00,224):break
        c.step()
    else:raise AssertionError('Actual four-byte warm header bound')
    assert m.tag==2
    return bool(c.p&1)

def static(raw,image):
    old=C.P.inspect(raw);q=C.inspect(image);head=q['header'];original=old['header']
    assert q['decoded']==old['decoded']and len(head)==1024
    for lo,hi in((0,0xf0),(0x11b,0x132),(0x151,0x157),(0x175,0x1e8),(0x20c,0x39d)):
        assert head[lo:hi]==original[lo:hi],('Original mount/scatter/GetByte/map/compare/failure tails',hex(lo),hex(hi))
    assert C.P.following(C.P.carrier(raw))==old['cookie']and old['cookie'][:4]==bytes.fromhex('aa10200f')
    assert q['cookie'][:4]==bytes.fromhex('aa102010')and raw.count(old['cookie'])==image.count(q['cookie'])==3
    assert header_leaf(image,(q['cookie'],q['cookie']))
    assert not header_leaf(image,(old['cookie'],old['cookie']))
    for bank in(0,1):
        for i in range(4):
            values=[bytearray(q['cookie']),bytearray(q['cookie'])];values[bank][i]^=1
            assert not header_leaf(image,values)
    assert q['header'][0x1c5:0x1db]==original[0x1c5:0x1db]
    # Exact finite direct CFG of the installed1KiB kernel. External services
    # are retained calls; the B800 bank-aware tail enters the retainedB850.
    from py65.devices.mpu6502 import MPU
    from py65.disassembler import Disassembler
    memory=[0]*65536;memory[0xb800:0xbc00]=head;d=Disassembler(MPU(memory=memory))
    todo=[0xb800,0xb850];heads={};edges=[]
    while todo:
        pc=todo.pop()
        if pc in heads:continue
        assert 0xb800<=pc<0xbc00
        n,text=d.instruction_at(pc);op=memory[pc];assert op and '???'not in text,(hex(pc),text)
        heads[pc]=text
        if op in(0x60,0x40):continue
        if op==0x4c:
            target=memory[pc+1]|memory[pc+2]<<8
            if 0xb800<=target<0xbc00:todo.append(target);edges.append((pc,target))
            else:assert target==0x15a
            continue
        if op==0x20:
            target=memory[pc+1]|memory[pc+2]<<8
            if 0xb800<=target<0xbc00:todo.append(target);edges.append((pc,target))
        elif op in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
            target=pc+2+int.from_bytes(bytes((memory[pc+1],)),'little',signed=True)
            assert 0xb800<=target<0xbc00;todo.append(target);edges.append((pc,target))
        todo.append(pc+n)
    assert {0xb935,0xb951,0xb957,0xb975,0xb9e8,0xb9ff,0xbbad}<=set(heads)
    public=[];table=image[16+79*8192:16+80*8192]
    for row in range(144):
        i=table[0x1975+row];tag=table[0x1a33+i];pc=table[0x18e5+row]|table[0x1a05+i]<<8
        if tag==1 and 0xb800<=pc<0xbc00:public.append((row,pc))
    rda=[]
    for kind,count,bo,ho in Residency.RDA_TABLES:
        for i in range(count):
            if image[bo+i]==1 and 0xb8<=image[ho+i]<=0xbb:rda.append((kind,i))
    assert not public and not rda,(public,rda)
    return dict(passed=True,header_bytes=1024,kernel_copy_bytes=1024,new_execution_outside_original_mount=False,
        original22_scatter_rows=True,BA0C_reader_BA61_compare_history_failure_full16_commit_literal=True,
        fourth_byte_explicit_revision='Prior following() constructor explicitly changedAA10200E→AA10200F. This distinct byte format usesAA102010, all3 source-backed views together; current four-byte warm key rejects the old cache.',
        current_warm_leaf_cases=10,full16_kernel_publish_and_compare_literal=True,
        kernel_CFG_heads=len(heads),reclaimed_block_callers={hex(v):[hex(a)for a,b in edges if b==v]for v in(0xb935,0xb957,0xb9e8,0xb9ff,0xbbad)},
        public144_and_RDA224_direct_kernel_targets=[public,rda],
        scope='Exact source-owned current kernel CFG and declared public/RDA target closure. Fixed existingB800 bootstrap/FRC targetB850 is retained; old literalPutB951, ringB975, failureB9B4 and completionB9C5 entries stay fixed. No arbitrary synthesized private pointers are admitted.')

class Bus(S.Bus):
    qual_isr=False;qual_warm=False
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if isinstance(at,int)and 0x8000<=at<=0xffff:
            tag=self.rawtags[(at-0x8000)//8192]
            if tag==1 and 0x1800<=at&8191<0x1c00:
                if self.qual_isr:self.qual_kernel_access.append(('read',getattr(self,'jay_point',None),at,value))
                if self.qual_warm:self.qual_warm_access.append(('read',getattr(self,'jay_point',None),at,value))
        if self.qual_isr and at in(0x2002,0x2007):self.qual_ppu_reads.append((at,value))
        return value
    def __setitem__(self,at,value):
        if self.qual_isr and isinstance(at,int)and(0x2000<=at<=0x2007 or 0x4000<=at<=0x4017 or 0x5000<=at<=0x5206):
            self.qual_hardware.append((at,value&255))
        return super().__setitem__(at,value)

def call(m,target):
    m[0x16a]=83;m[0x16c]=target&255;m[0x16d]=target>>8
    c=S.CPU(memory=m,pc=0x15a);c.a,c.x,c.y,c.p,c.sp=0xc1,71,109,0x71,224;c.stPushWord(0x5aff)
    for _ in range(8000000):
        if(c.pc,c.sp)==(0x5b00,224):return c
        assert m[c.pc],('Actual scene/retire BRK',T.point(c));c.step()
    raise AssertionError(('Scene/retire bound',hex(target),T.point(c)))

def fields(m):
    N.put(m,OperMode=1,NmiDisable=255,FamilyMainCommit=1,DisableScreenFlag=1,Mirror_PPUMASK=0)

def equal(a,b,old,new):
    saved=[bytes(b.ram[k][0x1fe0:0x1ff0])for k in(1,2,3)];inner=bytes(b.ram[1][0x1b9d:0x1bad])
    for k in(1,2,3):b.ram[k][0x1fe0:0x1ff0]=old
    b.ram[1][0x1b9d:0x1bad]=old
    try:
        differences=[(k,i)for k in range(8)for i,(x,y)in enumerate(zip(a.ram[k],b.ram[k]))if x!=y]
        assert all(k==1 and 0x1800<=i<0x1c00 for k,i in differences),differences[:32]
        native=[i for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
        assert not native,('Warm native',native[:32])
        assert(a.rawtags,a.chr_latches,a.vram,a.ppuctrl)==(b.rawtags,b.chr_latches,b.vram,b.ppuctrl)
    finally:
        for k,v in zip((1,2,3),saved):b.ram[k][0x1fe0:0x1ff0]=v
        b.ram[1][0x1b9d:0x1bad]=inner

def warm(raw,image):
    old=C.P.inspect(raw)['cookie'];new=C.NEW_COOKIE;rows=[]
    with patch.object(S,'Bus',Bus):
        for name in('JAY MCCRAY','STEVE HERMANN'):
            a,_=S.cold(raw,name);b,_=S.cold(image,name)
            for m in(a,b):m.qual_warm=True;m.qual_warm_access=[]
            with T.context(),patch.object(N,'NesMPU',S.CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',S.CPU),patch.object(T.B.Profile,'normal_nmi',S.Profile.normal_nmi):
                for _ in range(4):
                    for m in(a,b):T.B.main_step(m,0,S.Current.Profile.Main.Calls())
                    equal(a,b,old,new)
                cpus=[]
                for m in(a,b):fields(m);before=m.ppu_reads;c=call(m,0xa696);assert m.ppu_reads==before;cpus.append(c)
                assert all(getattr(cpus[0],k)==getattr(cpus[1],k)for k in('a','x','y','p','sp'))
                equal(a,b,old,new)
                assert not a.qual_warm_access and not b.qual_warm_access
                for m in(a,b):
                    m.qual_warm=False;fields(m)
                    headers=[bytes(m.ram[k][0x1fe0:0x1ff0])for k in(2,3)]
                    call(m,0xae0a)
                    assert headers==[bytes(m.ram[k][0x1fe0:0x1ff0])for k in(2,3)],'AE0A retains actual AA10 pair'
                    N.put(m,SelectedCharacter=38);fields(m);c=call(m,0xae00)
                    assert c.p&1 and all(m.ram[k][0x1fe0]==0xa7 for k in(2,3))
                    N.put(m,SelectedCharacter=16);fields(m);call(m,0xa696)
                equal(a,b,old,new)
            rows.append(dict(name=name,passed=True,four_actual_Main_updates=True,warm_scene_no_source_reads=True,
                warm_kernel_alias_reads=0,actual_AE0A_preserves_AA_pair=True,
                actual_foreign_constructor_route=[16,38,16],real_cold_scene_retry_exact=True))
            print('JAY_BYTE_WARM',name,flush=True)
    return dict(passed=True,rows=rows)

def probe(original,variant):
    m=Clone.clone(original.memory);m.qual_isr=True;m.qual_kernel_access=[];m.qual_hardware=[];m.qual_ppu_reads=[]
    c=S.CPU(memory=m,pc=original.pc);c.a,c.x,c.y,c.p,c.sp=original.a,original.x,original.y,original.p,original.sp
    if variant:c.a^=0x5a;c.x^=0x10;c.p^=0x41
    assert c.p&4 and N.get(m,'NmiDisable')==255
    before=T.regs(c);live=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x15a,0x17b)
    actor=tuple(map(bytes,m.ram[1:4]));zp=T.peek(m,3,11);maps=(tuple(m.rawtags),m.upper,tuple(m.chr_latches))
    ppu=(m.ppu_addr,m.toggle,m.buffer)
    cycles=c.processorCycles;c.irq();assert T.regs(c)==before and c.processorCycles==cycles
    c.nmi();minimum=c.sp
    for steps in range(200000):
        if(c.pc,c.sp)==(before[5],before[4]):break
        minimum=min(minimum,c.sp);c.step()
    else:raise AssertionError(('Actual Jay busy NMI bound',T.point(c)))
    m.qual_isr=False
    assert T.regs(c)==before and T.peek(m,0x101+c.sp,0x200)==live and T.peek(m,0x15a,0x17b)==smc
    assert tuple(map(bytes,m.ram[1:4]))==actor and T.peek(m,3,11)==zp
    assert(tuple(m.rawtags),m.upper,tuple(m.chr_latches))==maps and(m.ppu_addr,m.toggle,m.buffer)==ppu
    assert not m.qual_kernel_access and not m.qual_ppu_reads
    assert not any(at in(0x2006,0x2007,0x4014)for at,v in m.qual_hardware)
    view=(T.peek(m,0,0x100),T.peek(m,0x145,0x17b),T.peek(m,0x101+c.sp,0x8000),tuple(map(bytes,m.ram)),
        bytes(m.vram),maps,ppu,m.ppuctrl,tuple(m.qual_hardware),c.processorCycles)
    return view,dict(cycles=c.processorCycles,minimum_SP=minimum,APU_writes=sum(0x4000<=at<=0x4017 or 0x5000<=at<=0x5015 for at,v in m.qual_hardware))

def isr(image):
    Base=S.CPU;rows=[];reached=set();minimum=255;names=[]
    class CPU(Base):
        def step(self):
            nonlocal minimum
            m=self.memory
            if isinstance(m,Bus)and m.rawtags[1]==1 and m.jay_active:
                pc=self.pc
                if 0xb935<=pc<0xb951 or 0xb957<=pc<0xb975 or 0xb9e8<=pc<0xba0c or 0xbbad<=pc<0xbc00:
                    key=(names[-1],pc,m.ram[1][0x1ace],m.ram[1][0x1ad2]==0)
                    if key not in reached:
                        reached.add(key);a,row=probe(self,False);b,other=probe(self,True)
                        assert a==b and row==other,('Busy NMI transient AX/C/V independence',key)
                        minimum=min(minimum,row['minimum_SP']);rows.append(dict(name=key[0],PC=pc,compare=key[2],control_refill=key[3],**row))
                        if len(rows)%50==0:print('JAY_BYTE_ISR',len(rows),minimum,flush=True)
            return super().step()
    with patch.object(S,'Bus',Bus),patch.object(S,'CPU',CPU):
        for name in('JAY MCCRAY','STEVE HERMANN'):
            names.append(name);S.cold(image,name)
    assert len(rows)>100 and {r['compare']for r in rows}=={0,1}
    return dict(passed=True,cuts=len(rows),actual_busy_NMI=2*len(rows),hardware_masked_IRQ_checks=2*len(rows),minimum_SP=minimum,rows=rows,
        exact='RawAXYP/SP/PC/live stack/33SMC/ZP03..0A/actorRAM1..3/maps/CHR/PPU cursor+buffer. No kernel access/PPU2002or2007read/partial2006or2007orDMA. All8WRAM/native/APU/timing independent of foregroundAX/C/V.',
        scope='Genuine initialized Jay and Steve menu/Select/Start cold states at every reached changed block head, both store/compare phases and control-refill classes. I remains set: IRQ is hardware-masked, not executed unmasked.')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--warm',action='store_true');ap.add_argument('--isr',action='store_true');a=ap.parse_args()
    raw=C.Codec.ROM.read_bytes();image=C.compose(raw);q=dict(source_only=True,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),composer_source_SHA256=H(Path(C.__file__).read_bytes()),
        parent_SHA256=H(raw),candidate_SHA256=H(image))
    key='Jay_Steve_byte_group_ISR_1215'if a.isr else'Jay_Steve_byte_group_warm_1215'if a.warm else'Jay_Steve_byte_group_static_1215'
    q.update(isr(image)if a.isr else warm(raw,image)if a.warm else static(raw,image))
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer[key]=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('JAY_BYTE_GATE',key,q['passed'],flush=True)

if __name__=='__main__':main()
