"""Actual bank99 CPU compatibility for compact Music Test data/readers.

All fixtures are in memory. Audio Reset and the external GuestAudioBegin
farcall are stubbed identically in paired Input tests; their players are not
changed by this component. Queue, Count, EffectPointer, Cue, variant handling,
navigation and the complete emitted VRAM packets execute actual instructions.
Relocated label arithmetic can change the raw return V flag. The actual
GameLoop/IdleLoop caller, normal NMI and following idle update separately prove
that flag and its BillNativeReturnP capture retire without a V branch or any
other persistent state difference. Raw entry-return AXYP is not claimed exact.
"""
from collections import Counter
from datetime import datetime,timezone
import json
from pathlib import Path
from py65.devices.mpu6502 import MPU
import component_compact_music_menu_1213 as C
import run_sound_menu_current_1130 as Native

OUT=C.ROOT/'build/compact-music-menu-1213/receipt.json'
SYMBOL_NAMES=('SoundTestEnter','SoundTestInput','SoundTestInput::Count','SoundTestRestoreVariant',
    'SoundTestQueue','SoundTestEffectPointer','SoundTestReset','SoundTestCue','SoundTestHero',
    'SoundTestKind','SoundTestIndex','SoundTestPlaying','SoundTestCommand','SoundTestReserved',
    'SoundTestVariantActive','SoundTestSavedVariantLo','SoundTestSavedVariantHi','SoundTestSavedVariantValue',
    'SoundTestCueKind','SoundTestCueValue','CrossoverMenuPressed','CrossoverMenuState','CrossoverOptionsFocus',
    'R0','R1','R2','R3','R4','R5','VRAM_Buffer1','VRAM_Buffer1_Offset')


class Bus(bytearray):
    def __init__(self,image):
        super().__init__(65536);self.written=set();self.external=Counter()
        bytearray.__setitem__(self,slice(0xa000,0xc000),image[C.off(99,0xa000):C.off(99,0xa000)+8192])
    def __setitem__(self,at,value):
        assert isinstance(at,int) and 0<=at<0x8000,('Unowned write',at,value)
        self.written.add(at);return super().__setitem__(at,value)


def put(m,s,**values):
    for name,value in values.items():m[s[name]]=value


def invoke(m,s,name,stub=False,pc=None,stop=None):
    m.written.clear();m.external.clear()
    m[0x1fe]=0xff;m[0x1ff]=0x7e
    cpu=MPU(memory=m,pc=pc if pc is not None else s[name]);cpu.sp=0xfd
    for _ in range(8000):
        if cpu.pc==(stop if stop is not None else 0x7f00):break
        if stub and cpu.pc in (s['SoundTestReset'],0x15a):
            m.external[cpu.pc]+=1;cpu.pc=cpu.stPopWord()+1
        else:
            assert 0xa000<=cpu.pc<0xc000,('Unexpected code mapping',name,hex(cpu.pc))
            assert m[cpu.pc]!=0,('BRK',name,hex(cpu.pc))
            cpu.step()
    else:raise AssertionError(('CPU bound',name,hex(cpu.pc)))
    assert stop is not None or cpu.sp==0xff
    return cpu


def packet(m,s):
    size=m[s['VRAM_Buffer1_Offset']];at=s['VRAM_Buffer1']
    assert size==78 and m[at+size]==0
    result={};cursor=0
    while cursor<size:
        address=m[at+cursor]<<8|m[at+cursor+1];n=m[at+cursor+2]
        result[address]=bytes(m[at+cursor+3:at+cursor+3+n]);cursor+=n+3
    assert cursor==size
    return bytes(m[at:at+size+1]),result


def fresh(image,s,row,kind,index,playing=0):
    m=Bus(image)
    put(m,s,SoundTestHero=row,SoundTestKind=kind,SoundTestIndex=index,SoundTestPlaying=playing,
        CrossoverMenuState=8,R5=0xa5,VRAM_Buffer1_Offset=0)
    return m


