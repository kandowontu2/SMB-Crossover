"""Current A102/E43 adapter plan and bounded production ABI prototypes.

The qualified native component stays frozen. This adds independently assembled
unmounted writer/bridge prototypes and explicit production gates to its one
aggregate receipt. No ROM image or current-source file is written.
"""
from collections import defaultdict
from pathlib import Path
import json
import traceback

import study_parodius_compact_native_1212 as C
import study_music_ordered_adapter_1203 as Writer

ROOT,H,OUT=C.ROOT,C.H,C.OUT


def parent():
    raw=C.ROM.read_bytes();observed=H(raw)
    if observed!=C.CURRENT:
        import compose_rogue_reader_music_1212 as Rogue
        import compose_rogue_next_music_1212 as Next
        raw=Rogue.inverse(Next.parent())
    assert H(raw)==C.CURRENT
    return raw,observed


def baseline(raw):
    Parent=C.Areas.Classes.Parent;p=Parent.program();s=p['symbols'];segments=[]
    for name,blob in p['a']['images'].items():
        pc=next(r['pc']for r in p['a']['instructions']if r['segment']==name)
        expected=bytearray(blob)
        at=s['JDwTracks']+2
        if pc<=at<pc+len(blob):assert expected[at-pc]==6;expected[at-pc]=9
        start=C.Areas.Prior.C.off(102,pc)
        assert raw[start:start+len(blob)]==expected,('Actual current A102 source image',name)
        segments.append(dict(segment=name,CPU=[pc,pc+len(blob)],bytes=len(blob),SHA256=H(expected)))
    bridge=p['e']['images']['JBRIDGE']
    for bank in(109,110):
        a=C.Areas.Prior.C.off(bank,0xfd80);assert raw[a:a+len(bridge)]==bridge
    irq=raw[C.Areas.Prior.C.off(126,0x8000):C.Areas.Prior.C.off(126,0x8000)+68]
    assert H(irq)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    for bank in(43,109,110,119,120,125,127):assert raw[C.Areas.Prior.C.off(bank,0xfffe):C.Areas.Prior.C.off(bank,0xfffe)+2]==bytes.fromhex('0080')
    bundle=Parent.Joint.Old.T.W.Symbols.bundle();w=Parent.Joint.Old.T.W
    symbols=dict(s)
    for name in('VvVariant','XgAudioSelection','GuestNativeApu','GuestNativeDirty','GuestApuLast',
                 'GuestMixMask','GuestNativeEnable','GuestCombinedEnable','CurrentBankC','CurrentBank','XgMusicApu'):
        symbols[name]=w.address(bundle,name)
    facts=dict(parent_SHA256=H(raw),A102_total_bytes=sum(r['bytes']for r in segments),A102_segments=segments,
        E109_110_bridge_CPU=[0xfd80,0xfd80+len(bridge)],E109_110_bridge_SHA256=H(bridge),
        JCoreReturn=int(s['JCoreReturn']),JDispatch=int(s['JDispatch']),JStatus=int(s['JStatus']),
        JPre=int(s['JPre']),JType=int(s['JType']),JParam=int(s['JParam']),JMode=int(s['JMode']),
        logical_C=int(s['CurrentBankC']),old_E_bridge_literal_required=True,
        IRQ=dict(physical_bank=126,CPU=[0x8000,0x8044],SHA256=H(irq),all7_E_vectors_8000=True,
            no_C_bank_prefix_required=True,no_5114_writes_permitted=True),
        A102_remaining_inside_owned_slots=dict(JENTRY=0x90-next(r['bytes']for r in segments if r['segment']=='JENTRY'),
            JPRE=0x429-next(r['bytes']for r in segments if r['segment']=='JPRE'),
            JUNIVERSAL=0xa7-next(r['bytes']for r in segments if r['segment']=='JUNIVERSAL'),
            JSTATUS=0x2a0-next(r['bytes']for r in segments if r['segment']=='JSTATUS')))
    return facts,symbols


