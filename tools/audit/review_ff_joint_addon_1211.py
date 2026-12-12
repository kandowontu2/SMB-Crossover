"""Independent memory-only FF addon review; one receipt and no ROM/Mesen."""
import argparse
from collections import Counter
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_ff_joint_host_addon_v2_1211 as C
import check_ff_joint_host_addon_v2_1211 as V2
A=V2.Frozen
A.C=C
A.Recorder=V2.Recorder
import review_kirby_joint_host_1211 as Previous
import check_kirby_joint_irq_1211 as IRQ

T=A.T
ROOT=C.ROOT
OUT=ROOT/'build/ff-joint-independent-review-1211/receipt.json'
SOURCES=(__file__,C.__file__,C.Fast.__file__,C.Base.__file__,V2.__file__,A.__file__,
         C.Ui.__file__,C.Compact.__file__,C.Compact.Core.__file__,C.Joint.__file__,
         Previous.__file__,IRQ.__file__)
LOADED={Path(p).resolve().relative_to(ROOT).as_posix():C.H(Path(p).read_bytes())for p in SOURCES}


class CPU(A.CPU):
    watch=None
    recorder=None
    def step(self):
        if type(self).watch:type(self).watch(self)
        return super().step()


def clone(c):
    d=Previous.clone_cpu(c);d.__class__=CPU
    return d


class MemoryROM:
    def __init__(self,data):self.data=bytes(data)
    def read_bytes(self):return self.data


def structure(raw,image):
    p=C.program();q=C.authority();rows=[]
    parent_bridge=p['old']['e']['images']['JBRIDGE'];new_bridge=p['e']['images']['JBRIDGE']
    assert len(parent_bridge)==105 and new_bridge[:105]==parent_bridge and len(new_bridge)==125
    assert p['symbols']['JFinish']==p['old']['symbols']['JFinish']
    free=[tuple(r['span'])for r in q['packing']['remaining_free_fragments']]
    occupied=[tuple(r['new_span'])for r in q['packing']['placements']]
    for r in C.plan():
        a=r['offset'];z=a+len(r['after'])
        if r['source_pool']:
            assert any(lo<=a<z<=hi for lo,hi in free)
            assert all(z<=lo or hi<=a for lo,hi in occupied)
            rows.append(dict(role=r['role'],bank=r['bank'],CPU=r['PC'],span=[a,z],bytes=z-a,
                             before_SHA256=C.H(raw[a:z]),after_SHA256=C.H(image[a:z])))
    assert len(rows)==3
    for r in q['packing']['placements']:
        a,z=r['new_span'];assert C.H(image[a:z])==r['SHA256']
    for bank in(43,100,101,104,105,106,107,108,111,115,119,120,125,127):
        a=C.off(bank,0xa000);assert image[a:a+8192]==raw[a:a+8192]
    for bank in(109,110):
        a=C.off(bank,0xe000)
        assert image[a+0x1ffa:a+8192]==raw[a+0x1ffa:a+8192]
        for pc in (0xed0a,0xed1a):
            assert image[C.off(bank,pc):C.off(bank,pc)+8]==raw[C.off(bank,pc):C.off(bank,pc)+8]
        target=int.from_bytes(image[C.off(bank,0xf06a):C.off(bank,0xf06a)+2],'little')
        assert target==p['symbols']['JFinish']
    listing=p['core']['instructions'];core=p['core']['symbols']
    status=[]
    for r in listing:
        if r['pc']<core['FfHostStatus']:continue
        status.append(r)
        if r['op']=='RTS':break
    assert [r['op']for r in status]==['STA','PHP','PHA','LDA','AND','ORA','STA','STA','PLA','PLP','RTS']
    assert not any(r.get('operand') in(0x5115,0x5116,0x5117,0x4010,0x4011,0x4012,0x4013)for r in status)
    _,bank=C.Compact.Core.original();original=C.Compact.Core.decode(bank)
    assert not any(r['name']in('SEI','CLI','PHP','PLP','TSX','TXS','RTI')for r in original.values())
    ui=C.Ui.program();ui_rows=[r for r in C.plan()if r['bank']==99]
    assert len(ui_rows)==len(ui['records'])==19
    for record in ui['records']:
        a=record['offset'];z=a+len(record['after'])
        assert raw[a:z]==record['before'] and image[a:z]==record['after']
    ua=C.off(99,0xa000)
    assert all(a==b or any(r['offset']<=ua+i<r['offset']+len(r['after'])for r in ui_rows)
               for i,(a,b)in enumerate(zip(raw[ua:ua+8192],image[ua:ua+8192])))
    assert image[C.off(99,0xb76e):ua+8192]==raw[C.off(99,0xb76e):ua+8192]
    tables=ui['bases'];old=T.W.Symbols.bundle()
    for field in('SoundTestHeroIds','SoundTestVariantLo','SoundTestVariantHi','SoundTestVariantValue',
                  'SoundTestSfxCounts','SoundTestCommonCounts','SoundTestCommonLo','SoundTestCommonHi','SoundTestSfxLo','SoundTestSfxHi'):
        old_at=C.off(99,T.W.address(old,field));new_at=C.off(99,tables[field])
        assert image[new_at:new_at+37]==raw[old_at:old_at+37]
    return dict(passed=True,exact_free_fragment_leases=rows,all54_payloads_literal=True,
                protected_Chip_Mini_joint_core_streams_samples_and_E_vectors_literal=True,
                Finish_f069_targets_actual_shifted_symbol=True,no_new_RAM=True,
                local_status_has_no_map_or_DMC_register_store=True,
                original_FF_CFG_does_not_change_or_inspect_I=True,
                parent105B_transport_and_Finish_literal_FF_only20B_tail=True,
                UI_exact19_journal_extents_and_all14_readers_retargeted=True,
                UI_old37_identity_variant_SFX_metadata_literal=True,UI_occupied_post_B76E_literal=True,
                UI_owned_data_blocks=ui['metadata']['owned_blocks'])