def equal_cpu(a,b,ca,cb,label_return=False):
    assert (ca.a,ca.x,ca.y,ca.sp)==(cb.a,cb.x,cb.y,cb.sp),('AXY_SP',
        (ca.a,ca.x,ca.y,ca.p,ca.sp),(cb.a,cb.x,cb.y,cb.p,cb.sp),
        a[0x73c9],a[0x73ca],a[0x73cb],a[0x7308])
    difference=ca.p^cb.p
    assert difference==0 or label_return and difference==0x40,('Raw_P',ca.p,cb.p)
    assert a.external==b.external
    # Extra shims may use dead stack slots. Every non-stack RAM/MMIO write
    # and every final non-stack value touched by either implementation agrees.
    for at in a.written|b.written:
        if not 0x100<=at<0x200:assert a[at]==b[at],('CPU observable RAM',hex(at),a[at],b[at])
    return difference


def label_and_pointer_proof(raw,image,rows,s):
    labels=effects=count_cases=0
    for row,model in enumerate(rows):
        for kind in (0,1):
            count=14 if kind==0 else len(model['common'])+len(model['native'])
            a,b=[fresh(code,s,row,kind,0) for code in (raw,image)]
            ca,cb=[invoke(m,s,'SoundTestInput::Count') for m in (a,b)]
            assert ca.x==cb.x==count;equal_cpu(a,b,ca,cb);count_cases+=1
            cues=model['common']+model['native']
            for index in range(count):
                if kind:
                    for code in (raw,image):
                        m=fresh(code,s,row,kind,index);cpu=invoke(m,s,'SoundTestEffectPointer')
                        pointer=m[3]|m[4]<<8
                        assert tuple(m[pointer:pointer+2])==cues[index][:2]
                    effects+=1
                for playing in (0,1):
                    packets=[]
                    for code in (raw,image):
                        m=fresh(code,s,row,kind,index,playing);invoke(m,s,'SoundTestQueue')
                        data,lines=packet(m,s);packets.append(data)
                        assert lines[0x2145]==model['name'] and m[s['R5']]==0xa5
                        expected=C.chunk(raw,0xa9fa+index*24,24) if not kind else cues[index][2]
                        assert lines[0x2224]==expected
                    assert packets[0]==packets[1],('Complete original label packet',row,kind,index,playing)
                    labels+=1
    return dict(passed=True,complete_original_VRAM_packet_pairs=labels,
        all_valid_SFX_pointer_pairs=effects,actual_Count_pairs=count_cases,
        all_hero_track_SFX_status_labels_and_R5_preserved=True)


def input_proof(raw,image,rows,s):
    moves=plays=stops=0;raw_V=Counter()
    def compare(a,b,ca,cb):
        if equal_cpu(a,b,ca,cb,label_return=True):
            assert (ca.a,ca.x,ca.y,ca.sp)==(0,78,8,255)
            assert {ca.p,cb.p}=={0x33,0x73}
            raw_V[ca.p,cb.p]+=1
    for row,model in enumerate(rows):
        pointer=model['variant_pointer']
        for kind in (0,1):
            cues=model['common']+model['native'];count=14 if kind==0 else len(cues)
            for index in range(count):
                for action in (1,2,4,8,32):
                    a,b=[fresh(code,s,row,kind,index) for code in (raw,image)]
                    for m in (a,b):m[s['CrossoverMenuPressed']]=action
                    ca,cb=[invoke(m,s,'SoundTestInput',True) for m in (a,b)]
                    compare(a,b,ca,cb);assert packet(a,s)[0]==packet(b,s)[0]
                    expected_row=(row+(1 if action==4 else -1))%len(rows) if action in (4,8) else row
                    expected_kind=kind^1 if action==32 else kind
                    expected_index=(index+(1 if action==1 else -1))%count if action in (1,2) else 0
                    assert (b[s['SoundTestHero']],b[s['SoundTestKind']],b[s['SoundTestIndex']])==(expected_row,expected_kind,expected_index)
                    moves+=1
                a,b=[fresh(code,s,row,kind,index) for code in (raw,image)]
                for m in (a,b):
                    if pointer:m[pointer]=0xa5
                    m[s['CrossoverMenuPressed']]=128
                ca,cb=[invoke(m,s,'SoundTestInput',True) for m in (a,b)]
                compare(a,b,ca,cb);assert packet(a,s)[0]==packet(b,s)[0]
                assert b[s['SoundTestPlaying']]==1 and b[s['SoundTestCommand']]==1
                if pointer:assert b[pointer]==model['variant_value'] and b[s['SoundTestSavedVariantValue']]==0xa5
                if kind:assert (b[s['SoundTestCueKind']],b[s['SoundTestCueValue']])==cues[index][:2]
                else:assert b[s['SoundTestCueValue']]==C.Legacy.read_header(raw,45)['music_bits'][index]
                plays+=1
                for m in (a,b):m[s['CrossoverMenuPressed']]=16;m[s['VRAM_Buffer1_Offset']]=0
                ca,cb=[invoke(m,s,'SoundTestInput',True) for m in (a,b)]
                compare(a,b,ca,cb)
                assert b[s['SoundTestPlaying']]==0 and b[s['SoundTestCommand']]==2
                if pointer:assert b[pointer]==0xa5
                stops+=1
            for action in (16,64):
                a,b=[fresh(code,s,row,kind,0) for code in (raw,image)]
                for m in (a,b):m[s['CrossoverMenuPressed']]=action
                ca,cb=[invoke(m,s,'SoundTestInput',True) for m in (a,b)]
                compare(a,b,ca,cb)
                if action==64:assert b[s['CrossoverMenuState']]==3
                stops+=1
        if row%10==0:print('compact menu input row',row,flush=True)
    return dict(passed=True,all_valid_cursor_movement_pairs=moves,all_valid_Play_dispatch_pairs=plays,
        Stop_Back_pairs=stops,all_pairs_final_AXY_SP_and_P_except_V_and_nonstack_written_RAM_exact=True,
        raw_return_V_differences=[dict(parent_P=a,candidate_P=b,pairs=n) for (a,b),n in sorted(raw_V.items())],
        raw_entry_return_AXYP_exact=False,V_lifetime_proof='actual_caller_V_lifetime',
        actual_variant_transactions_cue_kind_value_and_SoundTestCue_queue_writes=True,
        external_audio_reset_and_GuestAudioBegin_stubbed_identically=True)


