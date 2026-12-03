"""Source/publication closure for the two genuine WWF RawSnapshot callers.

The identity guard itself does not test NmiDisable.  Its admitted source
contexts inherit the real GameLoop busy bracket.  Direct fabricated raw calls
and caller-written busy/owner flags are explicitly outside this theorem.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import compose_shared_wwf_proxy_empty_1203 as C
import check_shared_wwf_proxy_empty_ingress_1203 as Ingress
import check_shared_empty_sfx_mix_1202 as T

ROOT=Path(__file__).resolve().parents[2]
H=lambda q:sha256(q).hexdigest()


def static(raw):
    get=lambda k,p,n:raw[16+(k&127)*8192+(p&8191):16+(k&127)*8192+(p&8191)+n]
    # Exact current direct/RMW publishers, not names inferred from old DBG.
    writers={at:[]for at in(0x5FFF,0x139)}
    for bank in range(128):
        q=get(bank,0xA000,8192)
        for i in range(8190):
            at=q[i+1]|q[i+2]<<8
            if at in writers and q[i]in(0x8D,0x8E,0x8C,0xEE,0xCE,0x0E,0x4E,0x2E,0x6E):writers[at].append((bank,i,q[i]))
    assert writers[0x5FFF]==[(63,0x1404,0xEE),(63,0x1420,0xEE),(63,0x1428,0x8D),
        (63,0x1501,0x8D),(63,0x1540,0x8D),(63,0x15E1,0x8D),(70,0x1C9A,0x8D),
        (82,0x1DF2,0x8D),(95,0x18AE,0x8D)]
    assert writers[0x139]==[(63,0x142D,0x8D),(119,0x37B,0xCE),(120,0x37B,0xCE),
        (125,0x37B,0xCE),(126,0x2DB,0x8D),(127,0x37B,0xCE)]
    assert get(126,0x82D9,8)==bytes.fromhex('a9ff8d3901205983')
    assert get(63,0xB400,9)==bytes.fromhex('0848f017eeff5f6828')
    assert get(63,0xB41B,22)==bytes.fromhex('2031b49006eeff5f4c2bb4a9008dff5f68288d390160')
    assert get(63,0xB431,23)==bytes.fromhex('ad7107f010ad0260c902d009adee5fc901d00238601860')
    # Other native writers clear, or preserve bit0 with AND1; none can turn
    # a published zero into an admitted odd value.
    for k,pc,enc in((63,0xB4FF,'a9008dff5f'),(63,0xB53B,'adff5f29018dff5f'),
                   (63,0xB5DF,'a9008dff5f'),(82,0xBDED,'adff5f29018dff5f')):
        assert get(k,pc,len(bytes.fromhex(enc)))==bytes.fromhex(enc)
    # Arthur's only source constructor dispatch is owner32. Its OR1 is not
    # an unrestricted public WWF publisher. Real Rogue fresh similarly has
    # the exact owner2/variant1 gate before its STA1.
    assert get(26,0xBF01,12)==bytes.fromhex('0848ad0260c920f003682860')
    assert get(26,0xBF66,19)==bytes.fromhex('8d6a01a9958d6c01a9bc8d6d01a9c6205a0160')
    assert get(70,0xBC95,8)==bytes.fromhex('adff5f09018dff5f')
    assert get(95,0xAF3D,18)==bytes.fromhex('ad0260c902d009adee5fc901d00238601860')
    assert get(95,0xB891,9)==bytes.fromhex('0848203daf90246828')
    assert get(95,0xB8AC,5)==bytes.fromhex('a9018dff5f')
    for k in(119,120,125,127):assert get(k,0xE37B,3)==bytes.fromhex('ce3901')
    # The generic indirect memory clear cannot reach ND139: page1 stops
    # before StackClear137. It also never reaches SRAM5FFF.
    b=T.W.Symbols.bundle()
    assert T.W.address(b,'StackClear')==0x137
    reset=(ROOT/'src/reset.s').read_text()
    assert 'cpx #$01'in reset and 'cpy #<StackClear'in reset and 'bcs SkipByte'in reset
    assert 'sta (InitializeMemoryRAMLo),y'in reset
    assert H(get(126,0x8000,68))=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    # Both genuine callers' dominators are unchanged. WfReady and Active
    # always call the same full Auth->Identity; no epoch-only admission.
    assert get(96,0xAC6B,12)==bytes.fromhex('2079a99020ad29ddc9a7d019')
    assert get(96,0xB2BF,7)==bytes.fromhex('2079a99009ad29')
    assert get(96,0xB2CF,5)==bytes.fromhex('20bfb290f9')
    assert get(96,0xB312,8)==bytes.fromhex('20cfb2b0034c34b9')
    assert get(96,0xA979,5)==bytes.fromhex('2036a99025')
    assert get(96,0xA94D,9)==bytes.fromhex('adff5f2901f0023860')
    return dict(native_direct_publishers=writers,
        gameLoop_arms_before_MainCommit=(126,0x82DB,63,0xB404),
        WWF_end_clears_commit_before_ready=(63,0xB428,0xB42D),
        selected29_excludes_Rogue_end_increment=True,
        other_bit_setters={'C6:BC9A':'ArHostConstruct is reached through ArDispatch owner32',
                           'DF:B8AE':'RdLifeFresh is dominated by RdHostEnabled owner2/variant1'},
        other_native_writers='clear0 or AND1; cannot turn published0 into busy1',
        InitializeMemory_indirect_pages='0..7; page1 writes below0137 only',
        IRQ_exact68B_no_snapshot_or_field_publisher=True,
        raw_callers={'AC8A':'AC45 saveframe -> A979 Auth -> A936 Identity -> ReadyA7 -> restore input -> Raw',
                     'B346':'B2E6 SaveRuntime -> B2CF Active -> B2BF Ready -> A979 Auth -> A936 Identity; FindEnemy local loop'},
        identity='Selected29,low3roster<6,OperMode1,FamilyMainCommit bit0; it does NOT directly read NmiDisable')


def audio_domains(raw):
    """Reuse frozen complete accepted-WWF native/imported graphs cheaply."""
    import check_shared_ff_body_readers_1203 as Bridge
    import check_shared_wwf_audio_native_writers_1203 as Native
    import check_shared_wwf_oam_writer_domains_1202 as Imported
    native,protocol=Bridge.graph(Native,raw,'heads',29)
    heads=native.pop('_heads');found=[];count=0
    for pc,(op,mn,mode,at)in heads.items():
        if mn not in('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR')or mode=='acc':continue
        assert mode not in('inx','iny','ind')
        domain=range(256)if mode in('zpx','zpy')else range(at,at+(256 if mode in('abx','aby')else 1))
        count+=1
        if any(x in(0x139,0x5FFF)for x in domain):found.append((pc,mn,mode,at))
    assert count==331 and not found
    built=[];assembler=Imported.Asm.assemble
    def capture(*a,**kw):
        result=assembler(*a,**kw);built.append(result);return result
    with patch.object(Imported.Asm,'assemble',capture):ported=Imported.qualify_imported(raw)
    assert len(built)==1
    imported=0
    for q in built[0]['instructions']:
        if q['op']not in('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR')or q['mode']=='acc':continue
        mode,at=q['mode'],q['operand'];assert mode not in('inx','iny','ind')
        domain=range(256)if mode in('zpx','zpy')else range(at,at+(256 if mode in('abx','aby')else 1))
        assert not any(x in(0x139,0x5FFF)for x in domain),q
        imported+=1
    assert imported==169
    return dict(passed=True,native_writer_heads=count,imported_writer_heads=imported,
        native_graph=native,graph_protocol_SHA256=protocol,imported_graph=ported,
        actual_protected_fields=(0x139,0x5FFF),all_XY_values=256,
        scope='Initialized acceptedSelected29 native/audio driver and current fixed callees; no indirect stores. Other normal-NMI publications are the separately bound clear/AND1 sites.')


def witness(raw):
    """Small genuine cold/Main/public witness; no flag, owner or RAM edits."""
    changes=Counter();entries=Counter();phase=['cold'];active=[None]
    with T.context():
        base=T.Strict.ORIGINAL_MPU;step=base.step
        def watch(c):
            m=c.memory
            if not hasattr(m,'rawtags'):return step(c)
            point=T.point(c)
            before=(list.__getitem__(m,0x139),list.__getitem__(m,0x5FFF))
            if point in((0xE0,0xAC45),(0xE0,0xB2E6),(0xE0,C.START)):
                owner=list.__getitem__(m,0x6002);role=list.__getitem__(m,0x5FE8)&7
                entries[phase[0],point,before,owner,role]+=1
                if point==(0xE0,C.START):assert before==(255,1)and owner==29 and role<6
            result=step(c)
            after=(list.__getitem__(m,0x139),list.__getitem__(m,0x5FFF))
            if before!=after:changes[phase[0],point,before,after]+=1
            return result
        with patch.object(base,'step',watch):
            memory=T.Q.P.start(raw,'HULK HOGAN')
            for pad in(0,1):
                phase[0]='genuineMain';T.B.main_step(memory,pad,T.Trace())
            assert (memory[0x139],memory[0x5FFF])==(0,0)
            before=sum(v for k,v in entries.items()if k[1]==(0xE0,C.START))
            phase[0]='normal_public_guard'
            T.N.invoke(memory,'WfProxySnapshot',a=0x53,x=0,y=0x6D,p=0x31)
            T.N.invoke(memory,'WfMovement',a=0x53,x=0,y=0x6D,p=0x31)
            assert sum(v for k,v in entries.items()if k[1]==(0xE0,C.START))==before
            assert (memory[0x139],memory[0x5FFF])==(0,0)
    return dict(passed=True,controller_created_cold_menu_Start=True,additional_Main_inputs=(0,1),
        public_inputs_only_AXYP_no_RAM_or_flags_mutation=True,
        normal_API_snapshot_and_movement_both_decline_before_Raw=True,
        entries=[dict(phase=ph,point=p,NmiDisable=n,MainCommit=co,owner=o,roster=ro,count=v)
                 for(ph,p,(n,co),o,ro),v in entries.items()],
        publication_changes=[dict(phase=ph,point=p,before=a,after=b,count=v)for(ph,p,a,b),v in changes.items()],
        scope='Small witness supplements source writer/caller closure; it is not an all-state reachability sample.')


def qualify(raw,candidate=None):
    raw=bytes(raw);assert H(raw)==C.PARENT
    if candidate is not None:assert bytes(candidate)==C.compose(raw)
    assert H(Path(Ingress.__file__).read_bytes())=='3d916c586785eebbac8b04f2e09dfbb451103eb566be4c1046b0ce55121c2d90'
    ingress=Ingress.qualify(raw,candidate);publication=static(raw);audio=audio_domains(raw);observed=witness(raw)
    paths=('src/game.s','src/reset.s','src/memory.s','src/rogue_dawn_audio_scheduler_hooks_v5.s',
           'src/rogue_dawn_host.s','src/rogue_dawn_host_lifecycle.s','src/samus_audio.s',
           'tools/audit/arthur_joint_generation_constructor_v1.s','tools/audit/arthur_joint_live_build_v1.py',
           'tools/reference/wwf_hogan_runtime_v13.s','tools/reference/wwf_first_hogan_owner_v2.s',
           'tools/audit/check_shared_wwf_proxy_empty_ingress_1203.py')
    return dict(passed=True,source_CPU_only=True,Mesen=False,parent_SHA256=H(raw),candidate_SHA256=H(C.compose(raw)),
        source_SHA256=H(Path(__file__).read_bytes()),bindings={p:H((ROOT/p).read_bytes())for p in paths},
        all_genuine_snapshot_entries_NmiDisable_FF=True,ingress=ingress,publication=publication,audio=audio,witness=observed,
        source_invariant='For source-validSelected29 callbacks, commitbit1 is published only inside the existing Main busy bracket; foreign-owned constructors cannot admit a WWF call. Mainend clearscommit BEFORE ready0. BusyNMI cannot take normalDEC; IRQ/acceptedWWFaudio publish neither field. Both genuine rawcallers require the sameIdentity first.',
        limits='Actual native Main/guarded-owner/public service paths and initialized guest state only. The RawAEC2 symbol is not an unrestricted public service. Caller-writtencommit/ND/Selected, fabricatedinteriorentry, corruptindirectpointers and rawdirectnormal-NMI API fixtures are outside this admitted-state theorem.')