def prototypes(q,s):
    text=q['component']['assembly'];groups=defaultdict(list)
    for pc,name,at,mode in q['component']['writer_sites']:
        assert name=='STA'and mode in('abs','abx')
        suffix=',x'if mode=='abx'else''
        old='PcWrite%04X:\n sta $%04x%s\n rts'%(pc,0x7600+at-0x4000,suffix)
        assert text.count(old)==1;text=text.replace(old,'')
        groups[at,mode].append(pc)
    stubs=[]
    for(at,mode),sites in sorted(groups.items()):
        stubs.extend('PcWrite%04X:'%pc for pc in sites)
        if mode=='abx'and at==0x4000:stubs+=[' jmp PcTypedWriteApu']
        elif mode=='abs':stubs+=[' php',' stx $7529',' ldx #$%02x'%(at-0x4000),' jsr PcTypedWriteApu',' ldx $7529',' plp',' rts']
        else:stubs+=[' php',' stx $7529',' pha',' txa',' clc',' adc #$%02x'%(at-0x4000),' tax',' pla',' jsr PcTypedWriteApu',' ldx $7529',' plp',' rts']
    marker='PcNativeReset:';assert text.count(marker)==1
    text=text.replace(marker,'\n'.join(stubs)+'\n'+marker)
    old=' lda #$24\n pha\n plp\n ldx #0'
    assert text.count(old)==3
    text=text.replace(old,' tsx\n lda $0104,x\n and #4\n ora #$20\n pha\n plp\n ldx #0')
    text='PcTypedWriteApu=$f641\n'+text
    text+='''
PcHostDispatch:
 lda #$aa
 sta $%04x
 lda $%04x
 cmp #8
 beq PcHostInitTrack
 cmp #9
 beq PcHostPlay
 brk
PcHostInitTrack:
 lda #0
 ldx #0
PcHostClearChannels:
 sta $7400,x
 inx
 bne PcHostClearChannels
 ldx #0
PcHostClearPrivate:
 sta $7500,x
 inx
 cpx #$2a
 bne PcHostClearPrivate
 lda #$e6
 sta $7525
 lda #0
 jsr PcNativeReset
 lda $%04x
 jmp PcNativeRequest
PcHostPlay:
 lda #$e6
 sta $7525
 lda #0
 jmp PcNativePlay
'''%(s['CurrentBankC'],s['JMode'],s['JParam'])
    layout=q['layout'];p=C.Assembly.assemble(text,{'PC_CORE':(layout['core_PC'],layout['core_reservation'])})
    declarations='\n'.join('%s=$%04x'%(name,s[name])for name in('GuestNativeApu','GuestNativeDirty','GuestApuLast','GuestMixMask','GuestNativeEnable','GuestCombinedEnable'))
    dac='cpy #$11\nbne OM23NotDac\nsta OM23SavedDac\nOM23NotDac:\n'
    writer_source=Writer.WRITER.replace('cpy #$12\nbne OM23EmitSpecial',dac+'cpy #$12\nbne OM23EmitSpecial')
    writer_source=declarations+'\nOM23DmcAddressDelta=$c4\nOM23SavedDac=$%04x\n'%(s['XgMusicApu']+1)+writer_source
    writer=C.Assembly.assemble(writer_source,{'OM23_WRITER':(0xf641,116)})
    assert len(writer['images']['OM23_WRITER'])==116
    bridge_source='''
CurrentBankC=$%04x
PcHostDispatch=$%04x
.segment "PC_E_BRIDGE"
JPaCallBridge:
 lda CurrentBankC
 pha
 lda #$aa
 sta $5116
 jsr PcHostDispatch
JPaCoreReturn:
 pla
 sta CurrentBankC
 sta $5116
 lda #$e6
 sta $5115
 rts
'''%(s['CurrentBankC'],p['symbols']['PcHostDispatch'])
    bridge=C.Assembly.assemble(bridge_source,{'PC_E_BRIDGE':(0xf6b5,0xf700-0xf6b5)})
    assert len(bridge['images']['PC_E_BRIDGE'])==25
    assert not any(r['op']in('STA','STX','STY')and r.get('operand')==0x5114 for r in p['instructions']+writer['instructions']+bridge['instructions'])
    # These source nodes were proven under complete recurrence. The original
    # engine has no instruction capable of observing/altering I or inspecting
    # the incoming return stack, so input I normalization changes only I.
    names={v['name']for v in q['profile_code'].values()}
    assert not names&{'CLI','SEI','RTI','PHP','PLP','TSX','TXS'}
    for row in q['component']['data_placements']:
        if row['bank']==43:assert row['CPU'][0]>=0xb700 or row['CPU'][1]<=0xb641
    facts=dict(assembled=True,mounted=False,core_bytes=len(p['images']['PC_CORE']),core_SHA256=H(p['images']['PC_CORE']),
        core_CPU=[layout['core_PC'],layout['core_PC']+len(p['images']['PC_CORE'])],core_reserved_bytes=layout['core_reservation'],
        E_writer=dict(CPU=[0xf641,0xf6b5],bytes=116,SHA256=H(writer['images']['OM23_WRITER'])),
        E_bridge=dict(CPU=[0xf6b5,0xf6b5+25],bytes=25,SHA256=H(bridge['images']['PC_E_BRIDGE'])),
        E_bridge_source=bridge_source,core_source=text,writer_source=writer_source,
        source_flags_input_I_only_normalization=True,original_engine_has_no_I_sensitive_or_stack_inspection_instructions=True,
        additional_private_byte_inside_existing_history=0x7529,new_global_RAM=0,fixture_APU_shadow7600_retired=True,
        APIs={name:int(p['symbols'][name])for name in('PcHostDispatch','PcHostInitTrack','PcHostPlay','PcNativeReset','PcNativeRequest','PcNativePlay')},
        E_APIs={name:int(bridge['symbols'][name])for name in('JPaCallBridge','JPaCoreReturn')},
        all22_score_data_placement_literal=True,all7_existing_E_vectors_literal=True,
        first7_roles_only_for_initial_production_route=True)
    return facts,p,writer