def actual_caller_V_lifetime(raw,image):
    """Execute actual caller returns and keep main-thread P across normal NMI.

    The native rare return stores P at $7ff4; it is a live difference and is
    deliberately retained through NMI. This test does not reset P between
    updates. Both directions of raw V change execute the same live callers.
    """
    N,W=Native.E.N,Native.E.W;bundle=W.Symbols.bundle()
    names=('IdleLoop','GameLoop','CrossoverMenuInput::SoundInput','CrossoverMenuInput::MenuIdle',
        'NativeRareGameMenuRoutine','NativeRareGameMenuRoutineCore',
        'NativeRareGameMenuRoutineCore::ExitMenu','BillNativeCaptureP','BillNativeRestoreP',
        'BillRareCallCommon','NonMaskableInterrupt')
    bindings=[]
    for name in names:
        pc,offset=W.address(bundle,name),W.location(bundle,name)
        # Every caller/handler bank is literal; the only modified bank is 99.
        bank=(offset-16)//8192;at=16+8192*bank
        assert raw[at:at+8192]==image[at:at+8192]
        bindings.append(dict(name=name,PC=pc,bank=bank,bank_SHA256=C.H(raw[at:at+8192])))
    idle=W.address(bundle,'IdleLoop');stop=(idle+12,252);cases=[]
    def cpu_state(c):return(c.pc,c.a,c.x,c.y,c.p,c.sp)
    def ram_differences(ms):
        return [(at,ms[0][at],ms[1][at]) for at in
            (*range(0x100),*range(0x15a,0x17b),*range(0x200,0x800),*range(0x5c00,0x8000))
            if ms[0][at]!=ms[1][at]]
    def ordered_writes(ms):
        assert len(ms[0].writes)==len(ms[1].writes)
        for (at,a),(bt,b) in zip(ms[0].writes,ms[1].writes):
            assert at==bt
            assert a==b or ((0x100<=at<0x200 or at==0x7ff4) and a^b==0x40),('Caller write',hex(at),a,b)
        assert ms[0].ppu_log==ms[1].ppu_log
    def walk_pair(cs,goal,bound=300000):
        V_branches=V_captures=0
        for step in range(bound):
            if all((c.pc,c.sp)==goal for c in cs):return step,V_branches,V_captures
            assert (cs[0].pc,cs[0].sp)==(cs[1].pc,cs[1].sp),('Caller control flow',list(map(cpu_state,cs)))
            op=cs[0].memory[cs[0].pc]
            assert op==cs[1].memory[cs[1].pc] and op
            if (cs[0].p^cs[1].p)&0x40:
                assert op not in (0x50,0x70),('V consumed by branch',hex(cs[0].pc))
                V_captures+=op==0x08
            for c in cs:c.step()
        raise AssertionError(('Caller bound',list(map(cpu_state,cs))))
    # These source fixtures exercise both directions of the differing flag.
    # The exact raw-return shape is checked in every exhaustive Input pair.
    for initial_index,action in ((5,1),(6,1)):
        ms=[N.fresh(dict(bundle,raw=code)) for code in (raw,image)];cs=[]
        for m in ms:
            N.put(m,CrossoverMenuState=8,SoundTestHero=0,SoundTestKind=0,
                SoundTestIndex=initial_index,SoundTestPlaying=0,SoundTestCommand=0,
                CrossoverMenuButtons=0,SavedJoypad1Bits=action,SavedJoypad2Bits=0,
                VRAM_Buffer1_Offset=0,OperMode_Task=3)
            c=N.NesMPU(memory=m,pc=idle);c.sp,c.p=255,0x31;c.stPushWord(0xe33b);cs.append(c)
            for _ in range(50000):
                if(c.pc,c.sp)==stop:break
                assert m[c.pc],('Caller BRK',hex(c.pc));c.step()
            else:raise AssertionError('Initial actual GameLoop bound')
        difference=ram_differences(ms)
        assert all(at==0x7ff4 and a^b==0x40 for at,a,b in difference),difference
        assert (cs[0].a,cs[0].x,cs[0].y,cs[0].sp)==(cs[1].a,cs[1].x,cs[1].y,cs[1].sp)
        assert cs[0].p^cs[1].p in (0,0x40)
        before=[c.p for c in cs]
        # Use the genuine main-thread CPU objects so NMI saves the different
        # live P on each real stack and RTI restores that same P.
        for m in ms:m.controller_pad=0;W.clear_logs(m)
        for c in cs:c.nmi()
        nmi_steps,_,nmi_captures=walk_pair(cs,stop)
        assert [c.p for c in cs]==before
        assert ram_differences(ms)==difference
        ordered_writes(ms)
        for m in ms:W.clear_logs(m)
        for c in cs:c.step()  # leave the prior update's return boundary
        next_steps,_,next_captures=walk_pair(cs,stop)
        assert cpu_state(cs[0])==cpu_state(cs[1])
        assert not ram_differences(ms)
        assert tuple(map(bytes,ms[0].ram))==tuple(map(bytes,ms[1].ram))
        assert tuple(ms[0].rawtags)==tuple(ms[1].rawtags)
        assert tuple(ms[0].chr_latches)==tuple(ms[1].chr_latches)
        assert ms[0].vram==ms[1].vram and ms[0].ppuctrl==ms[1].ppuctrl
        ordered_writes(ms)
        assert bytes(ms[0][0x101+cs[0].sp:0x200])==bytes(ms[1][0x101+cs[1].sp:0x200])
        cases.append(dict(initial_index=initial_index,action=action,raw_return_P=before,
            initial_nonstack_differences=difference,normal_NMI_steps=nmi_steps,
            following_idle_steps=next_steps,V_branches_before_retirement=0,
            PHP_captures_while_V_differs=nmi_captures+next_captures,
            final_AXYP_SP_live_stack_all_nonstack_RAM_WRAM_maps_PPU_and_ordered_IO_exact=True))
    assert any(c['initial_nonstack_differences'] for c in cases)
    return dict(passed=True,actual_caller_banks_literal=bindings,cases=cases,
        normal_NMI_retains_raw_V_and_7FF4=True,following_idle_update_retires_both=True,
        scope='Initialized static Music Test, navigation return and following normal NMI/idle update; no arbitrary ABI or old savestate claim.')


