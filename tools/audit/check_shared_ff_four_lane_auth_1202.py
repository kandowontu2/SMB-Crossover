"""Source-CPU proof of four-lane FF auth and its existing loader funding.

Fixtures and images remain in memory. Only --output writes the final compact
receipt; no cartridge copy, emulator, capture, or per-case artifact is made.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import compose_shared_ff_four_lane_auth_1202 as C
import check_ff_header_pair_1124 as Pair
import check_shared_a1_admission_1130 as A
import check_shared_callback_joint_1130 as J
import check_shared_header_pair_1130 as S
import check_shared_side_c1_forward_1202 as Linked

P,N,W,B=J.P,J.N,J.W,J.B
H=lambda q:sha256(q).hexdigest()


def regs(c):return c.a,c.x,c.y,c.p,c.sp,c.pc


def run(c,stop,bound=1500000,watch=None):
    for _ in range(bound):
        if (c.pc,c.sp)==stop:return c
        if watch:watch(c)
        assert c.memory[c.pc],('FF linked BRK',A.point(c),c.sp)
        c.step()
    raise AssertionError(('FF linked bound',A.point(c),stop))


def endpoint(a,b,label):
    assert regs(a)==regs(b),(label,'registers',regs(a),regs(b))
    assert bytes(list.__getitem__(a.memory,slice(0x101+a.sp,0x200)))==bytes(
        list.__getitem__(b.memory,slice(0x101+b.sp,0x200))),(label,'live stack')
    A.equal(a.memory,b.memory,label)
    assert a.memory.ppu_log==b.memory.ppu_log,(label,'ordered PPU writes')


def return_to(c):
    m=c.memory
    return ((list.__getitem__(m,0x101+c.sp)+256*list.__getitem__(m,0x102+c.sp)+1)&65535,c.sp+2)


def capture_cold(raw,image):
    """Capture the real private JSR, following actual menu/Start/cold paths."""
    seeds=[];models=[]
    base=N.NesMPU
    for code,entry in ((raw,C.OLD_LOAD),(image,C.LOAD)):
        found=[]
        class Capture(base):
            def step(self):
                if not found and A.point(self)==(0xbe,entry):found.append(S.clone(self))
                return super().step()
        with patch.object(N,'NesMPU',Capture):models.append(P.start(code,'FF FIGHTER'))
        assert len(found)==1,('Genuine FF cold entry',entry)
        seeds.append(found[0])
    a,b=seeds
    assert regs(a)[:-1]==regs(b)[:-1] and return_to(a)==return_to(b)==(0xaa1e,a.sp+2)
    A.equal(a.memory,b.memory,'Actual cold entry state')
    A.equal(*models,'Actual cold menu/Start endpoints')
    return seeds,dict(passed=True,private_JSR=[0xbe,0xaa1b],old_entry=C.OLD_LOAD,
        new_entry=C.LOAD,real_return=return_to(a),cold_AXYP_maps_WRAM_PPU_exact=True)


def primitives(raw,image):
    class Memory(bytearray):rawtags=(0xfe,0xbe,3,0xff)
    with patch.object(Pair,'MPU',J.Strict.Strict),patch.object(Pair,'bytearray',Memory,create=True):
        proof=Pair.component_controls(raw,image)
    assert proof['cases']==4591 and proof['successful_cycles']==[288,268]
    return dict(proof,passed=True,all16_bytes_255_corruptions=True,all256_statuses=True,
                all255_foreign_owners=True,strict_unsupported_opcode_guard=True)


def header_bus(raw,image):
    """Real MMC5 C-bus normalization, including shadow/hardware mismatches."""
    with patch.object(N,'Bus',W.ControllerBus):
        pair=[A.Prefix.Q.seed(code,W.Symbols.bundle())for code in(raw,image)]
    cookie=raw[C.off(0xaf0e):C.off(0xaf0e)+16]
    maps=[(v,v)for v in range(4)]+[(v,v)for v in range(128,256)]
    maps += [(3,2),(2,3),(156,3),(3,156),(0,255),(255,0)]
    costs=Counter();count=0
    tests=[(22,None,p,3,3)for p in range(256)]
    tests += [(22,byte,0x69,shadow,hardware)for shadow,hardware in maps for byte in(None,0,15)]
    tests += [(owner,None,owner^0xa5,156,3)for owner in range(256)if owner!=22]
    for owner,bad,status,shadow,hardware in tests:
        cpus=[]
        for m in pair:
            m.ram[3][0x1fe0:0x1ff0]=cookie
            if bad is not None:m.ram[3][0x1fe0+bad]^=0x80
            N.put(m,SelectedCharacter=owner,CurrentBank=0xbe,CurrentBankC=shadow)
            m.raw_page(1,0xbe);m.raw_page(2,hardware);m.raw_page(3,0xff)
            S.clear(m)
            c=N.NesMPU(memory=m,pc=C.START)
            c.a,c.x,c.y,c.p,c.sp=0x81,0x76,0x24,status,224;c.stPushWord(0x5aff)
            run(c,(0x5b00,224));cpus.append(c)
        endpoint(*cpus,('Actual mapped header',owner,bad,status,shadow,hardware))
        assert cpus[0].memory.rawtags[2]==shadow
        assert cpus[0].memory.writes==cpus[1].memory.writes,('Header ordered mapper/context writes',owner,bad)
        costs[cpus[1].processorCycles-cpus[0].processorCycles]+=1;count+=1
    return dict(passed=True,cases=count,coherent_C_maps=132,mismatch_pairs=maps[-6:],
        cycle_delta_hist=dict(costs),all_actual_mapper_transactions_and_AXYP_exact=True)


def cold_success(seeds,cuts=None):
    cpus=[S.clone(c)for c in seeds];stop=return_to(cpus[0]);cost=[]
    for i,c in enumerate(cpus):
        begin=c.processorCycles
        def watch(z):
            if cuts is not None and A.point(z)[0]==0xbe:
                key=i,z.pc,z.p&5
                if key not in cuts:cuts[key]=(S.clone(z),stop,'cold')
        run(c,stop,watch=watch);cost.append(c.processorCycles-begin)
    endpoint(*cpus,'Full 8192-byte cold load')
    assert cpus[0].p&1 and cpus[0].memory.ram[3][0x1fe0]==0xa7
    assert cpus[0].memory.ram_writes==cpus[1].memory.ram_writes
    return dict(passed=True,cycles=cost,saved=cost[0]-cost[1],bytes_copied=8192,
        bytes_verified=8192,all16_cookie_bytes_published_after_verify=True,
        ordered_private_writes_PPU_and_full_return_exact=True),cpus


def cold_faults(seeds):
    """Stream genuine verify cuts; clone only the current fault suffix pair."""
    cpus=[S.clone(c)for c in seeds];stop=return_to(cpus[0]);p=C.program()
    pcs=[p[k]['symbols']['FwVerify256']+3 for k in('old_load','new_load')]
    count=0;addresses=set();suffix=Counter()
    while True:
        for c,pc in zip(cpus,pcs):
            for _ in range(100000):
                if(c.pc,c.sp)==stop or A.point(c)==(0xbe,pc):break
                c.step()
            else:raise AssertionError('FF streaming verify cut bound')
        if(cpus[0].pc,cpus[0].sp)==stop:
            assert(cpus[1].pc,cpus[1].sp)==stop;break
        assert regs(cpus[0])[:-1]==regs(cpus[1])[:-1]
        bad=[]
        for c in cpus:
            z=S.clone(c);m=z.memory;address=(m[3]+256*m[4]+z.y)&65535
            assert 0xc000<=address<0xe000
            m.ram[3][address&8191]^=1
            begin=z.processorCycles;run(z,stop,bound=10000)
            bad.append(z);suffix[z.processorCycles-begin]+=1
        assert address not in addresses;addresses.add(address)
        endpoint(*bad,('Readback byte fault',address))
        assert not bad[0].p&1 and bad[0].memory.ram[3][0x1fe0]==0
        assert bad[0].memory.ram_writes==bad[1].memory.ram_writes
        count+=1
        if count%1024==0:print('FF_READBACK_FAULTS',count,flush=True)
        for c in cpus:c.step()
    assert count==8192 and addresses==set(range(0xc000,0xe000))
    endpoint(*cpus,'Unpoisoned verify stream success')
    return dict(passed=True,cases=count,all8192_destination_bytes=True,
        exact_fault_return_AXYP_live_stack_maps_PPU_WRAM=True,validity_invalidated=True,
        fixture_protocol='Unpoisoned genuine verification stream; two cloned suffixes per byte; no fixture files.',
        suffix_cycle_hist=dict(suffix))


def cold_guards(seeds,warm):
    cases=[]
    for owner in range(256):cases.append(('owner',owner,0x69))
    for key,values in(('OperMode',(0,1,255)),('Mirror_PPUMASK',(0,8,16,24,255)),
        ('DisableScreenFlag',(0,1,255)),('NmiDisable',(0,1,127,128,255))):
        for value in values:
            for status in(0x20,0x65,0xe9):cases.append((key,value,status))
    counts=Counter()
    for key,value,status in cases:
        cpus=[S.clone(c)for c in seeds]
        for c in cpus:
            N.put(c.memory,**{('SelectedCharacter'if key=='owner'else key):value})
            c.p=status;S.clear(c.memory);run(c,return_to(c))
        endpoint(*cpus,('Cold guards',key,value,status));counts['cold']+=1
    for status in range(256):
        cpus=[]
        for seed,loaded in zip(seeds,warm):
            c=S.clone(seed);c.memory.ram[3][:]=loaded.memory.ram[3]
            c.p=status;S.clear(c.memory);run(c,return_to(c));cpus.append(c)
        endpoint(*cpus,('Warm load',status));assert cpus[0].p&1;counts['warm']+=1
    return dict(passed=True,cases=sum(counts.values()),groups=dict(counts),
                all_foreign_owners_all256_warm_P=True,guards_and_AXYP_scratch_maps_exact=True)


def ownership(raw,image):
    """Close typed control/data domains; arbitrary damaged pointers excluded."""
    import prince_cold_header_compact_1130 as Header
    import check_shared_tail_residency_1130 as R
    from py65.disassembler import Disassembler
    from py65.devices.mpu6502 import MPU
    assert C.inverse(image)==raw
    p=C.program();old=p['old_load']['images']['LOAD']
    assert raw[C.off(C.OLD_LOAD):C.off(C.END)]==old
    # Instruction boundaries come from the exact assembled original envelope.
    d=Disassembler(MPU(memory=bytearray(65536)));d._mpu.memory[C.OLD_LOAD:C.END]=old
    boundaries=set();pc=C.OLD_LOAD
    while pc<C.END:
        boundaries.add(pc);length,text=d.instruction_at(pc);pc+=length
    assert pc==C.END
    near=[];relative=[];far=[];read=[];triples=[]
    readops={0xad,0xae,0xac,0x2c,0x6d,0x2d,0x0d,0x4d,0xed,0xcd,0xec,0xcc,
             0xbd,0xb9,0xbc,0xbe,0x7d,0x79,0x3d,0x39,0x1d,0x19,0x5d,0x59,0xfd,0xf9,0xdd,0xd9}
    for bank in range(128):
        q=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            dest=q[i+1]|q[i+2]<<8
            if bank in(62,126,127)and q[i]in(0x20,0x4c,0x6c)and C.OLD_LOAD<=dest<C.END:
                near.append((bank,0xa000+i if bank==62 else 0x8000+(bank-126)*0x6000+i,q[i],dest))
            if bank in(62,126,127)and q[i]in readops and C.OLD_LOAD<=dest<C.END:read.append((bank,i,q[i:i+3].hex()))
            if q[i+2]==0xbe and C.OLD_LOAD<=int.from_bytes(q[i:i+2],'little')<C.END:
                triples.append((bank,i,q[i:i+3].hex()))
        if bank in(62,126,127):
            origin=0xa000 if bank==62 else 0x8000 if bank==126 else 0xe000
            for i in range(8191):
                if q[i]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
                    dest=(origin+i+2+(q[i+1]if q[i+1]<128 else q[i+1]-256))&65535
                    if C.OLD_LOAD<=dest<C.END and not C.OLD_LOAD<=origin+i<C.END:
                        relative.append((bank,origin+i,q[i],dest))
        for i in range(8178):
            if(q[i]==q[i+5]==q[i+10]==0xa9 and q[i+2:i+5]==bytes.fromhex('8d6c01')
                and q[i+7:i+10]==bytes.fromhex('8d6d01')and q[i+11]==0xbe):
                dest=q[i+1]|q[i+6]<<8
                if C.OLD_LOAD<=dest<C.END:far.append((bank,i,dest))
    assert near==[(62,0xaa1b,0x20,0xaa6e),(62,0xaa89,0x4c,0xab62),
        (62,0xaa91,0x4c,0xab62),(62,0xaa9b,0x4c,0xab62),(62,0xaaa3,0x4c,0xab62),
        (62,0xaaab,0x4c,0xab62),(62,0xaab3,0x4c,0xab56),
        (62,0xaade,0x20,0xab83),(62,0xaaf7,0x20,0xab83),
        (62,0xab2a,0x4c,0xab3b),(62,0xab53,0x4c,0xab6b),(62,0xab5f,0x4c,0xab6b),
        (126,0x8401,0x20,0xab8f)],near
    assert not relative and not far,(relative,far)
    assert read==[(126,0xa4,'3da0aa'),(126,0x66d,'bec9aa')],read
    assert triples==[(17,0x227,'b7aabe'),(86,0x84a,'9aaabe')],triples
    # Fixed8401 is the same-A80 cannon near call, not an A62 call. The raw
    # fixed80A4 is JSR A03D's low operand followed by TAX. Fixed866D is
    # LDA $BE,X's operand followed by CMP #AA. Neither is an absolute read.
    assert raw[16+126*8192+0xa3:16+126*8192+0xa7]==bytes.fromhex('203da0aa')
    assert raw[16+126*8192+0x66c:16+126*8192+0x670]==bytes.fromhex('b5bec9aa')
    native=W.Symbols.bundle()
    assert W.address(native,'ProcessCannons')==0xab8f
    import re
    metroid=Path('src/audio/metroid/bank4.inc')
    data=bytes(int(v,16)for line in metroid.read_text().splitlines()if '.byte'in line
        for v in re.findall(r'\$([0-9a-fA-F]{2})',line.split(';')[0]))
    assert raw[16+17*8192:16+17*8192+0x131c]==data[:0x131c]
    dragon=Path('src/dragon_power_native.inc');text=dragon.read_text()
    words=text.split('DpNE867:\n',1)[1].split('\n',1)[0].strip().removeprefix('.word ')
    targets=[W.address(native,name)for name in words.split(',')]
    assert W.address(native,'DpNE867')==0xa842
    expected=b''.join(a.to_bytes(2,'little')for a in targets)
    assert raw[16+86*8192+0x842:16+86*8192+0x842+len(expected)]==expected
    rd=[]
    for kind,n,bo,ho in R.RDA_TABLES:
        for i in range(n):
            if raw[bo+i]&127==62:rd.append((kind,i,raw[ho+i]))
    assert not rd
    chunks=Header.extract(raw)[0]
    private=[]
    for bank,q in enumerate(chunks):
        for i in range(len(q)-2):
            if q[i+2]==0xbe and C.OLD_LOAD<=int.from_bytes(q[i:i+2],'little')<C.END:private.append((bank,i))
    assert not private
    public=raw[16+79*8192:16+80*8192]
    for row in range(144):
        ix=public[0x1975+row];target=public[0x18e5+row]|public[0x1a05+ix]<<8
        assert not(public[0x1a33+ix]==0xbe and C.OLD_LOAD<=target<C.END)
    changed={i for i,(a,b)in enumerate(zip(raw,image))if a!=b}
    owned={i for at,old,new in C.static_extents()for i in range(at,at+len(old))}
    assert changed<=owned and raw[16+128*8192:]==image[16+128*8192:]
    return dict(passed=True,owned_envelope=[0xbe,C.START,C.END-C.START],
        sole_external_private_near=[0xbe,0xaa1b,C.OLD_LOAD],internal_near_edges=near[1:-1],
        external_relative_edges=relative,tagged_far_macros=far,public144_and_private4_cold_entries=0,
        RDA224_nativeBE_pages=rd,raw_false_reader_patterns=read,raw_data_triples=triples,
        triple_classification=['17:0227 is byte data in source-exact MetroidAudio4 prefix131C',
          '86:084A is DragonPower action word AA9A followed by low byte BE of AABE'],
        asset_source_SHA256={q.as_posix():H(q.read_bytes())for q in(metroid,dragon)},
        original_source_cold_SHA256=H(old),assembled_instruction_boundaries=len(boundaries),
        changed_bytes=len(changed),CHR_packets_unchanged=True,
        preserved_entries=['FwCheck AA2D','trusted AA2F','B48E seam','BFF5 restore','FwRetire ABA8'],
        limits='Actual source-linked entries, tagged/public/private tables and RDA descriptor domains; not arbitrary corrupt pointers or a new public MapPage ABI.')


def collect_isr(seeds):
    """Collect real cold, warm, rejected and failed loader instruction cuts."""
    p=C.program();groups=[]
    success,warm=cold_success(seeds)
    for mode in('cold','warm','reject','failed'):
        cuts=[{},{}];ends=[]
        for i,seed in enumerate(seeds):
            c=S.clone(seed);stop=return_to(c)
            if mode=='warm':c.memory.ram[3][:]=warm[i].memory.ram[3]
            elif mode=='reject':N.put(c.memory,SelectedCharacter=0)
            verify=p[('old_load','new_load')[i]]['symbols']['FwVerify256']+3
            fault=[False]
            def watch(z):
                tag,pc=A.point(z)
                if tag==0xbe and(C.START<=pc<C.END or 0xbff5<=pc<0xc000):
                    key=pc,z.p&5
                    if key not in cuts[i]:
                        cuts[i][key]=S.clone(z)
                        cuts[i][key].ff_io_prefix=tuple(z.memory.ppu_log)
                if mode=='failed'and not fault[0]and(tag,pc)==(0xbe,verify):
                    z.memory.ram[3][0]^=1;fault[0]=True
            run(c,stop,watch=watch);ends.append(c)
        endpoint(*ends,('ISR source context',mode));groups.append((mode,cuts,return_to(seeds[0])))
    return groups


def isr_view(c):
    m=c.memory;get=lambda k:list.__getitem__(m,k)
    return (c.a,c.x,c.y,c.p&0xef,c.sp,c.pc,bytes(get(slice(0x101+c.sp,0x200))),
            bytes(get(slice(0x15a,0x17b))),bytes(get(slice(3,16))),tuple(m.rawtags))


def interrupt_pair(a,b,stop,kind,label):
    for c in(a,b):
        before=isr_view(c);pc,sp=c.pc,c.sp
        getattr(c,kind)();run(c,(pc,sp),bound=100000)
        after=isr_view(c);expected=list(before)
        if after[-1]!=before[-1]:
            # Native NMI restores C from its software publication. Exactly
            # the pending mapper-store seam may have shadow!=hardware.
            mapping=list(before[-1]);mapping[2]=c.memory[0x7da1]
            assert after[-1]==tuple(mapping),(label,kind,'map reconciliation')
            expected[-1]=tuple(mapping)
        assert after==tuple(expected),(label,kind,'ISR foreground restore',before,after)
        run(c,stop)
    endpoint(a,b,(label,kind,'resumed actual loader return'))


def loader_interrupts(seeds,only=None):
    groups=collect_isr(seeds);counts=Counter();cuts_count=0
    for mode,(old,new),stop in groups:
        if only is not None and mode!=only:continue
        originals=list(old.values())
        bystate={}
        for c in originals:bystate.setdefault((A.state(c.memory),c.sp,c.ff_io_prefix),[]).append(c)
        print('FF_LOADER_ISR_BEGIN '+json.dumps(dict(mode=mode,cuts=len(new))),flush=True)
        for key,cut in new.items():
            # Choose a genuinely reached old cut with matching P/SP/C map
            # where available; no synthetic status/header/stack rewriting.
            same=bystate.get((A.state(cut.memory),cut.sp,cut.ff_io_prefix),[])
            assert same,(mode,key,'No equivalent actual old loader side-effect cut')
            matches=[c for c in same if c.p==cut.p]
            ref=(matches or same)[0]
            for kind in('nmi',)+(('irq',)if not cut.p&4 and not ref.p&4 else()):
                a,b=S.clone(ref),S.clone(cut)
                interrupt_pair(a,b,stop,kind,(mode,key));counts[mode,kind]+=1
            cuts_count+=1
            if cuts_count%32==0:print('FF_LOADER_ISR_CUTS',mode,cuts_count,flush=True)
        print('FF_LOADER_ISR '+json.dumps(dict(mode=mode,cuts=len(new))),flush=True)
    return dict(passed=True,candidate_instruction_cuts=cuts_count,
        vectors=[dict(mode=m,vector=k,cases=v)for(m,k),v in counts.items()],
        busy_NMI_cold_envelope=True,IRQ_only_where_I_clear=True,
        exact_AXYP_liveframe_SMC_maps_and_full_loader_continuation=True,
        no_footer_or_status_difference_waiver=True)


def actual_Main(raw,image):
    proof,_=Linked.profiles(raw,image,names=Pair.FORMS+('BASS','MARIO','SAMUS ARAN','PRINCE PERSIA'),frames=2)
    return proof


def hot_interrupts(raw,image):
    """Real first active FF Main; normal/busy NMI and eligible IRQ cuts."""
    models=[P.start(code,'FF FIGHTER')for code in(raw,image)]
    A.equal(*models,'Hot ISR genuine cold endpoint')
    cuts=[{},{}];stops=[];completed=[]
    for i,m in enumerate(models):
        class Trace:
            def run(self,c,stop):
                stops.append(stop)
                def watch(z):
                    tag,pc=A.point(z)
                    if tag==0xbe and(C.START<=pc<(C.OLD_LOAD if i==0 else C.LOAD)or 0xbff5<=pc<0xc000):
                        key=pc,z.p&5
                        if key not in cuts[i]:
                            cuts[i][key]=S.clone(z)
                            cuts[i][key].ff_io_prefix=tuple(z.memory.ppu_log)
                run(c,stop,watch=watch)
                completed.append(S.clone(c))
        B.main_step(m,0,Trace())
    assert stops[0]==stops[1]
    A.equal(*models,'Hot ISR capture completed Main')
    originals=list(cuts[0].values());bystate={}
    for c in originals:bystate.setdefault((A.state(c.memory),c.sp,c.ff_io_prefix),[]).append(c)
    counts=Counter();unmatched_P=0
    for key,cut in cuts[1].items():
        same=bystate.get((A.state(cut.memory),cut.sp,cut.ff_io_prefix),[])
        assert same,('Hot ISR side-effect source cut',key)
        matched=[c for c in same if c.p==cut.p]
        if not matched:unmatched_P+=1
        ref=(matched or same)[0]
        assert N.get(cut.memory,'NmiDisable')==N.get(ref.memory,'NmiDisable')==255
        for kind in('busy_NMI',)+(('IRQ',)if not cut.p&4 and not ref.p&4 else()):
            a,b=S.clone(ref),S.clone(cut)
            vector='nmi'if kind=='busy_NMI'else'irq'
            interrupt_pair(a,b,stops[0],vector,('Hot FF Main',key,kind));counts[kind]+=1
    assert N.get(completed[0].memory,'NmiDisable')==N.get(completed[1].memory,'NmiDisable')==0
    interrupt_pair(*completed,stops[0],'nmi','Normal NMI at actual completed Main');counts['normal_NMI_completed_Main']+=1
    return dict(passed=True,actual_Main_instruction_cuts=len(cuts[1]),vectors=dict(counts),
        old_reached_same_P_unavailable=unmatched_P,each_vector_restores_foreground=True,
        resumed_complete_Main_AXYP_SP_live_stack_SMC_WRAM_maps_PPU_exact=True,
        auth_cut_NmiDisable_FF_in_every_actual_Main=True,
        normal_NMI_at_actual_published_Main_endpoint=True,
        source_guard='src/game.s GameLoop armsFF; PauseSkip publishes0. No synthetic normal NMI inside protected Main.',
        no_footer_or_return_status_waiver=True)


def commutation(current):
    import compose_shared_sonic_snapshot_activation_1202 as Sonic
    assert H(current)=='d7371ba942f568db52703f04efe8306fc08401dea5dd23f0c506df5c07af4510'
    raw=Sonic.inverse(current);assert H(raw)==C.PARENT
    alone=C.compose(raw);joint=C.compose(current)
    assert joint==Sonic.transform(alone)
    assert C.inverse(joint)==current and Sonic.inverse(joint)==alone
    assert H(joint)=='d553bc2e838f9fd86cf50fdc1d17ca6444d3925660260a8afc0cd8aa70e34992'
    assert current[C.off(0xa000):C.off(0xa000)+8192]==raw[C.off(0xa000):C.off(0xa000)+8192]
    cf={i for at,old,new in C.static_extents()for i in range(at,at+len(old))}
    sc={i for i,(a,b)in enumerate(zip(raw,current))if a!=b}
    assert not cf&sc
    return dict(passed=True,parent_SHA256=H(current),candidate_SHA256=H(joint),
        reference_parent_SHA256=H(raw),reference_candidate_SHA256=H(alone),
        both_orders_byte_exact=True,both_inverses_byte_exact=True,
        nativeBE_identical_to_reference=True,nativeBE_SHA256=H(raw[C.off(0xa000):C.off(0xa000)+8192]),
        Sonic_native_private_cookie_extents_disjoint=True,
        source_SHA256={Path(Sonic.__file__).resolve().as_posix():H(Path(Sonic.__file__).read_bytes())})


def public_normal_interrupts(raw,image):
    """Unrestricted exported-auth seam on a real normal-NMI-ready FF seed.

    This is a standalone API contract, not an assertion that a particular
    music/menu callback was observed. NmiDisable is inherited, never cleared.
    """
    warm=P.start(raw,'FF FIGHTER')
    assert N.get(warm,'NmiDisable')==0
    seed=N.NesMPU(memory=warm,pc=0x5b00)
    groups=[];ends=[]
    for i,code in enumerate((raw,image)):
        c=S.clone(seed,code);m=c.memory
        assert N.get(m,'NmiDisable')==0
        m[0x16a]=0x81;m[0x16c:0x16e]=C.START.to_bytes(2,'little')
        c.pc,c.sp,c.a,c.x,c.y,c.p=0x15a,224,0xbe,0x76,0x24,0x69
        c.stPushWord(0x5aff);cuts={}
        def watch(z):
            tag,pc=A.point(z)
            if tag==0xbe and(C.START<=pc<(C.OLD_LOAD if i==0 else C.LOAD)or 0xbff5<=pc<0xc000):
                assert N.get(z.memory,'NmiDisable')==0
                key=pc,z.p&5
                if key not in cuts:
                    cuts[key]=S.clone(z);cuts[key].ff_io_prefix=tuple(z.memory.ppu_log)
        run(c,(0x5b00,224),watch=watch);groups.append(cuts);ends.append(c)
    endpoint(*ends,'Standalone normal-NMI-ready exported auth')
    assert ends[0].p&1
    old={}
    for c in groups[0].values():old.setdefault((A.state(c.memory),c.sp,c.ff_io_prefix),[]).append(c)
    unavailable=0
    for key,cut in groups[1].items():
        same=old.get((A.state(cut.memory),cut.sp,cut.ff_io_prefix),[])
        assert same,('Public normal NMI source cut',key)
        matched=[c for c in same if c.p==cut.p]
        if not matched:unavailable+=1
        ref=(matched or same)[0]
        a,b=S.clone(ref),S.clone(cut)
        assert N.get(a.memory,'NmiDisable')==N.get(b.memory,'NmiDisable')==0
        interrupt_pair(a,b,(0x5b00,224),'nmi',('Exported auth actual normal-ready state',key))
    return dict(passed=True,normal_NMI_pairs=len(groups[1]),
        old_reached_same_P_unavailable=unavailable,guard_unchanged_from_genuine_completed_Main=True,
        real_SFC_and_exported_auth_entry=True,all16_valid_cookie_bytes_checked=True,
        exact_complete_public_return_AXYP_liveframe_SMC_WRAM_maps_PPU=True,
        no_footer_or_status_waiver=True,
        scope='Standalone exported-auth ABI with naturally0 NmiDisable; covers possible public/menu users without claiming an observed menu overlap or excluding legal normal-NMI callers.')


def function_hashes():
    import ast
    tree=ast.parse(Path(__file__).read_text())
    return {n.name:H(ast.dump(n,include_attributes=False).encode())for n in tree.body
            if isinstance(n,(ast.FunctionDef,ast.ClassDef))}


def bindings():
    import sys
    paths=(__file__,C.__file__,str(C.SOURCE),Pair.__file__,A.__file__,J.__file__,
        S.__file__,Linked.__file__,P.__file__,N.__file__,W.__file__,B.__file__,
        A.Prefix.__file__,A.Prefix.Q.__file__,J.Strict.__file__,
        sys.modules[J.Strict.ORIGINAL_MPU.__module__].__file__,W.Symbols.__file__,
        sys.modules[C.assemble.__module__].__file__,
        'tools/audit/check_shared_ff_map_page_1202.py',
        'tools/audit/compose_ff_validation_1130.py',
        'tools/audit/compose_shared_sonic_snapshot_activation_1202.py',
        'tools/audit/prince_cold_header_compact_1130.py',
        'tools/audit/check_shared_tail_residency_1130.py',
        'src/audio/metroid/bank4.inc','src/dragon_power_native.inc','src/game.s')
    return {Path(p).resolve().as_posix():H(Path(p).read_bytes())for p in paths}


def qualify(current,completed=None):
    """Reproduce all stages, or consolidate their checked in-memory results.

    The optional checkpoint must bind the tested function ASTs. It is used
    only to consolidate already completed bounded stdout stages, so a long
    readback/ISR matrix need not run again merely to serialize one receipt.
    """
    import check_shared_ff_map_page_1202 as Map
    import compose_shared_sonic_snapshot_activation_1202 as Sonic
    current=bytes(current);commute=commutation(current)
    raw=Sonic.inverse(current);alone=C.compose(raw);image=C.compose(current)
    if completed is None:
        with J.strict_context():
            seeds,capture=capture_cold(raw,alone)
            success,warm=cold_success(seeds)
            reference=dict(capture=capture,primitive=primitives(raw,alone),cold_success=success,
                cold_guards=cold_guards(seeds,warm),readback_faults=cold_faults(seeds),
                header_bus=header_bus(raw,alone),loader_interrupts=loader_interrupts(seeds))
            completed=dict(reference=reference,actual_Main=actual_Main(current,image),
                hot_interrupts=hot_interrupts(current,image),
                public_normal_interrupts=public_normal_interrupts(current,image),
                function_AST_SHA256=function_hashes(),dependency_SHA256=bindings(),
                provenance=dict(protocol='All stages executed by this invocation.'))
    else:
        tested=completed['function_AST_SHA256'];actual=function_hashes()
        for name,value in tested.items():assert actual[name]==value,('Tested function AST changed',name)
        for path,value in completed['dependency_SHA256'].items():
            assert H(Path(path).read_bytes())==value,('Tested dependency changed',path)
    ref=completed['reference']
    assert ref['primitive']['cases']==4591 and ref['primitive']['successful_cycles']==[288,268]
    assert ref['cold_success']['cycles']==[265219,256999]
    assert ref['cold_guards']['cases']==560 and ref['readback_faults']['cases']==8192
    assert ref['header_bus']['cases']==925 and ref['loader_interrupts']['candidate_instruction_cuts']==434
    assert completed['actual_Main']['complete_Main_pairs']==48
    assert completed['hot_interrupts']['actual_Main_instruction_cuts']==49
    assert completed['public_normal_interrupts']['normal_NMI_pairs']==41
    assert all(value.get('passed')for value in ref.values())
    assert all(completed[key]['passed']for key in('actual_Main','hot_interrupts','public_normal_interrupts'))
    with J.strict_context(),patch.object(Map,'MPU',J.Strict.Strict),patch.object(
            Map.BufferedPPU,'rawtags',(0xfe,0xbe,3,0xff),create=True):
        map_proof=Map.qualify(raw,alone)
    owned=ownership(raw,alone)
    result=dict(passed=True,parent_SHA256=H(current),candidate_SHA256=H(image),
        source_CPU_only=True,exact_inverse=C.inverse(image)==current,
        reference_parent_SHA256=H(raw),reference_candidate_SHA256=H(alone),
        reference_nativeBE_tests=ref,current_parent_actual_Main=completed['actual_Main'],
        current_parent_hot_interrupts=completed['hot_interrupts'],
        current_parent_public_normal_interrupts=completed['public_normal_interrupts'],
        independent_MapPage=map_proof,ownership=owned,commutation=commute,
        stage_provenance=completed['provenance'],
        tested_function_AST_SHA256=completed['function_AST_SHA256'],
        source_SHA256=bindings(),
        benefit='20cycles/full valid auth; four FF classes save340/Main in48 current-parent pairs. Global controls exactcost. Cold-only load saves8220.',
        tradeoffs='Malformed headers may reject at a different byte and take -40..+20cycles; every16-byte acceptance/return result is exact. MapPage transientNZ differs until both immediateLDX4 callers.',
        scope='Source CPU and declared buses/callers; no native cadence, full1-1 or music acceptance claim. No arbitrary damaged-pointer proof.',
        Mesen=False,ROM_copies=0,captures=0,output_files=1,outputs=['receipt.json'])
    for path,value in map_proof['bindings'].items():
        if path in result['source_SHA256']:assert result['source_SHA256'][path]==value
        result['source_SHA256'][path]=value
    return result


def parent(path):
    raw=Path(path).read_bytes()
    if H(raw)!=C.PARENT:
        import compose_shared_sonic_snapshot_activation_1202 as Sonic
        raw=Sonic.inverse(raw)
    assert H(raw)==C.PARENT
    return raw


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--parent',default=r'C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
    ap.add_argument('--stage',choices=('smoke','faults','finite','ownership','isr','hot-isr','public-isr','main','finalize','all'),default='smoke')
    ap.add_argument('--isr-mode',choices=('cold','warm','reject','failed'))
    ap.add_argument('--output',type=Path)
    ap.add_argument('--staged-stdin',action='store_true')
    args=ap.parse_args();raw=parent(args.parent);image=C.compose(raw)
    import ctypes
    priority=ctypes.windll.kernel32.SetPriorityClass
    priority.argtypes=(ctypes.c_void_p,ctypes.c_ulong)
    assert priority(ctypes.c_void_p(-1),0x4000)
    if args.stage=='finalize':
        import sys
        checkpoint=json.load(sys.stdin)if args.staged_stdin else None
        result=qualify(Path(args.parent).read_bytes(),checkpoint)
        assert args.output is not None
        output=args.output.resolve()
        assert output==Path('build/shared-ff-four-lane-study-1202').resolve()
        assert not output.exists()or not list(output.iterdir())
        output.mkdir(parents=True,exist_ok=True)
        receipt=output/'receipt.json'
        receipt.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n',encoding='utf-8')
        print('FF_FOUR_LANE_QUALIFIED '+json.dumps(dict(passed=True,parent=result['parent_SHA256'],
            candidate=result['candidate_SHA256'],receipt_SHA256=H(receipt.read_bytes()),
            checker_SHA256=H(Path(__file__).read_bytes()),composer_SHA256=H(Path(C.__file__).read_bytes())),
            separators=(',',':')),flush=True)
        return
    with J.strict_context():
        if args.stage=='ownership':
            print('FF_OWNERSHIP '+json.dumps(ownership(raw,image),separators=(',',':')),flush=True);return
        if args.stage=='main':
            current=Path(args.parent).read_bytes();trial=C.compose(current)
            print('FF_ACTUAL_MAIN '+json.dumps(dict(parent_SHA256=H(current),candidate_SHA256=H(trial),
                proof=actual_Main(current,trial)),separators=(',',':')),flush=True);return
        if args.stage=='hot-isr':
            current=Path(args.parent).read_bytes();trial=C.compose(current)
            print('FF_HOT_ISR '+json.dumps(dict(parent_SHA256=H(current),candidate_SHA256=H(trial),
                proof=hot_interrupts(current,trial)),separators=(',',':')),flush=True);return
        if args.stage=='public-isr':
            current=Path(args.parent).read_bytes();trial=C.compose(current)
            print('FF_PUBLIC_ISR '+json.dumps(dict(parent_SHA256=H(current),candidate_SHA256=H(trial),
                proof=public_normal_interrupts(current,trial)),separators=(',',':')),flush=True);return
        if args.stage=='finite':
            print('FF_FINITE '+json.dumps(header_bus(raw,image),separators=(',',':')),flush=True);return
        seeds,proof=capture_cold(raw,image)
        result=dict(parent_SHA256=H(raw),candidate_SHA256=H(image),capture=proof)
        if args.stage in('smoke','all'):
            result['primitive']=primitives(raw,image)
            result['cold_success'],warm=cold_success(seeds)
            result['cold_guards']=cold_guards(seeds,warm)
        if args.stage in('faults','all'):result['readback_faults']=cold_faults(seeds)
        if args.stage in('finite','all'):result['header_bus']=header_bus(raw,image)
        if args.stage in('isr','all'):result['loader_interrupts']=loader_interrupts(seeds,args.isr_mode)
    print('FF_FOUR_LANE_STAGE '+json.dumps(result,separators=(',',':')),flush=True)


if __name__=='__main__':main()