class Flat(list):
    def __init__(self,p,writer,s):
        super().__init__([0]*65536);self.io=[];self.s=s
        for program in(p,writer):
            for name,blob in program['images'].items():
                pc=next(r['pc']for r in program['instructions']if r['segment']==name)
                list.__setitem__(self,slice(pc,pc+len(blob)),blob)
    def __setitem__(self,at,value):
        value&=255
        if 0x4000<=at<=0x4017:self.io.append((at,value))
        return list.__setitem__(self,at,value)


def writer_abi(p,writer,s):
    m=Flat(p,writer,s);c=C.O.NesMPU(memory=m);cases=0
    for pc,name,at,mode in q_writers:
        for index in((0,4,8,12)if mode=='abx'else(0x37,)):
            register=at-0x4000+(index if mode=='abx'else 0);assert register<24
            for flags in range(256):
                for value in(0,15,16,255):
                    for mask in(0,8):
                        for key,n in(('GuestMixMask',mask),('GuestNativeEnable',7),('GuestCombinedEnable',7)):
                            list.__setitem__(m,s[key],n)
                        for field in('GuestNativeApu','GuestNativeDirty','GuestApuLast'):
                            list.__setitem__(m,slice(s[field],s[field]+16),bytes([0x55])*16)
                        c.pc,c.a,c.x,c.y,c.p,c.sp=p['symbols']['PcWrite%04X'%pc],value,index,0x59,flags,0xdf
                        c.stPushWord(0x5aff);m.io=[];live=bytes(m[0x1e0:0x200])
                        for _ in range(300):
                            if(c.pc,c.sp)==(0x5b00,0xdf):break
                            c.step()
                        else:raise AssertionError('Production writer ABI bound')
                        assert(c.a,c.x,c.y,c.p&0xcf)==(value,index,0x59,flags&0xcf)
                        assert live==bytes(m[0x1e0:0x200])
                        expected=[]
                        if register<16:
                            assert m[s['GuestNativeApu']+register]==value
                            if register>=12 and mask:
                                assert m[s['GuestNativeDirty']+register]==1
                            else:
                                expected=[(0x4000+register,value)]
                                assert m[s['GuestApuLast']+register]==value and m[s['GuestNativeDirty']+register]==0
                        elif register==0x15:
                            assert m[s['GuestNativeEnable']]==value
                            expected=[(0x4015,value|mask)];assert m[s['GuestCombinedEnable']]==value|mask
                        elif register not in(0x14,0x16):
                            expected=[(0x4000+register,(value+0xc4)&255 if register==0x12 else value)]
                            if register==0x11:assert m[s['XgMusicApu']+1]==value
                        assert m.io==expected,('Production exact typed writer',pc,index,flags,value,mask,m.io,expected)
                        cases+=1
    return dict(passed=True,cases=cases,all256_physical_P=True,values=[0,15,16,255],noise_masks=[0,8],
        all24_source_writer_sites=True,AXYP_SP_live_stack_exact=True,
        original_ordered_writer_semantics_plus_DMC_translation=True,hardware_IO_guest_image_dirty_last_and_enable_checked=True)


