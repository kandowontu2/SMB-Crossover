"""Proportional genuine WWF cold/public/fault/ISR checks; one aggregate.

No cartridge files, emulator, production-source edit or allocation. Current
six-owner menu/Select/Start supplies the public loader's entire live frame.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,inspect,json,time
import compose_wwf_cold_pair_copy_1215 as C
import study_wwf_cold_pair_copy_1215 as Study
import qualify_lives_portrait_isr_1214 as Clone
import qualify_empty_actor_music_m0_1214 as Current

I,T=Study.I,Study.T
H=lambda b:sha256(b).hexdigest()
NAMES=('HULK HOGAN','TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN','RANDY SAVAGE','ANDRE THE GIANT')
PIN='b27a46ed9d378f2d48e7b42f559d6546bda590f59937874c21f1082287147b61'
PROTOTYPE='d7629fbe168350899f56470bd13b2b299b0c02f8ee0d1fb017728e2b47937b33'
COMPOSER='a40001bbbe08d2cfeb55a701a9e49b0cbe3e18f831fbedb100f27f4a42ada076'


class Bus(I.Hot.Bus64):
    wf_point=None;wf_fault=None;wf_used=False;wf_isr=False
    wf_copy=0;wf_verify=0
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if not isinstance(at,int):return value
        if self.wf_isr:
            if 0x8000<=at<0x10000 and self.rawtags[(at-0x8000)//8192]==0xe0 and 0x1d46<=at&8191<0x1d8c:
                self.wf_alias.append(('read',self.wf_point,at))
            return value
        p=self.wf_point
        if p in((0xe0,0xdd46),(0xe0,0xdd4c))and at==0x2007:
            self.wf_copy+=1
            if self.wf_fault==('copy',self.wf_copy)and not self.wf_used:
                self.wf_used=True;return value^1
        if p in((0xe0,0xdd62),(0xe0,0xdd68))and 0xa000<=at<0xc000 and self.rawtags[1]in(1,2,3):
            self.wf_verify+=1
            if self.wf_fault==('readback',self.wf_verify)and not self.wf_used:
                self.wf_used=True;return value^1
        return value
    def __setitem__(self,at,value):
        if isinstance(at,int)and not self.wf_isr and self.wf_point in((0xe0,0xdd49),(0xe0,0xdd4f))and 0xa000<=at<0xc000:
            if self.wf_fault==('write',self.wf_copy)and not self.wf_used:
                self.wf_used=True;value^=1
        return super().__setitem__(at,value)


class CPU(Current.CurrentAuditCPU):
    def step(self):
        self.memory.wf_point=T.point(self)
        return super().step()


class Seed(Exception):
    def __init__(self,c):self.cpu=c


def seed(raw,name):
    original=I.recorder
    def recorder(base):
        Parent=original(base)
        class Capture(Parent):
            def step(self):
                # Current genuine WfScene already owns its19-byte frame and
                # calls the typed inner loader directly (B8E7->A9FD).
                if T.point(self)==(0xe0,0xa9fd):raise Seed(self)
                return super().step()
        return Capture
    with patch.object(I.Hot,'Bus64',Bus),patch.object(I,'recorder',recorder):
        try:I.observe(raw,name)
        except Seed as caught:
            c=caught.cpu
            assert c.memory[0x6002]==29 and c.memory[0x771]==1 and c.memory[0x775] and c.memory[0x139]==255
            return c
    raise AssertionError(('No genuine typed WfLoad inner entry reached',name))


def arena(c0,raw):
    m=Clone.clone(c0.memory);m.bundle=dict(m.bundle,raw=raw)
    for win,tag in enumerate(m.rawtags):
        if tag&128:m.raw_page(win,tag)
    m.wf_copy=m.wf_verify=0;m.wf_used=False;m.wf_fault=None;m.wf_isr=False
    return m


def execute(m,c0,*,pc=None,fault=None,watch=None,flags=None):
    m.wf_copy=m.wf_verify=0;m.wf_used=False;m.wf_fault=fault
    c=CPU(memory=m,pc=c0.pc if pc is None else pc)
    c.a,c.x,c.y,c.p,c.sp=c0.a,c0.x,c0.y,c0.p if flags is None else flags,c0.sp
    ret=(m[0x101+c.sp]|m[0x102+c.sp]<<8)+1;stop=(ret&65535,(c.sp+2)&255)
    minimum=c.sp;before=m.ppu_reads
    for _ in range(2_000_000):
        if(c.pc,c.sp)==stop:break
        minimum=min(minimum,c.sp)
        if watch:watch(c)
        c.step()
    else:raise AssertionError(('Actual public WWF bound',T.point(c)))
    return c,dict(CPU=c.processorCycles,minimum_SP=minimum,raw_return=T.regs(c),
        PPU_data_reads=m.ppu_reads-before,copy_bytes=m.wf_copy,readback_bytes=m.wf_verify,
        fault_reached=m.wf_used,private_writes=len(m.ram_writes),
        ordered_private_writes_SHA256=H(json.dumps(m.ram_writes,separators=(',',':')).encode()))


def compare(a,ca,b,cb):
    assert T.regs(ca)==T.regs(cb),'Public raw AXYP/SP/PC'
    assert a.ram==b.ram and len(a.ram)==8
    assert all(list.__getitem__(a,i)==list.__getitem__(b,i)for i in list(range(0x100))+list(range(0x101+ca.sp,0x8000)))
    for key in('rawtags','banks','low_bank','chr_latches','upper','lastset','ppu_addr','toggle','buffer','ppuctrl','vram',
               'protection','blocked','ram_writes','ppu_log','joint_io_writes','joint_reads'):
        assert getattr(a,key)==getattr(b,key),('Exact public state/order',key)
    assert len(a.writes)==len(b.writes)
    dead=Counter()
    for left,right in zip(a.writes,b.writes):
        if left==right:continue
        at,old=left;bt,new=right
        assert at==bt and 0x100<=at<=0x100+ca.sp
        assert(old,new)in((0x5c,0x62),(0x86,0x89)),('Private relocated JSR words only',left,right)
        dead[old,new]+=1
    assert dead[0x5c,0x62]<=24 and dead[0x86,0x89]<=1
    return dict(dead_stack_low_return_changes={f'{a:02x}->{b:02x}':n for(a,b),n in dead.items()})


def direct(m,target,*,a=0x53,x=0x47,y=0x6d,p=0x61):
    for name in('writes','ram_writes','ppu_log','joint_reads','joint_io_writes'):
        setattr(m,name,[])
    c=CPU(memory=m,pc=target);c.a,c.x,c.y,c.p,c.sp=a,x,y,p,0xdf;c.stPushWord(0x5aff)
    c0=type('Frame',(),dict(pc=target,a=a,x=x,y=y,p=p,sp=c.sp))()
    return execute(m,c0)


def pair(c0,raw,image,fault=None,flags=None):
    a,b=arena(c0,raw),arena(c0,image)
    ca,left=execute(a,c0,fault=fault,flags=flags);cb,right=execute(b,c0,fault=fault,flags=flags)
    scope=compare(a,ca,b,cb)
    if fault:
        assert left['fault_reached']and right['fault_reached']and not ca.p&1
        assert a.ram[2][0x1fe0]==a.ram[3][0x1fe0]==0
    else:assert ca.p&1 and left['copy_bytes']==right['copy_bytes']==24576 and left['readback_bytes']==right['readback_bytes']==24576
    return a,b,dict(passed=True,parent=left,candidate=right,saved_cycles=left['CPU']-right['CPU'],**scope)


def public(raw,image):
    rows=[];first=None
    for name in NAMES:
        c0=seed(raw,name)
        a,b,row=pair(c0,raw,image);row['name']=name
        assert row['saved_cycles']==61441
        if first is None:first=c0
        # Actual authenticated public check, then retirement invalidates both
        # views. Public reload restores the complete same owner image.
        ca,left=direct(a,0xa9a5);cb,right=direct(b,0xa9a5);compare(a,ca,b,cb);assert ca.p&1
        ca,_=direct(a,0xaaaa);cb,_=direct(b,0xaaaa);compare(a,ca,b,cb)
        assert a.ram[2][0x1fe0]==a.ram[3][0x1fe0]==0
        ca,_=direct(a,0xa9a5);cb,_=direct(b,0xa9a5);compare(a,ca,b,cb);assert not ca.p&1
        ca,left=direct(a,0xa9d1);cb,right=direct(b,0xa9d1);compare(a,ca,b,cb);assert ca.p&1
        row['auth_retire_reject_reload_exact']=True;rows.append(row)
        print('WWF_PUBLIC',name,row['saved_cycles'],flush=True)
    flag_rows=[]
    for p in(0x20,0x21,0x61,0xe1):
        a,b=arena(first,raw),arena(first,image)
        ca,left=direct(a,0xa9d1,p=p);cb,right=direct(b,0xa9d1,p=p);compare(a,ca,b,cb)
        assert(ca.a,ca.x,ca.y,ca.p&0xcf)==(0x53,0x47,0x6d,((p&0xcf)&254)|1)
        flag_rows.append(dict(input_P=p,return_P=ca.p))
    return dict(passed=True,rows=rows,raw_flag_envelopes=flag_rows,
        exact='Six genuine WfScene B8E7->typedinnerA9FD frames; additionally actual publicA9D1/auth/retire/reload wrappers and four incomingP envelopes. Complete24KiB copy plus original variant patch/validator/full headers; all8WRAM/live native+33SMC/stack/maps/PPU/byte-order/raw return exact. Only25 proven dead-stack privateJSR low return bytes differ on success.')


def faults(raw,image):
    c0=seed(raw,NAMES[0]);rows=[]
    for kind in('copy','write','readback'):
        for at in(1,12289,24576):
            a,b,row=pair(c0,raw,image,(kind,at));row.update(kind=kind,payload_byte=at)
            # Reject the invalid publication, then retry through the actual
            # public loader without a new constructor or invented owner RAM.
            for m in(a,b):m.wf_fault=None
            ca,_=direct(a,0xa9a5);cb,_=direct(b,0xa9a5);compare(a,ca,b,cb);assert not ca.p&1
            ca,left=direct(a,0xa9d1);cb,right=direct(b,0xa9d1);compare(a,ca,b,cb);assert ca.p&1
            row['invalid_auth_and_clean_retry_exact']=True;rows.append(row)
            print('WWF_FAULT',kind,at,row['parent']['copy_bytes'],row['parent']['readback_bytes'],flush=True)
    return dict(passed=True,rows=rows,scope='Transient source-copy read corruption, destination-write corruption and first/middle/last independent readback corruption. Existing first failing byte/partial writes/PPU cursor/return flags/unwind/header invalidation exact; retries use the untouched resulting machine state.')


def probe(c):
    assert c.p&4 and c.memory[0x139]==255 and c.memory[0x775]
    m=Clone.clone(c.memory);m.wf_isr=True;m.wf_alias=[]
    n=CPU(memory=m,pc=c.pc);n.a,n.x,n.y,n.p,n.sp=c.a,c.x,c.y,c.p,c.sp
    before=T.regs(n);live=T.peek(m,0x101+n.sp,0x200);zp=T.peek(m,3,11);smc=T.peek(m,0x15a,0x17b)
    actors=tuple(bytes(v)for v in m.ram[1:4]);maps=(tuple(m.rawtags),m.low_bank,m.upper,tuple(m.chr_latches),m.lastset)
    ppu=m.ppu_addr,m.toggle,m.buffer,m.ppuctrl
    n.irq();assert T.regs(n)==before and not n.processorCycles
    n.nmi();minimum=n.sp
    for steps in range(200000):
        if(n.pc,n.sp)==(before[5],before[4]):break
        minimum=min(minimum,n.sp);n.step()
    else:raise AssertionError(('WWF actual busyNMI bound',T.point(n)))
    m.wf_isr=False
    assert T.regs(n)==before and T.peek(m,0x101+n.sp,0x200)==live
    assert T.peek(m,3,11)==zp and T.peek(m,0x15a,0x17b)==smc
    assert tuple(bytes(v)for v in m.ram[1:4])==actors
    after=(tuple(m.rawtags),m.low_bank,m.upper,tuple(m.chr_latches),m.lastset)
    nmi_cycles=n.processorCycles;completed_mapper_pair=False
    if after!=maps:
        # Existing failure code writes CurrentBank then5115. At the one
        # intervening head the ordinary NMI restores the newshadow early.
        # Both executions converge at the original nextSTA5115; code stays
        # in fixedC96, so this completes the actual instruction, not a repair.
        assert c.pc in(0xddc4,0xddd1),('Unexpected cold mapper gap',T.point(c),maps,after)
        assert bytes(m[c.pc:c.pc+3])==bytes.fromhex('8d1551')
        expected=list(maps[0]);expected[1]=c.a
        assert after==(tuple(expected),*maps[1:]) and m[0x145]==c.a
        n.step();assert T.regs(n)==(before[0],before[1],before[2],before[3],before[4],before[5]+3)
        assert(tuple(m.rawtags),m.low_bank,m.upper,tuple(m.chr_latches),m.lastset)==after
        completed_mapper_pair=True
    assert (m.ppu_addr,m.toggle,m.buffer,m.ppuctrl)==ppu
    assert not m.wf_alias and not m.blocked
    assert not any(at in(0x2006,0x2007,0x4014,0x5113,0x512b,0x5130)for at,_ in m.joint_io_writes)
    return minimum,dict(cycles=nmi_cycles,steps=steps,hardware_APU_writes=len(m.joint_io_writes),
        original_mapper_pair_completed=completed_mapper_pair)


def interrupts(raw,image):
    rows=[]
    for name in NAMES:
        c0=seed(image,name);m=arena(c0,image);seen=set();minimum=255;counts=Counter();heads=set()
        def watch(c):
            nonlocal minimum
            if T.point(c)[0]!=0xe0 or not C.START<=c.pc<C.END:return
            pc=c.pc;heads.add(pc);key=(pc,'first')
            high=m[4]
            if name==NAMES[0]and pc in(0xdd46,0xdd4c,0xdd51,0xdd52,0xdd54,0xdd68,0xdd6c,0xdd6f)and high in(0xa0,0xa3,0xbc,0xbf)and c.y in(0,1,2,127,128,253,254,255):
                key=(pc,high,c.y,c.x==1)
            elif high==0xbf and c.y in(0,254,255):key=(pc,'last',c.y,c.x==1)
            if key in seen:return
            seen.add(key);low,result=probe(c);minimum=min(minimum,low);counts[result['cycles']]+=1
        execute(m,c0,watch=watch)
        assert {0xdd46,0xdd4c,0xdd52,0xdd54,0xdd65,0xdd68,0xdd6a,0xdd6f,0xdd87,0xdd8a}<=heads
        row=dict(passed=True,name=name,reached_cuts=len(seen),busy_NMIs=len(seen),masked_IRQ_checks=len(seen),minimum_SP=minimum,
            NMI_cycles=dict(counts),reached_key_SHA256=H(json.dumps(sorted(seen,key=str),separators=(',',':')).encode()))
        rows.append(row);print('WWF_ISR',name,len(seen),minimum,flush=True)
    # A real mismatch reaches the changed conditional branch with Z clear,
    # then the original failure continuation/header invalidation.
    c0=seed(image,NAMES[0]);m=arena(c0,image);failure=set();minimum=255
    def fail_watch(c):
        nonlocal minimum
        if T.point(c)[0]==0xe0 and(c.pc==0xdd6a and not c.p&2 or 0xddbf<=c.pc<=0xddda):
            if c.pc not in failure:
                failure.add(c.pc);low,_=probe(c);minimum=min(minimum,low)
    c,_=execute(m,c0,fault=('readback',12289),watch=fail_watch)
    assert not c.p&1 and {0xdd6a,0xddbf,0xddd9,0xddda}<=failure
    return dict(passed=True,rows=rows,failure=dict(reached_heads=sorted(failure),minimum_SP=minimum,
        original_failure_mapper_pair_contract='AtDDC4/DDD1 the NMI may install the new CurrentBank shadow before the original pendingSTA5115. FixedC96code and rawregisters stay exact; executing that actual nextstore converges with the ordinary path.'),
        scope='Genuine reached initialized six-owner I=1/NDFF cold heads; Hulk includes both alternatingcopy loads, first/last256Bpages, Y127/128/253/254/255/0 and X1 completion. ExactrawAXYP/PC/SP/live33SMC+ZP/actorbanks/PPU/maps retained; NMI never reads changedcodecells. HardwareIRQ is masked, not an unmaskedISR theorem.')


def recipe(raw,image):
    assert C.inverse(image)==raw and C.compose(image)==image and C.inverse(raw)==raw
    changed=[i for i,(a,b)in enumerate(zip(raw,image))if a!=b];assert changed and all(C.AT<=i<C.AT+70 for i in changed)
    disjoint=bytearray(raw);disjoint[1234]^=1;disjoint=bytes(disjoint)
    assert C.inverse(C.compose(disjoint))==disjoint
    for at in(0,20,69):
        bad=bytearray(raw);bad[C.AT+at]^=1
        try:C.compose(bad)
        except AssertionError:pass
        else:raise AssertionError('Foreign partial envelope accepted')
    assert Study.program(raw)[0]==image
    # Actual registered resident routes cannot target the moved private
    # verification head; all current absolute heads and complete FarCalls
    # are checked separately from raw pointer-looking data.
    table=raw[16+79*8192:16+80*8192];public=[]
    for i in range(144):
        kind=table[0x1975+i];tag=table[0x1a33+kind]
        pc=table[0x18e5+i]|table[0x1a05+kind]<<8
        if tag&127==96:public.append((i,tag,pc))
        assert not(tag==0xe0 and C.START<=pc<C.END)
    rda=[]
    for kind,count,bo,ho in T.Residency.RDA_TABLES:
        for i in range(count):
            if raw[bo+i]&127==96:
                rda.append((kind,i,raw[bo+i],raw[ho+i]))
                assert raw[ho+i]not in(0xbd,0xdd)
    body=raw[16:1048592]
    assert not any(bytes((op,0x5f,0xdd))in body for op in(0x20,0x4c))
    assert bytes.fromhex('20fd a9')==raw[16+96*8192+0x18e7:16+96*8192+0x18ea]
    assert bytes.fromhex('a9e08da17d8d16512000dd60')==raw[16+96*8192+0xa09:16+96*8192+0xa15]
    return dict(passed=True,exact_local_inverse_and_idempotence=True,unrelated_bytes_preserved=True,
        no_installed_parent_dependency=True,changed_file_offsets=changed,old70_SHA256=C.OLD_SHA,new70_SHA256=C.NEW_SHA,
        current_public144_bank96_targets=public,current_RDA224_bank96_pages=rda,
        exact_genuine_scene_B8E7_A9FD_and_inner_C96_DD00_call_bound=True,
        moved_DD5F_no_global_absolute_JSR_JMP=True,
        private_head_contract='WfVerifyPage is an inner counted loop of this current cold core, reached by fallthrough and its two local relative branches only; public144/RDA224 have no C96 BD/DD page ingress. Authored references are export/definition/its own two branches only. Newlocalrelativebranches targetDD65; copyentryDD46 and externalcontinuationsDD8C/DDBF/DE21/DEFA fixed.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--stage',required=True,choices=('recipe','public','faults','isr'));a=ap.parse_args()
    raw=I.ROM.read_bytes();assert H(raw)==PIN
    assert H(Path(Study.__file__).read_bytes())==PROTOTYPE and H(Path(C.__file__).read_bytes())==COMPOSER
    image=C.compose(raw);path=a.output/'receipt.json';outer=json.loads(path.read_bytes());key='WWF_cold_pair_copy_qualification_1215'
    q=outer.get(key,{})
    bindings=dict(parent_SHA256=H(raw),candidate_SHA256=H(image),composer_SHA256=COMPOSER,prototype_SHA256=PROTOTYPE)
    if any(q.get(k)!=v for k,v in bindings.items()):q=dict(passed=False,stages={})
    q.update(bindings,source_only=True,Mesen=False,ROM_files=0,source_qualified=False)
    functions=dict(recipe=('recipe',),public=('public','seed','arena','execute','compare','direct','pair'),faults=('faults','seed','arena','execute','compare','direct','pair'),isr=('interrupts','probe','seed','arena','execute'))
    def function_binding(stage):
        names=functions[stage]
        text='\n'.join(inspect.getsource(globals()[n])for n in names)
        return H((inspect.getsource(Bus)+inspect.getsource(CPU)+text).encode())
    for stage in list(q['stages']):
        if q['stages'][stage].get('active_function_SHA256')!=function_binding(stage):del q['stages'][stage]
    started=time.monotonic();result=globals()[dict(recipe='recipe',public='public',faults='faults',isr='interrupts')[a.stage]](raw,image)
    result.update(active_function_SHA256=function_binding(a.stage),observed_qualifier_SHA256=H(Path(__file__).read_bytes()))
    result['seconds']=round(time.monotonic()-started,3);q['stages'][a.stage]=result
    q['passed']=set(q['stages'])=={'recipe','public','faults','isr'}and all(v['passed']for v in q['stages'].values())
    outer[key]=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    assert I.ROM.read_bytes()==raw
    print('WWF_QUALIFICATION',a.stage,q['passed'],result['seconds'],flush=True)


if __name__=='__main__':main()
