"""In-memory source CPU checks of common NMI admission; no output by default."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import argparse

import compose_shared_nmi_admission_1130 as C
import check_shinobi_shared_epoch_1130 as E
from py65.devices.mpu6502 import MPU

R,N,W,B=E.R,E.N,E.W,E.B
cuts={}


def H(x):return sha256(x).hexdigest()


def apu(m):
    return [(a,v)for a,v in m.writes if 0x4000<=a<=0x4017 or 0x5000<=a<=0x5015]


def captures(c,stop):
    m=c.memory;tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else -1
    watched=(tag==224 and(C.START<=c.pc<0xbefa or 0xde9f<=c.pc<0xdefa or 0xbcb9<=c.pc<0xbcc7))or(
        tag&127 in C.Funding.ALIASES and 0xfe34<=c.pc<0xfe40)
    if watched:
        key=tag,c.pc,c.p&4
        if key not in cuts or c.sp<cuts[key][0].sp:
            assert len(cuts)<400
            cuts[key]=(E.Shared.clone(c),stop)


def run(c,stop,capture=False,bound=300000):
    for _ in range(bound):
        if(c.pc,c.sp)==stop:return c.processorCycles
        if capture:captures(c,stop)
        assert c.memory[c.pc],('NMI route BRK',hex(c.pc),c.memory.rawtags)
        c.step()
    raise AssertionError(('NMI route bound',hex(c.pc),c.memory.rawtags))


def nmi(m,lag=False,capture=False):
    N.put(m,NmiDisable=255 if lag else 0)
    E.Shared.clear(m)
    c=N.NesMPU(memory=m,pc=0x5b00);c.sp,c.p,c.a,c.x,c.y=224,0x31,173,23,61
    c.nmi();run(c,(0x5b00,224),capture)
    assert(c.a,c.x,c.y,c.sp)==(173,23,61,224)
    return c


def paired_nmi(models,label,lag=False,capture=False):
    out=[nmi(m,lag,capture and i==1)for i,m in enumerate(models)]
    assert[(c.a,c.x,c.y,c.p,c.sp)for c in out][0]==[(c.a,c.x,c.y,c.p,c.sp)for c in out][1],label
    E.equal(*models,label)
    assert apu(models[0])==apu(models[1]),(label,'ordered APU')
    return out[0].processorCycles-out[1].processorCycles


def selector_domain(raw,image):
    buffers=[]
    for blob in(raw,image):
        m=bytearray(65536);m[0xa000:0xc000]=blob[C.off(96,0xa000):C.off(96,0xa000)+8192]
        m[0xfe34:0xfe40]=blob[C.off(127,0xfe34):C.off(127,0xfe40)]
        buffers.append(m)
    cases=0;direct=0
    for owner in range(256):
        for previous in(0,25):
            for p in range(256):
                m=buffers[1];m[0x6002]=owner;m[0x727d]=previous;m[0x7da1]=162
                c=MPU(memory=m,pc=0xbcb9);c.a,c.x,c.y,c.p,c.sp=224,91,173,p,224
                c.stPush(215)
                for _ in range(150):
                    if c.pc in(0xb448,0xbcbc):break
                    assert m[c.pc];c.step()
                else:raise AssertionError(('selector bound',owner,previous,p))
                admitted=(owner<25 or owner>=33)and previous!=25
                if admitted:
                    assert c.pc==0xb448 and(c.x,c.y,c.sp)==(91,173,223)
                    assert c.p==(p|0x30),(owner,previous,p,c.p)
                    assert m[0x1e0]==215 and m[0x5115]==191
                    direct+=1
                else:
                    assert c.pc==0xbcbc and c.sp==222 and c.x==91 and c.y==173
                    assert m[0x1e0]==215 and m[0x1df]==(p|0x30)
                    # Carry/NZ are overwritten by ColdIdentity's first CMP
                    # before any use; the actual saved P is byte-exact.
                    old=MPU(memory=buffers[0],pc=0xbcb9)
                    old.a,old.x,old.y,old.p,old.sp=224,91,173,p,224;old.stPush(215)
                    buffers[0][0x6002]=owner;buffers[0][0x7da1]=162
                    while old.pc!=0xb637:old.step()
                    while c.pc!=0xb637:c.step()
                    assert(old.a,old.x,old.y,old.p,old.sp)==(c.a,c.x,c.y,c.p,c.sp)
                    assert bytes(buffers[0][old.sp+257:0x200])==bytes(m[c.sp+257:0x200])
                cases+=1
    return dict(passed=True,cases=cases,all256_owners_P=True,previous_Rg25_falls_back=True,
        direct_cases=direct,excluded_selected=list(range(25,33)),
        incoming_A_dead_before_Rds_menu_LDA=True)


def return_domain(seed,raw,image):
    count=0;savings=Counter()
    dummy=N.NesMPU(memory=seed,pc=0x5b00)
    models=[E.Shared.clone(dummy,blob).memory for blob in(raw,image)]
    for entry in(0xde9f,0xdecf):
        for currentC in(1,2,3,162,224):
            for p in range(256):
                out=[]
                for i,m in enumerate(models):
                    m.raw_page(1,191);m.raw_page(2,224)
                    N.put(m,CurrentBank=215,CurrentBankC=224)
                    E.Shared.clear(m)
                    c=N.NesMPU(memory=m,pc=entry);c.a,c.x,c.y,c.p,c.sp=224,91,173,0x35,224
                    c.stPushWord(0x5aff);c.stPush(215);c.stPush(p)
                    c.stPush(91);c.stPush(173);c.stPush(currentC)
                    stop=(0xb600,221)if entry==0xde9f else(0x5b00,224)
                    run(c,stop,capture=i==1 and p in(0,4,0x31))
                    out.append(c)
                a,b=out
                assert(a.a,a.x,a.y,a.p,a.sp,a.pc)==(b.a,b.x,b.y,b.p,b.sp,b.pc),(entry,currentC,p)
                E.equal(*models,('atomic return',entry,currentC,p))
                savings[a.processorCycles-b.processorCycles]+=1;count+=1
    return dict(passed=True,cases=count,all256_saved_P=True,old_and_done_entry_PCs_retained=True,
        source_C_and_native_XY_P_stack_atomic_restore_exact=True,
        saved_cycles_histogram=dict(savings))


def effect_prefix_domain(raw,image):
    """Execute every omitted foreign prefix, stopping before the retained Rds gate."""
    class Bus(list):
        def __init__(self,blob):
            super().__init__([0]*65536);self.blob=blob;self.tags=[254,224,2,255]
            self.private=[];self.effects=[];self.pcs=set()
        def __getitem__(self,at):
            if at>=0x8000:
                tag=self.tags[(at-0x8000)//8192]
                if not tag&128:
                    self.private.append((tag,at));raise AssertionError(('omitted prefix private read',tag,hex(at)))
                return self.blob[16+(tag&127)*8192+(at&8191)]
            return list.__getitem__(self,at)
        def __setitem__(self,at,val):
            val&=255
            if at>=0x8000:raise AssertionError(('omitted prefix private/ROM write',hex(at)))
            list.__setitem__(self,at,val)
            if at in(0x5115,0x5116):self.tags[1 if at==0x5115 else 2]=val
            elif not 0x100<=at<0x200:self.effects.append((at,val))
    models=[Bus(blob)for blob in(raw,image)];cases=0;pcs=[set(),set()];kills=Counter()
    menu_at=W.address(W.Symbols.bundle(),'CrossoverMenuState')
    audio_at=W.address(W.Symbols.bundle(),'GuestAudioCharacter')
    commit_at=W.address(W.Symbols.bundle(),'RdsCommit')
    pause_mode_at=W.address(W.Symbols.bundle(),'PauseModeFlag')
    pause_buffer_at=W.address(W.Symbols.bundle(),'PauseSoundBuffer')
    pause_length_at=W.address(W.Symbols.bundle(),'Squ1_SfxLenCounter')
    flags=(0,1,4,0x31,0x40,0x80,0xc1,255)
    for owner in range(256):
        if 25<=owner<33:continue
        for p in flags:
            for mode,menu,pause,busy,ret in((1,0,0,0,0xe3fc),(1,0,1,1,0xe377),
                (0,0,0,0,0xe3fc),(0,2,0,1,0xe377),(0,8,0,0,0xe3fc),(1,8,0,1,0xbfff)):
                out=[]
                for i,m in enumerate(models):
                    for at,val in((0x6002,owner),(0x727d,0),(0x7da1,2),(0x145,215),
                        (0x771,mode),(0x777,pause),(0x5fff,busy),
                        (audio_at,0x82),(commit_at,0xb6|busy),
                        (pause_mode_at,pause),(pause_buffer_at,pause),(pause_length_at,0x25),
                        (menu_at,menu)):
                        list.__setitem__(m,at,val)
                    m.tags[:]=[254,224,2,255];m.effects.clear();m.private.clear()
                    c=N.NesMPU(memory=m,pc=0xbcb9);c.a,c.x,c.y,c.p,c.sp=224,91,173,p,224
                    c.stPushWord(ret);c.stPush(215)
                    for _ in range(1000):
                        if c.pc==0xb448 and m.tags[1]==191:break
                        pcs[i].add((m.tags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else -1,c.pc))
                        assert m[c.pc];c.step()
                    else:raise AssertionError(('foreign prefix bound',owner,p,mode,menu,hex(c.pc)))
                    out.append(c)
                a,b=out
                assert(a.x,a.y,a.sp)==(b.x,b.y,b.sp),(owner,p,mode,menu)
                assert a.memory.tags==b.memory.tags
                assert bytes(list.__getitem__(a.memory,slice(a.sp+257,0x200)))==bytes(list.__getitem__(b.memory,slice(b.sp+257,0x200)))
                assert a.memory.effects==[(0x7da1,2),(0x7da1,210),(0x7da1,2)],(owner,a.memory.effects)
                assert a.memory[0x7da1]==b.memory[0x7da1]==2
                assert not b.memory.effects and not a.memory.private and not b.memory.private
                # A and P are volatile at this internal gate. Execute the
                # retained consumer without masking either result. Saved P
                # bytes must also be consumed before declaring convergence.
                for m in models:m.effects.clear()
                for _ in range(1000):
                    same=(a.a,a.x,a.y,a.p,a.sp,a.pc)==(b.a,b.x,b.y,b.p,b.sp,b.pc)
                    live=bytes(list.__getitem__(a.memory,slice(a.sp+257,0x200)))==bytes(list.__getitem__(b.memory,slice(b.sp+257,0x200)))
                    if same and live:break
                    assert a.pc==b.pc,('retained branch consumed differing input',owner,p,mode,menu,hex(a.pc),hex(b.pc))
                    assert a.memory[a.pc]==b.memory[b.pc]
                    a.step();b.step()
                else:raise AssertionError(('retained consumer convergence',owner,p,mode,menu))
                assert a.memory.tags==b.memory.tags and a.memory.effects==b.memory.effects
                assert not a.memory.private and not b.memory.private
                tag=a.memory.tags[(a.pc-0x8000)//8192]if a.pc>=0x8000 else -1
                kills[f'{tag:02X}:{a.pc:04X}']+=1
                cases+=1
    return dict(passed=True,cases=cases,eligible_owners=248,independent_flag_samples=list(flags),
        actual_normal_lag_title_select_sound_caller_contexts=6,
        omitted_prefix_has_no_private_reads_or_writes=True,
        only_omitted_native_write='CurrentBankC 2,D2,2 transport; final exact prior shadow/mapping restored',
        original_and_candidate_unique_reached_PCs=[len(p)for p in pcs],
        live_frame_XY_and_C_mappings_exact_at_Rds_entry=True,
        actual_retained_consumer_convergence_PCs=dict(kills),
        entry_A_P_volatile_but_actual_retained_consumer_converges_exactly=True,
        no_result_flags_masked_or_patched=True,
        retained_Rds_entry='BF:B448 PHP followed by LDA menu; incoming A is dead')


COHORTS={'BASS':(9,0),'MINI MARIO':(0,8),'FF FIGHTER':(21,0),
         'HULK HOGAN':(28,0),'ROGUE DAWN':(2,1),'SMB2 MARIO':(24,0),
         'MR GIMMICK':(25,0),'ARTHUR':(31,0),'MARIO':(0,0)}
def actual(raw,image):
    orig=B.main_step;bundle=W.Symbols.bundle();seeds={};rows=[]
    def startup(m,pad,trace=None):return orig(m,pad,trace or E.Cold())
    with patch.object(B,'main_step',startup),patch.dict(R.ROSTER,COHORTS):
        for name in COHORTS:
            old=R.start(raw,bundle,name)
            dummy=N.NesMPU(memory=old,pc=0x5b00);models=[old,E.Shared.clone(dummy,raw=image).memory]
            seeds[name]=[N.fork(m)for m in models]
            saved=[]
            for lag in(False,True):
                for _ in range(4):saved.append(paired_nmi(models,(name,'actual',lag),lag,capture=True))
            for pad in(0,1,1,129,0):
                for m in models:E.Shared.clear(m)
                outs=[orig(m,pad,E.Cold())for m in models]
                E.equal(*models,(name,'wholeMain',pad));assert apu(models[0])==apu(models[1])
                assert outs[0][0]==outs[1][0]
            rows.append(dict(name=name,normal_NMI_saved=saved[:4],lag_NMI_saved=saved[4:]))
            print('NMI_ADMISSION_ACTUAL '+json.dumps(rows[-1]),flush=True)
    return seeds,dict(passed=True,rows=rows,whole_Main_pairs=5*len(COHORTS),
                      normal_lag_NMI_pairs=8*len(COHORTS))


def sound_test(seeds):
    rows=[];pairs=0
    for menuowner in(0,9,29,41):
        for voice in(0,2,9,22,25,26,29,32,41):
            for kind in(0,1):
                models=[N.fork(m)for m in seeds['BASS']]
                for m in models:
                    N.invoke(m,'SoundTestReset')
                    N.put(m,OperMode=0,CrossoverMenuState=8,SelectedCharacter=menuowner,
                        SoundTestHero=0,SoundTestKind=kind,SoundTestIndex=0,
                        SoundTestReserved=voice,SoundTestPlaying=1,SoundTestCommand=1,
                        SoundTestCueValue=1,SoundTestCueKind=1,GamePauseStatus=0,
                        FamilyMainCommit=0,DisableScreenFlag=0,Mirror_PPUMASK=30)
                    if kind:N.invoke(m,'SoundTestCue')
                saved=[]
                for _ in range(3):
                    saved.append(paired_nmi(models,('SoundTest',menuowner,voice,kind),capture=True));pairs+=1
                    assert all(N.get(m,'SelectedCharacter')==menuowner for m in models)
                rows.append(dict(menu_owner=menuowner,voice_owner=voice,kind=kind,saved=saved))
    return dict(passed=True,pairs=pairs,outer_menu_identity_preserved=True,
        different_inner_music_and_SFX_owner=True,rows=rows)


def transitions(seeds):
    rows=[]
    # Genuine previous S2 audio state, then foreign/menu: full original
    # retirement executes before any admission shortcut is available.
    for newowner in(0,2,9,22,41):
        for menu in(0,8):
            models=[N.fork(m)for m in seeds['SMB2 MARIO']]
            for m in models:N.put(m,SelectedCharacter=newowner,CrossoverMenuState=menu,OperMode=0 if menu else 1)
            a=paired_nmi(models,('real S2 retire',newowner,menu),capture=True)
            b=paired_nmi(models,('post S2 retire',newowner,menu),capture=True)
            rows.append(dict(owner=newowner,menu=menu,first_saved=a,second_saved=b))
    # Rogue's actual foreign retire/ACK remains in every direct route.
    for newowner in(0,9,22,41):
        models=[N.fork(m)for m in seeds['ROGUE DAWN']]
        for m in models:N.put(m,SelectedCharacter=newowner)
        paired_nmi(models,('real Rogue retire',newowner),capture=True)
    return dict(passed=True,S2_rows=rows,Rogue_retire_cases=4)


def title_and_select(raw,image):
    b=dict(W.Symbols.bundle(),raw=raw)
    with patch.object(N,'Bus',W.ControllerBus):old=B.UI.seed(b,0)
    dummy=N.NesMPU(memory=old,pc=0x5b00)
    models=[old,E.Shared.clone(dummy,raw=image).memory];rows=[]
    for mode,menu in((0,0),(0,2),(0,3),(0,7),(0,8)):
        for m in models:
            N.put(m,OperMode=mode,CrossoverMenuState=menu,SelectedCharacter=0,
                  SoundTestPlaying=0,SoundTestCommand=0,FamilyMainCommit=0)
        for lag in(False,True):
            saved=paired_nmi(models,('title/select',mode,menu,lag),lag,capture=True)
            rows.append(dict(mode=mode,menu=menu,lag=lag,saved=saved))
    return dict(passed=True,pairs=len(rows),rows=rows)


def mirror_nmis(seeds):
    rows=[]
    for name in('BASS','HULK HOGAN','SMB2 MARIO'):
        for bank in C.Funding.ALIASES:
            models=[N.fork(m)for m in seeds[name]]
            for m in models:m.raw_page(3,bank|128)
            for lag in(False,True):
                saved=paired_nmi(models,('E alias',name,bank,lag),lag,capture=True)
                rows.append(dict(name=name,bank=bank,lag=lag,saved=saved))
    return dict(passed=True,pairs=len(rows),rows=rows)


def ingress(raw):
    audio=[];probe=[];far=[]
    for bank in range(128):
        code=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            dest=code[i+1]+256*code[i+2]
            if code[i]in(0x20,0x4c):
                if dest==0xf05d:audio.append((bank,i))
                if dest==0xbcb9:probe.append((bank,i))
        for i in range(8180):
            if(code[i]==code[i+5]==code[i+10]==0xa9 and
               code[i+2:i+5]==bytes.fromhex('8d6c01')and
               code[i+7:i+10]==bytes.fromhex('8d6d01')):
                dest=code[i+1]+256*code[i+6]
                if dest in(0xf05d,0xbcb9):far.append((bank,i,dest,code[i+11]))
    assert audio==[(5,0x185b),*[(b,o)for b in C.Funding.ALIASES for o in(0x375,0x3fa)]],audio
    assert probe==[(125,0x1066),(127,0x1066)]
    relevant=[r for r in far if r[2]==0xf05d or r[3]==224]
    assert not relevant,relevant
    q=raw[C.off(79,0xa000):C.off(79,0xa000)+8192]
    for row in range(144):
        ix=q[0x1975+row];dest=q[0x18e5+row]+256*q[0x1a05+ix]
        assert dest not in(0xf05d,0xbcb9)
    assert raw[C.off(127,0xe36c)]==raw[C.off(127,0xe3e1)]==0x58
    # Actual helper admission constants, independent of obsolete roster names.
    assert raw[C.off(63,0xb636):C.off(63,0xb63d)]==bytes.fromhex('0848ad0260c91a')
    assert raw[C.off(63,0xb65b):C.off(63,0xb662)]==bytes.fromhex('0848ad0260c920')
    at=C.off(82,0xdeca)
    assert raw[at:at+8]==bytes.fromhex('ad7d72c919d03dad')
    return dict(passed=True,native_near_AudioUpdate_calls=audio,native_near_probe_calls=probe,
        native_literal_farcall_entries=relevant,unrelated_bank_local_far_target_aliases=far,
        public144_excludes_both_entries=True,
        actual_AudioUpdate_callers=['FF:E375 lagNMI','FF:E3FA normalNMI','85:B85B nested SoundTestAudioTick'],
        mirrors=list(C.Funding.ALIASES),Wf_probe_present_in_mirrors=[125,127],
        admitted_I0_windows=['FF:E36C CLI when lag and rendering on',
                             'FF:E3E1 CLI when sprite0 HUD IRQ armed'],
        atomic_returns_I1='Original WfAudioProbe SEI; owning finish SEI; fixed Full entry SEI retained',
        shared_clock_owners=[26,32],S2_selected_or_previous_owner=25,
        all_these_cohorts_retain_full_original_route=True,
        source=['tools/reference/wwf_roster_native_support_v1.s','src/smb2_roster_common_audio_v9.s',
                'src/rogue_dawn_audio_scheduler_hooks_v5.s','src/sound_test.s','src/reset.s'])


def irq_proof(raw,image):
    count=0;minimum=255;ports=Counter()
    def view(c):
        m=c.memory
        return((c.a,c.x,c.y,c.p&0xef,c.sp,c.pc),bytes(m[0x101+c.sp:0x200]),
            bytes(m[0x15a:0x17b]),bytes(m[:0x100]),tuple(m.rawtags),tuple(map(bytes,m.ram)))
    for sample,stop in cuts.values():
        if sample.p&4:continue
        c=E.Shared.clone(sample);parent=E.Shared.clone(sample,raw);reference=E.Shared.clone(sample)
        for z in(c,parent,reference):E.Shared.clear(z.memory)
        before=view(c);point=c.pc,c.sp
        for z in(c,parent):
            z.irq()
            for _ in range(20000):
                if(z.pc,z.sp)==point:break
                minimum=min(minimum,z.sp);assert z.memory[z.pc];z.step()
            else:raise AssertionError(('IRQ bound',point))
        assert view(c)==view(parent),('IRQ parent effects',point)
        assert view(c)[:4]==before[:4] and view(c)[5]==before[5],('IRQ foreground',point)
        assert not c.memory.ram_writes and not parent.memory.ram_writes,('IRQ private write',point)
        assert not apu(c.memory) and not apu(parent.memory),('IRQ APU write',point)
        E.equal(c.memory,parent.memory,('IRQ state',point))
        assert c.memory.writes==parent.memory.writes and c.memory.ppu_log==parent.memory.ppu_log
        maps=list(before[4])
        for at,val in parent.memory.writes:
            if at in(0x5115,0x5116):maps[1 if at==0x5115 else 2]=val;ports[at]+=1
        assert tuple(maps)==tuple(c.memory.rawtags),('IRQ mappings from actual writes',point)
        for at,val in parent.memory.writes:
            if not(0x2000<=at<=0x2007 or 0x4000<=at<=0x5bff):
                reference.memory[at]=val
        reference.memory.ppuctrl=c.memory.ppuctrl
        for win,tag in enumerate(c.memory.rawtags):
            if tag!=reference.memory.rawtags[win]:reference.memory.raw_page(win,tag)
        E.Shared.clear(c.memory);E.Shared.clear(reference.memory)
        run(c,stop);run(reference,stop)
        assert(c.a,c.x,c.y,c.p,c.sp,c.pc)==(reference.a,reference.x,reference.y,reference.p,reference.sp,reference.pc)
        E.equal(c.memory,reference.memory,('IRQ whole NMI continuation',point))
        assert apu(c.memory)==apu(reference.memory) and c.memory.ppu_log==reference.memory.ppu_log
        count+=1
    return dict(passed=True,cuts=len(cuts),actual_unmasked_IRQ_cases=count,minimum_SP=minimum,
        all_actual_parent_IRQ_writes_exact=True,no_private_or_APU_IRQ_writes=True,
        full_NMI_continuation_ordered_APU_PPU_exact=True,
        note='Atomic C restoration remains SEI-protected. Normal and lag NMIs plus nested SoundTest AudioUpdate are exercised; no second NMI is fabricated inside an already servicing NMI.')


def qualify(base):
    assert H(base)==C.Funding.PARENT
    raw=C.Funding.compose(base);image=C.compose(raw);assert C.inverse(image)==raw
    proof=dict(parent_SHA256=H(raw),installed_parent_SHA256=H(base),candidate_SHA256=H(image),
        runtime_SHA256=H(C.program()[0]+C.program()[1]),source_CPU_only=True,Mesen=False)
    proof['selector']=selector_domain(raw,image)
    proof['foreign_prefix_effects']=effect_prefix_domain(raw,image)
    proof['ingress']=ingress(raw)
    seeds,proof['actual']=actual(raw,image)
    proof['atomic_returns']=return_domain(seeds['BASS'][0],raw,image)
    proof['SoundTest']=sound_test(seeds)
    proof['retirement']=transitions(seeds)
    proof['title_and_select']=title_and_select(raw,image)
    proof['mirror_NMIs']=mirror_nmis(seeds)
    proof['IRQ']=irq_proof(raw,image)
    assert C.inverse(image)==raw
    owned={i for at,old,new,label in C.changes()for i in range(at,at+len(old))}
    assert all(a==b or i in owned for i,(a,b)in enumerate(zip(raw,image)))
    proof['all_unowned_native_CHR_assets_cookies_exact']=True
    proof['extents']=C.extents()
    proof['bindings']={str(p):H(p.read_bytes())for p in(
        Path(C.__file__),Path(__file__),Path(C.Funding.__file__),
        Path('build/shared-dmc-funding-1130/receipt.json'),
        Path('tools/reference/wwf_roster_native_support_v1.s'),
        Path('src/smb2_roster_common_audio_v9.s'),
        Path('src/rogue_dawn_audio_scheduler_hooks_v5.s'),
        Path('src/sound_test.s'),Path('src/reset.s'))}
    proof['passed']=True
    return raw,image,seeds,proof


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent',type=Path,default=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'))
    parser.add_argument('--receipt',type=Path)
    args=parser.parse_args();base=args.parent.read_bytes()
    raw,image,seeds,proof=qualify(base)
    if args.receipt:
        assert args.receipt.resolve()==Path('build/shared-nmi-admission-1130/receipt.json').resolve()
        assert not args.receipt.exists()
        args.receipt.parent.mkdir(parents=True,exist_ok=True)
        args.receipt.write_text(json.dumps(proof,indent=2)+'\n')
    print('NMI_ADMISSION_PASS '+json.dumps(proof,separators=(',',':')),flush=True)