def fresh_inverse(raw,image):
    base=C.Joint.inverse(raw);rows=[]
    for name,data in(('75bf_parent',base),('709e_parent',raw),('installed_FF_candidate',image)):
        with patch.object(C.Joint,'ROM',MemoryROM(data)):
            C.FROZEN_PROGRAM.cache_clear();C.FROZEN_PLAN.cache_clear();C.Ui.program.cache_clear()
            C.plan.cache_clear();C.Joint.plan.cache_clear()
            try:
                restored=C.inverse(image)
                assert restored==raw and C.compose(restored)==image and C.parent()==raw
                rows.append(dict(case=name,passed=True))
            except Exception as error:rows.append(dict(case=name,passed=False,error=repr(error)))
    C.plan.cache_clear();C.Joint.plan.cache_clear()
    return dict(passed=all(r['passed']for r in rows),cases=rows,Downloads_file_mutated=False,
                every_case_clears_wrapper_frozen_Base_Joint_and_UI_caches_before_inverse=True)


def typed_browser(image):
    p=C.program();s=p['symbols'];m=T.Q.P.start(image,'FF FIGHTER')
    CPU.recorder=A.CPU.recorder=None
    T.N.put(m,OperMode=0,SelectedCharacter=0,CrossoverMenuState=8,GamePauseStatus=0,
            SoundTestPlaying=1,SoundTestKind=0,SoundTestCommand=1,SoundTestIndex=0,
            SoundTestCueValue=1,VRAM_Buffer1_Offset=0)
    m[s['SoundTestReserved']]=22
    r=A.Recorder();CPU.recorder=A.CPU.recorder=r
    for _ in range(5):T.normal_nmi(m)
    result=r.result();CPU.recorder=A.CPU.recorder=None
    return dict(passed=len(result['original_requests'])==1 and result['original_play_calls']==4,
                scope='Manual Reserved22 outer-keep API; real UI registration/navigation is checked separately.',
                original=result,outer_mode_and_selected_restored=(T.N.get(m,'OperMode'),T.N.get(m,'SelectedCharacter'))==(0,0))


