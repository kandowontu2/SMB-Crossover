"""Concrete unmounted Kirby F2 DMC/pause protocol and E-clone review seal."""
from collections import Counter
import json
from pathlib import Path

import review_kirby_dmc_1211 as R

K,T,ROOT,H=R.K,R.T,R.ROOT,R.H
OUT=R.OUT
POLL='''.segment "POLL"
KF2Poll:
 php
 pha
 lda $6f37
 cmp #$f2
 bne KF2Foreign
 lda $6002
 cmp #13
 bne KF2Foreign
 lda $0771
 cmp #1
 bne KF2Foreign
 pla
 pha
 and #$10
 beq KF2Off
 lda $4015
 and #$10
 bne KF2Busy
 lda $72e5
 and #15
 sta $72e5
 lda $72e6
 and #15
 sta $72e6
KF2Off:
 pla
 and #15
 jmp KF2Result
KF2Busy:
 pla
 ora #$10
KF2Result:
 plp
 ora #0
 rts
KF2Foreign:
 pla
 plp
 jmp $ed0a
'''
PAUSE='''.segment "PAUSE"
KF2PauseDac:
 php
 ldx $6f37
 cpx #$f0
 beq KF2KeepDac
 cpx #$f2
 bne KF2WriteDac
 ldx $6002
 cpx #13
 bne KF2WriteDac
 ldx $0771
 cpx #1
 bne KF2WriteDac
 ldx $727d
 cpx #13
 beq KF2KeepDac
KF2WriteDac:
 sta $4011
KF2KeepDac:
 plp
 rts
'''


def run(c,pc,a,flags):
    c.pc=pc;c.a=a;c.x=37;c.y=91;c.p=flags;c.sp=224;c.stPushWord(0x5aff)
    c.memory.writes.clear();T.execute(c,(0x5b00,224),bound=300)
    return(c.a,c.x,c.y,c.p&0xcf,c.sp,c.pc)


def poll_protocol(raw):
    p=K.assemble(POLL,{'POLL':(0xb400,192)});code=p['images']['POLL']
    memories=[T.FlatBus(raw),T.FlatBus(raw)]
    list.__setitem__(memories[1],slice(0xb400,0xb400+len(code)),code)
    cpus=[T.Strict.Strict(memory=m) for m in memories]
    fields={0x6f37:0,0x6002:13,0x771:1,0x7c0b:0,0x715d:0,0x72e5:31,0x72e6:31,0x4011:64,0x4015:0}
    foreign=eligible=0
    domains=((0,13,1),(0xf0,13,1),(0xf1,13,1),(0xfb,13,1),(0xf2,14,1),(0xf2,13,0))
    for owner,selected,mode in domains:
        for argument in range(256):
            for hw in (0,16):
                for bass in (0,1,3):
                    for priority in (0,5):
                        for flags in (0x24,0xe9):
                            for m in memories:
                                for at,value in fields.items():list.__setitem__(m,at,value)
                                for at,value in ((0x6f37,owner),(0x6002,selected),(0x771,mode),(0x4015,hw),(0x7c0b,bass),(0x715d,priority)):
                                    list.__setitem__(m,at,value)
                            a=run(cpus[0],0xed0a,argument,flags);b=run(cpus[1],0xb400,argument,flags)
                            assert a==b,('Foreign exact current ED0A',owner,selected,mode,argument,hw,bass,priority,flags,a,b)
                            for lo,hi in ((0,0x17b),(0x200,0x8000),(0x1e1,0x200)):
                                assert T.peek(memories[0],lo,hi)==T.peek(memories[1],lo,hi)
                            io=lambda m:[(at,v) for at,v in m.writes if 0x2000<=at<=0x5130]
                            assert io(memories[0])==io(memories[1]);foreign+=1
    c=cpus[1];m=c.memory
    for argument in range(256):
        for hw in (0,16):
            for flags in (0,0x24,0x69,255):
                for native,combined in ((0,0),(15,15),(31,31)):
                    for at,value in fields.items():list.__setitem__(m,at,value)
                    for at,value in ((0x6f37,0xf2),(0x4015,hw),(0x72e5,native),(0x72e6,combined)):
                        list.__setitem__(m,at,value)
                    got=run(c,0xb400,argument,flags)
                    expected=(argument|16) if argument&16 and hw&16 else (argument&15)
                    assert got[:3]==(expected,37,91) and got[4:]==(224,0x5b00)
                    assert got[3]&0x4d==flags&0x4d and bool(got[3]&0x80)==bool(expected&0x80)
                    assert bool(got[3]&2)==(expected==0)
                    clear=bool(argument&16 and not hw&16)
                    assert(m[0x72e5],m[0x72e6])==((native&15,combined&15) if clear else (native,combined))
                    assert not [(at,v) for at,v in m.writes if 0x2000<=at<=0x5130]
                    eligible+=1
    return dict(passed=True,unmounted_algorithm_only=True,assembled_bytes=len(code),source=POLL,SHA256=H(code),
        eligible_cases=eligible,foreign_current_E127_exact_pairs=foreign,
        eligible='FullF2 tag, actualSelected13 andOperMode1; host acquisition/retire/persistentE/secondary-owner invariant remainsrequired.',
        formula='inputA|16 iff inputA.bit4 AND physical4015.bit4; otherwise inputA&15. Under valid0..31 status inputs this is exact5-bit requested-and-active masking.',
        fixture_contract_correction='Busy branch intentionally retains inputhighbits like currentlegacyORA10; initialoverstrongall256-inputfive-bit/N=0expectationwasrejected. Actualsource/statusABI uses0..31.',
        completion_clears_only_software_native_and_combined_bit4=True,
        no_hardware_4015_or_4011_or_mapper_write_on_owned_poll=True,
        foreign_AXY_CZIDVN_SP_RAM_score_live_stack_and_ordered_IO_exact=True,
        foreign_scope='Byte-exact delegation to current E127 ED0A semantics, including Bass/CV3 completion and priority. F0E43 dispatcher is not replaced or executed in this flat fixture; it must remain literal.',
        explicit_source_4015_start_contract='Source0F/1F pair bypasses this poll and writes its deliberateDMC bits directly after validated descriptor/map; common mixer/status queries callpoll later. Do not feed first1F through acompletionmask.',
        caller_or_manual_ED_dispatch_ABI_qualified=False,new_ROM_or_RAM_lease=False)