def api_flags(p,writer,s):
    m=Flat(p,writer,s);count=0
    source_entry=p['symbols']['PcP80A2']
    for flags in range(256):
        for at in C.ZP:list.__setitem__(m,at,0xa5)
        list.__setitem__(m,slice(0x7500,0x7511),bytes(17))
        list.__setitem__(m,0x7525,0xe6)
        c=C.O.NesMPU(memory=m,pc=p['symbols']['PcNativePlay']);c.a,c.x,c.y,c.p,c.sp=0xad,0x37,0x59,flags,0xdf;c.stPushWord(0x5aff)
        for _ in range(300):
            if c.pc==source_entry:break
            c.step()
        else:raise AssertionError('Native input-I bridge bound')
        assert(c.a,c.x,c.y,c.p&0xcf)==(0,0,0,(flags&4)|2)
        count+=1
    return dict(passed=True,cases=count,outer_I_preserved_at_original_Play_entry=True,all_other_physical_flags_canonical_except_LDA0_Z=True,
        first_original_Play_LDA45_overwrites_NZ=True,no_full_host_IRQ_claim=True)


def main():
    global q_writers
    q=json.loads(OUT.read_bytes());assert q['passed']and not q['qualification_pending']
    previous=q.get('adapter_plan',{})
    component_receipt=previous.get('qualified_component_receipt_SHA256',H(OUT.read_bytes()));q_writers=q['component']['writer_sites']
    if previous.get('failure'):
        q.setdefault('retained_adapter_attempts',[]).append(dict(SHA256=H(OUT.read_bytes()),failure=previous['failure']))
    plan=dict(stable=False,source_only=True,mounted=False,qualified_component_receipt_SHA256=component_receipt)
    q['adapter_plan']=plan
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw,observed=parent();plan['observed_installed_SHA256']=observed
        plan['baseline'],symbols=baseline(raw);plan['production_prototype'],p,writer=prototypes(q,symbols)
        plan['writer_ABI']=writer_abi(p,writer,symbols);plan['API_input_I']=api_flags(p,writer,symbols)
        plan['stable_API']=dict(core_bank=42,score_pointer_format='Original virtual16-bit pointers; per-page native A-bank/high table is part of the linked core.',
            modes=dict(InitTrack=8,Play=9),JParam='One of22 original grouped music requests. Initial area route uses52/56/5A/5E/72/6A/7A hexadecimal.',
            InitTrack='Caller A102 setsJMode8/JParam; dispatch clears7400..<752A, then originalReset and Request. Every new cue restarts from a clean score state.',
            Play='JMode9. One original play call only after fresh native SFX mask at the admitted A9D:A574 status return. Other status queries only poll.',
            core_public='PcNativeReset/Request/Play retainAXYP/SP/live stack,19 borrowed ZP bytes and hardwareA supplied at7525. Request is initially admitted only afterReset.',
            C_owner='Caller enters E43 bridge. HardwareC42 publishes before logicalCurrentBankC; PcHostDispatch publishesAA as its first operation. Dedicated JPaCoreReturn restores savedC and A102.',
            E_owner='E43 remains mapped for the whole sample lifetime. Neither the native core nor A-page readers may change5117.',
            stack='The new E bridge saves only callerC. It MUST NOT jump to oldJCoreReturn, which expects14 additional borrowed-ZP stack bytes.',
            nonnested='Existing nonnestedAudioUpdate ownership remains mandatory; no recursive NMI or arbitrary raw request/pointer ABI is admitted.')
        plan['mount_steps']=[
            'Use a new versioned centralA102 assembler, binding the exact current A/C38/E bytes; do not edit frozen joint/FF/DW constructors or use their historical E127 inverse as current input.',
            'Add raw18/variant1..3 to JType/JMenuOwner and the C38 first-call relay. Keep variant0 on the original Gradius route. Store variant in existingXgAudioSelection and force reacquire when it changes.',
            'JUNIVERSAL has only3B spare. Put new menu/variant checks out of line in the331B JPRE or444B JSTATUS slack, with a3B JMP replacing an existing owned internal tail. Keep JPreB890/JStatusBD60 and all public fixed entries at their PCs; regenerate only source-owned internal references.',
            'Route only exact area bits1/2/4/8/16 initially. Ground selects52/56/5A by variant, otherareas5E/72/6A/7A. Queue0 keeps the active selection. Events/Intro32/Star64 retain explicit legacy release until original event callsite roles are qualified.',
            'Extend JPre/JUniversal ownership forF0/raw18. Disable DMC while oldE is still mapped, invoke the established S2/CV3 retirement barrier, invalidate the old owner, clear the native state, mapE43, initialize, then publishF0/raw18. Release disables DMC before restoring oldE and clearingowner.',
            'Keep the original E109/E110 JCallBridge/JCoreReturn/JFinish prefix literal. Add the Parodius-only E43 bridge and 116B typedwriter inF641..<F6CE. Update E43ED0A to the existing28B joint JStatus/ED1A ABI and E43F062 universal-bank operand toE6.',
            'Add JMode8 InitTrack andJMode9 Play branches only on admittedF0 owner tails. JStatus clears the pending80 bit once, runs Play only for the actual A574 caller, then derives status from fresh GuestMixMask/NativeEnable and physical4015.',
            'Conditionally retire all three ordered streams/player only after their former source/descriptor/status aliases are unreachable. Mount coreC42:C819 and all declared real score pages/tables; preserve every byte outside the exact journals and the E43 sample1281B/vector/fixed-code invariants.',
            'Run InitTrack per new cue rather than exposing an unqualified live Request transition. Preserve original full4015/4017 writes and immediate ordered writer calls; no per-frame replay, shadow-only commit or sorted-register coalescing.',
            'Retain sourceI from outer audio entry. The prototype removes the qualified fixtureI=1 forcing; the actual lower IRQ remains physical126:$8000 and no5114 mutation is needed.'
        ]
        plan['required_gates']=[
            'Versioned memory-only composer, exact inverse and current bytes/diff/alias closure for every retired ground/player/root and every retained54 legacy root.',
            'All3 cold/menu/Start, all5 areas and queue0 continuation; variant changes, Gradius0, AudioTest rows, otherfamily releases and oldF0 ownership retirement.',
            'Actual NMI original-source recorder with real typed mixer,24 SFX bits, noise ownership, event/Intro/Star release, pause/resume, silence, title/menu and owner reacquire.',
            'All19 borrowed-ZP consumers/publishers including45 andEC..EF; initialized history exclusivity and revalidate07EE exclusion for the new reader domain.',
            'All I-clear instruction cuts across C publication, page readers, writer and return with IRQpending0/128; exact120cycles, ownRTI registers/live stack/R0/SMC/maps and resumed real NMI output.',
            'Full status/ED and public query caller ancestry: only the fresh A574 status callback clocks one frame; unrelated queries must not consume pending phase.',
            'All7 E vectors and fixed68B lowerIRQ literal; physical/literal mapper publishers and late DMC completion cannot restoreE127 mid-sample.',
            'Root physical Mesen timing/DMC/mixer/Menu/controller qualification and Downloads launch-context delivery. No helper performs deployment.',
            'Peak CPU budget before mounting: prototype source callbacks are not a 29780-cycle whole-NMI bound; the full22 repertoire includes a30581-cycle fixture peak and initial7 peaks15938..21907 before production mixer overhead.',
            'Future original event-role binding and live-request-transition proofs remain separate from the first seven-track five-area production route.'
        ]
        plan['stable']=True;plan['writer_stopped']=True
        for path in(Path(__file__),Path(Writer.__file__),Path(C.Areas.Classes.Parent.__file__),ROOT/'src/reset.s',ROOT/'src/music_drivers/audio.s',ROOT/'tools/audit/summarize_parodius_compact_numeric_1212.py'):
            q['bindings'][path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
        assert all(H((ROOT/path).read_bytes())==digest for path,digest in q['bindings'].items())
    except Exception as error:
        plan['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('PARODIUS_COMPACT_ADAPTER_PLAN_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
