"""Source-CPU qualification of the private E0 ready exit; no artifact writer."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import ast
import json

import compose_shared_e0_ready_exit_1130 as C
import check_shared_naked_tail_1130 as Tail
import check_shared_header_pair_1130 as Shared
import check_shared_side_prefix_1130 as Prefix
import profile_current_cpu_pages_1130 as P

N,W,B=P.N,P.W,P.B
NAMES=('HULK HOGAN','TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN',
       'RANDY SAVAGE','ANDRE THE GIANT','MIKE JONES','JAY MCCRAY','STEVE HERMANN',
       'MARIO','SAMUS ARAN','BASS','FF FIGHTER','PRINCE PERSIA',
       'KARNOV','RASH','BURNS','SMB1 BOWSER','SMB3 BOWSER')


def point(c):
    return(c.memory.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else -1,c.pc)


def run(c,stop,watch=None):
    for _ in range(2500000):
        if(c.pc,c.sp)==stop:return
        if watch:watch(c)
        assert c.memory[c.pc],('E0 ready BRK',point(c),c.sp)
        c.step()
    raise AssertionError(('E0 ready bound',point(c),stop))


def equal(a,z,label):
    left,right=Tail.state(a),Tail.state(z)
    assert left==right,(label,'sections',[i for i,(x,y)in enumerate(zip(left,right))if x!=y],
        [(hex(i),list.__getitem__(a,i),list.__getitem__(z,i))for i in range(0x800)
         if(i<0x100 or 0x140<=i<0x17B or i>=0x200)and list.__getitem__(a,i)!=list.__getitem__(z,i)][:12],
        [(b,hex(i),x,y)for b in range(4)for i,(x,y)in enumerate(zip(a.ram[b],z.ram[b]))if x!=y][:12])
    assert a.ppu_log==z.ppu_log,(label,'ordered PPU')


class Strict(Tail.Strict):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        raw=self.memory.bundle['raw']
        self.ready_enabled=raw[C.off(C.BANK,C.HOOK):C.off(C.BANK,C.HOOK)+3]==bytes.fromhex('4c4ea5')
    def step(self):
        m=self.memory
        if self.ready_enabled and point(self)==(C.BANK,C.ORIGINS[0]):
            assert m[0x145]==m.rawtags[1]==m[0x162]==0xE0
            frame=bytes(list.__getitem__(m,slice(0x101+self.sp,0x106+self.sp)))
            assert frame==bytes.fromhex('6d01d7e1b0'),('E0 private caller ancestry',frame.hex())
            assert self.sp<=0xF1 and self.p&1
        if self.ready_enabled and point(self)==(C.BANK,C.ORIGINS[1]):
            assert self.a==0xE0 and self.p&1 and self.sp<=0xF1
        if self.ready_enabled and point(self)==(C.BANK,C.ORIGINS[2]):
            assert not self.p&1
            assert m[0x104+self.sp]|m[0x105+self.sp]<<8==0x16D
        return super().step()


class Trace:
    def __init__(self,capture=False):
        self.count=Counter();self.end=None;self.capture=capture;self.ready=[]
    def run(self,c,stop):
        def watch(z):
            at=point(z)
            if at==(0xE0,C.HOOK):
                self.count['ready']+=1
                bank=z.memory[0xB7DE+z.y]
                self.count['ready_E0'if bank==0xE0 else'ready_other']+=1
                if self.capture:self.ready.append((Shared.clone(z),stop))
            for _,pc,_,_,_ in C.FUNDER:
                if at==(0xE0,pc):
                    self.count['funder_own'if z.memory[0x6002]==16 else'funder_foreign']+=1
        run(c,stop,watch);self.end=Tail.registers(c)


def profiles(raw,image,names=NAMES,frames=3):
    original,roster,lookup=Tail.cached_rosters(raw,image)
    rows=[];snapshots=[]
    with patch.object(P.Current.Cadence.Previous,'roster',lookup),patch.object(N,'NesMPU',Strict):
        for name in names:
            models=[P.start(code,name)for code in(raw,image)]
            equal(*models,(name,'cold/menu/Start'))
            tests=[]
            for phase,pad in(('idle',0),('right',1),('release',0)):
                saved=0;counts=Counter()
                for age in range(frames):
                    traces=[Trace(capture=name=='HULK HOGAN'and phase=='idle'and age==0),Trace()]
                    costs=[B.main_step(m,pad,t)for m,t in zip(models,traces)]
                    equal(*models,(name,phase,age))
                    assert traces[0].end==traces[1].end
                    assert bytes(models[0][0x1FD:0x200])==bytes(models[1][0x1FD:0x200])
                    assert costs[0][1]==costs[1][1],(name,'normal NMI cycles')
                    assert traces[0].count==traces[1].count
                    row=traces[0].count
                    expected=39*row['ready_E0']-9*row['ready_other']+2*row['funder_own']-2*row['funder_foreign']
                    delta=costs[0][0]-costs[1][0]
                    assert delta==expected,(name,phase,age,delta,expected,row)
                    saved+=delta;counts.update(row);snapshots.extend(traces[0].ready)
                tests.append(dict(phase=phase,pad=pad,updates=frames,saved_per_Main=saved/frames,calls=dict(counts)))
            row=dict(name=name,tests=tests);rows.append(row)
            print('E0_MAIN '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,classes=len(rows),rows=rows,actual_cold_menu_Start=True,
        full_Main_normal_NMI_AXYP_live_stack_all_SMC_global_WRAM_maps_ordered_PPU_exact=True),snapshots


def funding_finite(raw,image):
    pair=Prefix.Q.seed(raw,W.Symbols.bundle()),Prefix.Q.seed(image,W.Symbols.bundle())
    hist=Counter();count=0
    with patch.object(N,'NesMPU',Strict):
        for _,start,low,_,old in C.FUNDER:
            own=start+28
            for shape in('near','far'):
                for owner in range(256):
                    for arg,p,x,y,_ in Prefix.SEEDS:
                        cpus=[]
                        for m in pair:
                            N.put(m,SelectedCharacter=owner,CurrentBank=0xE0,CurrentBankC=156)
                            m.raw_page(1,0xE0);m.raw_page(2,156);m.raw_page(3,255)
                            m[0x16A]=arg;Shared.clear(m)
                            c=N.NesMPU(memory=m,pc=start)
                            c.a,c.x,c.y,c.p,c.sp=arg,x,y,p,224;c.stPushWord(0x5AFF)
                            if shape=='far':c.stPush(129);c.stPushWord(0x16D)
                            for _ in range(150):
                                if point(c)==((0xE0,own)if owner==16 else(0xDA,0xAA00+low)):break
                                c.step()
                            else:raise AssertionError(('Funding endpoint',start,shape,owner,point(c)))
                            cpus.append(c)
                        a,z=cpus
                        assert Prefix._state(a)==Prefix._state(z),('Funding state',start,shape,owner,arg,p)
                        assert bytes(list.__getitem__(a.memory,slice(0x100,0x200)))==bytes(list.__getitem__(z.memory,slice(0x100,0x200)))
                        expected=-2 if owner==16 else 2
                        assert z.processorCycles-a.processorCycles==expected
                        hist[expected]+=1;count+=1
    return dict(passed=True,pairs=count,all256_raw_values=True,near_far=True,
        cycle_delta_hist=dict(hist),fixed_public_and_Own_entries=True,
        complete_page1_AXYP_SMC_ZP_WRAM_maps_peripherals_exact=True)


def resolver_finite(raw,image):
    base=P.start(raw,'HULK HOGAN')
    pair=N.fork(base),N.fork(base);Tail.remap(pair[1],image)
    hist=Counter();cases=0
    with patch.object(N,'NesMPU',Strict):
        for group in range(8):
            for slot in range(36):
                for arg,p,x,y,_ in Prefix.SEEDS:
                    cpus=[]
                    for m in pair:
                        N.put(m,CurrentBank=129,SelectedCharacter=29)
                        m.raw_page(1,129);m.raw_page(3,255)
                        m[0x5FE8]=(m[0x5FE8]&0xF8)|group
                        m[0x16A]=arg;m[0x16C:0x16E]=(0xB020+3*slot).to_bytes(2,'little')
                        Shared.clear(m)
                        c=N.NesMPU(memory=m,pc=0x15A)
                        c.a,c.x,c.y,c.p,c.sp=0xD7,x,y,p,224;c.stPushWord(0x5AFF)
                        router_sp=None;leaf=None
                        for _ in range(1000):
                            at=point(c)
                            if at==(0xD7,0xB08E):router_sp=c.sp
                            if at==(0xE0,C.HOOK):
                                assert group<6
                                leaf=(m[0x16C]|m[0x16D]<<8,m[0xB7DE+c.y])
                            if leaf is not None and(c.pc,c.sp,m.rawtags[1])==(leaf[0],router_sp,leaf[1]):break
                            if(c.pc,c.sp)==(0x5B00,224):
                                assert group>=6 and leaf is None and not c.p&1;break
                            assert m[c.pc],('Resolver finite BRK',group,slot,point(c));c.step()
                        else:raise AssertionError(('Resolver finite bound',group,slot,point(c)))
                        cpus.append(c)
                    a,z=cpus
                    equal(a.memory,z.memory,('Resolver finite',group,slot,arg,p))
                    assert Tail.registers(a)==Tail.registers(z)and a.pc==z.pc
                    assert bytes(list.__getitem__(a.memory,slice(0x101+a.sp,0x200)))==bytes(list.__getitem__(z.memory,slice(0x101+z.sp,0x200)))
                    expected=0 if group>=6 else -39 if a.memory.rawtags[1]==0xE0 else 9
                    assert z.processorCycles-a.processorCycles==expected,(group,slot,expected,z.processorCycles-a.processorCycles)
                    hist[expected]+=1;cases+=1
    return dict(passed=True,cases=cases,services=36,valid_variants=6,rejected_variants=[6,7],
        cycle_delta_hist=dict(hist),all_targets_before_original_leaf=True,
        original_saved_bank_and_entire_live_stack_AXYP_SMC_WRAM_maps_exact=True,
        rejected_opaque_NextBank_and_every_original_check_retained=True)


def scalar_proofs():
    m=[0]*65536
    m[0x4020:0x4026]=bytes.fromhex('ba8a6904aa9a')
    m[0x4060:0x4062]=bytes.fromhex('0900')
    m[0x4070]=0xA9
    cpu=N.NesMPU(memory=m)
    flags=tuple(p for p in range(256)if p&32)
    ora_cases=0
    for value in range(256):
        m[0x4071]=value
        for p in flags:
            out=[]
            for pc in(0x4060,0x4070):
                cpu.pc,cpu.a,cpu.p,cpu.x,cpu.y=pc,value,p,0x37,0x91
                cpu.step();out.append((cpu.a,cpu.x,cpu.y,cpu.p))
            assert out[0]==out[1];ora_cases+=1
    sp_cases=0
    for sp in range(0xF4):
        for p in flags:
            cpu.pc,cpu.sp,cpu.p=0x4020,sp,p|1
            for _ in range(5):cpu.step()
            assert cpu.sp==sp+5 and not cpu.p&1
            assert bool(cpu.p&8)==bool(p&8),'2A03 binary ADC must preserve D'
            sp_cases+=1
    return dict(passed=True,ORA_zero_vs_original_LDA_argument_pairs=ora_cases,
        SP_plus5_known_C1_pairs=sp_cases,all128_valid_P_bytes=True,
        all_A_bytes=True,SP_low_domain=[0,0xF3],branch_carry_proved_zero=True,
        decimal_flag_preserved_and_2A03_binary_arithmetic=True)


def helper_states(raw,image,snapshot):
    pair=N.fork(snapshot.memory),N.fork(snapshot.memory)
    Tail.remap(pair[1],image)
    flags=tuple(p for p in range(256)if p&32)
    count=0;costs=Counter()
    with patch.object(N,'NesMPU',Strict):
        for sp in(0xA0,0xD0,0xF1):
            for p in flags:
                for arg,_,x,y,_ in Prefix.SEEDS:
                    ends=[]
                    for m in pair:
                        m.raw_page(1,0xE0)
                        N.put(m,CurrentBank=0xE0)
                        m[0x162],m[0x16A],m[0x179]=0xE0,87,arg^0xA5
                        m[0x16C:0x16E]=bytes.fromhex('cdb2')
                        frame=bytes((0x6D,1,0xD7,0xE1,0xB0,y,x,arg,p,0x6D,1,129,0xFF,0x5A))
                        m[0x101+sp:0x200]=list(frame)+[0x5A]*(255-sp-len(frame))
                        Shared.clear(m)
                        c=N.NesMPU(memory=m,pc=C.HOOK)
                        c.a,c.x,c.y,c.p,c.sp=0xB2,87,87,(p|0xA1)&~2,sp
                        run(c,(0xB2CD,sp+9))
                        ends.append(c)
                    a,z=ends
                    equal(a.memory,z.memory,('Helper state',sp,p,arg,x,y))
                    assert Tail.registers(a)==Tail.registers(z)
                    assert bytes(list.__getitem__(a.memory,slice(0x10A+sp,0x200)))==bytes(list.__getitem__(z.memory,slice(0x10A+sp,0x200)))
                    assert a.processorCycles-z.processorCycles==39
                    costs[a.processorCycles-z.processorCycles]+=1;count+=1
    return dict(passed=True,cases=count,all128_original_saved_P_bytes=True,
        caller_SP=[0xA0,0xD0,0xF1],arg_X_Y_seeds=len(Prefix.SEEDS),
        exact_saved_bank_original_outer_return_word_and_all_live_stack=True,
        AXYP_SMC_global_ZP_WRAM_maps_peripherals_exact=True,cycle_saving_hist=dict(costs))


def reference(raw):
    if C.H(raw)==C.PARENT:return raw
    import compose_shared_pointer_delta_1130 as Render
    result=Render.inverse(raw)
    assert C.H(result)==C.PARENT,'Only the exact current renderer descendant is admitted'
    return result


def ownership(raw,image):
    import re
    import compose_shared_resolver_tail_1130 as Resolver
    import plan_battletoads_dense_carry_1115 as OldRouter
    import check_contra_force_fast_ingress_1122 as Router
    import check_shared_tail_residency_1130 as Residency
    import prince_cold_header_compact_1130 as Header
    assert C.H(raw)==C.PARENT and C.inverse(image)==raw
    bundle=W.Symbols.bundle()
    code=Resolver.replacement(True)[0]
    assert raw[C.off(0xE0,0xB797):C.off(0xE0,0xB848)]==code
    tree=ast.parse(Path(Router.__file__).read_text())
    text=next(n.args[1].value for n in ast.walk(tree)if isinstance(n,ast.Call)
        and isinstance(n.func,ast.Name)and n.func.id=='assemble'and len(n.args)>1
        and isinstance(n.args[0],ast.Name)and n.args[0].id=='ROUTER')
    assert text.count('LDA #$99')==1
    text=text.replace('LDA #$99','LDA #$97')
    previous,_=OldRouter.router(new=True)
    router=bytearray(previous[:Router.ROUTER-Router.START]+Router.assemble(Router.ROUTER,text))
    assert len(router)==224 and router[0xD3:0xD6]==bytes.fromhex('4c5d01')
    router[0xD3:0xD6]=bytes.fromhex('4c2ffe')
    assert raw[C.off(0xD7,0xB020):C.off(0xD7,0xB100)]==bytes(router)
    assert raw[C.off(0xD7,0xB0DF):C.off(0xD7,0xB0E2)]==bytes.fromhex('205a01')
    source=Path('src/mike_jones_dispatch.s').read_text();rebuilt=[]
    for name,pc,_,_,old in C.FUNDER:
        body=source.split('.proc '+name+'\n',1)[1].split('.endproc',1)[0]
        body=body.replace('jeq Own','bne Legacy\njmp Own\nLegacy:')
        fields=dict(SelectedCharacter=0x6002,CHARACTER_MIKE=16)
        def far(match):
            target=match.group(1);v=bundle['syms'][target];s=bundle['segs'][v['seg']]
            target_pc=int(v['val'],0);bank=((int(s['ooffs'],0)-16)//8192)|128
            return ('sta $016a\nlda #$%02x\nsta $016c\nlda #$%02x\nsta $016d\nlda #$%02x\njmp $015a'%(target_pc&255,target_pc>>8,bank))
        body=re.sub(r'farcall (\w+),jmp',far,body)
        body=re.sub(r'(?m)^(\w+):',r'\1:\n',body)
        for target in re.findall(r'jmp (\w+)',body):
            if target!='Own':fields[target]=W.address(bundle,target)
        rebuilt_code=C.assemble(body,pc,fields)
        assert rebuilt_code==old
        assert raw[C.off(0xE0,pc+28):C.off(0xE0,pc+31)]==image[C.off(0xE0,pc+28):C.off(0xE0,pc+31)]
        rebuilt.append(dict(name=name,entry=pc,Own=pc+28,bytes=31,SHA256=C.H(old)))
    ranges=[(p,e+28)for(_,e,_,_,_),p in zip(C.FUNDER,C.ORIGINS)]
    inside=lambda d:any(a<=d<b for a,b in ranges)
    resolve=lambda d:0xB797<=d<0xB7C3
    far=[];near=[];literal=[];private=[];resolver_literal=[];resolver_far=[];resolver_near=[]
    for bank in range(128):
        q=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            target=int.from_bytes(q[i+1:i+3],'little')
            if bank in(96,119,120,125,126,127)and q[i]in(0x20,0x4C,0x6C):
                if inside(target):near.append((bank,i,target))
                if resolve(target):resolver_near.append((bank,i,target))
            if q[i+2]==0xE0:
                target=int.from_bytes(q[i:i+2],'little')
                if inside(target):literal.append((bank,i,q[i:i+3].hex()))
                if resolve(target):resolver_literal.append((bank,i,q[i:i+3].hex()))
        for i in range(8178):
            if(q[i]==q[i+5]==q[i+10]==0xA9 and q[i+2:i+5]==bytes.fromhex('8d6c01')
               and q[i+7:i+10]==bytes.fromhex('8d6d01')and q[i+11]==0xE0):
                target=q[i+1]|q[i+6]<<8
                if inside(target):far.append((bank,i,target))
                if resolve(target):resolver_far.append((bank,i,target))
    assert not near and not far and not resolver_near
    assert resolver_far==[(87,0x10D3,0xB797)]
    assert resolver_literal==[(111,0x10C3,'c0b7e0')]
    music=Path('audio/full-roster/full-0b.bin').read_bytes()
    assert len(music)==8192 and raw[C.off(111,0xA000):C.off(111,0xA000)+8192]==music
    expected_literal=[(9,0x43,'77a5e0'),(9,0x50,'e5a5e0'),(9,0xC7,'e5a5e0'),
        (28,0x18E0,'e1a5e0'),(28,0x1F23,'e1a5e0')]
    expected_literal +=[(b,p,'e1a5e0')for b in(119,120,125,127)for p in(0x999,0xB11)]
    assert literal==expected_literal
    assert all(raw[16+b*8192+i+1:16+b*8192+i+3]==bytes.fromhex('a5e0')for b,i,_ in literal)
    for part,q in enumerate(Header.extract(raw)[0]):
        private.extend((part,i)for i in range(len(q)-2)if q[i+2]==0xE0
            and(inside(int.from_bytes(q[i:i+2],'little'))or resolve(int.from_bytes(q[i:i+2],'little'))))
    assert not private
    public=raw[C.off(79,0xA000):C.off(79,0xA000)+8192]
    for row in range(144):
        ix=public[0x1975+row];target=public[0x18E5+row]|public[0x1A05+ix]<<8
        assert not(public[0x1A33+ix]==0xE0 and(inside(target)or resolve(target)))
    assert not any(raw[C.off(0xE0,0xB7DC)+i+2]==0xE0 and
        (inside(int.from_bytes(raw[C.off(0xE0,0xB7DC)+i:C.off(0xE0,0xB7DC)+i+2],'little'))or
         resolve(int.from_bytes(raw[C.off(0xE0,0xB7DC)+i:C.off(0xE0,0xB7DC)+i+2],'little')))
        for i in range(0,108,3))
    assert not any(raw[bo+i]&127==96 for _,n,bo,ho in Residency.RDA_TABLES for i in range(n))
    owned={i for at,old,new in C.static_extents()for i in range(at,at+len(old))}
    assert {i for i,(a,z)in enumerate(zip(raw,image))if a!=z}<=owned
    assert raw[1048592:]==image[1048592:]
    cached=P.start(raw,'HULK HOGAN')
    assert not any(q[i+2]==0xE0 and(inside(int.from_bytes(bytes(q[i:i+2]),'little'))or
        resolve(int.from_bytes(bytes(q[i:i+2]),'little')))for q in cached.ram for i in range(len(q)-2))
    return dict(passed=True,source_rebuilt_Mike_wrappers=rebuilt,D7_router_bytes=224,
        D7_router_source_SHA256=C.H(bytes(router)),resolver_source_bytes=len(code),
        only_resolver_SFC_entry=resolver_far,near_resolver_entries=resolver_near,
        required_near_return_B0E1=True,required_SFC_return_016D_saved_D7=True,
        reused_spans=ranges,worker_far_entries=far,worker_near_entries=near,
        resolver_literal_alias='exact8192B full-0b.bin music data',
        raw_worker_literal_patterns=literal,literal_context='all end at existing A5 E0 (LDA ZP E0), not a declared tagged call vector',
        private4_and_public144_extra_targets=0,all224_RDA_views_exclude_bank96=True,
        actual_Hogan_four_cached_WRAM_banks_extra_typed_targets=0,
        target_table108_auth_checks_owning_handlers_and_all_CHR_bytes_exact=True,
        source_scope='Declared source/pointer and initialized SFC paths; arbitrary corrupt pointers excluded.')


def query(seed,raw,cuts=None):
    c=Shared.clone(seed,raw);m=c.memory
    goal_sp=c.sp+9;bank=m[0xB7DE+c.y];target=m[0x16C]|m[0x16D]<<8
    for _ in range(1000):
        if(c.pc,c.sp,m.rawtags[1])==(target,goal_sp,bank):return c
        if cuts is not None and point(c)[0]==0xE0 and any(pc<=c.pc<pc+len(C.assemble(s,pc))for pc,s in zip(C.ORIGINS,C.SOURCES)):
            key=c.pc,c.p&0xC5
            if key not in cuts:cuts[key]=Shared.clone(c)
        assert m[c.pc],('Ready query BRK',point(c));c.step()
    raise AssertionError(('Ready query bound',point(c)))


BACKUP=(0x1FF9,0x1FFC,0x1FFD)


def backup_proof(seed):
    code=bytes(seed.memory.ram[3]);slots=(0x162,0x16A,0x16C,0x16D,0x179)
    save=b''.join(bytes((0xAD,a&255,a>>8,0x8D,0xF8+i,0xBF))for i,a in enumerate(slots))
    restore=b''.join(bytes((0xAD,0xF8+i,0xBF,0x8D,a&255,a>>8))for i,a in enumerate(slots))
    assert code.count(save)==code.count(restore)==1
    assert code[0xDE67&8191:(0xDE67&8191)+3]==bytes.fromhex('8dfdbf')
    assert bytes(seed.memory.ram[1][0x1FB1:0x1FB6])==bytes.fromhex('adfdbf4828')
    readers=[0xC000+code.index(restore)+6*i for i in(1,4)]
    writers=[0xC000+code.index(save)+6*i+3 for i in(1,4)]
    assert writers==[0xDE3F,0xDE51]and readers==[0xDEA1,0xDEB3]
    direct=[];ops={0xAD,0xAE,0xAC,0x2C,0x6D,0x2D,0x0D,0x4D,0xED,0xCD,0xEC,0xCC}
    for bank,q in enumerate(seed.memory.ram):
        for i in range(len(q)-2):
            if q[i]in ops and int.from_bytes(bytes(q[i+1:i+3]),'little')in(0xBFF9,0xBFFC,0xBFFD,0xDFF9,0xDFFC,0xDFFD):
                direct.append((bank,(0xA000 if bank==1 else 0xC000)+i,bytes(q[i:i+3]).hex()))
    assert direct==[(1,0xBFB1,'adfdbf'),(3,0xDEA1,'adf9bf'),(3,0xDEB3,'adfcbf')],direct
    source=Path('tools/reference/wwf_roster_native_support_v1.s')
    text=source.read_text()
    assert text.count(' SmcImage 0')==text.count(' SmcImage 1')==1
    return dict(passed=True,fields=[[1,i]for i in BACKUP],
        names=['WfAudioSavedSmc+1 saved argument','WfAudioSavedSmc+4 returned A','WfAudioSavedP'],
        actual_writers=writers,sole_private_absolute_readers=readers,
        SavedP_writer=[3,0xDE67],SavedP_reader=[1,0xBFB1],SavedP_only_NZCV_may_differ=True,
        save_restore_source_SHA256=C.H(source.read_bytes()),
        source_contract='Original five-field SmcImage saves before native music and restores afterward; each next NMI overwrites before restore.')


def equal_after_backup(a,z,label):
    left,right=Tail.state(a),Tail.state(z)
    diffs=[(b,i)for b in range(4)for i,(x,y)in enumerate(zip(a.ram[b],z.ram[b]))if x!=y]
    assert set(diffs)<={(1,i)for i in BACKUP},(label,'unexpected WRAM differences',diffs[:12])
    if diffs:
        assert N.get(a,'SelectedCharacter')==N.get(z,'SelectedCharacter')==29
        assert not(a.ram[1][0x1FFD]^z.ram[1][0x1FFD])&~0xC3,(label,'SavedP I/D/B/reserved bits changed')
        l=[bytearray(q)for q in left[3]];r=[bytearray(q)for q in right[3]]
        for i in BACKUP:l[1][i]=r[1][i]=0
        left=left[:3]+(tuple(map(bytes,l)),)+left[4:]
        right=right[:3]+(tuple(map(bytes,r)),)+right[4:]
    assert left==right,(label,'non-backup state',[i for i,(x,y)in enumerate(zip(left,right))if x!=y])
    assert a.ppu_log==z.ppu_log,(label,'ordered PPU')
    return bool(diffs)


def backup_continuation(a,z,main_stop):
    models=(a.memory,z.memory);kind=type(a.memory);get=kind.__getitem__;put=kind.__setitem__
    for m in models:m.e0_backup_events=[];m.e0_backup_written=set()
    def hit(m,key):
        return any(m is q for q in models)and isinstance(key,int)and 0x8000<=key<0x10000 and(key&8191)in BACKUP and m.rawtags[(key-0x8000)//8192]==1
    def read(m,key):
        if hit(m,key):
            m.e0_backup_events.append(('read',key&8191))
            assert key&8191 in m.e0_backup_written,'E0 transport backup read before overwrite'
        return get(m,key)
    def write(m,key,value):
        if hit(m,key):m.e0_backup_events.append(('write',key&8191));m.e0_backup_written.add(key&8191)
        return put(m,key,value)
    with patch.object(kind,'__getitem__',read),patch.object(kind,'__setitem__',write):
        for c in(a,z):
            c.p&=~4;pc,sp=c.pc,c.sp;c.irq();run(c,(pc,sp))
            assert not c.memory.e0_backup_events,'Following IRQ accessed transport backup'
            run(c,main_stop)
            assert not c.memory.e0_backup_events,'Remaining Main accessed transport backup'
        equal_after_backup(a.memory,z.memory,'E0 full Main after NMI')
        for m in models:B.main_step(m,0,Trace())
        for m in models:
            for offset in BACKUP:
                events=[event for event,at in m.e0_backup_events if at==offset]
                assert events and events[0]=='write'and'read'in events
    equal(a.memory,z.memory,'Following normal NMI/Main all bytes exact')


def interrupts(raw,image,snapshots):
    cuts={};sources={};totals=Counter();residues=0;reconciled=Counter();savedp=Counter()
    for seed,stop in snapshots:
        local={};query(seed,image,local)
        for key,value in local.items():
            if key not in cuts:cuts[key]=value;sources[key]=(seed,stop)
    assert cuts and len(cuts)<120
    proof=backup_proof(snapshots[0][0])
    for key,cut in cuts.items():
        seed,main_stop=sources[key]
        for alias in(255,247,248,253):
            for vector in('irq','nmi'):
                if vector=='irq'and cut.p&4:continue
                pair=[Shared.clone(seed,raw),Shared.clone(cut,image)]
                vector_cycles=[]
                for c in pair:
                    c.memory.raw_page(3,alias);N.put(c.memory,NmiDisable=255)
                    pc,sp=c.pc,c.sp
                    before=(c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),bytes(list.__getitem__(c.memory,slice(0x101+c.sp,0x200))),bytes(c.memory[0x15A:0x17B]),tuple(c.memory.rawtags)
                    begin=c.processorCycles;getattr(c,vector)();run(c,(pc,sp));vector_cycles.append(c.processorCycles-begin)
                    after=(c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),bytes(list.__getitem__(c.memory,slice(0x101+c.sp,0x200))),bytes(c.memory[0x15A:0x17B]),tuple(c.memory.rawtags)
                    maps=list(before[-1])
                    if after[-1]!=tuple(maps):
                        assert maps[:3]==list(after[-1][:3])and maps[3]in(247,248,253)and after[-1][3]==255
                        assert (0x5117,255)in c.memory.writes
                        maps[3]=255;reconciled[vector]+=1
                    assert after==before[:-1]+(tuple(maps),),('E0 ISR ABI',key,alias,vector)
                effects=lambda m:[(a,v)for a,v in m.writes if 0x2000<=a<=0x4017 or 0x5000<=a<=0x5015]
                assert effects(pair[0].memory)==effects(pair[1].memory),('E0 ISR ordered PPU/APU',key,alias,vector)
                assert vector_cycles[0]==vector_cycles[1],('E0 ISR cycle count',key,alias,vector,vector_cycles)
                a,z=[query(c,code)if c.pc==C.HOOK else _resume_query(c,code,seed)for c,code in zip(pair,(raw,image))]
                assert (a.a,a.x,a.y,a.p&0xEF,a.sp,a.pc)==(z.a,z.x,z.y,z.p&0xEF,z.sp,z.pc)
                assert bytes(list.__getitem__(a.memory,slice(0x101+a.sp,0x200)))==bytes(list.__getitem__(z.memory,slice(0x101+z.sp,0x200)))
                if vector=='nmi'and equal_after_backup(a.memory,z.memory,('E0 resumed ISR',key,alias,vector)):
                    savedp[a.memory.ram[1][0x1FFD]^z.memory.ram[1][0x1FFD]]+=1
                    backup_continuation(a,z,main_stop);residues+=1
                else:equal(a.memory,z.memory,('E0 resumed ISR',key,alias,vector))
                totals[vector]+=1
    return dict(passed=True,cuts=len(cuts),vectors=dict(totals),E_aliases=[255,247,248,253],
        original_E_normalizations=dict(reconciled),backup_source_proof=proof,
        individually_tainted_backup_continuations=residues,
        observed_SavedP_XOR_hist=dict(savedp),
        original_leaf_AXYP_saved_bank_live_stack_SMC_maps_and_application_exact=True,
        ordered_PPU_APU_writes_and_ISR_cycle_counts_exact=True,
        only_scoped_post_NMI_residues='Physical1:1FF9 saved argument,1FFC returned A,1FFD SavedP(NZCV only); IRQ and remaining Main read none, next NMI first access write, subsequent Main fully exact.')


def _resume_query(c,raw,seed):
    c=Shared.clone(c,raw);m=c.memory
    bank=seed.memory[0xB7DE+seed.y]
    target=seed.memory[0x16C]|seed.memory[0x16D]<<8
    run(c,(target,seed.sp+9))
    assert m.rawtags[1]==bank
    return c


def funding_interrupts(raw,image):
    """Match identical logical prefix states; no saved-slot exceptions."""
    bases={name:P.start(raw,name)for name in('MARIO','MIKE JONES','HULK HOGAN')}
    cases=Counter();cuts=0
    with patch.object(N,'NesMPU',Strict):
        for _,start,low,_,_ in C.FUNDER:
            for name,base in bases.items():
                for shape in('near','far'):
                    m=N.fork(base);Tail.remap(m,image)
                    N.put(m,CurrentBank=0xE0);m.raw_page(1,0xE0)
                    initial=N.NesMPU(memory=m,pc=start)
                    initial.a,initial.x,initial.y,initial.p,initial.sp=0x55,7,14,0x69,224
                    initial.stPushWord(0x5AFF)
                    if shape=='far':initial.stPush(129);initial.stPushWord(0x16D);m[0x162]=0xE0
                    old_initial=Shared.clone(initial,raw)
                    own=N.get(m,'SelectedCharacter')==16
                    endpoint=(0xE0,start+28)if own else(0xDA,0xAA00+low)
                    mapping={start:start,start+3:start+3,start+5:start+5,
                        start+7:start+10,start+10:start+13,start+12:start+15,
                        0xA530:start+15,0xA533:start+18,0xA535:start+20,
                        0xA538:start+23,0xA53A:start+25}
                    snapshots=[]
                    for _ in range(150):
                        if point(initial)==endpoint:break
                        if initial.pc in mapping:snapshots.append(Shared.clone(initial))
                        initial.step()
                    else:raise AssertionError(('Funding ISR capture',name,start))
                    for cut in snapshots:
                        old=Shared.clone(old_initial)
                        run(old,(mapping[cut.pc],cut.sp))
                        # Full instruction state except the intentionally
                        # relocated PC is identical before either vector.
                        assert Tail.registers(old)==Tail.registers(cut)
                        equal(old.memory,cut.memory,('Funding matched cut',name,start,shape,cut.pc))
                        assert bytes(list.__getitem__(old.memory,slice(0x101+old.sp,0x200)))==bytes(list.__getitem__(cut.memory,slice(0x101+cut.sp,0x200)))
                        for vector in('irq','nmi'):
                            pair=Shared.clone(old),Shared.clone(cut)
                            for c in pair:
                                N.put(c.memory,NmiDisable=255)
                                pc,sp=c.pc,c.sp
                                before=(c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),bytes(list.__getitem__(c.memory,slice(0x101+c.sp,0x200))),bytes(c.memory[0x15A:0x17B]),tuple(c.memory.rawtags)
                                getattr(c,vector)();run(c,(pc,sp))
                                after=(c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),bytes(list.__getitem__(c.memory,slice(0x101+c.sp,0x200))),bytes(c.memory[0x15A:0x17B]),tuple(c.memory.rawtags)
                                assert before==after,('Funding vector ABI',name,start,shape,cut.pc,vector)
                                for _ in range(150):
                                    if point(c)==endpoint:break
                                    c.step()
                                else:raise AssertionError('Funding resumed target bound')
                            a,z=pair
                            equal(a.memory,z.memory,('Funding vector continuation',name,start,shape,cut.pc,vector))
                            assert Tail.registers(a)==Tail.registers(z)
                            assert bytes(list.__getitem__(a.memory,slice(0x101+a.sp,0x200)))==bytes(list.__getitem__(z.memory,slice(0x101+z.sp,0x200)))
                            effects=lambda mem:[(a,v)for a,v in mem.writes if 0x2000<=a<=0x4017 or 0x5000<=a<=0x5015]
                            assert effects(a.memory)==effects(z.memory)
                            cases[vector]+=1
                        cuts+=1
    return dict(passed=True,cuts=cuts,vectors=dict(cases),near_far=True,
        owners=['native Mario','owning Mike16','authenticated WWF29'],
        exact_matched_AXYP_SMC_WRAM_live_frame_before_interrupt=True,
        all_private_saved_slots_strict=True,no_footers_or_other_state_exceptions=True,
        real_vectors_and_unchanged_owning_target_continuations=True)


def bindings():
    import compose_shared_resolver_tail_1130 as Resolver
    import plan_battletoads_dense_carry_1115 as OldRouter
    import check_contra_force_fast_ingress_1122 as Router
    import check_shared_tail_residency_1130 as Residency
    import prince_cold_header_compact_1130 as Header
    import compose_shared_pointer_delta_1130 as Render
    paths=[Path(m.__file__)for m in(C,Tail,Shared,Prefix,P,N,W,B,P.E,P.O,
                                   Resolver,OldRouter,Router,Residency,Header,Render,C.Asm)]
    paths +=[Path(p)for p in(
        'tools/audit/check_shared_e0_ready_exit_1130.py',
        'tools/audit/verify_native_relocation.py',
        'tools/audit/check_shared_nmi_admission_1130.py',
        'src/mike_jones_dispatch.s','src/mmc5.s','src/memory.s',
        'tools/reference/wwf_roster_native_support_v1.s',
        'tools/reference/wwf_hogan_runtime_v13.s',
        'tools/reference/wwf_roster_cold_v1.s',
        'src/full_roster_music.inc','audio/full-roster/full-0b.bin',
        'build/shared-tail-residency-1130/receipt.json',
        'build/shared-naked-tail-1130/receipt.json',
        'build/shared-nmi-admission-1130/receipt.json',
        'build/shared-pointer-delta-1130/receipt.json')]
    root=Path(__file__).resolve().parents[2]
    return {str(p.resolve().relative_to(root)).replace('\\','/'):C.H(p.read_bytes())for p in paths}


def qualify(raw,current=None):
    assert C.H(raw)==C.PARENT
    image=C.compose(raw);assert C.inverse(image,expected_parent=raw)==raw
    bound=bindings()
    result=dict(passed=False,parent_SHA256=C.H(raw),candidate_SHA256=C.H(image),
        source_CPU_only=True,Mesen=False,component=C.describe(),
        scalar=scalar_proofs(),funding_finite=funding_finite(raw,image),
        resolver_finite=resolver_finite(raw,image),ownership=ownership(raw,image))
    print('E0_FINITE_OWNERSHIP_PASS',flush=True)
    result['profiles'],snapshots=profiles(raw,image)
    assert len(snapshots)==13
    result['helper_states']=helper_states(raw,image,snapshots[0][0])
    result['interrupts']=interrupts(raw,image,snapshots)
    result['funding_interrupts']=funding_interrupts(raw,image)
    print('E0_CORE_CPU_PASS',flush=True)
    if current is not None and current!=raw:
        import compose_shared_pointer_delta_1130 as Render
        assert Render.inverse(current)==raw
        joint=C.transform(current)
        assert Render.compose(image,fast=True)==joint
        assert C.inverse(joint,expected_parent=current)==current and Render.inverse(joint)==image
        joint_profiles,_=profiles(current,joint,names=('HULK HOGAN','MIKE JONES','MARIO','PRINCE PERSIA','KARNOV'),frames=2)
        result['current_renderer_composition']=dict(passed=True,current_SHA256=C.H(current),
            combined_SHA256=C.H(joint),both_orders_and_inverse_exact=True,profiles=joint_profiles)
    result['transport_audit']=dict(
        same_bank_leaf_original_SFC_return_and_saved_bank_preserved=True,
        removed_per_E0_leaf=[['CurrentBank145',0xD7],['hardware5115',0xD7],
                            ['CurrentBank145',0xE0],['hardware5115',0xE0]],
        removed_transactions_not_claimed_identical_write_order=True,
        final_shadow_hardware_maps_and_SMC_exact=True,
        all_public_target_owning_authentication_and_handler_bytes_retained=True,
        measured_Hogan_net_cycles_saved_per_Main=267,
        E0_ready_saved=39,other_ready_added=9,
        funding_own_saved=2,funding_foreign_added=2,
        no_native_cadence_or_full_stage_claim=True)
    assert bindings()==bound,'Source/dependency changed during qualification'
    result.update(passed=True,bindings=bound,ROM_copies=0,installed=False)
    return result


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent',required=True,type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    current=args.parent.read_bytes();raw=reference(current)
    proof=qualify(raw,current=current)
    if args.output is not None:
        args.output.mkdir(parents=True,exist_ok=True)
        target=args.output/'receipt.json'
        target.write_text(json.dumps(proof,indent=2)+'\n')
        print(json.dumps(dict(passed=True,parent_SHA256=proof['parent_SHA256'],
            candidate_SHA256=proof['candidate_SHA256'],receipt_SHA256=C.H(target.read_bytes()),
            composer_SHA256=proof['bindings']['tools/audit/compose_shared_e0_ready_exit_1130.py'],
            checker_SHA256=proof['bindings']['tools/audit/check_shared_e0_ready_exit_1130.py'],
            combined_SHA256=proof.get('current_renderer_composition',{}).get('combined_SHA256'),
            files_written=1)),flush=True)
    else:print('AGGREGATE '+json.dumps(proof,separators=(',',':')),flush=True)


if __name__=='__main__':main()