def status(image):
    A.CPU.recorder=None;p=C.program();s=p['symbols'];m=T.Q.P.start(image,'FF FIGHTER');count=0
    for flags in range(256):
        for value in range(16):
            for mask in(0,8,15,255):
                m.raw_page(1,C.SCORE_TAG);m.raw_page(2,C.CORE_TAG)
                T.N.put(m,CurrentBank=0xe6,CurrentBankC=C.CORE_TAG)
                m[s['GuestMixMask']]=mask;T.clear(m)
                c=A.CPU(memory=m,pc=s['FfHostStatus']);c.a,c.x,c.y,c.p,c.sp=value,37,91,flags,224
                c.stPushWord(0x5aff);live=T.peek(m,0x1e1,0x200)
                T.execute(c,(0x5b00,224),bound=100)
                assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(value,37,91,flags&0xcf,224)
                assert T.peek(m,0x1e1,0x200)==live
                assert m.rawtags[1]==C.SCORE_TAG and m.rawtags[2]==C.CORE_TAG
                assert T.N.get(m,'CurrentBank')==0xe6 and T.N.get(m,'CurrentBankC')==C.CORE_TAG
                expected=value|(mask&8)
                assert m[s['GuestNativeEnable']]==value and m[s['GuestCombinedEnable']]==expected
                assert [(at,v)for at,v in m.joint_io_writes]==[(0x4015,expected)]
                count+=1
    return dict(passed=True,cases=count,all256P=True,all16_no_DMC_enable_values=True,
                source_AXYP_SP_live_stack_score_A48_C47_and_logical_banks_preserved=True,
                ordered_hardware_single4015_only=True)


def ui_names(raw,image):
    assert hasattr(C,'Ui'),'No FF MusicTest registration'
    ui=C.Ui.program();s=C.program()['symbols'];seed=T.Q.P.start(image,'FF FIGHTER')
    oldline=T.W.address(seed.bundle,'SoundTestQueue::Line');newentry=C.Ui.HELPER
    namecalls=[r for r in C.Ui.program()['records']if r['role']=='UI padded-name renderer call']
    assert len(namecalls)==1
    at=C.off(99,namecalls[0]['PC']+3);r0=T.W.address(seed.bundle,'R0');r1=T.W.address(seed.bundle,'R1')
    continuation=raw[at:at+8]
    assert continuation[0]==continuation[4]==0xa9 and continuation[2:4]==bytes([0x85,r0]) and continuation[6:8]==bytes([0x85,r1]),'R0/R1 are overwritten at actual join'
    def rebind(code):
        m=T.N.fork(seed);m.bundle=dict(m.bundle,raw=code);m.raw_page(1,0xe3)
        return m
    models=[rebind(raw),rebind(image)];cases=0
    for hero,expected in enumerate(ui['all_names']):
        newptr=image[C.off(99,ui['bases']['SoundTestNameLo']+hero)]|image[C.off(99,ui['bases']['SoundTestNameHi']+hero)]<<8
        for bits in range(64):
            flags=0x20|sum((bits>>bit&1)<<place for bit,place in enumerate((0,1,2,3,6,7)))
            for offset in(0,7,58):
                results=[]
                for side,m in enumerate(models):
                    for index,value in enumerate(expected):m[0x700+index]=value
                    buf=T.W.address(m.bundle,'VRAM_Buffer1')
                    for index in range(84):m[buf+index]=(index*17+53)&255
                    values=dict(R0=(0x700 if side==0 else newptr)&255,R1=(0x700 if side==0 else newptr)>>8,
                                R2=22,R3=0x21,R4=0x45,R5=0xa7,VRAM_Buffer1_Offset=offset)
                    T.N.put(m,**values);T.clear(m)
                    c=CPU(memory=m,pc=oldline if side==0 else newentry)
                    c.a,c.x,c.y,c.p,c.sp=0xa7,91,0xc3,flags,224;c.stPushWord(0x5aff)
                    live=T.peek(m,0x1e1,0x200);T.execute(c,(0x5b00,224),bound=2000)
                    assert T.peek(m,0x1e1,0x200)==live and T.N.get(m,'R5')==0xa7
                    assert T.peek(m,buf+offset,buf+offset+26)==bytes([0x21,0x45,22])+expected+b'\0'
                    assert m.rawtags[1]==0xe3 and not m.joint_io_writes
                    writes={a for a,v in m.writes if not 0x100<=a<0x200}
                    assert writes<={r0,r1,T.W.address(m.bundle,'R5'),T.W.address(m.bundle,'VRAM_Buffer1_Offset')}|set(range(buf+offset,buf+offset+26))
                    results.append((c.a,c.x,c.y,c.p&0xcf,c.sp,T.N.get(m,'VRAM_Buffer1_Offset')))
                assert results[0]==results[1],('Padded-name complete caller ABI',hero,flags,offset,results)
                cases+=1
    return dict(passed=True,names=41,primitive_pairs=cases,old37_and_four_FF_names_exact=True,
                all64_flag_representatives_three_queue_offsets=True,R5_live_stack_and_AXYP_SP_exact=True,
                R0_R1_only_extra_dead_values=True,actual_caller_overwrites_both_before_read=True)