def pause_protocol():
    p=K.assemble(PAUSE,{'PAUSE':(0xb500,96)});code=p['images']['PAUSE'];m=[0]*65536
    m[0xb500:0xb500+len(code)]=code;c=K.NesMPU(memory=m);cases=0
    for owner in (0,6,13,0xf0,0xf1,0xf2,0xfb,0xfc,0xfe,0xff):
        for selected in (13,14):
            for mode in (0,1):
                for secondary in (5,13):
                    for flags in range(256):
                        for at,value in ((0x6f37,owner),(0x6002,selected),(0x771,mode),(0x727d,secondary),(0x4011,64)):
                            m[at]=value
                        c.pc=0xb500;c.a=0;c.x=37;c.y=91;c.p=flags;c.sp=0xfd;m[0x1fe]=255;m[0x1ff]=0x7e
                        for _ in range(30):
                            if c.pc==0x7f00:break
                            c.step()
                        keep=owner==0xf0 or (owner==0xf2 and selected==13 and mode==1 and secondary==13)
                        assert m[0x4011]==(64 if keep else 0)
                        assert(c.a,c.y,c.p&0xcf,c.sp)==(0,91,flags&0xcf,255);cases+=1
    return dict(passed=True,unmounted_algorithm_only=True,source=PAUSE,assembled_bytes=len(code),cases=cases,
        original_F0_tag_domain_unchanged=True,
        F2_DAC_keep_requires_actual_Selected13_OperMode1_secondary_Rg13=True,
        stale_F1_and_stale_foreign_F2_write_DAC0=True,input_A0_Y_CZIDVN_SP_preserved=True,
        X_intentionally_dead_under_existing_A517_LDX15_caller_contract=True,
        global_callsite_funding_and_eligibility_lifecycle_not_qualified=True,
        negative_contiguous13B_proposal='CPX#F3/BMI fits13B but also acceptsF1. ChipF1canpersistwhileforeignRg3/4/5plays; Cv3DmcOwnerWrite/ResetOwnerdonotwrite4011. Rejectwithoutindependentforeign-DMC/DACrevocationproof.')