def variants(image,rows,s):
    m=Bus(image);cases=0
    for i,row in enumerate(rows):
        pointer=row['variant_pointer']
        for prior in range(256):
            put(m,s,SoundTestHero=i,SoundTestVariantActive=0)
            if pointer:m[pointer]=prior
            invoke(m,s,'SoundTestInput',pc=41455,stop=41499)
            if pointer:
                assert m[pointer]==row['variant_value']
                assert m[s['SoundTestSavedVariantValue']]==prior
                assert m[s['SoundTestSavedVariantLo']]|m[s['SoundTestSavedVariantHi']]<<8==pointer
            invoke(m,s,'SoundTestRestoreVariant')
            assert m[s['SoundTestVariantActive']]==0
            if pointer:assert m[pointer]==prior
            cases+=1
    return dict(passed=True,all45_all256_prior_value_transactions=cases)


def capacity(image,p,s):
    rows=C.read_rows(image);names=list(json.loads((C.ROOT/'docs/qa/area-music-1212.json').read_bytes())['rows'])
    decode=lambda b:''.join(chr(v+48) if v<10 else chr(v+55) if v<36 else ' ' for v in b).rstrip()
    alias={'SAMUS':'SAMUS ARAN','BILL':'BILL RIZER','LANCE':'LANCE BEAN','SIMON':'SIMON BELMONT',
        'SCROOGE':'SCROOGE MCDUCK','RYU':'RYU HAYABUSA','SOPHIA':'SOPHIA III'}
    seen={alias.get(decode(r['name']),decode(r['name'])) for r in rows}
    extra=[n for n in names if n not in seen];assert len(extra)==56
    for name in extra:rows.append(rows[13]|dict(name=C.Legacy.tiles(name.ljust(22)) if not any(c.isdigit() for c in name)
        else bytes(0x24 if c==' ' else int(c) if c.isdigit() else ord(c)-55 for c in name).ljust(22,b'\x24')))
    expanded=C.make(image,rows);large=C.apply_rows(image,expanded['records'])
    assert C.read_rows(large)==rows and len(rows)==101
    for row in range(101):
        for action,expected in ((4,(row+1)%101),(8,(row-1)%101)):
            m=fresh(large,s,row,0,0);m[s['CrossoverMenuPressed']]=action
            invoke(m,s,'SoundTestInput',True)
            assert m[s['SoundTestHero']]==expected
        m=fresh(large,s,row,1,0);invoke(m,s,'SoundTestQueue')
        assert packet(m,s)[1][0x2145]==rows[row]['name']
    assert C.apply_rows(large,expanded['records'],True)==image
    try:C.make(image,rows+[rows[-1]])
    except AssertionError:pass
    else:raise AssertionError('Above101 rows rejected')
    return dict(passed=True,synthetic101_row_data_roundtrip=True,synthetic101_up_down_cases=202,
        synthetic101_hero_label_packets=101,synthetic_new_rows_have_no_playback_admission_claim=True,
        metadata=expanded['metadata'])