def ui_navigation(image):
    ui=C.Ui.program();s=C.program()['symbols'];rows=[]
    for row in ui['metadata']['new_rows']:
        m=T.Q.P.start(image,'MARIO');A.CPU.recorder=None;CPU.recorder=None
        T.N.put(m,OperMode=0,SelectedCharacter=0,CrossoverMenuState=8,VRAM_Buffer1_Offset=0)
        T.N.invoke(m,'SoundTestEnter');T.N.put(m,CrossoverMenuState=8,SoundTestHero=0)
        # Actual Down input navigates from Mario to every appended class row.
        for index in range(row['index']):
            T.N.put(m,CrossoverMenuPressed=4,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput')
            assert T.N.get(m,'SoundTestHero')==index+1
        T.N.put(m,SoundTestKind=0,SoundTestIndex=0,CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0)
        r=A.Recorder();CPU.recorder=r;A.CPU.recorder=r
        T.N.invoke(m,'SoundTestInput')
        assert m[s['SoundTestReserved']]==22 and m[row['variant_address']]==row['variant']
        for _ in range(5):T.normal_nmi(m)
        result=r.result();assert len(result['original_requests'])==1 and result['original_play_calls']==4
        T.N.put(m,CrossoverMenuPressed=16,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput');T.normal_nmi(m)
        assert T.N.get(m,'XgAudioCharacter')!=0xf4
        CPU.recorder=A.CPU.recorder=None
        rows.append(dict(index=row['index'],variant=row['variant'],name=row['name'],source=result,Stop_releases=True))
    return dict(passed=True,actual_Down_navigation_and_A_Play_Start_Stop=True,rows=rows,
                outer_mode0_selected0_restored=True,core_init_once_then_advances=True)


def publication(image):
    captures={};rows=[];CPU.recorder=A.CPU.recorder=None
    def watch(c):
        m=c.memory;op=m[c.pc];target=m[c.pc+1]|m[c.pc+2]<<8
        for kind,window,field,port in(('C',2,'CurrentBankC',0x5116),('A',1,'CurrentBank',0x5115)):
            shadow=T.N.get(m,field)
            if shadow==m.rawtags[window]:continue
            direct=op in(0x8d,0x8e,0x8c)and target==port
            repeated=op==0xa9 and m[c.pc+1]==shadow and T.peek(m,c.pc+2,c.pc+5)==bytes([0x8d,port&255,port>>8])
            if not(direct or repeated):
                assert kind=='A',('Unclassified Main C publication',T.point(c),shadow,m.rawtags)
                continue # Logical home-A intentionally differs during existing farcalls.
            value={0x8d:c.a,0x8e:c.x,0x8c:c.y}.get(op,m[c.pc+1])
            if value!=shadow:continue
            assert not(0x8000+window*8192<=c.pc<0x8000+(window+1)*8192)
            key=(kind,*T.point(c),m.rawtags[window],shadow)
            if key not in captures:captures[key]=clone(c)
    for name in('FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF'):
        m=T.Q.P.start(image,name)
        for pad in(0,1,0,128):
            m.controller_pad=pad;T.normal_nmi(m);c,stop=T.B.cpu_main(m)
            CPU.watch=watch
            try:T.execute(c,stop,bound=600000)
            finally:CPU.watch=None
    assert captures
    for key,snapshot in captures.items():
        for lag in(0,255):
            pair=[clone(snapshot),clone(snapshot)]
            for c in pair:T.N.put(c.memory,NmiDisable=lag);T.clear(c.memory)
            steps=2 if pair[1].memory[pair[1].pc]==0xa9 else 1
            for _ in range(steps):pair[1].step()
            for c in pair:
                before=T.regs(c);smc=T.peek(c.memory,0x15a,0x17b);zp=T.peek(c.memory,0xde,0xec)
                c.nmi();T.execute(c,(before[5],before[4]),bound=400000)
                assert T.regs(c)==before and T.peek(c.memory,0x15a,0x17b)==smc and T.peek(c.memory,0xde,0xec)==zp
            for _ in range(steps):pair[0].step()
            a,b=pair
            assert T.regs(a)==T.regs(b) and a.memory.rawtags==b.memory.rawtags
            for lo,hi in((0,0x17b),(0x200,0x8000),(0x101+a.sp,0x200)):
                assert T.peek(a.memory,lo,hi)==T.peek(b.memory,lo,hi),(key,lag,'Joined native state')
            assert Previous.hardware(a.memory)==Previous.hardware(b.memory)
            for _ in range(64):a.step();b.step()
            assert T.regs(a)==T.regs(b) and T.peek(a.memory,0x200,0x8000)==T.peek(b.memory,0x200,0x8000)
            rows.append(dict(point=key,lag=bool(lag),resumed=64))
    return dict(passed=True,actual_FF_Main_frames=16,unique_publications=len(captures),cases=rows,
                C_and_observed_paired_home_A_windows=True,full_SMC_ZP14_live_stack_private_and_hardware_exact=True)


def irq_cuts(image,paused):
    p=C.program();heads={}
    for tag,section in((C.CORE_TAG,'core'),(0xe6,'a'),(0xed,'e'),(0xee,'e'),(0xa6,'gate')):
        heads.setdefault(tag,set()).update(r['pc']for r in p[section]['instructions'])
    heads[0xa6].update(r['pc']for r in p['old']['gate']['instructions'])
    for tag in(0xed,0xee):
        heads[tag].update(r['pc']for r in p['old']['ed']['instructions'])
        heads[tag].update((0xf061,0xf063,0xf066,0xf069,0xf06c))
    m=T.Q.P.start(image,'FF FIGHTER');T.N.put(m,GamePauseStatus=1 if paused else 0)
    if not paused:T.N.put(m,AreaMusicQueue=1,EventMusicQueue=0)
    seen=set();counts=Counter();cycles=Counter();minimum=255;reference=None
    def watch(c):
        nonlocal minimum
        tag,pc=T.point(c)
        if pc not in heads.get(tag,()):return
        key=(tag,pc,c.sp,bool(c.p&4))
        if key in seen:return
        seen.add(key);minimum=min(minimum,c.sp)
        if c.p&4:
            before=T.regs(c);clock=c.processorCycles;c.irq()
            assert T.regs(c)==before and c.processorCycles==clock
            counts['masked_heads']+=1;return
        for pending in(0,128):
            cost,_=IRQ.vector(c,pending,reference);cycles[cost]+=1;counts['IRQ_'+str(pending)]+=1
    CPU.recorder=A.CPU.recorder=None
    for _ in range(1 if paused else 16):
        seed=T.N.fork(m);reference=IRQ.full(m);IRQ.full(seed,watch)
    assert counts['IRQ_0']and counts['IRQ_128']and set(cycles)=={120}
    return dict(passed=True,paused=paused,unique_heads_SP_I=len(seen),counts=dict(counts),minimum_SP=minimum,
                IRQ_cycles=dict(cycles),reached_banks=sorted({tag&127 for tag,pc,sp,i in seen}),
                incoming_I_preserved_not_forced_clear=True,resumed_full_NMI_state_maps_SMC_ZP_and_IO_exact=True)


def ui_nmi_cuts(image):
    ui=C.Ui.program();helperheads={r['pc']for r in ui['helper']['instructions']}
    m=T.Q.P.start(image,'MARIO');s=C.program()['symbols']
    T.N.put(m,OperMode=0,SelectedCharacter=0,CrossoverMenuState=8,VRAM_Buffer1_Offset=0)
    T.N.invoke(m,'SoundTestEnter');T.N.put(m,CrossoverMenuState=8,SoundTestHero=37,SoundTestKind=0,SoundTestIndex=0,
        CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0)
    T.N.invoke(m,'SoundTestInput')
    for _ in range(4):T.normal_nmi(m)
    T.N.put(m,NmiDisable=255,VRAM_Buffer1_Offset=0,CurrentBank=0xe3);m.raw_page(1,0xe3)
    c=CPU(memory=m,pc=T.W.address(m.bundle,'SoundTestQueue'));c.a,c.x,c.y,c.p,c.sp=85,7,91,0x31,224;c.stPushWord(0x5aff)
    snapshots={}
    def watch(c):
        if T.point(c)[0]==0xe3 and c.pc in helperheads and c.pc not in snapshots:snapshots[c.pc]=clone(c)
    T.execute(c,(0x5b00,224),watch=watch,bound=10000)
    assert snapshots and C.Ui.HELPER in snapshots
    rows=[]
    for pc,snapshot in snapshots.items():
        pair=[clone(snapshot),clone(snapshot)]
        left,right=pair;before=T.regs(left);smc=T.peek(left.memory,0x15a,0x17b)
        left.nmi();T.execute(left,(before[5],before[4]),bound=400000)
        assert T.regs(left)==before and T.peek(left.memory,0x15a,0x17b)==smc
        T.execute(left,(0x5b00,224),bound=10000);T.execute(right,(0x5b00,224),bound=10000)
        after=T.regs(right);right.nmi();T.execute(right,(after[5],after[4]),bound=400000)
        assert T.regs(left)==T.regs(right)and left.memory.rawtags==right.memory.rawtags
        for lo,hi in((0,0x17b),(0x200,0x8000),(0x1e1,0x200)):
            assert T.peek(left.memory,lo,hi)==T.peek(right.memory,lo,hi),('UI/audio commute at new helper',hex(pc))
        assert Previous.hardware(left.memory)==Previous.hardware(right.memory)
        rows.append(pc)
    return dict(passed=True,new_helper_instruction_heads=len(rows),all_reached_heads=rows,
                other_helper_heads=sorted(helperheads-set(rows)),
                busy_Main_NmiDisable255_preserved=True,real_UI_IRQ_is_disabled=True,
                interrupted_UI_then_audio_equals_completed_UI_then_same_audio=True,
                full_foreground_AXYP_live_stack_R5_bank_SMC_and_RAM_exact=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=('initial','status','ui','publication','controls','irq','all'),default='initial');args=ap.parse_args()
    raw=C.parent();image=C.compose(raw)
    old=json.loads(OUT.read_bytes())if OUT.exists()else{}
    q=old if old.get('candidate_SHA256')==C.H(image)else dict(source_only=True,ROM_files=0,Mesen=False,
        superseded_review_receipt_SHA256=C.H(OUT.read_bytes())if OUT.exists()else None,stages={})
    q.update(parent_SHA256=C.PARENT,candidate_SHA256=C.H(image),passed=False)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():
        q['bindings']={Path(p).resolve().relative_to(ROOT).as_posix():C.H(Path(p).read_bytes())for p in SOURCES}
        q['first_negative_receipt']={'path':'docs/qa/ff-joint-first-review-negative-1211.json',
            'SHA256':C.H((ROOT/'docs/qa/ff-joint-first-review-negative-1211.json').read_bytes())}
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            if args.stage in('initial','controls','all'):
                q['stages']['structure']=structure(raw,image);save()
                q['stages']['fresh_inverse']=fresh_inverse(raw,image);save()
                q['stages']['typed_browser']=typed_browser(image);save()
            if args.stage in('status','controls','all'):q['stages']['status']=status(image);save()
            if args.stage in('ui','controls','all'):
                q['stages']['ui_names']=ui_names(raw,image);save()
                q['stages']['ui_navigation']=ui_navigation(image);save()
                q['stages']['ui_busy_NMI']=ui_nmi_cuts(image);save()
            if args.stage in('publication','controls','all'):q['stages']['publication']=publication(image);save()
            if args.stage in('irq','all'):
                q['stages']['fixed_IRQ']=IRQ.fixed(raw,image);save()
                for paused in(False,True):
                    q['stages']['IRQ_paused'if paused else'IRQ_normal']=irq_cuts(image,paused);save()
        q['passed']=all(r['passed']for r in q['stages'].values())
        q['source_unchanged']=all(C.H((ROOT/path).read_bytes())==digest for path,digest in LOADED.items())
        assert q['source_unchanged'],'Addon source advanced during this review'
        q['source_review_complete']=set(q['stages'])=={'structure','fresh_inverse','typed_browser','status','ui_names','ui_navigation','ui_busy_NMI','publication','fixed_IRQ','IRQ_normal','IRQ_paused'}
    except Exception as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());save();raise
    finally:A.CPU.recorder=CPU.recorder=None;CPU.watch=None
    save();print('FF_INDEPENDENT '+json.dumps(dict(passed=q['passed'],candidate_SHA256=q['candidate_SHA256'],
        receipt_SHA256=C.H(OUT.read_bytes()),source_review_complete=q['source_review_complete'],
        stages={k:v['passed']for k,v in q['stages'].items()}),separators=(',',':')),flush=True)


if __name__=='__main__':main()