def mirror_review(raw,closure):
    off=lambda b,pc:16+b*8192+(pc&8191)
    base=raw[off(127,0xe000):off(127,0xe000)+8192]
    shield=(ROOT/'audio/bass/water-shield.dmc').read_bytes()
    assert len(shield)==3281 and base[0x1140:0x1e11]==shield
    nsf,_=K.source();samples=nsf[128+0x8c00:128+0x8fe1];assert len(samples)==993
    clone=bytearray(base);clone[0x1980:0x1d61]=samples
    assert all(a==b or 0x1980<=i<0x1d61 for i,(a,b) in enumerate(zip(base,clone)))
    records=[]
    for rate,address,length,a,z,n in closure['configurations']:
        new=(address+0xf6)&255;cpu=0xc000+64*new
        assert 0xf980<=cpu and cpu+n<=0xfd61 and z-a==n
        expected=nsf[128+a:128+z];actual=clone[cpu&8191:(cpu&8191)+n]
        assert actual==expected
        records.append(dict(rate=rate,old_4012=address,new_4012=new,length_4013=length,
                            source_physical_half_open=[a,z],new_CPU_half_open=[cpu,cpu+n],bytes=n,SHA256=H(expected)))
    parodius=raw[off(43,0xe000):off(43,0xe000)+8192]
    allowed=lambda i:0x1140<=i<0x1e11 or 0xd0a<=i<0xd27 or i==0x1062
    unexpected=[i for i,(a,b) in enumerate(zip(base,parodius)) if a!=b and not allowed(i)]
    assert not unexpected
    irq=raw[off(126,0x8000):off(126,0x8000)+68]
    assert H(irq)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    assert base[0x1ffe:]==parodius[0x1ffe:]==bytes.fromhex('0080')
    return dict(passed=True,memory_only_proposed_clone=True,current_ROM_SHA256=H(raw),
        exact_current_E127_SHA256=H(base),original_Bass_DPCM_half_open=[0xf140,0xfe11],
        original_Bass_DPCM_bytes=3281,source_asset='audio/bass/water-shield.dmc',
        source_Kirby_contiguous_half_open=[0x8c00,0x8fe1],source_Kirby_bytes=993,
        source_sample_SHA256=H(samples),new_Kirby_CPU_half_open=[0xf980,0xfd61],
        all_closed_sample_bytes_exact=records,new_4012_delta_mod256=0xf6,
        SMB3_reserved_per_clone_half_open=[0xf140,0xf941],SMB3_per_clone_bytes=2049,
        two_SMB3_bins_need_two_E_views=True,unused_payload_half_open=[[0xf941,0xf980],[0xfd61,0xfe11]],unused_payload_bytes=239,
        all_new_clone_bytes_outside_proposed_samples_literal=True,new_clone_vectors_literal=True,
        current_Parodius_E43_versus_current_E127_outside_payload_differences_only_ED0A_29B_and_F062=True,
        fixed_IRQ_target=[126,0x8000],fixed_IRQ_bytes=68,fixed_IRQ_SHA256=H(irq),
        safe_reader_contract='Copy actualcurrent127 in full; change only source-owned BassDPCM payload plus explicitlyqualified newcloneED0A andF062/status/universal transports. GenericfixedNMI/IRQ/SFC/mapperentrybytes andvectors remainliteral. Kirbycode/table CPUreads use its originalportedA/C data, not this E samplepayload. GenericworldSFXretainsA9D sources. Newcloneis admitted onlyunderpositive typedF2/actual13 eligibility; no oldBass/CV3/SMB2 DMC source may run against its replacedpayload.',
        remaining_reader_gates=['Physicalbankfunding/oldKirbyrecords consumerclosure beforeallocation; newROMtagmustnotbecomeanoldRDA/public/privateEpublisheralias.',
            'ActualnewED0A/F062transports, callerstack/33SMC/hardware-logicalA/C restoration andnewEownerrelease/resetdominance.',
            'RootmappedDMCreadoracle provesphysicalsamplefetchbytes andpersistentE acrossnormal/busyNMI/IRQ/pause/ownertransitions.'],
        no_actual_bank_lease_or_runtime_mount=True)


