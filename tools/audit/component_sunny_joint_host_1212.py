"""Relocatable Sunny A102 host/admission on exact current4fa; memory only.

Requires the admitted RAM4 C43D dispatcher to preserve AXYP/ZP.  The resident
bridge restores hardware A=$E6. Root owns RAM/CHR loading and A63 admission.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json
import re
import traceback
from verify_native_relocation import NesMPU
import compose_parodius_events_1212 as Pa

ROOT,H,off,ROM=Pa.ROOT,Pa.H,Pa.off,Pa.ROM
Joint=Pa.Current.Base.Host.Joint
SLOTS=Pa.Current.Base.Host.SLOTS
PIN='4fa5043c6dc1f613f24be804366ea1db36c6f33a2e3bd2e3521aef92b139ade9'
OUT=ROOT/'build/sunny-joint-host-1212/receipt.json'
one=Pa.Current.Base.Host.one

HELPERS='''
JSyInit:
lda JParam
jsr SyBridge
jmp JInitDone
JSyMenu:
lda #SyOwner
jmp JMenuTag
JSyPre:
lda CrossoverMenuState
cmp #8
bne JSyPreGood
lda SoundTestKind
beq JSyPreGood
jmp JInactive
JSyPreGood:
jmp JPre
'''

MODE='''
JSyValidMode:
lda OperMode
beq JSyModeInvalid
cmp #4
rts
JSyModeInvalid:
sec
rts
'''

BRIDGE='''
.segment "SY_E_BRIDGE"
SyBridge:
php
pha
txa
pha
tya
pha
lda CurrentBankC
pha
lda #SyCTag
sta $5116
tsx
lda $0104,x
jsr SyHostDispatch
lda #$e6
sta $5115
pla
sta $5116
pla
tay
pla
tax
pla
plp
rts
.segment "SY_E_PLAY"
JSyPlay:
lda #$80
jsr SyBridge
jmp JPlayReturn
'''


def assemble_packed(source,s):
    """Pack literal host tables into its five existing source-owned slots."""
    asm=Joint.Kirby.V1.assemble
    tables=re.findall(r'(?m)^\w+:\n(?:[ \t]*\.byte[^\n]*\n)+',source)
    for table in tables:source=one(source,table,'')
    for n in range(64):
        try:a=asm(Joint.declarations(s)+source,SLOTS);break
        except AssertionError as exc:
            detail=exc.args[0]
            if not isinstance(detail,tuple)or not isinstance(detail[0],dict):
                roomy=asm(Joint.declarations(s)+source,{k:(pc,4096)for k,(pc,_)in SLOTS.items()})
                raise AssertionError(('Host code capacity',[(k,len(v),SLOTS[k][1])for k,v in roomy['images'].items()]))from exc
            row,_=detail;assert row['op']in('BEQ','BNE','BCC','BCS','BPL','BMI','BVC','BVS')
            inv=dict(BEQ='bne',BNE='beq',BCC='bcs',BCS='bcc',BPL='bmi',BMI='bpl',BVC='bvs',BVS='bvc')
            lines=source.splitlines();at=row['line']-1-Joint.declarations(s).count('\n');label='SyLong%d'%n
            lines[at]=inv[row['op']]+' '+label+'\njmp '+row['operand']+'\n'+label+':'
            source='\n'.join(lines)+'\n'
    else:raise AssertionError('Host branch bound')
    ordered=sorted(tables,key=lambda t:-t.count(','));sizes=[sum(len(line.split(','))for line in t.splitlines()[1:])for t in ordered]
    gaps={k:[pc+len(a['images'][k]),cap-len(a['images'][k])]for k,(pc,cap)in SLOTS.items()}
    def fit(i,caps):
        if i==len(sizes):return []
        seen=set()
        for j,cap in enumerate(caps):
            if cap<sizes[i]or cap in seen:continue
            seen.add(cap);rest=list(caps);rest[j]-=sizes[i];answer=fit(i+1,tuple(rest))
            if answer is not None:return[j,*answer]
        return None
    choices=fit(0,tuple(v[1]for v in gaps.values()))
    assert choices is not None,('Host table capacity',sizes,gaps)
    extra_slots={};extra=''
    for i,table in enumerate(ordered):
        slot=list(gaps)[choices[i]];pc,cap=gaps[slot];key='SY_TABLE_%d'%i
        out=asm(Joint.declarations(s)+'.segment "'+key+'"\n'+table,{key:(pc,sizes[i])})
        name=table.split(':')[0];s[name]=out['symbols'][name]
        extra_slots[key]=(pc,sizes[i]);extra+='.segment "'+key+'"\n'+table
        gaps[slot]=[pc+sizes[i],cap-sizes[i]]
    a=asm(Joint.declarations(s)+source+extra,{**SLOTS,**extra_slots})
    s.update(a['symbols'])
    return a,source+extra,extra_slots,gaps


@lru_cache(None)
def program(owner=0xf9,bridge_pc=0xfd52,host_dispatch=0xc43d,c_tag=4,e_tag=0xee):
    assert 0xf0<=owner<=0xfe and 0<=c_tag<8 and 128<=e_tag<=255
    assert 0xe000<=bridge_pc<=0xffd2
    base=Pa.program();s=dict(base['symbols'],SyOwner=owner,SyBridge=bridge_pc,JSyPlay=bridge_pc+38,
        SyHostDispatch=host_dispatch,SyCTag=c_tag,SyETag=e_tag)
    a=base['sources']['a']
    # Match installed Pa effective semantics before making any Sunny change.
    begin=a.index('lda EventMusicQueue\n',a.index('JPaPre:'));end=a.index('JPaContinue:',begin)
    retired_filter=a[begin:end]
    a=a[:begin]+'jmp JPre\n'+a[end:]
    end=a.index('JPaFallback:',a.index('JPaContinue:'))
    dead_continue=a[a.index('JPaContinue:'):end]
    assert not any('JPaContinue'in line for line in a.splitlines()if not line.startswith('JPaContinue:'))
    a=one(a,dead_continue,'')
    a=one(a,'JPaOthers:\n.byte $5e,$72,$6a,$7a\n','JPaOthers:\n.byte '+','.join('$%02x'%v for v in Pa.OTHERS)+'\n')
    # One source-funded initialization compaction: the same eight literal
    # Kirby map values0,1,2,3,8,8,8,8, with carry dead before the next SEC.
    a=one(a,'JMaps:\nlda JInitialMaps,x\nsta $7400,x','''JMaps:
txa
cpx #4
bcc JSyMapValue
lda #8
JSyMapValue:
sta $7400,x''')
    a=one(a,'JInitialMaps:\n.byte 0,1,2,3,8,8,8,8\n','')
    a=one(a,'JPaType:\ncmp #19','JPaType:\ncmp #23\nbeq JSyType\ncmp #19')
    a=one(a,'.segment "JPRE"','JSyType:\nlda #SyOwner\nrts\n.segment "JPRE"')
    # The sole source caller stores only the tag; JSyValidMode's CMP kills C
    # before any consumer. Owner/menu predicates retain all their carry code.
    assert a.count('jsr JType\n')==1 and 'jmp JType\n'not in a
    begin,end=a.index('JType:'),a.index('.segment "JPRE"')
    classifier=a[begin:end]
    carry_count=sum(classifier.splitlines().count(op)for op in('sec','clc'))
    assert carry_count==10,carry_count
    classifier=classifier.replace('sec\n','').replace('clc\n','')
    classifier=one(classifier,'bcs JTnTypeNo','bcs JPaInvalid')
    classifier=one(classifier,'JTnTypeNo:\nrts\n','')
    a=a[:begin]+classifier+a[end:]
    a=one(a,'JPre:\nlda #0\nsta JMode\njsr JType\nsta JExpectedTag\nlda OperMode\ncmp #1',
        'JPre:\nlda #0\nsta JMode\njsr JType\nsta JExpectedTag\njsr JSyValidMode')
    a=one(a,'jsr JSyValidMode\nbeq JPreActive','jsr JSyValidMode\nbcc JPreActive')
    a=one(a,'JIsOwner:\nlda OperMode\ncmp #1','JIsOwner:\njsr JSyValidMode')
    a=one(a,'jsr JSyValidMode\nbne JNotOwner','jsr JSyValidMode\nbcs JNotOwner')
    a=one(a,'lda OperMode\ncmp #1\nbne JPaFallback','jsr JSyValidMode\nbcs JPaFallback')
    a=one(a,'JInitSmb3:\ncmp #19','JInitSmb3:\ncmp #23\nbne JSyInitOther\njmp JSyInit\nJSyInitOther:\ncmp #19')
    if e_tag==s['TnETag']:
        a=one(a,'JPaOriginalE:\ncmp #19','JPaOriginalE:\ncmp #23\nbeq JSyCommitE\ncmp #19')
        a=one(a,'lda #TnETag\nbne JPaCommitBank','JSyCommitE:\nlda #SyETag\nbne JPaCommitBank')
    else:
        a=one(a,'JPaOriginalE:\ncmp #19','JPaOriginalE:\ncmp #23\nbne JSyOriginalOtherE\nlda #SyETag\nbne JPaCommitBank\nJSyOriginalOtherE:\ncmp #19')
    a=one(a,'JPaCheck:\ncmp #19','JPaCheck:\ncmp #23\nbne JSyPreOther\njmp JSyPre\nJSyPreOther:\ncmp #19')
    a=one(a,'JTnOtherPre:\nlda VvVariant','JTnOtherPre:\ncmp #18\nbeq JSyIsParodius\njmp JPaOldCall\nJSyIsParodius:\nlda VvVariant')
    a=one(a,'JPaMenuOther:\ncmp #19','JPaMenuOther:\ncmp #23\nbne JSyMenuOther\njmp JSyMenu\nJSyMenuOther:\ncmp #19')
    a=one(a,'JPaPlayChoice:\ncmp #19','JPaPlayChoice:\ncmp #23\nbne JSyPlayOther\njmp JSyPlay\nJSyPlayOther:\ncmp #19')
    a=one(a,'jsr JMenuOwner\nbcs JUniversalKeep\nlda GuestNativeEnable','''jsr JMenuOwner
bcs JUniversalKeep
lda XgAudioCharacter
cmp #SyOwner
bne JSyNoStop
lda #$81
jsr SyBridge
JSyNoStop:
lda GuestNativeEnable''')
    a=one(a,'.segment "JUNIVERSAL"',HELPERS+'.segment "JUNIVERSAL"')
    a=one(a,'.segment "JPA"',MODE+'.segment "JPA"')
    host,a,extras,gaps=assemble_packed(a,s)
    for name in('JEntry','JPre','JUniversal','JStatus','JPaPre'):assert s[name]==base['symbols'][name],name
    bridge=Joint.Kirby.V1.assemble(Joint.declarations(s)+BRIDGE,
        {'SY_E_BRIDGE':(bridge_pc,38),'SY_E_PLAY':(bridge_pc+38,8)})
    assert len(bridge['images']['SY_E_BRIDGE'])==38 and len(bridge['images']['SY_E_PLAY'])==8
    gate_source='''
.segment "SY_C38_RESIDENT"
lda SelectedCharacter
cmp #6
beq SyResidentNative
cmp #12
beq SyResidentNative
and #$fa
jmp SyOtherGate
SyResidentNative:
lda #$e6
jmp SyGateRelay
.segment "SY_C38_OTHER"
SyOtherGate:
cmp #$12
beq SyGateNative
jmp $99fe
'''
    sy=dict(s,SyGateNative=0xc94b,SyGateRelay=0xc9aa)
    gate=Joint.Kirby.V1.assemble(Joint.declarations(sy)+gate_source,
        {'SY_C38_RESIDENT':(0xdfe8,23),'SY_C38_OTHER':(0xc8f1,7)})
    return dict(base=base,symbols=s,a=host,bridge=bridge,gate=gate,
        sources=dict(a=a,bridge=BRIDGE,gate=gate_source),slots={**SLOTS,**extras},gaps=gaps,
        parameters=dict(owner=owner,bridge_pc=bridge_pc,host_dispatch=host_dispatch,c_tag=c_tag,e_tag=e_tag),
        retired_filter_source=retired_filter,retired_continue_source=dead_continue,
        external_contract='RAM4 HostDispatch preservesAXYP and public5ZP and maps5/6 before reads; leavingA5/6 is allowed. Ebridge restores hardwareA toE6. Cache must be admitted before Root removes A63raw23 vanilla rejection.')


def parent():
    raw=ROM.read_bytes();assert H(raw)==PIN
    return raw


def plan(raw,**parameters):
    raw=bytes(raw);assert H(raw)==PIN
    p=program(**parameters);base=Pa.program();prior=Pa.inverse(raw)
    rows=[]
    for key,(pc,cap)in SLOTS.items():
        old=base['a']['images'][key];at=off(102,pc)
        assert prior[at:at+len(old)]==old,(key,'Exact source parent preimage')
        blob=bytearray(b'\xea'*cap)
        for name,data in p['a']['images'].items():
            start=p['slots'][name][0]
            if pc<=start and start+len(data)<=pc+cap:blob[start-pc:start-pc+len(data)]=data
        rows.append(dict(bank=102,PC=pc,offset=at,before=raw[at:at+cap],after=bytes(blob),role=key,conditional=False))
    for key,pc,cap in(('SY_C38_RESIDENT',0xdfe8,23),('SY_C38_OTHER',0xc8f1,7)):
        at=off(38,pc);old=base['gate']['images']['TN_RESIDENT'if pc==0xdfe8 else'TN_GATE_OTHER']
        assert raw[at:at+len(old)]==old
        rows.append(dict(bank=38,PC=pc,offset=at,before=raw[at:at+cap],
            after=bytes(p['gate']['images'][key]).ljust(cap,b'\xea'),role=key,conditional=False))
    pc=p['parameters']['bridge_pc'];bank=p['parameters']['e_tag']&127
    blob=p['bridge']['images']['SY_E_BRIDGE']+p['bridge']['images']['SY_E_PLAY'];at=off(bank,pc)
    assert raw[off(110,0xfd41):off(110,0xfd52)]==bytes.fromhex('ada17d48a9b28d165120dac3688d165160')
    rows.append(dict(bank=bank,PC=pc,offset=at,before=raw[at:at+len(blob)],after=bytes(blob),role='SY_E_BRIDGE',conditional=True))
    rows.sort(key=lambda r:r['offset']);assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return tuple(rows)


def apply(raw,rows,reverse=False):
    image=bytearray(raw)
    for r in rows:
        old,new=(r['after'],r['before'])if reverse else(r['before'],r['after']);at=r['offset']
        assert image[at:at+len(old)]==old,(r['role'],'Journal preimage')
        image[at:at+len(old)]=new
    return bytes(image)


def compose(raw,**parameters):return apply(raw,plan(raw,**parameters))


def inverse(image,**parameters):
    raw=parent();out=apply(image,plan(raw,**parameters),True)
    assert H(out)==PIN
    return out


class Bus(Pa.Current.Base.Host.Bus):
    pass


def put(m,s,**fields):
    for name,value in fields.items():m[s[name]]=value


def fixture(m,pc,s,registers=(0xa5,37,91,0x61),stops=(0x7f00,),hooks=False,ancestry=False):
    c=NesMPU(memory=m,pc=pc);c.a,c.x,c.y,c.p=registers;c.sp=224;c.stPushWord(0x7eff)
    if ancestry:m[0x1e1],m[0x1e2]=0x74,0xa5
    for _ in range(20000):
        if c.pc in stops:return c
        if hooks and c.pc==s.get('SyHostDispatch',-1)and m.tags[2]==s['SyCTag']:
            m.calls.append((c.a,c.x,c.y,c.p&0xcf))
            # The external dispatcher contract preservesAXYP/publicZP. It
            # intentionally leaves a score in A; only the real Ebridge fixes
            # the return mapping. Real banked-driver proof is root-owned.
            m[0x5115]=5+(c.a&1)
            m[s['GuestNativeEnable']]=0 if c.a==0x81 else 15
            c.pc=(c.stPopWord()+1)&65535
        elif hooks and c.pc==s['JRetire']:
            c.pc=(c.stPopWord()+1)&65535
        elif hooks and c.pc==s['JCallBridge']:
            m.calls.append(('Kirby',c.a,c.x,c.y,c.p&0xcf,m[s['JParam']],m[s['JMode']]))
            c.pc=(c.stPopWord()+1)&65535
        elif hooks and c.pc in {s[k]for k in('JPaCallBridge','JFfCallBridge','JDwCallBridge','JScCall','JPiBridge','JTnBridge')}:
            name=next(k for k in('JPaCallBridge','JFfCallBridge','JDwCallBridge','JScCall','JPiBridge','JTnBridge')if s[k]==c.pc)
            m.calls.append((name,c.a,c.x,c.y,c.p&0xcf,m[s['JParam']],m[s['JMode']]))
            c.pc=(c.stPopWord()+1)&65535
        else:
            assert m[c.pc]!=0,('FixtureBRK',hex(c.pc),m.tags)
            c.step()
    raise AssertionError(('Fixture bound',hex(c.pc),m.tags))


def bridge_checks(raw,image,p):
    m=Bus(image);s=p['symbols'];cases=0
    for flags in range(256):
        for mode in(*range(12),0x80,0x81):
            oldc=(0,1,2,3,4,0x80,0xb2,0xff)[(mode+flags)%8]
            put(m,s,CurrentBank=0xe6,CurrentBankC=oldc)
            m.tags=[0xfe,0xe6,oldc,0xee];m.io=[];m.calls=[]
            before=bytes((i*17+flags)&255 for i in range(5))
            for i,v in enumerate(before):m[0xde+i]=v
            regs=(mode,(flags*37+mode)&255,(flags*53+mode)&255,flags)
            live=bytes(m[0x1e1:0x200]);smc=bytes(m[0x15a:0x17b])
            c=fixture(m,s['SyBridge'],s,regs,hooks=True)
            assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(*regs[:3],flags&0xcf,224)
            assert len(m.calls)==1 and m.calls[0][0]==mode and m.calls[0][2]==regs[2]
            assert m.calls[0][3]&0x4d==flags&0x4d
            assert m.tags==[0xfe,0xe6,oldc,0xee]
            assert(m[s['CurrentBank']],m[s['CurrentBankC']])==(0xe6,oldc)
            assert bytes(m[0xde:0xe3])==before
            assert bytes(m[0x1e1:0x200])==live and bytes(m[0x15a:0x17b])==smc
            cases+=1
    return dict(passed=True,all256P14commands=cases,allAXYP_SP_public5ZP_exact=True,
        hardware_A_E6_and_software_coherent=True,entry_C_hardware_restored_and_software_literal=True,
        true_live_stack_and_SMC33_literal=True,
        external_dispatcher_is_explicit_contract_hook=True)


def gate_checks(raw,image,p):
    s=p['symbols'];old,new=Bus(raw),Bus(image);counts=Counter();cost=Counter()
    for flags in range(256):
        for char in range(256):
            pair=[]
            for m in(old,new):
                m.tags=[0xfe,0xe6,0xa6,0xee];put(m,s,SelectedCharacter=char)
                m.io=[];m.calls=[]
                c=fixture(m,0xdfe8,s,(char,37,91,flags),stops=(0x99fe,s['JPaPre']))
                pair.append(c)
            a,z=pair;native0=char in(6,12,18,19);native1=char in(6,12,18,19,22,23)
            assert(a.pc==s['JPaPre'])==native0 and(z.pc==s['JPaPre'])==native1
            if char not in(22,23):
                if not native0:
                    for c in pair:
                        assert c.pc==0x99fe
                        c.step();c.step()
                    assert a.pc==z.pc==0x9a03
                assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(z.a,z.x,z.y,z.p&0xcf,z.sp)
                assert old.io==new.io
                counts['unchanged_registered_continuation']+=1
            else:counts['new_narrow_admission']+=1
            cost[z.processorCycles-a.processorCycles]+=1
    # Actual raw22 prefix avoids the later resident gate in registered calls.
    assert raw[off(38,0xc0ee):off(38,0xc0f5)]==bytes.fromhex('c916d0034ce2cb')
    assert raw[off(38,0xcbe2):off(38,0xcbe7)]==bytes.fromhex('a9e64cafc0')
    assert raw[off(38,0xc0af):off(38,0xc0b5)]==bytes.fromhex('8d15514c00b8')
    return dict(passed=True,all256raw256P=65536,counts=dict(counts),
        foreign_actual99FE_LDA_CMP_continuation_AXYP_SP_ordered_writes_exact=True,
        original6_12_18_19_admission_exact=True,FF22_registered_early_dispatch_literal=True,
        synthetic22_falls_back_via_JPaOldCall=True,cycle_delta_histogram=dict(cost))


def predicate_checks(raw,image,p):
    s=p['symbols'];b=p['base']['symbols'];old,new=Bus(raw),Bus(image);cases=0
    for char in range(256):
        for mode in range(4):
            for flags in(0x20,0x61,0xa5,0xff):
                for m in(old,new):
                    m.tags=[0xfe,0xe6,0xa6,0xee]
                    put(m,s,SelectedCharacter=char,OperMode=mode,RgAudioCharacter=char,
                        XgAudioCharacter=0xf9 if char==23 else 0xf3,TnVariant=0,VvVariant=1,
                        PitVariant=0,DarkwingVariant=1,FmAlts=0)
                a=fixture(old,b['JIsOwner'],b,(37,71,93,flags))
                z=fixture(new,s['JIsOwner'],s,(37,71,93,flags))
                if char!=23 and mode==1:assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(z.a,z.x,z.y,z.p&0xcf,z.sp),(char,mode,flags)
                assert bool(z.p&1)==(mode in(1,2,3)and char in(17,27,23))
                cases+=1
    calls=[r for r in p['a']['instructions']if r['op']=='JSR'and r.get('operand')==s['JType']]
    assert len(calls)==1 and s['JPre']<=calls[0]['pc']<s['JPreActive']
    return dict(passed=True,owner_predicate_cases=cases,foreign_mode1_AXYP_SP_cases=1020,
        all_registered_fullrole_native_families_modes1_2_3=True,title0_not_owned=True,
        mode2_3_new_owner_admission_is_intentional_lifecycle_fix=True,sole_private_Type_caller_PC=calls[0]['pc'],
        Type_carry_killed_by_actual_valid_mode_CMP_before_any_consumer=True,
        raw_Type_carry_is_intentionally_not_a_public_contract=True)


def prior_controls(raw,image,p):
    s=p['symbols'];b=p['base']['symbols'];old,new=Bus(raw),Bus(image);prefix_cases=0;init_cases=0
    for char in range(256):
        for flags in range(256):
            for m in(old,new):
                m.tags=[0xfe,0xe6,0xa6,0xee]
                put(m,s,SelectedCharacter=char,OperMode=1,TnVariant=0,VvVariant=1,
                    DarkwingVariant=1,PitVariant=0,FmAlts=0)
            a=fixture(old,b['JPre'],b,(37,71,93,flags),stops=(b['JPreActive']+6,b['JInactive']))
            z=fixture(new,s['JPre'],s,(37,71,93,flags),stops=(s['JPreActive']+6,s['JInactive']))
            if char!=23:
                assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(z.a,z.x,z.y,z.p&0xcf,z.sp)
                assert old[s['JExpectedTag']]==new[s['JExpectedTag']]
            else:assert new[s['JExpectedTag']]==0xf9
            prefix_cases+=1
    def app(m):return bytes(m[:0x100])+bytes(m[0x200:0x8000])
    # Every source-valid host Init table index in the prior native families.
    # External unchanged player bridges are registered cut points: compare
    # their complete inputs, then their caller's complete returned state.
    families=[(13,0,12),(13,1,12),(17,0,12),(27,0,12),(22,0,12),
        (12,1,12),(12,0,7),(6,0,5),(6,1,5),(18,1,12),(18,2,12),(18,3,12),
        (19,0,12),(19,1,12),(19,2,12),(19,3,12)]
    for char,variant,count in families:
        for request in range(1,count+1):
            for flags in(0x20,0x61,0xa5,0xff):
                pair=[]
                for m,sy in((old,b),(new,s)):
                    # The source init deliberately clears these shared music
                    # images. Start both sides from the same nonzero values.
                    list.__setitem__(m,slice(0x7000,0x7800),bytes([0xa7])*0x800)
                    m.tags=[0xfe,0xe6,0xa6,0xed];m.calls=[];m.io=[]
                    tag={13:0xf2,17:0xf3,27:0xf3,22:0xf4,6:0xf6,18:0xf0,19:0xf8}.get(char,0xf5 if variant else 0xf7)
                    put(m,s,SelectedCharacter=char,OperMode=1,KbVariant=variant,
                        TnVariant=variant if char==19 else 0,VvVariant=variant if char==18 else 1,
                        DarkwingVariant=variant if char==12 else 1,PitVariant=variant if char==6 else 0,
                        XgAudioSelection=variant,RgAudioRequest=request,JExpectedTag=tag,
                        FmAlts=0,CurrentBank=0xe6,CurrentBankC=0xa6)
                    c=fixture(m,sy['JInitTrack'],sy,(37,71,93,flags),hooks=True)
                    pair.append((c.a,c.x,c.y,c.p&0xcf,c.sp,app(m),m.tags[:],m.calls[:],m.io[:]))
                assert pair[0]==pair[1],('PriorInit',char,variant,request,flags,pair[0][:5],pair[1][:5],pair[0][7:],pair[1][7:])
                init_cases+=1
    return dict(passed=True,all256raw256P_private_Type_registered_prefix_cases=prefix_cases,
        source_valid_prior_family_Init_pairs=init_cases,
        compared_families='Kirby/Meta,SMB3Mario/Bowser,FF,Darkwing/Scrooge,Pit/GBPit,Octopus/Twinbee/Pentarou,TMNT',
        full_API_inputs_returned_AXYP_SP_all_nonstack_RAM_mapper_tags_ordered_IO_exact=True,
        Kirby_eight_initial_maps_and_all_Pa_effective12cue_inputs_exact=True,
        actual_external_player_execution_not_repeated=True)


def lifecycle_checks(image,p):
    s=p['symbols'];m=Bus(image);m.calls=[]
    put(m,s,CurrentBank=0xe6,CurrentBankC=0xa6,SelectedCharacter=23,OperMode=1,
        CrossoverMenuState=0,SoundTestKind=0,GamePauseStatus=0,RgAudioCharacter=255,
        XgAudioCharacter=255,GuestNativeEnable=0,GuestCombinedEnable=0,
        AreaMusicQueue=1,EventMusicQueue=0,GuestMixMask=0)
    def pre(**fields):
        put(m,s,**fields);m.tags[1]=0xe6;m.tags[3]=0xee
        fixture(m,s['JPaPre'],s,hooks=True)
        assert m.tags[1]==0xe6 and m.tags[2]==m[s['CurrentBankC']]
    pre();assert m.calls[-1][0]==0 and m[s['XgAudioCharacter']]==0xf9
    assert all(m[s[name]]==0 for name in('AreaMusicQueue','EventMusicQueue','Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue'))
    roles=set()
    for i in range(7):
        pre(AreaMusicQueue=1<<i,EventMusicQueue=0);assert m.calls[-1][0]==i;roles.add(i)
    events=(8,9,10,11,9,10,12)
    for i,role in enumerate(events):
        pre(AreaMusicQueue=0,EventMusicQueue=1<<i);assert m.calls[-1][0]==role-1;roles.add(role-1)
    assert roles==set(range(12))
    pre();assert m[s['XgAudioStatus']]&128
    before=len(m.calls)
    fixture(m,s['JStatus'],s,stops=(s['JPlayReturn'],s['JPoll']),hooks=True,ancestry=True)
    assert len(m.calls)==before+1 and m.calls[-1][0]==0x80 and not m[s['XgAudioStatus']]&128
    before=len(m.calls)
    fixture(m,s['JStatus'],s,stops=(s['JPoll'],),hooks=True,ancestry=True)
    assert len(m.calls)==before,'Standalone poll must not tick again'
    pre(GamePauseStatus=1)
    assert len(m.calls)==before and m[s['XgAudioEvent']]==1 and not m[s['XgAudioStatus']]&128
    pre(GamePauseStatus=0);assert len(m.calls)==before and m[s['XgAudioStatus']]&128
    pre(OperMode=2,EventMusicQueue=8);assert m.calls[-1][0]==10
    c=fixture(m,s['JIsOwner'],s);assert c.p&1
    pre(OperMode=3,EventMusicQueue=2);assert m.calls[-1][0]==8
    c=fixture(m,s['JIsOwner'],s);assert c.p&1
    for mode,event,role in((2,8,10),(3,2,8)):
        pre(SelectedCharacter=18,VvVariant=1,OperMode=mode,EventMusicQueue=event)
        assert m.calls[-1][0]=='JPaCallBridge'and m.calls[-1][5]==Pa.OTHERS[role-1]
    pre(SelectedCharacter=23,OperMode=1,CrossoverMenuState=8,SoundTestKind=1,XgAudioCharacter=23)
    assert m[s['GuestNativeEnable']]==0
    put(m,s,OperMode=1,CrossoverMenuState=0,SelectedCharacter=0,RgAudioCharacter=23,XgAudioCharacter=0xf9)
    m.tags[3]=0xee
    before=len(m.calls);fixture(m,s['JUniversal'],s,stops=(0xf063,),hooks=True)
    assert len(m.calls)==before+1 and m.calls[-1][0]==0x81
    assert m[s['XgAudioCharacter']]==255 and m.tags[3]==255
    return dict(passed=True,all12_role_requests=sorted(roles),seven_event_queue_bits=True,
        cold_init_owner_commit=True,one_armed_late_update_and_zero_duplicate_poll_updates=True,
        pause_resume_no_reinit=True,Sunny_and_Parodius_victory2_gameover3=True,music_menu_SFX_kind_no_init=True,
        owner_handoff_explicit_Stop81_before_release=True,
        external_C4_driver_is_a_contract_hook_not_real_source_playback=True)


def operating_mode_and_menu_checks(image,p):
    s=p['symbols'];m=Bus(image);cases=0
    families=[(13,0,0xf2),(13,1,0xf2),(17,0,0xf3),(27,0,0xf3),(22,0,0xf4),
        (12,1,0xf5),(12,0,0xf7),(6,0,0xf6),(6,1,0xf6),(18,1,0xf0),(18,2,0xf0),(18,3,0xf0),
        (19,0,0xf8),(19,1,0xf8),(19,2,0xf8),(19,3,0xf8),(23,0,0xf9)]
    for char,variant,tag in families:
        for mode in(0,1,2,3,4,255):
            put(m,s,SelectedCharacter=char,RgAudioCharacter=char,XgAudioCharacter=tag,
                OperMode=mode,KbVariant=variant,DarkwingVariant=variant if char==12 else 1,
                PitVariant=variant if char==6 else 0,VvVariant=variant if char==18 else 1,
                TnVariant=variant if char==19 else 0,XgAudioSelection=variant,FmAlts=0)
            c=fixture(m,s['JIsOwner'],s)
            assert bool(c.p&1)==(mode in(1,2,3)),(char,variant,mode)
            cases+=1
    for kind in(0,1):
        for playing in(0,1):
            for owner in(0xf9,0xff):
                put(m,s,CrossoverMenuState=8,SoundTestKind=kind,SoundTestPlaying=playing,
                    SoundTestReserved=23,RgAudioCharacter=23,XgAudioCharacter=owner)
                c=fixture(m,s['JMenuOwner'],s)
                assert bool(c.p&1)==(kind==0 and playing==1 and owner==0xf9)
    text=(ROOT/'src/game.s').read_text()
    tree=text.split('.proc OperModeExecutionTree',1)[1].split('.endproc',1)[0]
    assert '.word TitleScreenMode\n  .word GameMode\n  .word VictoryMode\n  .word GameOverMode'in tree
    gameover=text.split('.proc SetupGameOver',1)[1].split('.endproc',1)[0]
    victory=text.split('.proc SetupVictoryMode',1)[1].split('.endproc',1)[0]
    assert 'lda #GameOverMusic'in gameover and 'sta EventMusicQueue'in gameover
    assert 'lda #EndOfCastleMusic'in victory and 'sta EventMusicQueue'in victory
    return dict(passed=True,all_prior_native_owner_variants_and_Sunny_modes=cases,
        music_menu_owner_kind_playing_tag_matrix=8,game_source_SHA256=H(text.encode()),
        actual_source_mode_tree=['Title0','Game1','Victory2','GameOver3'],
        actual_source_GameOver_and_castle_queues_bound=True,
        intended_change='Registered full-role native music remainsowned/ticks in actual victory2 andgameover3. Title0 remainsvanilla. Pit/Scrooge ingress retains its existing source-specific legacy-event fallback.')


def main():
    q=dict(passed=False,source_only=True,installed=False,ROM_files=0)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=parent();p=program();rows=plan(raw);image=compose(raw);assert inverse(image)==raw
        q.update(parent_SHA256=H(raw),memory_only_candidate_SHA256=H(image),
            source_SHA256=H(Path(__file__).read_bytes()),sizes={k:len(v)for k,v in p['a']['images'].items()},
            gaps=p['gaps'],bridge_bytes=len(p['bridge']['images']['SY_E_BRIDGE']),
            E_latePlay_bytes=len(p['bridge']['images']['SY_E_PLAY']),private_dead_Type_carry_bytes=10,
            journal=[dict(bank=r['bank'],PC=r['PC'],bytes=len(r['before']),before_SHA256=H(r['before']),after_SHA256=H(r['after']),conditional=r['conditional'])for r in rows],
            inverse_exact=True,external_contract=p['external_contract']);save()
        q['bridge']=bridge_checks(raw,image,p);save()
        q['gate']=gate_checks(raw,image,p);save()
        q['owner_predicates']=predicate_checks(raw,image,p);save()
        q['prior_controls']=prior_controls(raw,image,p);save()
        q['lifecycle']=lifecycle_checks(image,p);save()
        q['operating_modes_and_menu']=operating_mode_and_menu_checks(image,p);save()
        q.update(passed=True,qualification='Source host/gate/bridge contract fixtures only; actual banked RAM4 driver, bootstrap, realNMI/IRQ and native all-family comparisons remain root-owned.',
            limitations=['No A63 Sunny admission row, cache/header/CHR/bootstrap row, AudioTest row or player bytes are installed by this component.',
                'Actual C4 player uses explicit hooks in these host fixtures; its genuine 5/6 mapping-before-read correction must be independently source-qualified before integration.',
                'Unchanged captured families need the root combined realNMI/native comparison; this receipt does not claim all101 source playback equivalence.'])
        q['development_negatives']=['Initial inner-dispatch fixture incorrectly required originalX/NZ; inputA is the command, while outer returnAXYP is exact.',
            'Initial pause fixture incorrectly expected GuestNativeEnable0 beforeGuestAudioFinish; existing host retains the resumeimage while disarminglatePlay.',
            'SEC/SBC mode-range draft changedV and was rejected; final LDA/BEQ/CMP predicate preservesV/D/I.',
            'A102 table allocation initially failed; source-only privateType carry/duplicateRTS retirement and8BE110latePlaytail funded exact existing slots.']
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('SUNNY_JOINT_HOST',q.get('passed'),H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
