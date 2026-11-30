"""Reproduce A1 side admission source-CPU comparisons; fixtures stay in memory."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import compose_shared_a1_admission_1130 as C
import check_shared_side_prefix_1130 as Prefix
import profile_current_cpu_pages_1130 as P
import check_shared_header_pair_1130 as Shared

N,W,B=P.N,P.W,P.B
NAMES=('BASS','MARIO','SAMUS ARAN','FF FIGHTER','HULK HOGAN',
       'PRINCE PERSIA','DONKEY KONG','DONKEY KONG JR',
       'MARIO THE TANK','MEGA GIANT MARIO','MINI MARIO')
FOREIGN=tuple(v for v in range(256)if(v==4 or v>=11)and v not in(28,33,38,40,42))


def state(m):
    get=lambda at:list.__getitem__(m,at)
    return (bytes(get(slice(0,0x100))),bytes(get(slice(0x100,0x17b))),
            bytes(get(slice(0x200,0x8000))),tuple(map(bytes,m.ram)),
            tuple(m.rawtags),tuple(m.chr_latches),tuple(m.protection),
            Prefix._peripherals(m))


def equal(a,b,label):
    left,right=state(a),state(b)
    assert left==right,(label,'state sections',[i for i,(x,y)in enumerate(zip(left,right))if x!=y],
        [(hex(i),list.__getitem__(a,i),list.__getitem__(b,i))for i in range(0x800)
         if not 0x17b<=i<0x200 and list.__getitem__(a,i)!=list.__getitem__(b,i)][:20],
        [(bank,hex(i),x,y)for bank in range(len(a.ram))for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))if x!=y][:20])


def point(c):
    return (c.memory.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else-1,c.pc)


def run(c,stop,watch=None):
    for _ in range(2500000):
        if(c.pc,c.sp)==stop:return
        if watch:watch(c)
        assert c.memory[c.pc],('A1 linked BRK',point(c),c.sp)
        c.step()
    raise AssertionError(('A1 linked bound',point(c),stop))


class Trace:
    def __init__(self,capture=False):
        self.count=Counter();self.snapshot=None;self.capture=capture
    def run(self,c,stop):
        def watch(z):
            at=point(z)
            for name,pair in(('A1',(0xa1,0xbea2)),('D9',(0xd9,0xbc58)),
                 ('native',(0xfe,0x958b)),('PrinceEpoch',(0xd5,0xb0b0)),
                 ('DkEpoch',(0xd5,0xa8dc)),('TankCheck',(0x9c,0xbfb0)),
                 ('Classic',(0xc1,0xbce6)),('DkFallback',(0xc1,0xb0b6))):
                if at==pair:self.count[name]+=1
            if self.capture and self.snapshot is None and at==(0xfe,0x90e4):
                self.snapshot=Shared.clone(z)
                self.snapshot.memory.a1_full_main_stop=stop
        run(c,stop,watch)


def profiles(raw,image,names=NAMES,frames=4):
    rows=[];snapshots={}
    # The actual menu index is invariant under our two A1-only edits. Reuse
    # this source-derived index while still executing every real Start/cold.
    roster=P.Current.Cadence.Previous.roster(raw)
    def start(code,name):
        row=roster[name];bundle=W.Symbols.bundle()
        with patch.object(N,'Bus',W.ControllerBus):
            m=P.O.UI.seed(dict(bundle,raw=code),row['slot'])
        for _ in range(row['cycle']):P.O.UI.key(m,32)
        assert P.O.UI.menu_name(m)[0]==name
        a=P.O.UI.key(m,16)
        N.invoke(m,'NativeRareGameMenuRoutineCore::ChkContinue',a=a['A'],x=a['X'],y=a['Y'],p=a['P'])
        N.invoke(m,'PauseRoutine',a=0)
        for _ in range(300):
            if tuple(N.get(m,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine','Player_Y_Position'))==(1,3,8,176):break
            B.main_step(m,0,P.E.Cold())
        else:raise AssertionError(('Actual cold',name))
        for _ in range(4):B.main_step(m,0,P.E.Cold())
        return m
    for name in names:
        models=[start(r,name)for r in(raw,image)]
        equal(*models,(name,'cold/menu'))
        totals=[0,0];counts=[Counter(),Counter()]
        for phase,pad in(('idle',0),('right',1),('release',0)):
            for age in range(frames):
                traces=[Trace(capture=phase=='idle'and age==0),Trace()]
                nmis=[]
                for i,(m,t)in enumerate(zip(models,traces)):
                    main,nmi=B.main_step(m,pad,t);totals[i]+=main;nmis.append(nmi);counts[i].update(t.count)
                equal(*models,(name,phase,age))
                assert nmis[0]==nmis[1],(name,'NMI cycles')
                assert traces[0].count==traces[1].count,(name,'original owning services',traces[0].count,traces[1].count)
                if traces[0].snapshot:snapshots[name]=traces[0].snapshot
        row=dict(name=name,updates=frames*3,cycles=totals,saved_per_Main=(totals[0]-totals[1])/(frames*3),owning_calls=dict(counts[0]))
        rows.append(row)
        print('A1_MAIN '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,cohorts=rows,all_native_SMC_WRAM_maps_PPU_controller_exact=True),snapshots


def foreign_prefix(raw,image):
    bundle=W.Symbols.bundle()
    with patch.object(N,'Bus',W.ControllerBus):
        pair=[Prefix.Q.seed(r,bundle)for r in(raw,image)]
    for m in pair:
        m.controller_pad,m.serial_index=0xa5,[2,4]
        m.ppu_addr,m.toggle,m.buffer,m.ppuctrl=0x2345,1,0xa7,0x84
    def one(m,owner,seed):
        a,p,x,y,f=seed
        N.put(m,SelectedCharacter=owner,CurrentBank=129,CurrentBankC=156,CrossoverBehaviorVersion=1)
        m.raw_page(1,129);m.raw_page(2,156);m.raw_page(3,255)
        m[0x5fe5]=f;m[0x16a]=a;m[0x16c:0x16e]=(0xbea2).to_bytes(2,'little')
        Shared.clear(m)
        c=N.NesMPU(memory=m,pc=0x15a);c.a,c.x,c.y,c.p,c.sp=0xa1,x,y,p,224;c.stPushWord(0x5aff)
        for _ in range(1000):
            if point(c)==(0xd9,0xbc58):return c
            assert m[c.pc],('Prefix BRK',owner,point(c))
            c.step()
        raise AssertionError(('Prefix bound',owner,point(c)))
    costs=Counter()
    for owner in FOREIGN:
        for seed in Prefix.SEEDS:
            cpus=[one(m,owner,seed)for m in pair]
            assert Prefix._state(cpus[0])==Prefix._state(cpus[1]),('D9 entry',owner,seed)
            for c in cpus:
                app=[(at,v)for at,v in c.memory.writes
                     if at not in Prefix.TRANSPORT_WRITES and not 0x100<=at<0x200]
                assert not app and not c.memory.ram_writes,(owner,app)
            costs[cpus[1].processorCycles-cpus[0].processorCycles]+=1
    assert dict(costs)=={-38:4,-46:960}
    return dict(passed=True,cases=964,owners=241,cycle_delta_hist=dict(costs),
        boundary=[0xd9,0xbc58],AXYP_SP_livepage1_all33SMC_native_WRAM_maps_peripherals_exact=True,
        no_application_or_private_WRAM_writes=True)


def native_domain(raw,image):
    """The remaining nonzero low/native owners use the unchanged getter."""
    pair=[Prefix.Q.seed(r,W.Symbols.bundle())for r in(raw,image)]
    owners=(1,2,3,5,6,7,8,9,10,33,42)
    count=0
    for owner in owners:
        for status in range(256):
            if not status&32:continue
            cpus=[]
            for m in pair:
                N.put(m,SelectedCharacter=owner,CurrentBank=129,CurrentBankC=156)
                m.raw_page(1,129);m.raw_page(2,156);m.raw_page(3,255)
                m[0x16a]=status^owner;m[0x179]=status^255
                m[0x16c:0x16e]=(0xbea2).to_bytes(2,'little')
                c=N.NesMPU(memory=m,pc=0x15a)
                c.a,c.x,c.y,c.p,c.sp=0xa1,(status*3)&255,(status*7)&255,status,224
                c.stPushWord(0x5aff)
                for _ in range(1000):
                    if point(c)==(0xfe,0x958b):break
                    c.step()
                else:raise AssertionError(('Native owner bound',owner,status,point(c)))
                cpus.append(c)
            assert Prefix._state(cpus[0])==Prefix._state(cpus[1]),('Unchanged native getter entry',owner,status)
            count+=1
    return dict(passed=True,cases=count,all128_valid_status_bytes=True,owners=owners,
        exact_getter_entry_AXYP_SP_livepage1_SMC_scratch_maps=True)


def ownership(raw,image):
    import check_shared_tail_overlay_ingress_1130 as Overlay
    import compose_shared_nmi_admission_1130 as Nmi
    import compose_shared_naked_tail_1130 as Tail
    import prince_cold_header_compact_1130 as Header
    import check_shared_tail_residency_1130 as Residency
    original=Tail.inverse(Nmi.inverse(raw))
    proof=Overlay.qualify_overlay_ingress(original)
    assert proof['passed'] and C.inverse(image)==raw
    assert raw[C.off(33,0xbf00):C.off(33,0xbf99)]==image[C.off(33,0xbf00):C.off(33,0xbf99)]
    # Existing reader reconstructs the only RDA logical page overlapping the
    # changed tail. Its offset>=36 canonical zero path is unchanged.
    source=Path('tools/reference/mega_giant_mario_crush_side_1110.s')
    text='\n'.join(l for l in source.read_text().splitlines()if '.assert 'not in l)
    p=C.Original.M.assemble(text,dict(GIANT_SIDE=(0xbf00,256)))
    assert p['used']['GIANT_SIDE']==153
    assert raw[C.off(33,0xbf00):C.off(33,0xbf99)]==p['images']['GIANT_SIDE']
    desc=[]
    for kind,n,bo,ho in Residency.RDA_TABLES:
        for i in range(n):
            if raw[bo+i]&127==33 and raw[ho+i]in(0xbe,0xbf):
                desc.append((kind,i,raw[ho+i]))
    assert desc==[('lower',7,0xbf)],desc
    found=[];near=[];triples=[]
    for bank in range(128):
        q=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            dest=q[i+1]|q[i+2]<<8
            if bank in(33,126,127)and q[i]in(0x20,0x4c,0x6c)and 0xbf99<=dest<0xc000:
                near.append((bank,i,q[i],dest))
            if q[i+2]==0xa1 and 0xbf99<=int.from_bytes(q[i:i+2],'little')<0xc000:
                triples.append((bank,i,q[i:i+3].hex()))
        for i in range(8180):
            if(q[i]==q[i+5]==q[i+10]==0xa9 and q[i+2:i+5]==bytes.fromhex('8d6c01')
               and q[i+7:i+10]==bytes.fromhex('8d6d01')and q[i+11]==0xa1):
                dest=q[i+1]|q[i+6]<<8
                if 0xbf99<=dest<0xc000:found.append((bank,i,dest))
    assert not found
    assert near==[(33,0x1ed1,0x4c,0xbfe1),(33,0x1efd,0x4c,0xbfa4),
        (126,0x40a,0x20,0xbfdf),(126,0x5cd,0x4c,0xbff7),
        (126,0x1057,0x4c,0xbfe2),(126,0x108b,0x20,0xbfdd),(127,0x10c6,0x20,0xbfb4)]
    assert triples==[(63,0x1b2,'bdbfa1')]
    # This is CheatsSixPage::BackCopy's LDA A1BF,X, not a tagged pointer.
    assert raw[C.off(63,0xa1b0):C.off(63,0xa1bf)]==bytes.fromhex('a200bdbfa18d0720e8e00890f52860')
    assert 'BackCopy:' in Path('src/cheats_four.s').read_text()
    chunks=Header.extract(raw)[0]
    for q in chunks:
        assert not any(q[i+2]==0xa1 and 0xbf99<=int.from_bytes(q[i:i+2],'little')<0xc000
                       for i in range(len(q)-2))
    public=raw[C.off(79,0xa000):C.off(79,0xa000)+8192]
    for row in range(144):
        ix=public[0x1975+row];target=public[0x18e5+row]|public[0x1a05+ix]<<8
        assert not(public[0x1a33+ix]==0xa1 and 0xbf99<=target<0xc000)
    # Only the already proved foreign naked frame uses the shared helper;
    # its entry and all four E mirror bytes remain unchanged.
    for bank in(119,120,125,127):
        assert raw[C.off(bank,0xfe2c):C.off(bank,0xfe34)]==image[C.off(bank,0xfe2c):C.off(bank,0xfe34)]==bytes.fromhex('8d620168684c6101')
    changed={i for i,(a,z)in enumerate(zip(raw,image))if a!=z}
    owned={i for at,old,new in C.static_extents()for i in range(at,at+len(old))}
    assert changed<=owned
    return dict(passed=True,old_source_ingress=proof,
        owned_spans=[[0xa1,0xbea2,94],[0xa1,0xbf99,103]],changed_bytes=len(changed),
        one_fixed_SFC_entry='FE:90EE -> A1:BEA2',new_entries=0,
        tail_near_patterns=near,tail_far_macros=found,
        sole_tail_literal='63:A1B2 actual CheatsSixPage BackCopy LDA A1BF,X',
        RDA224_overlap=desc,unchanged_Giant_reader153=True,public144_and_private4_tail_entries=0,
        four_E_mirror_foreign_tail_worker_exact=True,
        limits='Declared native source/pointer domains; not arbitrary corrupted indirect pointers.')


def audio_readers(raw,image):
    pair=[Prefix.Q.seed(r,W.Symbols.bundle())for r in(raw,image)]
    rows=0
    for offset in range(256):
        results=[]
        for m in pair:
            N.put(m,CurrentBank=0xbe,CurrentBankC=0xe1,NmiDisable=255)
            m.raw_page(1,0xbe);m.raw_page(2,0xe1)
            m[0xe8],m[0xe9],m[0x23]=offset,0x87,0
            c=N.NesMPU(memory=m,pc=0xc410)
            c.a,c.x,c.y,c.p,c.sp=0x83,0x69,0x77,(0x20,0x21,0x65,0xe9)[offset%4],240
            c.stPushWord(0x5aff);run(c,(0x5b00,240))
            results.append(((c.a,c.x,c.y,c.p,c.sp),bytes(list.__getitem__(m,slice(0xe8,0xea))),
                m[0x7051],tuple(m.rawtags),m[0x145]))
        assert results[0]==results[1],('Actual translated RDA reader',offset,results)
        rows+=1
    return dict(passed=True,actual_C97_C410_calls=rows*2,logical_page=7,all256_offsets=True,
        unchanged_reader_reconstructs_first36_and_canonical_zero_tail=True,
        all_other223_descriptor_views_exclude_changed_pages=True)


def query(c,raw,mutate=None,cuts=None):
    c=Shared.clone(c,raw);m=c.memory
    if mutate:mutate(m)
    Shared.clear(m)
    sp=c.sp;stop=((m[0x101+sp]+256*m[0x102+sp]+1)&65535,sp+2)
    def watch(z):
        tag,pc=point(z)
        if cuts is not None and tag==0xa1 and (0xbea2<=pc<0xbf00 or 0xbf99<=pc<0xc000):
            key=pc,z.p&5
            if key not in cuts:
                assert len(cuts)<240
                cuts[key]=(Shared.clone(z),stop)
    run(c,stop,watch)
    return c


def query_pairs(raw,image,snapshots,full=True):
    cases=0;costs=Counter();cuts={};cut_sources={}
    for name,seed in snapshots.items():
        mutations=[('actual',lambda m:None),('pause',lambda m:N.put(m,GamePauseStatus=1)),
                   ('timer',lambda m:N.put(m,TimerControl=1)),('engine7',lambda m:N.put(m,GameEngineSubroutine=7))]
        if name in('PRINCE PERSIA','DONKEY KONG JR','MARIO THE TANK'):
            mutations += [(f'bad_header{bank}_{i}',lambda m,b=bank,k=i:m.ram[b].__setitem__(0x1fe0+k,m.ram[b][0x1fe0+k]^128))
                          for bank in(2,3)for i in range(16)]
        for label,mutate in mutations:
            statuses=tuple(p for p in range(256)if p&32)if full and label=='actual' else (0x20,0x21,0x69,0xe5)if full else(0x69,)
            for status in statuses:
                a=Shared.clone(seed);a.p=status
                before=set(cuts)
                left=query(a,raw,mutate)
                right=query(a,image,mutate,cuts if label=='actual'and status==0x69 else None)
                equal(left.memory,right.memory,(name,label,status))
                assert (left.a,left.x,left.y,left.p,left.sp,left.pc)==(right.a,right.x,right.y,right.p,right.sp,right.pc),(name,label,status,'AXYP')
                assert bytes(left.memory[0x101+left.sp:0x200])==bytes(right.memory[0x101+right.sp:0x200])
                for key in set(cuts)-before:cut_sources[key]=Shared.clone(a),mutate
                costs[name,right.processorCycles-left.processorCycles]+=1;cases+=1
    return dict(passed=True,cases=cases,AXYP_SP_live_stack_all_native_SMC_WRAM_maps_peripherals_exact=True,
        cycle_hist=[dict(name=n,delta=d,cases=k)for(n,d),k in costs.items()]),cuts,cut_sources


BACKUP_SLOTS=(2,3,4)
BACKUP_OFFSETS=tuple(0x1ff8+i for i in BACKUP_SLOTS)


def audio_backup_proof(snapshot):
    """Bind only the three changed transport slots, not the whole footer."""
    m=snapshot.memory
    assert W.address(m.bundle,'WfAudioSavedSmc')==0xbff8
    source=Path('tools/reference/wwf_roster_native_support_v1.s')
    text=source.read_text()
    assert text.count(' SmcImage 0')==1 and text.count(' SmcImage 1')==1
    assert text.index(' SmcImage 0')<text.index('WfAudioFinishC:')
    assert text.index(' SmcImage 1')>text.index('WfAudioFinishC:')
    slots=(0x162,0x16a,0x16c,0x16d,0x179)
    save=b''.join(bytes((0xad,a&255,a>>8,0x8d,(0xbff8+i)&255,0xbf))for i,a in enumerate(slots))
    restore=b''.join(bytes((0xad,(0xbff8+i)&255,0xbf,0x8d,a&255,a>>8))for i,a in enumerate(slots))
    code=bytes(m.ram[3])
    assert code.count(save)==code.count(restore)==1
    writers=[0xc000+code.index(save)+6*i+3 for i in BACKUP_SLOTS]
    readers=[0xc000+code.index(restore)+6*i for i in BACKUP_SLOTS]
    assert writers[-1]==0xde51
    reads=[]
    ops={0xad,0xae,0xac,0x2c,0x6d,0x2d,0x0d,0x4d,0xed,0xcd,0xec,0xcc}
    for bank,q in enumerate(m.ram):
        for i in range(len(q)-2):
            if q[i]in ops and int.from_bytes(q[i+1:i+3],'little')in(0xbffa,0xbffb,0xbffc,0xdffa,0xdffb,0xdffc):
                reads.append((bank,i,q[i:i+3].hex()))
    assert reads==[(3,pc&8191,bytes((0xad,0xf8+slot,0xbf)).hex())for pc,slot in zip(readers,BACKUP_SLOTS)],reads
    return dict(passed=True,fields=[[1,i]for i in BACKUP_OFFSETS],names=['WfAudioSavedSmc+2 target low','+3 target high','+4 returned A'],
        actual_writers=[[3,pc]for pc in writers],sole_private_payload_absolute_readers=[[3,pc]for pc in readers],
        save_sequence_SHA256=C.H(save),restore_sequence_SHA256=C.H(restore),
        source=str(source),source_SHA256=C.H(source.read_bytes()),
        source_contract='Authenticated WfAudioAcquiredC saves all five operands before native music; sole WfAudioFinishC restores them. IRQ uses no footer. Next accepted NMI saves before restore.',
        limits='Coherent authenticated WWF private layout and declared source pointer domains; not arbitrary indirect reads or damaged foreign layouts.')


def equal_after_audio_backup(a,b,label):
    """Only individually proved caller-dead transport backups may differ."""
    left,right=state(a),state(b)
    diffs=[(bank,i)for bank in range(len(a.ram))for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))if x!=y]
    assert set(diffs)<={(1,i)for i in BACKUP_OFFSETS},(label,'unexpected private differences',diffs[:20])
    if diffs:
        assert N.get(a,'SelectedCharacter')==N.get(b,'SelectedCharacter')==29
        l=[bytearray(q)for q in left[3]];r=[bytearray(q)for q in right[3]]
        for i in BACKUP_OFFSETS:l[1][i]=r[1][i]=0
        left=left[:3]+(tuple(map(bytes,l)),)+left[4:]
        right=right[:3]+(tuple(map(bytes,r)),)+right[4:]
    assert left==right,(label,'non-backup state')
    return bool(diffs)


def footer_continuation(a,z,stop):
    """Taint each proved slot until the next real NMI overwrites that slot."""
    kind=type(a.memory);get=kind.__getitem__;put=kind.__setitem__
    models=(a.memory,z.memory)
    for m in models:m.a1_footer_events=[];m.a1_footer_written=set()
    def hit(m,key):
        return any(m is q for q in models) and isinstance(key,int)and 0x8000<=key<0x10000 and (key&8191)in BACKUP_OFFSETS and m.rawtags[(key-0x8000)//8192]==1
    def read(m,key):
        if hit(m,key):
            m.a1_footer_events.append(('read',key&8191))
            assert key&8191 in m.a1_footer_written,'Saved transport slot read before next overwrite'
        return get(m,key)
    def write(m,key,value):
        if hit(m,key):
            m.a1_footer_events.append(('write',key&8191));m.a1_footer_written.add(key&8191)
        return put(m,key,value)
    with patch.object(kind,'__getitem__',read),patch.object(kind,'__setitem__',write):
        for c in(a,z):
            pc,sp=c.pc,c.sp
            c.p&=~4;c.irq();run(c,(pc,sp))
            assert not c.memory.a1_footer_events,'IRQ must not consume WWF saved return A'
            run(c,c.memory.a1_full_main_stop)
            assert not c.memory.a1_footer_events,'Remaining Main must not consume WWF saved return A'
        equal_after_audio_backup(a.memory,z.memory,('full Main after NMI','only saved return A'))
        for m in models:B.main_step(m,0,Trace())
        for m in models:
            for i in BACKUP_OFFSETS:
                events=[kind for kind,off in m.a1_footer_events if off==i]
                assert events and events[0]=='write' and 'read'in events
    equal(a.memory,z.memory,'Next NMI and full Main including footer exact')
    return dict(next_IRQ_no_access=True,remaining_full_Main_no_access=True,
        next_normal_NMI_first_access_write=True,following_read_after_write=True,
        next_complete_Main_every_byte_exact=True)


def interrupts(raw,image,cuts,sources,backup_proof):
    counts=Counter()
    continuations=0
    for key,(cut,stop)in cuts.items():
        for kind in('irq','nmi'):
            original,mutate=sources[key]
            a=Shared.clone(original);mutate(a.memory)
            # Match the original A1 owning window, rather than interrupting
            # its caller with an unrelated A map (audio records that map).
            for _ in range(1000):
                if point(a)==(0xa1,0xbea2):break
                a.step()
            else:raise AssertionError('Original A1 matched interrupt entry')
            z=Shared.clone(cut)
            for c in(a,z):
                N.put(c.memory,NmiDisable=255)
                c.p&=~4
                before=(c.a,c.x,c.y,c.p&0xef,c.sp,c.pc),bytes(c.memory[0x101+c.sp:0x200]),bytes(c.memory[0x15a:0x17b]),tuple(c.memory.rawtags)
                pc,sp=c.pc,c.sp
                getattr(c,kind)()
                run(c,(pc,sp))
                after=(c.a,c.x,c.y,c.p&0xef,c.sp,c.pc),bytes(c.memory[0x101+c.sp:0x200]),bytes(c.memory[0x15a:0x17b]),tuple(c.memory.rawtags)
                assert before==after,('ISR ABI',key,kind)
            run(a,stop);run(z,stop)
            if kind=='nmi'and equal_after_audio_backup(a.memory,z.memory,('ISR resumed query',key,kind)):
                assert backup_proof['passed']
                footer_continuation(a,z,stop);continuations+=1
            else:
                equal(a.memory,z.memory,('ISR resumed query',key,kind))
            assert (a.a,a.x,a.y,a.p&0xef,a.sp,a.pc)==(z.a,z.x,z.y,z.p&0xef,z.sp,z.pc),('ISR query regs',key,kind)
            assert bytes(a.memory[0x101+a.sp:0x200])==bytes(z.memory[0x101+z.sp:0x200])
            counts[kind]+=1
    return dict(passed=True,cuts=len(cuts),vectors=dict(counts),transport_backup_continuations=continuations,
        each_ISR_restores_AXYP_live_stack_SMC_maps=True,paired_resumed_query_application_and_live_state_exact=True,
        only_post_NMI_differences_permitted='Physical1:1FFA/1FFB/1FFC only after individually bound save/restore proof; IRQ +remaining full Main reads none, next normal NMI overwrites each before read, next complete Main fully exact.',
        scope='Actual IRQ and busy/lag NMI at every reached rewritten A1 instruction/P(C,I) boundary.')


def qualify(raw):
    assert C.H(raw)==C.PARENT
    image=C.compose(raw)
    assert C.inverse(image)==raw and C.transform(raw)==image
    # The only shared hot-tail join admits different dead A values. The
    # unchanged native getter kills A and X before reading either input.
    assert raw[C.off(126,0x958b):C.off(126,0x958f)]==bytes.fromhex('a901a200')
    result=dict(passed=False,parent_SHA256=C.H(raw),candidate_SHA256=C.H(image),
        scope='Source CPU / declared peripherals; no native cadence or full-stage claim.')
    result['ownership']=ownership(raw,image)
    result['foreign_prefix']=foreign_prefix(raw,image)
    result['native_domain']=native_domain(raw,image)
    result['translated_RDA']=audio_readers(raw,image)
    print('A1_STATIC_PREFIX_RDA_PASS',flush=True)
    result['actual_cold_and_Main'],snapshots=profiles(raw,image)
    result['query_ABI_and_faults'],cuts,sources=query_pairs(raw,image,snapshots)
    print('A1_QUERY_PASS '+json.dumps(dict(cases=result['query_ABI_and_faults']['cases'],cuts=len(cuts))),flush=True)
    result['audio_transport_backup_lifetime']=audio_backup_proof(snapshots['HULK HOGAN'])
    result['interrupts']=interrupts(raw,image,cuts,sources,result['audio_transport_backup_lifetime'])
    result['source_SHA256']={str(Path(p).as_posix()):C.H(Path(p).read_bytes())for p in(
        __file__,C.__file__,Prefix.__file__,P.__file__,Shared.__file__,
        'tools/audit/check_shared_tail_overlay_ingress_1130.py',
        'tools/audit/compose_dkjr_public_side_forward_1123.py',
        'tools/audit/compose_prince_side_current_1123.py',
        'tools/audit/compose_donkey_side_early_1123.py',
        'tools/audit/compose_dkjr_side_epoch_fast_1123.py',
        'tools/audit/compose_shared_naked_tail_1130.py',
        'tools/audit/compose_shared_nmi_admission_1130.py',
        'tools/audit/check_shared_tail_residency_1130.py',
        'tools/audit/prince_cold_header_compact_1130.py',
        'tools/reference/wwf_roster_native_support_v1.s',
        'tools/reference/mega_giant_mario_crush_side_1110.s','src/cheats_four.s')}
    result.update(passed=True,ROM_written=False,native_run=False,
        exact_inverse=True,output_files=1,outputs=['receipt.json'],
        initial_A1_crossing_retained=True,D9_CF_and_fixed_code_unchanged=True,
        caller_bypass_not_implemented=True,
        whole_1_1_or_every_powerup_not_claimed=True,
        live_frame_note='Prince epoch call uses one fewer internal argument byte; its original service and all returned/live caller state are compared. Dead return-address/stack storage inside rewritten functions is not an application output.',
        small_cost_tradeoff='Actual Tank opening adds one cycle/probe, four cycles/Main.',
        no_new_RAM_CHR_or_funding_lease=True)
    return result


def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--parent',type=Path,default=Path(r'C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'))
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    out=args.output.resolve()
    assert out==Path('build/shared-a1-admission-1130').resolve()
    assert not out.exists()or not list(out.iterdir())
    result=qualify(args.parent.read_bytes())
    out.mkdir(parents=True,exist_ok=True)
    receipt=out/'receipt.json'
    receipt.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print('A1_QUALIFIED '+json.dumps(dict(passed=True,parent=result['parent_SHA256'],
        candidate=result['candidate_SHA256'],receipt_SHA256=C.H(receipt.read_bytes()),
        source=result['source_SHA256'],interrupts=result['interrupts'])),flush=True)


if __name__=='__main__':main()