def main():
    q=json.loads(OUT.read_bytes());assert q['stages']['descriptor_closure']['passed']
    before=H(OUT.read_bytes());raw=T.ROM.read_bytes()
    q['stages']['F2_poll_prototype']=poll_protocol(raw)
    q['stages']['F2_pause_prototype']=pause_protocol()
    q['stages']['typed_E_clone_review']=mirror_review(raw,q['stages']['descriptor_closure'])
    paths=(Path(__file__),Path(R.__file__),Path(K.__file__),Path(K.Study.__file__),Path(T.__file__),
        ROOT/'src/guest_audio.s',ROOT/'src/bass_source_sfx.s',ROOT/'src/cv3_dmc_owner.inc',
        ROOT/'src/cv3_dmc_complete.s',ROOT/'src/cv3_dmc_completion.inc',ROOT/'src/smb2_roster_audio_host_v8.s',
        ROOT/'tools/audit/link_parodius_music_helpers_1204.py',ROOT/'tools/audit/compose_shared_parodius_music_v3_1204.py',
        ROOT/'tools/audit/check_shared_music_async_domains_1204.py',ROOT/'reference/new-roster-audio/playlist-plan.json')
    q['bindings']={p.relative_to(ROOT).as_posix():H(p.read_bytes()) for p in paths}
    source,plan=K.source();q['bindings'][(ROOT/plan['source']).relative_to(ROOT).as_posix()]=H(source)
    q.update(passed=True,review_sealed=True,writer_stopped=True,input_receipt_SHA256=before,
        host_integration_qualified=False,real_DMC_timing_or_DAC_qualified=False,ROM_files=0,Mesen=False,
        hardware_sources=[dict(title='NESdev APU Status',url='https://www.nesdev.org/wiki/APU_Status',
            claims='Readbit4 is bytesremaining>0; writebit4 restarts onlywhen remaining0; reads clearframeIRQ; writesclearDMCIRQ.'),
            dict(title='NESdev APU DMC',url='https://www.nesdev.org/wiki/APU_DMC',
            claims='Buffered/outputbits cancontinueafter4015stop; DACcounter remainsphysical; enablelatch differsfromphysicalstatus.')],
        integration_contract=['Onacquire establish originalNSFhardwarelower4enable andDAC0 attypednewownerboundary; stop/retireSMB2oldRg25beforeCv3/Bassreset, thenmapnewclone, initializeprivatecore/cursors, andpublishF2/secondary13last.',
            'Every source4010/4012/4013/4015/4017 write staysordered. Translate4012byF6onlyforcloseddescriptors; keep4013and4010low4rates. Source827D0Fthen82821F is anexplicitretrigger, not a genericstatuspoll.',
            'Sourcevoice00..0F writesfeedGuestNativeApu/Dirtythroughactualflag-preservingwriters; DMC10..13areseparatedirectregisterwrites, never indexedpast16-byteGuestNativeApu. Source4017directwrites80(init)/C0(play) remain.',
            'Afterexplicitstart, commonmixerstatusqueries preservelower4/FXnoise andretainDMCbit4onlywhilebothrequestedandphysical4015bit4active; completionclearssoftbit4toavoidautomaticrestart. No blindglobalDMCenable.',
            'Pausefreezessourceplay, clearsrequestedDMCbit4andhardware4015butkeepsE/DAC. Noresume4011rewrite orrestartofinterrupteddrum; nextsource0F/1FstartsupdatesDMC. F2DACkeepguardrequiresactual13/OperMode1/secondary13; F0domainunchanged.',
            'Foreigncharacter/title/menu/SoundTestresetreleasesF2beforelegacyDMC/mapping: stop4015, clearsoftDMCflags, releaseE127 andtypedowner, resetDACatdefinedacquire/releaseboundary. No instantaneousbufferflushorDMAquiescenceclaim.',
            'SourceplayrawA/Zmustbediscardedorpreservedbyactualhostcaller; physicalbit4altersonlyterminalA/Z/+9cycles. No latchedstatusframegoldenclaim.'],
        native_oracle_plan=['Rootonly: nativecandidateKirby+Meta ground, water andintro with4015readvalueatported823C, originalcallinputs, orderedAPUwrites andDMCfetchcallbacks; compareeveryfetchto8C00..<8FE1withnewEtag+4012F6translation.',
            'Recordexplicit0F/1Fstarts, physicalbit4polls, completionwithoutrestart, andactualDACthroughStartpause/resume. RequireEcloneheldthroughlastfetch; bit4clear doesnotmeanoutputbufferempty.',
            'ExerciseF0Parodius->F2, ChipF1->foreignCV3DMC->F2, oldSMB2Rg25->F2, F2->SMB3samplebank/legacy/Bass/title/SoundTeststop; rootownsIRQcutsandnativecadence.'],
        limits='Registered12originalmusicroles andfixedNSFcallABI only. RecurrenceclosesfutureDMCdescriptors, not arbitrarySFX/othertracks/malformedscore/state. Poll/pausebodies are normal-near-callfixtures with no actualbank/trampoline/transportgrant. ExistingF0/E43 and oldE119/120/125/127 mustremainliteralunlessseparatelyproved.')
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('KIRBY_DMC_REVIEW_SEALED '+json.dumps(dict(passed=True,SHA256=H(OUT.read_bytes()),bytes=OUT.stat().st_size,
        poll=q['stages']['F2_poll_prototype'],pause=q['stages']['F2_pause_prototype'],
        configurations=q['stages']['descriptor_closure']['configurations']),separators=(',',':')),flush=True)


if __name__=='__main__':main()