def main():
    bundle=Native.E.W.Symbols.bundle();s={n:Native.E.W.address(bundle,n) for n in SYMBOL_NAMES}
    raw=C.parent();p=C.program();image=C.compose(raw);rows=C.read_rows(raw,False)
    assert C.inverse(image)==raw and C.read_rows(image)==rows
    assert C.chunk(raw,C.HELPER,70)==C.chunk(image,C.HELPER,70)
    assert raw[:C.off(99,0xa000)]==image[:C.off(99,0xa000)]
    assert raw[C.off(100,0xa000):]==image[C.off(100,0xa000):]
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,Downloads_writes=0,
        parent=C.H(raw),candidate=C.H(image),inverse_exact=True,all45_typed_models_exact=True,
        original70B_name_helper_literal=True,metadata=p['metadata'])
    q['labels']=label_and_pointer_proof(raw,image,rows,s)
    print('compact menu all labels and SFX pointers passed',flush=True)
    q['input']=input_proof(raw,image,rows,s)
    q['actual_caller_V_lifetime']=actual_caller_V_lifetime(raw,image)
    q['variants']=variants(image,rows,s)
    q['capacity']=capacity(image,p,s)
    q.update(passed=True,utc=datetime.now(timezone.utc).isoformat(),
        bindings={Path(f).name:C.H(Path(f).read_bytes()) for f in (__file__,C.__file__)})
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('COMPACT_MUSIC_MENU PASS current45, all labels/cues/variants/navigation, scalable101; free='+str(p['metadata']['available_bytes']),flush=True)


if __name__=='__main__':main()
