"""Independent, bounded review of the real joint composer; no ROM or Mesen.

Hardware status is an explicit source-model input here. This does not model
DMC DMA, DAC phase, or grant native interrupt/timing acceptance.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_kirby_smb3_host_1211 as C
import check_shared_chip_host_1211 as Chip

T=Chip.T
ROOT=C.ROOT
OUT=ROOT/'build/kirby-joint-host-review-1211/receipt.json'
COMPOSER_LOADED_SHA=C.H(Path(C.__file__).read_bytes())


class CPU(Chip.CPU):
    watch=None
    def step(self):
        if type(self).watch:type(self).watch(self)
        return super().step()


@contextmanager
def context():
    with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
         patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
        yield


def call(m,pc,tag=None,a=0xad,x=23,y=61,p=0x31,sp=224,bound=300000):
    if tag is not None:m.raw_page((pc-0x8000)//8192,tag)
    c=CPU(memory=m,pc=pc)
    c.a,c.x,c.y,c.p,c.sp=a,x,y,p,sp;c.stPushWord(0x5aff)
    T.execute(c,(0x5b00,sp),bound=bound)
    return c


def rebind(m,image):
    z=T.N.fork(m);z.bundle=dict(z.bundle,raw=image)
    for win,tag in enumerate(tuple(z.rawtags)):
        if tag&128:z.raw_page(win,tag)
    T.clear(z)
    return z


def hardware(m):return [(a,v)for a,v in m.joint_io_writes if a not in (0x5115,0x5116,0x5117)]


def static(raw,image):
    p=C.program();s=p['symbols'];e=raw[C.off(127,0xe000):C.off(127,0xe000)+8192]
    clones=[]
    for bank in C.E_BANKS:
        z=image[C.off(bank,0xe000):C.off(bank,0xe000)+8192]
        declared=[(0xf140,0xf941),(0xfd80,0xfd80+len(p['e']['images']['JBRIDGE'])),
                  (0xed0a,0xed0a+len(p['ed']['images']['JED'])),(0xf062,0xf063),(0xf069,0xf06c)]
        if bank==109:declared.append((0xf980,0xfd61))
        assert all(a==b or any(lo<=0xe000+i<hi for lo,hi in declared)for i,(a,b)in enumerate(zip(e,z)))
        assert e[0x1ffa:]==z[0x1ffa:]
        clones.append(dict(bank=bank,SHA256=C.H(z),vectors=z[0x1ffa:].hex(),changed_bytes=sum(a!=b for a,b in zip(e,z))))
    # The legacy status copy calls the actual existing completion gate, never
    # the hooked ED0A entry. Its non-completion path is byte-identical.
    expected=raw[C.off(127,0xed0a):C.off(127,0xed0a)+29]
    pc=s['JLegacyStatus'];got=image[C.off(102,pc):C.off(102,pc)+len(expected)]
    assert got==expected,('Literal relocated old status',got.hex(),expected.hex())
    assert image[:16]==raw[:16] and image[1048592:]==raw[1048592:]
    for bank in (100,101,115,119,120,125,127):
        at=C.off(bank,0xa000);assert raw[at:at+8192]==image[at:at+8192]
    assert C.inverse(image)==raw
    for row in (*p['sample_layout']['SMB3'].values(),p['sample_layout']['Kirby']):
        at=C.off(row['bank'],row['CPU']);assert image[at:at+row['bytes']]==row['data']
    return dict(passed=True,E127_SHA256=C.H(e),E_clones=clones,legacy_status_literal_SHA256=C.H(got),
        ED0A_recursion_excluded=True,header_CHR_Chip_legacy_E_literal=True,
        inverse_exact=True,every_declared_sample_payload_literal=True,
        JCallBridge=s['JCallBridge'],JCoreReturn=s['JCoreReturn'],symbols=s)


def status_controls(raw,image,seed):
    s=C.program()['symbols'];cases=0;flags=set();busy=Counter()
    models=[rebind(seed,raw),rebind(seed,image)]
    # Exact legacy body vs actual clone ED0A transport. Domain excludes active
    # typed F2/F3: those have a deliberately different owner/status protocol.
    for status in range(256):
        flags.add(status)
        for physical in (0,16):
            for owner,selected,secondary in ((0xff,6,6),(0xf0,18,18),(0xf1,14,14),(0xf2,6,6),(0xf3,13,17)):
                ends=[]
                for side,m in enumerate(models):
                    T.N.put(m,OperMode=1,SelectedCharacter=selected,RgAudioCharacter=secondary,
                            XgAudioCharacter=owner,GuestNativeEnable=31,GuestCombinedEnable=31)
                    m[0x7c0b]=0 # old no-DMC branch: physical read is not taken
                    m[0x4015]=physical;m[0x0145]=0x9d;m[0x5115]=0x9d
                    T.clear(m)
                    ends.append(call(m,0xed0a,0xff if side==0 else 0xed,a=(status*13)&255,x=37,y=91,p=status))
                a,z=ends
                assert (a.a,a.x,a.y,a.p&0xcf,a.sp,a.pc)==(z.a,z.x,z.y,z.p&0xcf,z.sp,z.pc),('legacy status ABI',status,owner)
                assert T.peek(models[0],0,0x17b)==T.peek(models[1],0,0x17b),('legacy status low RAM',status,owner)
                assert T.peek(models[0],0x200,0x8000)==T.peek(models[1],0x200,0x8000),('legacy status RAM',status,owner,
                    [(hex(i),models[0][i],models[1][i])for i in range(0x200,0x8000)if models[0][i]!=models[1][i]][:12])
                assert hardware(models[0])==hardware(models[1]),('legacy status hardware',status,owner)
                assert models[1].rawtags[1]==0x9d
                cases+=1
    old_DMC=0
    for status in range(256):
        for active,selected in((1,9),(2,4),(3,5)):
            for physical in(0,16):
                ends=[]
                for side,m in enumerate(models):
                    T.N.put(m,OperMode=1,SelectedCharacter=selected,RgAudioCharacter=selected,
                            XgAudioCharacter=selected,GuestNativeEnable=31,GuestCombinedEnable=31)
                    # Clone acquisition first retires old DMC owner/priority.
                    # This stronger primitive control restores a nonzero old
                    # status byte, while retaining its required zero priority.
                    m[0x7c0b]=active;m[0x715d]=0;m[0x4015]=physical;m[0x0145]=0x9d;m[0x5115]=0x9d;T.clear(m)
                    ends.append(call(m,0xed0a,0xff if side==0 else 0xed,a=(status*13)&255,x=37,y=91,p=status))
                a,z=ends
                assert(a.a,a.x,a.y,a.p&0xcf,a.sp,a.pc)==(z.a,z.x,z.y,z.p&0xcf,z.sp,z.pc),('Legacy active/completed DMC ABI',active,status,physical)
                assert T.peek(models[0],0,0x17b)==T.peek(models[1],0,0x17b)
                assert T.peek(models[0],0x200,0x8000)==T.peek(models[1],0x200,0x8000)
                assert hardware(models[0])==hardware(models[1])
                old_DMC+=1;cases+=1
    # Owned polling uses the real source-model 4015 byte, never a latched
    # enable byte. XgAudioStatus bit7 is clear: no deferred music call here.
    m=rebind(seed,image)
    for owner,selected,secondary in ((0xf2,13,13),(0xf3,17,17),(0xf3,27,27)):
        for status in range(256):
            for physical in (0,16):
                for request in (0,15,16,31):
                    T.N.put(m,OperMode=1,SelectedCharacter=selected,RgAudioCharacter=secondary,
                        XgAudioCharacter=owner,XgAudioStatus=0,FmAlts=0,GuestNativeEnable=request,GuestCombinedEnable=request)
                    m[0x4015]=physical;m[0x0145]=0x9d;T.clear(m)
                    c=call(m,0xed0a,0xed,a=request,x=37,y=91,p=status)
                    expected=request if request&physical&16 else request&15
                    assert (c.a,c.x,c.y,c.p&0x4d)==(expected,37,91,(status&0x4d)),('owned status ABI',owner,status,physical,request,c.a,c.p)
                    assert bool(c.p&2)==(expected==0) and bool(c.p&128)==bool(expected&128)
                    assert not any(a in (0x4011,0x4015,0x5117)for a,v in m.joint_io_writes)
                    if request&16 and not physical:
                        assert T.N.get(m,'GuestNativeEnable')==request&15 and T.N.get(m,'GuestCombinedEnable')==request&15
                    busy[bool(expected&16)]+=1;cases+=1
    return dict(passed=True,cases=cases,all256P=True,physical_flags='CZIDVN; virtual B/U excluded',
                legacy_no_DMC_body_exact=True,owned_poll_busy_counts=dict(busy),
                legacy_active_and_completed_DMC_cases=old_DMC,legacy_clone_priority_zero_precondition=True,
                hardware_status_input_classes=[0,16],no_physical_DMA_or_DAC_phase_claim=True)


def lifecycle(image):
    s=C.program()['symbols'];rows=[];visits=Counter();borrow=[]
    def watch(c):
        m=c.memory;tag,pc=T.point(c)
        if borrow and (pc,c.sp)==borrow[-1]['stop']:
            row=borrow.pop()
            assert T.peek(m,0xde,0xec)==row['ZP'],('All14 borrowed ZP restored',row['stop'])
            assert m.rawtags[2]==row['C'] and T.N.get(m,'CurrentBankC')==row['C'],'Exact bridge physical/logical C restored'
            visits['borrow_return']+=1
        if pc==s['JCallBridge'] and tag in (0xed,0xee):
            assert m.rawtags[2]==T.N.get(m,'CurrentBankC'),('Bridge physical C at entry',m.rawtags,T.N.get(m,'CurrentBankC'))
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            borrow.append(dict(stop=((ret+1)&65535,c.sp+2),ZP=T.peek(m,0xde,0xec),C=m.rawtags[2]));visits['bridge']+=1
        if pc==s['JCoreReturn'] and tag in (0xed,0xee):visits['core_return']+=1
        if tag==0xe6 and pc in(s['JInitTrack'],s['JUniversal'],s['JStatus']):visits[pc]+=1
    CPU.watch=watch
    try:
        m=T.Q.P.start(image,'KIRBY')
        for selected,variant,fm in ((13,0,0),(13,1,0),(17,0,0),(27,0,0)):
            T.N.put(m,SelectedCharacter=selected,KbVariant=variant,FmAlts=fm,OperMode=1,GamePauseStatus=0,
                AreaMusicQueue=1,EventMusicQueue=0)
            T.normal_nmi(m)
            for _ in range(4):T.normal_nmi(m)
            assert T.N.get(m,'XgAudioCharacter')==(0xf2 if selected==13 else 0xf3)
            assert T.N.get(m,'RgAudioCharacter')==selected
            assert m.rawtags[3] in (0xed,0xee)
            before=T.peek(m,0x7322,0x7330)+T.peek(m,0x7400,0x7800)
            T.N.put(m,GamePauseStatus=1);T.clear(m);T.normal_nmi(m)
            assert not any(a==0x4011 for a,v in m.joint_io_writes),'Paused typed DAC is held'
            for _ in range(2):T.normal_nmi(m)
            assert T.peek(m,0x7322,0x7330)+T.peek(m,0x7400,0x7800)==before,'Paused driver/history is frozen'
            T.N.put(m,GamePauseStatus=0);T.clear(m);T.normal_nmi(m)
            assert not any(a==0x4011 for a,v in m.joint_io_writes),'Resume retains existing DAC'
            rows.append(dict(selected=selected,variant=variant,owner=T.N.get(m,'XgAudioCharacter'),E=m.rawtags[3]))
        assert not borrow and visits['bridge']==visits['borrow_return']
        return m,dict(passed=True,phases=rows,visits=dict(visits),bridge_C_shadow_equal_on_observed_entries=True,
                      all14_borrowed_ZP_exact_after_each_call=True,pause_frozen_and_DAC_preserved=True)
    finally:CPU.watch=None


def soundtest(raw,image,seed):
    rows=[]
    for selected in (13,17):
        pair=[rebind(seed,raw),rebind(seed,image)]
        for m in pair:
            # Genuine SoundTestInput A press resolves common-only heroes to
            # actual PIT6; the hero index comes from the compiled UI table.
            heroes=T.W.address(m.bundle,'SoundTestHeroIds');loc=T.W.location(m.bundle,'SoundTestHeroIds')
            data=image[loc:loc+37];index=next(i for i,v in enumerate(data)if v==selected)
            T.N.put(m,CrossoverMenuState=8,SoundTestHero=index,SoundTestKind=1,SoundTestIndex=0,
                CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0,SelectedCharacter=0,OperMode=0)
            T.N.invoke(m,'SoundTestInput')
            assert m[C.symbols()['SoundTestReserved']]==6
            assert T.N.get(m,'SoundTestPlaying')==1
            for _ in range(4):T.normal_nmi(m)
            assert T.N.get(m,'SelectedCharacter')==0 and T.N.get(m,'OperMode')==0
            assert T.N.get(m,'XgAudioCharacter')==6
        # New transport must not start a target engine from the SFX UI.
        a,z=pair
        assert T.peek(a,0,0x17b)==T.peek(z,0,0x17b)
        assert T.peek(a,0x200,0x7400)==T.peek(z,0x200,0x7400),('SFX browser RAM',selected,
            [(hex(i),a[i],z[i])for i in range(0x200,0x7400)if a[i]!=z[i]][:12])
        assert hardware(a)==hardware(z)
        rows.append(dict(hero=selected,actual_SFX_family=6,paired_ticks=4))
    music=[];s=C.program()['symbols']
    for index,selected in ((21,13),(22,13),(27,17),(28,17)):
        m=rebind(seed,image);calls=Counter()
        def watch(c):
            tag,pc=T.point(c)
            if tag==0xe6 and pc==s['JInitTrack']:calls['init']+=1
            if tag in (0xed,0xee)and pc==s['JCallBridge']:calls['original_calls']+=1
        CPU.watch=watch
        try:
            T.N.put(m,CrossoverMenuState=8,SoundTestHero=index,SoundTestKind=0,SoundTestIndex=0,
                CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0,SelectedCharacter=0,OperMode=0)
            T.N.invoke(m,'SoundTestInput')
            assert m[C.symbols()['SoundTestReserved']]==selected
            for _ in range(8):T.normal_nmi(m)
            assert calls['init']==1 and calls['original_calls']>=7,('Genuine music browser lifetime',index,dict(calls))
            assert T.N.get(m,'SelectedCharacter')==0 and T.N.get(m,'OperMode')==0
            assert T.N.get(m,'XgAudioCharacter')==(0xf2 if selected==13 else 0xf3)
            before=calls['original_calls']
            if index in(21,27):
                # Select then A before another NMI leaves the old E clone
                # live through the real browser reset and common-SFX cue.
                T.N.put(m,CrossoverMenuPressed=32);T.N.invoke(m,'SoundTestInput')
                T.N.put(m,CrossoverMenuPressed=128);T.N.invoke(m,'SoundTestInput')
                assert m[C.symbols()['SoundTestReserved']]==6
                for _ in range(4):T.normal_nmi(m)
                assert T.N.get(m,'XgAudioCharacter')==6
                phase='live_music_to_common_SFX'
            else:
                T.N.put(m,CrossoverMenuPressed=16);T.N.invoke(m,'SoundTestInput');T.normal_nmi(m)
                phase='live_music_to_Stop'
            assert m.rawtags[3]==0xff and calls['original_calls']==before,'Stopped/SFX Music Test releases clone before next callback'
            music.append(dict(index=index,selected=selected,counts=dict(calls),phase=phase,released=True))
        finally:CPU.watch=None
    return dict(passed=True,rows=rows,music=music,genuine_SoundTestInput_A_resolution=True,
                current_browser_count=37,SMB3_Bowser_browser_entry_exists=False,
                outer_normal_NMI_then_temporary_inner_audio_context=True)


def revoke(image,seed):
    s=C.program()['symbols'];m=rebind(seed,image);rows=Counter();count=0
    # Actual universal body up to its existing F063 tail. Stop before the
    # remaining original AudioUpdate pipeline; no fabricated near-call return.
    for owner,source in ((0xf2,13),(0xf3,17),(0xf3,27)):
        for selected in (0,3,4,5,6,9,13,14,17,18,25,27,41,43):
            for mode in (0,1):
                for tag in (owner,0xff):
                    for fm in (0,8):
                        for status in (0,0x41,0x80,0xff):
                            T.N.put(m,SelectedCharacter=selected,OperMode=mode,RgAudioCharacter=source,
                                XgAudioCharacter=tag,FmAlts=fm,GuestNativeEnable=31,GuestCombinedEnable=31,
                                XgAudioStatus=128,XgAudioEvent=3,RgAudioRequest=12,CrossoverMenuState=0,
                                SoundTestPlaying=0,SoundTestKind=1)
                            m[0x5117]=0xed;m[0x5115]=0xe6;T.clear(m)
                            c=CPU(memory=m,pc=s['JUniversal']);c.a,c.x,c.y,c.p,c.sp=0x17,37,91,status,224
                            T.execute(c,(0xf063,224),bound=1000)
                            expected=mode==1 and selected==source and tag==owner and not(selected==27 and fm&8)
                            assert (c.a,c.x,c.y,c.p&0xcf,c.sp)==(0xe0,37,91,(status&0x4d)|128,224),('Universal ABI',source,selected,mode,tag,status,c.p)
                            if expected:
                                assert m.rawtags[3]==0xed and T.N.get(m,'XgAudioCharacter')==owner
                                assert not any(a in (0x4011,0x4015,0x5117)for a,v in m.joint_io_writes)
                            else:
                                assert m.rawtags[3]==0xff and T.N.get(m,'XgAudioCharacter')==255 and T.N.get(m,'RgAudioCharacter')==255
                                assert T.N.get(m,'GuestNativeEnable')==15 and T.N.get(m,'GuestCombinedEnable')==15
                                assert [(a,v)for a,v in m.joint_io_writes if a in(0x4011,0x4015,0x5117)]==[(0x4015,15),(0x4011,0),(0x5117,255)]
                            rows['kept'if expected else'released']+=1;count+=1
    return dict(passed=True,cases=count,domains=dict(rows),actual_universal_body=True,
                stale_FF_view_released=True,physical_flags='CZIDVN; virtual B/U excluded')


def clone_cpu(c):
    z=CPU(memory=T.N.fork(c.memory),pc=c.pc)
    z.a,z.x,z.y,z.p,z.sp=c.a,c.x,c.y,c.p,c.sp;z.processorCycles=c.processorCycles
    return z


def callbacks(image,seed):
    p=C.program();s=p['symbols'];m=rebind(seed,image);count=0
    cases=[(13,a,(a+0xf6)&255)for a in (0xf0,0xf3,0xfa,0xfd)]
    old=(0x80,0xa6,0xaa,0x82,0xb8,0x60,0x6d);tokens=(0,1,2,4,5,7,9)
    cases += [(hero,a,p['sample_layout']['SMB3'][token]['hardware4012'])for hero in(17,27)for a,token in zip(old,tokens)]
    for status in range(256):
        for selected,original,expected in cases:
            T.N.put(m,SelectedCharacter=selected,FmAlts=0);T.clear(m)
            c=call(m,s['JWrite12'],0xec,a=original,x=37,y=91,p=status)
            assert(c.a,c.x,c.y,c.p&0xcf)==(original,37,91,status&0xcf)
            assert [(a,v)for a,v in m.joint_io_writes]==[(0x4012,expected)]
            count+=1
        for token,row in p['sample_layout']['SMB3'].items():
            T.clear(m);c=call(m,s['JSelectSample'],0xec,a=token,x=37,y=91,p=status)
            assert(c.a,c.x,c.y,c.p&0xcf)==(token,37,91,status&0xcf)
            assert [(a,v)for a,v in m.joint_io_writes]==[(0x5117,row['bank']|128)]
            assert m.rawtags[3]==row['bank']|128
            count+=1
    for bank in C.E_BANKS:
        bridge=p['e']['images']['JBRIDGE'];at=C.off(bank,0xfd80)
        assert image[at:at+len(bridge)]==bridge
    return dict(passed=True,cases=count,all256P=True,physical_flags='CZIDVN',
        all_registered_Kirby_and_SMB3_address_translations=True,ten_SMB3_sample_tokens=True,
        every_callback_AXYP_exact=True,E_bridge_instruction_bytes_identical=True,
        sample_DMA_phase_and_fetch_timing_excluded=True)


def reader_cache():
    p=C.program();s=p['symbols'];raw,_=C.Kirby.V1.source();payload=raw[128:]
    class Bus(list):
        def __init__(self):
            super().__init__([0]*65536);self.bank=0;self.expected_bank=0;self.effective=0;self.value=0;self.stores=[];self.reads=[]
            for name,code in p['c']['images'].items():
                at=next(row['pc']for row in p['c']['instructions']if row['segment']==name)
                list.__setitem__(self,slice(at,at+len(code)),code)
        def __getitem__(self,key):
            if isinstance(key,int)and 0xa000<=key<0xc000:
                assert self.bank==self.expected_bank,('Cache selects correct physical A before data read',self.bank,self.expected_bank,hex(key))
                self.reads.append(key)
                return self.value if key==self.effective else payload[self.bank*8192+(key&8191)]
            return list.__getitem__(self,key)
        def __setitem__(self,key,value):
            assert isinstance(key,int)and(key in(0x7408,0x5115)or 0x100<=key<0x200),('Cache helper unowned store',hex(key))
            self.stores.append((key,value&255))
            if key==0x5115:
                self.bank=(value&127)-104;assert 0<=self.bank<4
            return list.__setitem__(self,key,value&255)
    m=Bus();c=C.Kirby.NesMPU(memory=m);cases=0;hist=Counter();rows=[]
    def seed(entry,flags,cache,value,effective,expected_bank):
        c.pc,c.sp,c.a,c.x,c.y,c.p=entry,224,(flags*17)&255,9,1,flags
        c.processorCycles=0;m.bank={0:0,2:1,4:2,6:3,255:3}[cache];m.expected_bank=expected_bank
        m.effective,m.value=effective,value;m.stores=[];m.reads=[]
        list.__setitem__(m,0x7408,cache);list.__setitem__(m,0x145,0xa7)
    def finish(flags,value,expected_SP,expected_stores):
        expected=(flags&0x4d)|(value&0x80)|(2 if value==0 else 0)
        assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(value,9,1,expected,expected_SP),('Exact original LDA AXYP/SP',flags,value,c.a,c.p,c.sp)
        assert [(a,v)for a,v in m.stores if not 0x100<=a<0x200]==expected_stores
        assert m.reads==[m.effective]and m[0x145]==0xa7
    source=C.Kirby.program()['source_heads']
    lda=p['c']['branch_relaxation']['removed_dead_input_A_saves_for_original_LDA']
    for name in lda:
        original=int(name[2:],16);row=source[original];assert row['op']=='LDA'
        effective=row['operand']+0x2000+(9 if row['mode']=='abx'else 1 if row['mode']=='aby'else 0)
        for flags in range(256):
            for cache in(0,2,4,6,255):
                for value in(0,1,127,128,255):
                    seed(s[name],flags,cache,value,effective,0)
                    T.execute(c,(s[f'K{original+row["n"]:04X}'],224),bound=100)
                    finish(flags,value,224,[]if cache==0 else[(0x7408,0),(0x5115,0xe8)])
                    assert m[0x7408]==0;cases+=1;hist['fixed_hit'if cache==0 else'fixed_miss']+=1
        rows.append(dict(source_PC=original,original_op='LDA',mode=row['mode'],actual_inline_entry=s[name]))
    for maps in(2,4,6):
        for flags in range(256):
            for cache in(0,2,4,6,255):
                for value in(0,1,127,128,255):
                    # Include a real low-byte carry in the typed A/B data read.
                    ptr=C.Kirby.V1.ZP[0x18];seed(s['KRead18'],flags,cache,value,0xb000,maps//2)
                    list.__setitem__(m,ptr,255);list.__setitem__(m,ptr+1,0xaf);list.__setitem__(m,0x7402,maps)
                    c.stPushWord(0x5aff);T.execute(c,(0x5b00,224),bound=100)
                    finish(flags,value,224,[]if cache==maps else[(0x7408,maps),(0x5115,0xe8+maps//2)])
                    assert m[0x7408]==maps and m[ptr]==255 and m[ptr+1]==0xaf and m[0x7402]==maps
                    cases+=1;hist['Read18_hit'if cache==maps else'Read18_miss']+=1
    return dict(passed=True,cases=cases,all256P=True,physical_flags='CZIDVN; only virtual B/U excluded',
        result_values=[0,1,127,128,255],all_five_legal_cache_classes=[0,2,4,6,255],Read18_paired_source_pages=[2,4,6],
        histogram=dict(hist),fixed_LDA_helpers=rows,actual_constructed_instructions=True,
        A_X_Y_C_Z_I_D_V_N_SP_exact=True,only_declared_cache_mapper_and_dead_stack_stores=True,
        typed_ROM_read_requires_correct_physical_A=True,Read18_low_byte_carry=True,
        scope='Primitive data substitution at one typed ROM read; final LDA supplies NZ, cache hit path preserves CVID, miss saves/restores CVID. No DMC/IRQ timing model.')


def publication_cuts(image):
    captures={};rows=[]
    def watch(c):
        m=c.memory;shadow=T.N.get(m,'CurrentBankC')
        if shadow==m.rawtags[2]:return
        op=m[c.pc];target=m[c.pc+1]|m[c.pc+2]<<8
        # Observed live Main shadow→hardware windows. No unrelated mismatch
        # is silently accepted as a pending publication.
        direct=op in(0x8d,0x8e,0x8c)and target==0x5116
        repeated_immediate=op==0xa9 and m[c.pc+1]==shadow and T.peek(m,c.pc+2,c.pc+5)==bytes.fromhex('8d1651')
        assert direct or repeated_immediate,('Unpaired C publication window',T.point(c),shadow,m.rawtags)
        value={0x8d:c.a,0x8e:c.x,0x8c:c.y}.get(op,m[c.pc+1])
        assert value==shadow and not 0xc000<=c.pc<0xe000,('Safe pending mapper store fetch',T.point(c),value,shadow)
        key=(*T.point(c),m.rawtags[2],shadow)
        if key not in captures:captures[key]=clone_cpu(c)
    for name in ('KIRBY','META KNIGHT','SMB3 MARIO','SMB3 BOWSER'):
        m=T.Q.P.start(image,name)
        for pad in (0,1,0,128):
            m.controller_pad=pad;T.normal_nmi(m);c,stop=T.B.cpu_main(m)
            CPU.watch=watch
            try:T.execute(c,stop,bound=600000)
            finally:CPU.watch=None
    assert captures,'Actual Main must exercise C map publication'
    for key,snapshot in captures.items():
        for lag in (0,255):
            pair=[clone_cpu(snapshot),clone_cpu(snapshot)]
            for c in pair:T.N.put(c.memory,NmiDisable=lag);T.clear(c.memory)
            # Left: NMI in the shadow/publication gap; right: same NMI after
            # the pending mapper instruction. After NMI, left repeats store.
            right=pair[1];steps=2 if right.memory[right.pc]==0xa9 else 1
            for _ in range(steps):right.step()
            rightstop=(right.pc,right.sp)
            for c in pair:
                m=c.memory;before=(c.a,c.x,c.y,c.p&0xcf,c.sp,c.pc);smc=T.peek(m,0x15a,0x17b)
                zp=T.peek(m,0xde,0xec);stop=(c.pc,c.sp);c.nmi();T.execute(c,stop,bound=400000)
                assert (c.a,c.x,c.y,c.p&0xcf,c.sp,c.pc)==before
                assert T.peek(m,0x15a,0x17b)==smc and T.peek(m,0xde,0xec)==zp
                assert m.rawtags[2]==T.N.get(m,'CurrentBankC')
            for _ in range(steps):pair[0].step()
            assert(pair[0].pc,pair[0].sp)==rightstop
            a,z=pair;sp=a.sp
            assert T.regs(a)==T.regs(z)
            assert T.peek(a.memory,0,0x17b)==T.peek(z.memory,0,0x17b)
            assert T.peek(a.memory,0x200,0x8000)==T.peek(z.memory,0x200,0x8000)
            assert T.peek(a.memory,0x101+sp,0x200)==T.peek(z.memory,0x101+sp,0x200)
            assert a.memory.rawtags==z.memory.rawtags
            assert hardware(a.memory)==hardware(z.memory)
            # Continue through the next real public RTS, including any C-bank
            # caller fetches. Equality above makes later source execution
            # deterministic; compare an additional64 actual instructions.
            for _ in range(64):a.step();z.step()
            assert T.regs(a)==T.regs(z)
            assert T.peek(a.memory,0,0x17b)==T.peek(z.memory,0,0x17b)
            assert T.peek(a.memory,0x200,0x8000)==T.peek(z.memory,0x200,0x8000)
            assert hardware(a.memory)==hardware(z.memory)
            rows.append(dict(point=list(key),lag=bool(lag),resumed_instructions=64))
    return dict(passed=True,actual_Main_frames=16,unique_pending_stores=len(captures),cases=rows,
        inherited_NMI_shadow_publication_contract=True,all33_SMC_and_borrowed14ZP_exact=True,
        registers_live_stack_RAM_APU_and_mapper_state_exact=True,
        scope='Observed legal Main stores, normal and lag NMI. Original nonnested AudioUpdate admission retained; no arbitrary second NMI inside running audio.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=OUT)
    ap.add_argument('--stage',choices=('static','status','lifecycle','soundtest','revoke','publication','callbacks','cache','all'),default='all');args=ap.parse_args()
    raw=C.parent();image=C.compose(raw)
    old=json.loads(args.output.read_bytes())if args.output.exists()else{}
    retained=old.get('retained_failures',[])
    if 'failure'in old:retained.append(dict(failure=old['failure'],candidate_SHA256=old.get('candidate_SHA256'),bindings=old.get('bindings')))
    bindings={Path(p).resolve().relative_to(ROOT).as_posix():C.H(Path(p).read_bytes())for p in
            (__file__,C.__file__,C.Relax.__file__,Chip.__file__,T.__file__,C.Kirby.__file__,C.Kirby.V3.__file__,
             C.Kirby.V2.__file__,C.Kirby.V1.__file__,C.Smb3.__file__)}
    bindings[Path(C.__file__).resolve().relative_to(ROOT).as_posix()]=COMPOSER_LOADED_SHA
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,parent_SHA256=C.H(raw),candidate_SHA256=C.H(image),
        retained_failures=retained,stages={},bindings=bindings,
        review_harness_corrections=['Scheduler call is F069 (F06C is its following JMP).',
            'Legacy status fixture hardware A must start9D, matching its caller.',
            'B/U are virtual flags; exact physical flag maskCF includes CZIDVN.',
            'Current Music Test has37 heroes and no raw27 Bowser entry.',
            'Immediate BankPRGC repeats LDA between shadow and5116 store; both heads are legal cuts.'],
        excluded=['Physical DMC DMA/DAC phase, NMI/IRQ timing and native hardware remain root-owned gates.',
            'No arbitrary second NMI/reentrant AudioUpdate admission; inherited nonnested contract applies.'])
    args.output.parent.mkdir(parents=True,exist_ok=True)
    def save():
        args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        q['stages']['static']=static(raw,image);save();print('JOINT_STATIC_PASS',flush=True)
        if args.stage in('cache','all'):
            q['stages']['cache']=reader_cache();save();print('JOINT_CACHE_PASS '+json.dumps({k:q['stages']['cache'][k]for k in('cases','histogram')}),flush=True)
        if args.stage!='static':
            with context():
                seed=T.Q.P.start(raw,'MARIO')
                if args.stage in('status','all'):
                    q['stages']['status']=status_controls(raw,image,seed);save();print('JOINT_STATUS_PASS',flush=True)
                if args.stage in('lifecycle','all'):
                    _,q['stages']['lifecycle']=lifecycle(image);save();print('JOINT_LIFECYCLE_PASS',flush=True)
                if args.stage in('soundtest','all'):
                    q['stages']['soundtest']=soundtest(raw,image,seed);save();print('JOINT_SOUNDTEST_PASS',flush=True)
                if args.stage in('revoke','all'):
                    q['stages']['revoke']=revoke(image,seed);save();print('JOINT_REVOKE_PASS',flush=True)
                if args.stage in('publication','all'):
                    q['stages']['publication']=publication_cuts(image);save();print('JOINT_PUBLICATION_PASS',flush=True)
                if args.stage in('callbacks','all'):
                    q['stages']['callbacks']=callbacks(image,seed);save();print('JOINT_CALLBACKS_PASS',flush=True)
        for name,digest in bindings.items():assert C.H((ROOT/name).read_bytes())==digest,('Source changed during review',name)
        q['passed']=True
        q['source_review_complete']=set(q['stages'])=={'static','cache','status','lifecycle','soundtest','revoke','publication','callbacks'}
        q['writer_stopped']=q['source_review_complete']
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('JOINT_REVIEW_DONE '+C.H(args.output.read_bytes()),flush=True)


if __name__=='__main__':main()
