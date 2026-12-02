"""Strict source checks for the shared default bounding-box shortcut.

All cartridges, controller routes and CPU fixtures remain in memory. The
checker produces stdout only; no Mesen, ROM copy or capture is made.
"""
import argparse
import ast
from collections import Counter
import json
from pathlib import Path
from unittest.mock import patch

import compose_shared_bbox_default_1202 as C
import check_shared_callback_joint_1130 as J
import check_shared_header_pair_1130 as Shared

N,W,B=J.N,J.W,J.B
COHORTS=('MARIO','BASS','HULK HOGAN','FF FIGHTER','PRINCE PERSIA',
    'LITTLE MAC','SMB3 MARIO','VIC VIPER','LEONARDO','SHINOBI','BUB',
    'DONKEY KONG JR','MINI MARIO','EXCITEBIKE','GETSU FUMA','BOB')
PHASES=(('idle',0,3),('Right',1,3),('Right+A',129,3),('release',0,1),
    ('B',64,2),('Down',4,2),('A',128,1),('Up',8,1))


class Trace(J.Trace):
    def __init__(self):
        super().__init__()
        self.box=Counter()
        self.funding=Counter()
        self.fast=0

    def run(self,cpu,stop):
        for _ in range(3000000):
            if(cpu.pc,cpu.sp)==stop:
                self.end=(cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp,cpu.pc)
                cpu.memory.joint_last_Main=self.end
                return
            m=cpu.memory
            tag=m.rawtags[(cpu.pc-0x8000)//8192]if cpu.pc>=0x8000 else-1
            if(tag,cpu.pc)==(0xDD,0xA703):
                self.box[m[0x6002],cpu.x,cpu.y]+=1
            if tag==0xDD and cpu.pc in(0xA38B,0xA776,0xA798,0xA7B8):
                self.funding[cpu.pc]+=1
            if(tag,cpu.pc)==(0xDD,0xA779):self.fast+=1
            cpu.step()
        raise AssertionError(('BBox Main bound',J.Scan.failure_cpu(cpu)))


def equal(old,new,label,registers):
    J.equal(old,new,label,registers=registers)
    # Only A-window mapper transactions can be removed by this shortcut.
    keep=lambda m:[(a,v)for a,v in m.joint_io_writes if a!=0x5115]
    assert keep(old)==keep(new),(label,'all ordered non-A mapper/hardware writes')


def classify(raw):
    if raw in(19,41):return 'typed'
    if raw==15:return 'mac'
    # Carry comes from CMP#15. For0..14, SBC#17 subtracts18;
    # its wrapped values are disjoint from every subsequent slow case.
    a=(raw-17-(raw<15))&255
    if a<2 or a==19:return 'typed'
    a=(a-22-(a<19))&255
    return 'typed'if a<3 else'native'


def classification():
    rows=Counter()
    for raw in range(256):
        original=('mac'if raw==15 else'typed'if raw in(17,18,19,36,39,40,41)else'native')
        actual=classify(raw)
        assert actual==original,(raw,actual,original)
        rows[actual]+=1
    return dict(passed=True,all256_raw_IDs=True,counts=dict(rows),
        exception_source='Unchanged DD A00C/selector, DA A000, CD A000, C1 ADD8 actual instruction predicates',
        raw37_Excitebike_raw38_Prince_raw42_Getsu_raw43='Original C1 predicate falls through to the same native9F4E; Bob actually retains raw39 in the real constructor and therefore keeps the owning path.')


def finish(cpu,stop,bound=20000):
    for _ in range(bound):
        if(cpu.pc,cpu.sp)==stop:
            cpu.memory.joint_last_Main=(cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp,cpu.pc)
            return
        cpu.step()
    raise AssertionError(('BBox direct bound',J.Scan.failure_cpu(cpu)))


def direct(seed,code,raw_id,args):
    start=N.NesMPU(memory=seed,pc=0x5B00)
    c=Shared.clone(start,code);m=c.memory
    a,x,y,p,control=args
    m.raw_page(1,0x81)
    N.put(m,SelectedCharacter=raw_id,CurrentBank=0x81,NmiDisable=255)
    m[0x645+x]=control
    m[0x16A]=a;m[0x16C:0x16E]=(0xA703).to_bytes(2,'little')
    c.pc,c.a,c.x,c.y,c.p,c.sp=0x15A,0xDD,x,y,p,224
    c.stPushWord(0x5AFF)
    J.clear(m)
    finish(c,(0x5B00,224))
    return c


def finite(raw):
    image=C.compose(raw);counts=Counter();costs=Counter()
    with J.strict_context(),patch.object(W,'ControllerBus',J.ObservedBus),patch.object(J.Scan,'CompleteMain',Trace):
        roster=J.P.Current.Cadence.Previous.roster(raw)
        seed=J.Scan.start(raw,roster['MARIO'],{'phase':'bbox finite base'})[0]
        J.clear(seed)
        def pair(group,owner,args):
            cpus=[direct(seed,code,owner,args)for code in(raw,image)]
            equal(cpus[0].memory,cpus[1].memory,(group,owner,args),[c.memory.joint_last_Main for c in cpus])
            counts[group]+=1;costs[group,cpus[0].processorCycles-cpus[1].processorCycles]+=1
        args=((0x55,0,0,0x20,0),(0xF8,1,1,0x65,1),
              (0x81,5,7,0xA9,2),(0,255,255,0xE1,3))
        for owner in range(256):
            for row in args:pair('all_raw_object_arguments',owner,row)
        for owner in(0,9,15,17,18,19,22,29,36,38,39,40,41,42,43):
            for flags in range(256):pair('all_input_P',owner,(flags^owner,0,0,flags,2))
        for control in range(256):
            for x in(0,5):
                for flags in(0x20,0x65):pair('all_native_bbox_controls',0,(control^255,x,255,flags,control))
    return dict(passed=True,cases=sum(counts.values()),counts=dict(counts),
        cycle_savings_hist=[[g,s,n]for(g,s),n in sorted(costs.items())],
        all256_raw_IDs_all256_P_all256_native_bbox_controls=True,
        X_object_indices=[0,1,5,255],Y_offsets=[0,1,7,255],
        source_only_adversarial_ABI_cases_not_gameplay_states=True,
        all_AXYP_live_stack_all33SMC_native_all4WRAM_maps_OAM_IO_exact=True,
        includes_native_small_big_crouch_swim_and_every_other_control_byte=True,
        strict_opcodes=True,footer_masks=0)


def natural(raw,names=('MARIO','BASS','HULK HOGAN')):
    image=C.compose(raw);roster=J.P.Current.Cadence.Previous.roster(raw);rows=[]
    with J.strict_context(),patch.object(W,'ControllerBus',J.ObservedBus),patch.object(J.Scan,'CompleteMain',Trace):
        for name in names:
            models=[J.Scan.start(code,roster[name],{'phase':'natural Goomba'})[0]for code in(raw,image)]
            history=[];inputs=Counter();found=None
            for age in range(400):
                traces=[Trace(),Trace()];costs=[]
                for m,t in zip(models,traces):
                    J.clear(m);costs.append(B.main_step(m,1,t))
                equal(*models,(name,'real-input approach',age),[t.end for t in traces])
                assert traces[0].box==traces[1].box
                inputs.update(traces[0].box)
                m=models[0]
                camera=N.get(m,'ScreenLeft_X_Pos')+256*N.get(m,'ScreenLeft_PageLoc')
                for i in range(6):
                    x=N.get(m,'Enemy_X_Position',i)+256*N.get(m,'Enemy_PageLoc',i)
                    if(N.get(m,'Enemy_Flag',i)==1 and N.get(m,'Enemy_ID',i)==6
                       and N.get(m,'Enemy_Y_HighPos',i)==1 and 0<=x-camera<=240
                       and not N.get(m,'Enemy_State',i)&0x20):
                        found=dict(slot=i,world_x=x,screen_x=x-camera,
                            y=N.get(m,'Enemy_Y_Position',i),age=age+1)
                        break
                if found:break
            assert found,(name,'natural visible Goomba bound')
            for pad in(0,0,0,1,1,64,64,0):
                traces=[Trace(),Trace()];costs=[]
                for m,t in zip(models,traces):
                    J.clear(m);costs.append(B.main_step(m,pad,t))
                equal(*models,(name,'natural visible actor',pad),[t.end for t in traces])
                assert traces[0].box==traces[1].box
                inputs.update(traces[0].box)
                history.append(costs[0][0]-costs[1][0])
            row=dict(name=name,visible_actor=found,real_Right_approach_Main=age+1,
                observed_saved_per_Main=history,bbox_inputs=[[*key,n]for key,n in sorted(inputs.items())],
                enemies_initialized_by_original_parser=True,forced_enemy_or_player_state=False)
            rows.append(row);print('BBOX_NATURAL '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,rows=rows,all_completed_Main_state_IO_OAM_exact=True,
        no_enemy_or_projectile_bbox_multiplier_claim=True,strict_opcodes=True)


def ownership(raw):
    import prince_cold_header_compact_1130 as Header
    import check_shared_tail_residency_1130 as Residency
    C.ownership(raw);image=C.compose(raw)
    spans=[(pc,len(old))for pc,old,lead,n,s in C.SOURCES]
    inside=lambda target:any(pc<target<pc+n for pc,n in spans)
    near=[];relative=[];far=[];triples=[];readers=[];rda=[]
    for bank in range(128):
        q=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            target=q[i+1]+256*q[i+2]
            if bank in(93,126,127)and q[i]in(0x20,0x4C,0x6C)and inside(target):
                near.append((bank,i,q[i],target))
            if bank==93 and q[i]in(0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0):
                dest=0xA000+i+2+(q[i+1]if q[i+1]<128 else q[i+1]-256)
                if inside(dest):relative.append((i,dest,q[i]))
            if q[i+2]==0xDD and inside(q[i]+256*q[i+1]):triples.append((bank,i))
            if bank==93 and q[i]not in(0x20,0x4C,0x6C)and inside(target):readers.append((i,q[i],target))
        for i in range(8180):
            if(q[i]==q[i+5]==q[i+10]==0xA9 and q[i+2:i+5]==bytes.fromhex('8d6c01')
               and q[i+7:i+10]==bytes.fromhex('8d6d01')and q[i+11]==0xDD
               and inside(q[i+1]+256*q[i+6])):far.append((bank,i))
    assert not near and not far and not readers,(near,far,readers)
    assert relative==[(0x7F1,0xA79B,0x30)],relative
    assert raw[C.off(0xDD,0xA7F0):C.off(0xDD,0xA7F3)]==bytes.fromhex('4c30a8')
    assert triples==[(103,0x2F6)],triples
    music=Path('audio/full-roster/full-03.bin').read_bytes()
    assert len(music)==8192 and raw[C.off(103,0xA000):C.off(103,0xA000)+8192]==music
    assert 'X5_FULL_MUSIC_03:load=X5_NEW_67,type=ro;'in Path('smb1base-mmc5-expanded.cfg').read_text()
    for kind,n,bo,ho in Residency.RDA_TABLES:
        for i in range(n):
            if raw[bo+i]&127==93 and any(((pc&8191)+d)>>8==(raw[ho+i]&31)
                for pc,size in spans for d in range(size)):rda.append((kind,i))
    assert not rda
    public=raw[C.off(79,0xA000):C.off(79,0xA000)+8192]
    for row in range(144):
        ix=public[0x1975+row];target=public[0x18E5+row]+256*public[0x1A05+ix]
        assert not(public[0x1A33+ix]==0xDD and inside(target))
    chunks=Header.extract(raw)[0]
    for q in chunks:
        assert not any(q[i+2]==0xDD and inside(q[i]+256*q[i+1])for i in range(len(q)-2))
    allowed={i for at,old,new in C.static_extents()for i in range(at,at+len(old))}
    assert all(a==b or i in allowed for i,(a,b)in enumerate(zip(raw,image)))
    assert Header.extract(image)[0]==chunks and raw[1048592:]==image[1048592:]
    return dict(passed=True,exact_duplicate_emitter_funding=[['DD',hex(pc),len(old)]for pc,old,*_ in C.SOURCES],
        same_bank_and_fixed_absolute_interiors=[],actual_relative_interior_entries=[],
        raw_relative_alias='A7F1 is the30 operand of actual JMP A830 atA7F0',
        tagged_literal_alias='103:02F6 is unchanged full-03.bin music data, not a DD pointer',
        music_SHA256=C.H(music),RDA224_changed_byte_page_overlaps=[],public144_and_private4_interiors=[],
        all_unchanged_assets_packets_header_cookies_CHR_exact=True,
        source_domain='Native source/public tables and existing decoded private pointer domains; not arbitrary corrupted indirect pointers.')


def funding(raw):
    """Every A/P input at the exact original public emitter boundary."""
    image=C.compose(raw);rows=[]
    class Flat(list):
        rawtags=(0xFE,0xDD,0xC0,0xFF)
        def __setitem__(self,key,value):
            if isinstance(key,int):self.writes.append((key,value))
            super().__setitem__(key,value)
    with J.strict_context():
        for pc,old,lead,size,source in C.SOURCES:
            models=[]
            for code in(raw,image):
                m=Flat([0]*65536);m.writes=[]
                list.__setitem__(m,slice(0xA000,0xC000),code[C.off(0xDD,0xA000):C.off(0xDD,0xA000)+8192])
                models.append((m,N.NesMPU(memory=m,pc=pc)))
            cases=0
            for a in range(256):
                for p in range(256):
                    results=[]
                    for m,c in models:
                        list.__setitem__(m,slice(0x15A,0x17B),bytes((i*37+a+p)&255 for i in range(33)))
                        c.pc,c.a,c.x,c.y,c.p,c.sp=pc,a,71,109,p,224;c.processorCycles=0;m.writes=[]
                        for _ in range(40):
                            if c.pc==0x15A:break
                            c.step()
                        else:raise AssertionError('Funded emitter bound')
                        results.append(((c.a,c.x,c.y,c.p,c.sp,c.pc),J.Strict.peek(m,0x15A,0x17B),m.writes,c.processorCycles))
                    assert results[0][:3]==results[1][:3],(pc,a,p,results)
                    assert results[1][3]-results[0][3]==3
                    cases+=1
            rows.append(dict(pc=hex(pc),cases=cases,added_cycles=3,
                all_AXYP_stack_SMC_ordered_writes_exact=True))
    return dict(passed=True,cases=sum(r['cases']for r in rows),rows=rows,
        all256_A_by_all256_P=True,no_mapper_APU_PPU_or_stack_side_effect_added=True)


def saved_P_proof(seed):
    import check_shared_e0_ready_exit_1130 as E0
    original=E0.backup_proof(seed)
    return dict(passed=True,field=[1,0x1FFD],writer=[3,0xDE67],reader=[1,0xBFB1],
        physical_field='WfAudioSavedP',source_proof=original,
        allowed_difference='Only actual NZCV bits; no other saved field is waived.')


def equal_ISR(a,z,label):
    differences=[(b,i)for b in range(4)for i,(x,y)in enumerate(zip(a.memory.ram[b],z.memory.ram[b]))if x!=y]
    assert set(differences)<={(1,0x1FFD)},(label,'private differences',differences[:12])
    if not differences:
        equal(a.memory,z.memory,label,[a.memory.joint_last_Main,z.memory.joint_last_Main])
        return False
    assert a.memory[0x6002]==z.memory[0x6002]==29
    assert not(a.memory.ram[1][0x1FFD]^z.memory.ram[1][0x1FFD])&~0xC3
    left,right=J.state(a.memory),J.state(z.memory)
    private=[]
    for state in(left,right):
        banks=[bytearray(q)for q in state[3]];banks[1][0x1FFD]=0
        private.append(state[:3]+(tuple(map(bytes,banks)),)+state[4:])
    assert private[0]==private[1],(label,'non-SavedP state')
    assert a.memory.joint_last_Main==z.memory.joint_last_Main
    assert J.Strict.peek(a.memory,0x101+a.sp,0x200)==J.Strict.peek(z.memory,0x101+z.sp,0x200)
    assert a.memory.joint_reads==z.memory.joint_reads
    keep=lambda m:[(at,v)for at,v in m.joint_io_writes if at!=0x5115]
    assert keep(a.memory)==keep(z.memory)
    assert a.memory.joint_oam_dma==z.memory.joint_oam_dma and a.memory.ppu_log==z.memory.ppu_log
    clean=lambda m:[(b,i,v if(b,i)!=(1,0x1FFD)else 0)for b,i,v in m.ram_writes]
    assert clean(a.memory)==clean(z.memory),(label,'ordered non-SavedP private writes')
    return True


def saved_P_continuation(a,z,main_stop):
    models=(a.memory,z.memory);kind=type(a.memory);get=kind.__getitem__;put=kind.__setitem__
    for m in models:m.bbox_saved_P_events=[];m.bbox_saved_P_written=False
    def hit(m,key):
        return any(m is q for q in models)and isinstance(key,int)and 0x8000<=key<0x10000 and(key&8191)==0x1FFD and m.rawtags[(key-0x8000)//8192]==1
    def read(m,key):
        if hit(m,key):
            m.bbox_saved_P_events.append('read')
            assert m.bbox_saved_P_written,'SavedP read before next overwrite'
        return get(m,key)
    def write(m,key,value):
        if hit(m,key):m.bbox_saved_P_events.append('write');m.bbox_saved_P_written=True
        return put(m,key,value)
    with patch.object(kind,'__getitem__',read),patch.object(kind,'__setitem__',write):
        for c in(a,z):
            pc,sp=c.pc,c.sp;c.p&=~4;c.irq();finish(c,(pc,sp),200000)
            assert not c.memory.bbox_saved_P_events,'IRQ consumed SavedP'
            finish(c,main_stop,3000000)
            assert not c.memory.bbox_saved_P_events,'Remaining Main consumed SavedP'
        equal_ISR(a,z,'full actual Main before SavedP overwrite')
        for m in models:
            J.clear(m);B.main_step(m,0,Trace())
        for m in models:
            assert m.bbox_saved_P_events and m.bbox_saved_P_events[0]=='write'and'read'in m.bbox_saved_P_events
    J.equal(a.memory,z.memory,'Next normal NMI/full Main all saved fields exact')
    return True


def clone_logs(cpu,raw=None):
    result=Shared.clone(cpu,raw)
    for name in('writes','ram_writes','ppu_log','joint_reads','joint_io_writes','joint_oam_dma'):
        setattr(result.memory,name,list(getattr(cpu.memory,name)))
    return result


def interrupts(raw,names=('MARIO','HULK HOGAN','FF FIGHTER','PRINCE PERSIA','SONIC',
        'LITTLE MAC','SMB3 MARIO','VIC VIPER','LEONARDO','SHINOBI','BUB','DONKEY KONG JR','MINI MARIO')):
    image=C.compose(raw);roster=J.P.Current.Cadence.Previous.roster(raw)
    cuts={};counts=Counter();residues=0;xor=Counter();proof=None
    ranges=[(pc,len(old))for pc,old,*_ in C.SOURCES]
    with J.strict_context(),patch.object(W,'ControllerBus',J.ObservedBus),patch.object(J.Scan,'CompleteMain',Trace):
        for name in names:
            m=J.Scan.start(raw,roster[name],{'phase':'bbox ISR cold'})[0]
            seeds=[];step=J.Strict.Strict.step
            def capture_seed(c):
                if J.Strict.point(c)==(0xDD,0xA703)and not seeds:seeds.append(Shared.clone(c))
                return step(c)
            t=Trace()
            with patch.object(J.Strict.Strict,'step',capture_seed):B.main_step(m,0,t)
            assert len(seeds)==1
            seed=seeds[0];J.clear(seed.memory);main_stop=(t.end[5],t.end[4])
            if name=='HULK HOGAN':proof=saved_P_proof(seed)
            goal=((seed.memory[0x101+seed.sp]+256*seed.memory[0x102+seed.sp]+1)&65535,seed.sp+2)
            candidate=Shared.clone(seed,image);J.clear(candidate.memory)
            def capture_cut(c):
                tag,pc=J.Strict.point(c)
                watched=tag==0xDD and(any(base<=pc<base+n for base,n in ranges)or pc in(0xA716,0xA719))
                watched|=tag==0xFE and pc in(0x9F4E,0x9F50)and classify(c.memory[0x6002])=='native'
                if watched:
                    key=name,tag,pc,c.p&4
                    if key not in cuts:
                        origin=clone_logs(c,raw)if pc==0xA776 else clone_logs(seed,raw)
                        cuts[key]=(clone_logs(c),origin,goal,main_stop)
                return step(c)
            with patch.object(J.Strict.Strict,'step',capture_cut):finish(candidate,goal)
            print('BBOX_ISR_CAPTURE '+json.dumps(dict(name=name,cuts=sum(k[0]==name for k in cuts))),flush=True)
        assert cuts and proof and len(cuts)<500
        for key,(cut,origin,goal,main_stop)in cuts.items():
            for vector,disable in(('irq',255),('nmi',255),('nmi',0)):
                if vector=='irq'and(cut.p&4 or origin.p&4):continue
                pair=[clone_logs(origin,raw),clone_logs(cut,image)]
                prefixes=[];vector_logs=[];costs=[]
                for c in pair:
                    mem=c.memory
                    assert mem.rawtags[3]==255,'Only genuine FF constructor/Main return chains'
                    N.put(mem,NmiDisable=disable)
                    prefixes.append({name:list(getattr(mem,name))for name in('writes','ram_writes','ppu_log','joint_reads','joint_io_writes','joint_oam_dma')})
                    J.clear(mem)
                    before=((c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),J.Strict.peek(mem,0x101+c.sp,0x200),J.Strict.peek(mem,0x15A,0x17B),tuple(mem.rawtags))
                    pc,sp=c.pc,c.sp;at=c.processorCycles
                    getattr(c,vector)();finish(c,(pc,sp),200000)
                    after=((c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),J.Strict.peek(mem,0x101+c.sp,0x200),J.Strict.peek(mem,0x15A,0x17B),tuple(mem.rawtags))
                    assert before==after,(key,vector,disable,'ISR AXYP/live stack/SMC/maps')
                    costs.append(c.processorCycles-at)
                    vector_logs.append([(a,v)for a,v in mem.joint_io_writes if a!=0x5115])
                assert costs[0]==costs[1]and vector_logs[0]==vector_logs[1],(key,vector,disable,'ISR ordered IO/cost')
                for c,prefix in zip(pair,prefixes):
                    for name,value in prefix.items():setattr(c.memory,name,value)
                    finish(c,goal)
                # Prefix query writes are preserved while the ISR's ordered
                # hardware effects were compared separately above.
                changed=equal_ISR(*pair,(key,vector,disable,'query'))
                if changed:
                    assert vector=='nmi'and disable==255
                    xor[pair[0].memory.ram[1][0x1FFD]^pair[1].memory.ram[1][0x1FFD]]+=1
                    saved_P_continuation(*pair,main_stop);residues+=1
                else:
                    for c in pair:finish(c,main_stop,3000000)
                    equal(pair[0].memory,pair[1].memory,(key,vector,disable,'actual Main return'),
                        [c.memory.joint_last_Main for c in pair])
                counts[vector,disable]+=1
        return dict(passed=True,cuts=len(cuts),cohorts=list(names),
            vectors=[[v,d,n]for(v,d),n in sorted(counts.items())],
            exact_ISR_AXYP_live_stack_all33SMC_hardware_shadow_maps_IO_and_cycles=True,
            actual_FF_Main_chains_only=True,unsupported_opcode_trap=True,
            every_case_completed_actual_Main_return=True,
            SavedP_source_proof=proof,individually_tainted_SavedP_continuations=residues,
            observed_SavedP_XOR_hist=dict(xor),
            scoped_exception='Only observed WfAudioSavedP1:1FFD NZCV residues after normal NMI; next IRQ/remainder actual Main no reads, next NMI overwrites before sole read, next complete Main fully exact.')


def header_negatives(raw):
    image=C.compose(raw);roster=J.P.Current.Cadence.Previous.roster(raw);rows=[]
    with J.strict_context(),patch.object(W,'ControllerBus',J.ObservedBus),patch.object(J.Scan,'CompleteMain',Trace):
        for name in('SHINOBI','BUB','DONKEY KONG JR','MINI MARIO'):
            seed=J.Scan.start(raw,roster[name],{'phase':'bbox header control'})[0]
            owner=seed[0x6002];cases=0
            for flags in(0x20,0xE5):
                for bank,offset in[(None,None)]+[(b,0x1FE0+i)for b in(2,3)for i in range(16)]:
                    m=N.fork(seed)
                    if bank is not None:m.ram[bank][offset]^=255
                    J.clear(m)
                    cpus=[direct(m,code,owner,(0x55,0,0,flags,2))for code in(raw,image)]
                    equal(cpus[0].memory,cpus[1].memory,(name,flags,bank,offset),
                        [c.memory.joint_last_Main for c in cpus])
                    cases+=1
            rows.append(dict(name=name,actual_raw=owner,cases=cases,
                actual_authentic_constructor_and_both16byte_header_poison_domains=True))
    return dict(passed=True,cases=sum(r['cases']for r in rows),rows=rows,
        exact_owning_auth_cold_and_rejection_effects=True,strict_opcodes=True,no_status_or_footer_masks=True)


def funding_interrupts(raw):
    image=C.compose(raw);roster=J.P.Current.Cadence.Previous.roster(raw)
    counts=Counter();normalizations=0
    with J.strict_context(),patch.object(W,'ControllerBus',J.ObservedBus),patch.object(J.Scan,'CompleteMain',Trace):
        for name in('MARIO','HULK HOGAN'):
            seed=J.Scan.start(raw,roster[name],{'phase':'funded emitter ISR'})[0]
            for pc,old,lead,size,source in C.SOURCES:
                for flags in(0x20,0xE5):
                    for after_jump in(False,True):
                        for alias in(255,247,248,253):
                            for vector,disable in(('irq',255),('nmi',255),('nmi',0)):
                                if vector=='irq'and flags&4:continue
                                cpus=[];io=[];cycles=[]
                                for index,code in enumerate((raw,image)):
                                    c=Shared.clone(N.NesMPU(memory=seed,pc=pc),code);m=c.memory
                                    m.raw_page(1,0xDD);m.raw_page(3,alias)
                                    N.put(m,CurrentBank=0xDD,NmiDisable=disable)
                                    m[0x16A]=0x55
                                    c.pc,c.a,c.x,c.y,c.p,c.sp=pc,0x61,0,0,flags,224
                                    c.stPushWord(0x5AFF)
                                    if index and after_jump:c.step()
                                    J.clear(m)
                                    before=((c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),J.Strict.peek(m,0x101+c.sp,0x200),
                                        J.Strict.peek(m,0x15A,0x17B),tuple(m.rawtags))
                                    here,sp=c.pc,c.sp;at=c.processorCycles
                                    getattr(c,vector)();finish(c,(here,sp),200000)
                                    after=((c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),J.Strict.peek(m,0x101+c.sp,0x200),
                                        J.Strict.peek(m,0x15A,0x17B),tuple(m.rawtags))
                                    maps=list(before[-1])
                                    if tuple(maps)!=after[-1]:
                                        assert maps[:3]==list(after[-1][:3])and maps[3]in(247,248,253)and after[-1][3]==255
                                        assert(0x5117,255)in m.joint_io_writes
                                        maps[3]=255;normalizations+=1
                                    assert after==before[:-1]+(tuple(maps),),('funding ISR ABI',name,pc,flags,alias,vector)
                                    io.append(list(m.joint_io_writes));cycles.append(c.processorCycles-at)
                                    J.clear(m);finish(c,(0x15A,222))
                                    cpus.append(c)
                                assert io[0]==io[1]and cycles[0]==cycles[1]
                                equal(cpus[0].memory,cpus[1].memory,('funding ISR',name,pc,flags,alias,vector),
                                    [c.memory.joint_last_Main for c in cpus])
                                counts[vector,disable]+=1
    return dict(passed=True,emitter_entries=4,owners=['MARIO','HULK HOGAN'],
        E_aliases=[255,247,248,253],vectors=[[v,d,n]for(v,d),n in sorted(counts.items())],
        original_E_to_FF_normalizations=normalizations,
        exact_ISR_AXYP_live_stack_all33SMC_maps_ordered_IO_cycles=True,
        exact_original_emitter_AXYP_SMC_write_order_and_stack_after_resume=True,
        scope='Local formal emitter boundary only, stopped before the unchanged FarCall; no fabricated aliased whole-Main continuation.')


def main_profiles(raw,names=COHORTS):
    image=C.compose(raw)
    assert C.inverse(image,raw)==raw
    roster=J.P.Current.Cadence.Previous.roster(raw)
    rows=[]
    with J.strict_context(),patch.object(W,'ControllerBus',J.ObservedBus),patch.object(J.Scan,'CompleteMain',Trace):
        for name in names:
            models=[J.Scan.start(code,roster[name],{'phase':'bbox cold'})[0]for code in(raw,image)]
            J.equal(*models,(name,'cold/menu/Start'))
            samples=[];boxes=Counter();funds=Counter();fast=0
            for phase,pad,count in PHASES:
                for age in range(count):
                    traces=[Trace(),Trace()]
                    costs=[]
                    for m,t in zip(models,traces):
                        J.clear(m);costs.append(B.main_step(m,pad,t))
                    equal(*models,(name,phase,age),[t.end for t in traces])
                    assert traces[0].box==traces[1].box,(name,'all public bbox calls')
                    assert costs[0][1]==costs[1][1]
                    boxes.update(traces[0].box);funds.update(traces[0].funding);fast+=traces[1].fast
                    samples.append(dict(phase=phase,pad=pad,saved=costs[0][0]-costs[1][0],
                        cycles=[p[0]for p in costs]))
            row=dict(name=name,updates=len(samples),saved_min=min(x['saved']for x in samples),
                saved_max=max(x['saved']for x in samples),saved_total=sum(x['saved']for x in samples),
                bbox_inputs=[[*key,n]for key,n in sorted(boxes.items())],fast_calls=fast,
                funded_emitter_calls={f'{pc:04X}':n for pc,n in funds.items()},samples=samples)
            rows.append(row)
            print('BBOX_MAIN '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,parent_SHA256=C.H(raw),candidate_SHA256=C.H(image),
        source_CPU_only=True,Mesen=False,paired_Main=sum(r['updates']for r in rows),rows=rows,
        all_AXYP_live_stack_native_all4WRAM_all33SMC_OAM_IO_exact=True,footer_masks=0,
        only_A_mapper_transaction_removal_permitted=True,strict_opcodes=True,
        classification=classification(),files_written=0)


def bindings():
    import prince_cold_header_compact_1130 as Header
    import check_shared_tail_residency_1130 as Residency
    import check_shared_e0_ready_exit_1130 as E0
    root=Path(__file__).resolve().parents[2]
    paths=[Path(__file__),Path(C.__file__),Path(J.__file__),Path(J.Strict.__file__),
        Path(J.Scan.__file__),Path(N.__file__),Path(W.__file__),Path(B.__file__),
        Path(J.P.__file__),Path(Shared.__file__),Path(Header.__file__),Path(Residency.__file__),
        Path(E0.__file__),Path(C.Asm.__file__),Path(C.Asm.Asm.__file__),
        Path(C.Asm.Asm.Pipe.Cold.Lift.__file__)]
    paths += [root/p for p in('tools/audit/arthur_cache_host_controls_v1.py',
        'tools/audit/verify_native_relocation.py','tools/reference/mini_native_body_box_dispatch_1110_v1.s',
        'tools/reference/wwf_roster_native_support_v1.s','src/little_mac_terrain.s',
        'src/smb3_mario_dispatch.s','src/vic_dispatch.s','src/tmnt_dispatch.s',
        'src/rogue_dawn_host_body.s','src/smb2_roster_host_v5.s',
        'tools/audit/ff_joint_typed_services_v1.s','audio/full-roster/full-03.bin',
        'src/full_roster_music.inc','smb1base-mmc5-expanded.cfg')]
    return {p.resolve().relative_to(root).as_posix():C.H(p.read_bytes())for p in paths}


def function_AST():
    return {n.name:C.H(ast.dump(n,include_attributes=False).encode())
        for n in ast.parse(Path(__file__).read_text()).body
        if isinstance(n,(ast.FunctionDef,ast.ClassDef))}


def qualify(raw):
    """Reproduce every independent source phase without producing files."""
    assert C.H(raw)==C.PARENT
    image=C.compose(raw)
    assert C.H(image)==C.CANDIDATE and C.inverse(image,raw)==raw
    results=dict(classification=classification(),ownership=ownership(raw),funding=funding(raw),
        finite=finite(raw),headers=header_negatives(raw),
        Main=main_profiles(raw,COHORTS+('SONIC','SUPER SONIC')),natural=natural(raw),
        interrupts=interrupts(raw),funding_interrupts=funding_interrupts(raw))
    assert all(p['passed']for p in results.values())
    return dict(passed=True,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
        source_CPU_only=True,Mesen=False,results=results,bindings=bindings(),function_AST=function_AST(),
        files_written=0,ROM_copies=0,captures=0,
        scope='Source CPU/ABI/interrupt proof. No native cadence or full1-1 claim; existing owning physics/auth and D6 support remain intact.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--names',nargs='+')
    parser.add_argument('--phase',choices=('all','main','finite','natural','ownership','funding','interrupts','headers','funding-isr'),default='main')
    args=parser.parse_args()
    raw=J.C.ROM.read_bytes()
    if args.phase=='all':result=qualify(raw)
    elif args.phase=='finite':result=finite(raw)
    elif args.phase=='natural':result=natural(raw)
    elif args.phase=='ownership':result=ownership(raw)
    elif args.phase=='funding':result=funding(raw)
    elif args.phase=='interrupts':result=interrupts(raw)if args.names is None else interrupts(raw,args.names)
    elif args.phase=='headers':result=header_negatives(raw)
    elif args.phase=='funding-isr':result=funding_interrupts(raw)
    else:result=main_profiles(raw,COHORTS if args.names is None else args.names)
    print('BBOX_'+args.phase.upper()+'_AGGREGATE '+json.dumps(result,separators=(',',':')),flush=True)


if __name__=='__main__':main()
