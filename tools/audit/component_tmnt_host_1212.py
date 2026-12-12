"""Relocatable TMNT host/admission prototype over the 49c43b0f nightly.

The C50 helper and E110 trampoline are conditional integration components.
No player, score reader, sample bytes, ROM file or installed-file writer.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json
import traceback
from py65.devices.mpu6502 import MPU

import compose_scrooge_host_1212 as Base
import compose_wwf_continuous_1212 as Current
from verify_native_relocation import NesMPU

ROOT,H,off,Joint,one=Base.ROOT,Base.H,Base.off,Base.Joint,Base.one
PARENT='49c43b0fa56d658f24d90db10f95c3d694e3bd48c547862752910734a3b2b5f8'
OUT=ROOT/'build/tmnt-host-1212/receipt.json'
ROLES=('normal','water','underground','castle','bonus','intro','star','die','game_over','win','win_castle','hurry')
TRACKS=(2,5,3,10,8,1,7,14,16,13,11,6)
SLOTS=Base.SLOTS

BRIDGE='''
.segment "TN_E_BRIDGE"
JTnBridge:
lda CurrentBankC
pha
lda #TnCTag
sta $5116
jsr TnHostDispatch
pla
sta $5116
rts
'''

HELPER='''
.segment "TN_HOST_HELPER"
TnHostDispatch:
ldx #13
TnHostBorrow:
lda $de,x
pha
dex
bpl TnHostBorrow
lda JMode
cmp #TnInitMode
bne TnHostNotInit
lda #0
ldx #0
TnHostClear:
sta $7400,x
inx
cpx #188
bne TnHostClear
ldx JParam
lda TnHostTracks,x
jsr TnNativeInit
jmp TnHostReturn
TnHostNotInit:
cmp #TnPlayMode
bne TnHostPoll
lda #0
jsr TnNativePlay
jmp TnHostReturn
TnHostPoll:
jsr TnNativePoll
TnHostReturn:
ldx #0
TnHostRestore:
pla
sta $de,x
inx
cpx #14
bne TnHostRestore
lda #$e6
sta $5115
rts
TnHostTracks:
'''


@lru_cache(None)
def program(owner=0xf8,bridge_pc=0xfd41,helper_pc=0xc3da,helper_capacity=0xc76f-0xc3da,
            c_tag=0xb2,e_tag=0xee,init_pc=0xddc5,play_pc=0xde80,poll_pc=0xdf57,
            modes=(14,15,16),relay_pc=0xc9aa,raw19_pc=0xc94b):
    assert 0xf0<=owner<=0xfe and len(set(modes))==3 and all(0<=x<255 for x in modes)
    p=Base.program()
    s=dict(p['symbols'],TnOwner=owner,TnCTag=c_tag,TnETag=e_tag,
           TnInitMode=modes[0],TnPlayMode=modes[1],TnPollMode=modes[2],
           TnNativeInit=init_pc,TnNativePlay=play_pc,TnNativePoll=poll_pc)
    s['TnVariant']=Joint.Old.T.W.address(Joint.Old.T.W.Symbols.bundle(),'TnVariant')
    assert s['TnVariant']==0x5fe6
    asm=Joint.Kirby.V1.assemble
    helper_source=HELPER+'.byte '+','.join(str(t-1)for t in TRACKS)+'\n'
    helper=asm(Joint.declarations(s)+helper_source,{'TN_HOST_HELPER':(helper_pc,helper_capacity)})
    s.update(helper['symbols'])
    bridge=asm(Joint.declarations(s)+BRIDGE,{'TN_E_BRIDGE':(bridge_pc,0xfd80-bridge_pc)})
    s.update(bridge['symbols'])
    a=p['sources']['a']
    a=one(a,'JType:\nlda SelectedCharacter','JType:\nlda SelectedCharacter\ncmp #19\nbeq JTnType')
    a=one(a,'.segment "JPRE"','''JTnType:
lda TnVariant
cmp #4
bcs JTnTypeNo
lda #TnOwner
sec
rts
JTnTypeNo:
clc
rts
.segment "JPRE"''')
    a=one(a,'JInitSmb3:\ncmp #6','JInitSmb3:\ncmp #19\nbne JTnInitOther\njmp JTnInit\nJTnInitOther:\ncmp #6')
    a=one(a,'JPaOriginalE:\ncmp #12','''JPaOriginalE:
cmp #19
bne JTnOriginalE
lda #TnETag
bne JPaCommitBank
JTnOriginalE:
cmp #12''')
    a=one(a,'JPoll:\n','''JPoll:
lda SelectedCharacter
cmp #19
bne JTnPollOld
lda #TnPollMode
sta JMode
jsr JTnBridge
tsx
JTnPollOld:
''')
    a=one(a,'jsr JIsOwner\nbcc JStatusOld','jsr JIsOwner\nbcs JTnStatusOwned\njmp JStatusOld\nJTnStatusOwned:')
    # The existing JPRE section is tight. Its init tail lives after the
    # unconditional status exit, rather than enlarging the init section.
    a=one(a,'.segment "JPA"','''JTnInit:
lda #TnInitMode
sta JMode
jsr JTnBridge
jmp JInitDone
.segment "JPA"''')
    a=one(a,'JPaPre:\nlda SelectedCharacter\ncmp #6','''JPaPre:
lda SelectedCharacter
cmp #19
bne JTnOtherPre
lda TnVariant
cmp #4
bcs JTnOldPre
jmp JPre
JTnOldPre:
jmp JPaOldCall
JTnOtherPre:
cmp #6''')
    a=one(a,'JPaMenuOther:\ncmp #22','JPaMenuOther:\ncmp #19\nbne JTnMenuOther\njmp JTnMenu\nJTnMenuOther:\ncmp #22')
    a=one(a,'JPaPlayChoice:\ncmp #22','''JPaPlayChoice:
cmp #19
bne JTnOtherPlay
lda #TnPlayMode
sta JMode
jsr JTnBridge
jmp JPlayReturn
JTnOtherPlay:
cmp #22''')
    a+='\nJTnMenu:\nlda #TnOwner\njmp JMenuTag\n'
    host=asm(Joint.declarations(s)+a,SLOTS)
    s.update(host['symbols'])
    # All old entry addresses remain stable; internal call sites are rebuilt.
    for k in ('JEntry','JPre','JUniversal','JStatus','JPaPre'):
        assert s[k]==p['symbols'][k],k
    # Two seven-byte skipped EA islands keep the resident inside 23B.
    gate_source='''
.segment "TN_RESIDENT"
lda SelectedCharacter
cmp #6
beq TnResidentNative
cmp #12
beq TnResidentNative
cmp #18
beq TnResidentNative
jmp TnGateOther
TnResidentNative:
lda #$e6
jmp TnGateRelay
.segment "TN_GATE_OTHER"
TnGateOther:
cmp #19
beq TnGate19
jmp $99fe
.segment "TN_GATE_RELAY"
TnGateRelay:
sta $5115
jmp JPaPre
.segment "TN_GATE_19"
TnGate19:
lda #$e6
jmp TnGateRelay
'''
    s.update(TnGateRelay=relay_pc,TnGate19=raw19_pc)
    gate=asm(Joint.declarations(s)+gate_source,{'TN_RESIDENT':(0xdfe8,23),
        'TN_GATE_OTHER':(0xc8f1,7),'TN_GATE_RELAY':(relay_pc,7),'TN_GATE_19':(raw19_pc,7)})
    s.update(gate['symbols'])
    return dict(symbols=s,a=host,helper=helper,bridge=bridge,gate=gate,
                sources=dict(a=a,helper=helper_source,bridge=BRIDGE,gate=gate_source),
                parameters=dict(owner=owner,bridge_pc=bridge_pc,helper_pc=helper_pc,
                    helper_capacity=helper_capacity,c_tag=c_tag,e_tag=e_tag,init_pc=init_pc,
                    play_pc=play_pc,poll_pc=poll_pc,modes=modes,relay_pc=relay_pc,raw19_pc=raw19_pc))


def parent():
    image=Current.ROM.read_bytes()
    return image if H(image)==PARENT else Current.compose(Current.parent())


def plan(raw,**parameters):
    assert H(raw)==PARENT
    p=program(**parameters);rows=[]
    old=Base.program()
    for seg,blob in p['a']['images'].items():
        pc,cap=SLOTS[seg];at=off(102,pc)
        prior=bytes(old['a']['images'][seg])
        assert raw[at:at+len(prior)]==prior,(seg,'Current A102 source preimage')
        assert len(blob)<=cap
        rows.append(dict(bank=102,PC=pc,offset=at,before=raw[at:at+cap],
            after=bytes(blob).ljust(cap,b'\xea'),role=seg,conditional=False))
    for seg,(pc,expected)in dict(TN_RESIDENT=(0xdfe8,bytes.fromhex('ad0260c906f00bc90cf007c912f0034cfe99a9e64cf1c8')),
            TN_GATE_OTHER=(0xc8f1,bytes.fromhex('8d15514c60beea')),
            TN_GATE_RELAY=(parameters.get('relay_pc',0xc9aa),b'\xea'*7),
            TN_GATE_19=(parameters.get('raw19_pc',0xc94b),b'\xea'*7)).items():
        blob=bytes(p['gate']['images'][seg]);at=off(38,pc)
        assert raw[at:at+len(expected)]==expected,(seg,'Gate preimage')
        rows.append(dict(bank=38,PC=pc,offset=at,before=expected,
            after=blob.ljust(len(expected),b'\xea'),role=seg,conditional=False))
    # These rows require root's independent read-ownership/retirement grant.
    for bank,key,obj in ((50,'TN_HOST_HELPER',p['helper']),(110,'TN_E_BRIDGE',p['bridge'])):
        blob=bytes(obj['images'][key]);pc=next(r['pc']for r in obj['instructions']if r['segment']==key);at=off(bank,pc)
        rows.append(dict(bank=bank,PC=pc,offset=at,before=raw[at:at+len(blob)],after=blob,
            role=key,conditional=True))
    rows.sort(key=lambda r:r['offset'])
    assert all(r['offset']+len(r['after'])<=t['offset']for r,t in zip(rows,rows[1:]))
    return tuple(rows)


def apply_rows(image,rows,reverse=False):
    out=bytearray(image)
    for r in rows:
        a=r['offset'];before,after=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        assert out[a:a+len(before)]==before,(r['role'],'Journal preimage')
        out[a:a+len(after)]=after
    return bytes(out)


def compose(raw,**parameters):
    return apply_rows(raw,plan(raw,**parameters))


def inverse(image,**parameters):
    # Recover current source-backed parent in memory; never write it.
    raw=parent();rows=plan(raw,**parameters)
    recovered=apply_rows(image,rows,True)
    assert H(recovered)==PARENT and compose(recovered,**parameters)==image
    return recovered


class Bus(list):
    """Actual 6502 host fixture; external Init/Play/Poll hooks are explicit."""
    def __init__(self,raw):
        super().__init__([0]*65536);self.raw=raw;self.tags=[0xfe,0xe6,0xa6,0xee];self.io=[];self.calls=[];self.status=0x10
    def __getitem__(self,at):
        if isinstance(at,int):
            if at==0x4015:return self.status
            if 0x8000<=at:return self.raw[off(self.tags[(at-0x8000)//8192]&127,at)]
        return list.__getitem__(self,at)
    def __setitem__(self,at,value):
        if isinstance(at,slice):return list.__setitem__(self,at,value)
        value&=255
        if 0x5114<=at<=0x5117:self.tags[at-0x5114]=value;self.io.append((at,value))
        elif 0x4000<=at<=0x4017:self.io.append((at,value))
        return list.__setitem__(self,at,value)


def execute(m,pc,s,registers=(0xa5,37,91,0x20),stop=(0x7f00,),hooks=False):
    c=NesMPU(memory=m,pc=pc);c.a,c.x,c.y,c.p=registers;c.sp=0xe0;c.stPushWord(0x7eff)
    api={s['TnNativeInit']:'Init',s['TnNativePlay']:'Play',s['TnNativePoll']:'Poll'}
    for _ in range(20000):
        if c.pc in stop:return c
        if hooks and c.pc in api and m.tags[2]==s['TnCTag']:
            kind=api[c.pc];m.calls.append((kind,c.a,m.tags[3],bytes(m[0xde:0xec])))
            if kind=='Init':assert bytes(m[0x7400:0x74bc])==bytes(188)
            # Stand-in only for external player contracts. Mutate every
            # loan byte and mapper A, as the actual player does.
            if kind!='Poll':
                for at in range(0xde,0xec):m[at]=(at*17+c.a)&255
                m[0x5114]=0xe8;m[0x5115]=0xeb;m[0x5114]=0xfe
                m[s['GuestNativeEnable']]=31
            else:
                if not m.status&16:m[s['GuestNativeEnable']]&=15;m[s['GuestCombinedEnable']]&=15
            c.pc=(c.stPopWord()+1)&65535
        elif hooks and c.pc==s['JRetire']:
            # Retire remains source-literal; no previous private player is
            # installed in these isolated host API fixtures.
            c.pc=(c.stPopWord()+1)&65535
        else:c.step()
    raise AssertionError(('Host fixture bound',hex(c.pc)))


def gate_checks(raw,image,p):
    totals=Counter();s=p['symbols']
    assert raw[off(38,0xc948):off(38,0xc952)]==bytes.fromhex('4ce0c1')+b'\xea'*7
    assert raw[off(38,0xc9a7):off(38,0xc9b1)]==bytes.fromhex('4cb1c9')+b'\xea'*7
    # Raw words also occur across an opcode/operand and inside Bill data.
    # Classify them against actual reachable local instruction boundaries.
    b=raw[off(38,0xc000):off(38,0xc000)+8192]
    words=[(i,v)for v in(*range(0xc94b,0xc952),*range(0xc9aa,0xc9b1))for i in range(8191)if b[i:i+2]==v.to_bytes(2,'little')]
    assert words==[(0x22c,0xc94e),(0x228,0xc9aa),(0x1112,0xc9ac)],words
    assert b[0x228:0x22e]==bytes.fromhex('aac908904ec9')
    todo=[0xc854,0xc1c2,0xc1e0]
    heads={};sizes=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
    padding=set((*range(0xc94b,0xc952),*range(0xc9aa,0xc9b1)))
    while todo:
        pc=todo.pop()
        if pc in heads or not 0xc000<=pc<0xcbe8:continue
        op,mode=MPU.disassemble[b[pc-0xc000]];n=sizes[mode]
        assert op not in('BRK','???'),('Local code root',hex(pc),op)
        assert not padding.intersection(range(pc,pc+n)),('Old padding fetch',hex(pc))
        v=b[pc-0xc000+1]if n==2 else int.from_bytes(b[pc-0xc000+1:pc-0xc000+3],'little')if n==3 else None
        heads[pc]=(op,mode,v)
        if mode=='rel':todo.extend((pc+n,pc+2+(v-256 if v&128 else v)))
        elif op in('JMP','JSR'):
            assert mode=='abs',('Indirect local code',hex(pc))
            todo.append(v)
            if op=='JSR':todo.append(pc+n)
        elif op not in('RTS','RTI'):todo.append(pc+n)
        if mode in('abs','abx','aby')and op not in('JSR','JMP'):
            assert not padding.intersection(range(v,v+(256 if mode in('abx','aby')else 1))),('Padding reader',hex(pc))
    assert 0xc228 in heads and heads[0xc228][0]=='TAX' and 0xc22b in heads and heads[0xc22b][1]=='rel'
    for who in range(256):
        for flags in range(256):
            pair=[]
            for code in(raw,image):
                m=Bus(code);m.tags[1]=0xd7;m[0x6002]=who;m[0x145]=0xb2
                c=execute(m,0xdfe8,s,(0xa5,37,91,flags),stop=(0xbe60,0xc854,0xb800))
                pair.append((c,m))
            (a,ma),(z,mz)=pair
            assert(a.x,a.y,a.sp,ma[0x145],bytes(ma[0x1df:0x200]))==(z.x,z.y,z.sp,mz[0x145],bytes(mz[0x1df:0x200]))
            if who==19:
                assert(a.pc,z.pc,z.a,mz.tags[1])==(0xc854,0xbe60,0xe6,0xe6)
                totals['new_raw19']+=1
            else:
                assert(a.pc,a.a,a.p,ma.tags,ma.io)==(z.pc,z.a,z.p,mz.tags,mz.io),(who,flags)
                totals['old_path_exact']+=1
            totals['cycle_delta_'+str(z.processorCycles-a.processorCycles)]+=1
    return dict(totals),dict(padding_bytes=14,no_absolute_target_words=True,
        literal_preceding_unconditional_JMP=True,local_CFG_heads=len(heads),
        raw_word_candidates=3,opcode_operand_crossings=2,Bill_array_word=1,
        arbitrary_indirect_read_ownership_qualified=False)


def adapter_checks(image,p):
    s=p['symbols'];counts=Counter();m=Bus(image)
    def field(name,value):m[s[name]]=value
    field('CurrentBankC',0xa6)
    for variant in range(4):
        field('SelectedCharacter',19);field('TnVariant',variant);field('OperMode',1)
        for role,track in enumerate(TRACKS):
            for mode,kind in zip(p['parameters']['modes'],('Init','Play','Poll')):
                m.tags=[0xfe,0xe6,0xa6,0xee];m.calls=[];m.io=[]
                field('JParam',role);field('JMode',mode)
                seed=bytes((n*37+variant*11+role)&255 for n in range(14));m[0xde:0xec]=seed
                saved=bytes(m[0x15a:0x17b]);c=execute(m,s['JTnBridge'],s,hooks=True)
                assert m.calls[0][0:3]==(kind,track-1 if kind=='Init'else 0 if kind=='Play'else mode,0xee)
                assert bytes(m[0xde:0xec])==seed and m.tags==[0xfe,0xe6,0xa6,0xee]
                assert m[s['CurrentBankC']]==0xa6 and bytes(m[0x15a:0x17b])==saved and m[s['TnVariant']]==variant
                counts[kind]+=1
        # Actual shared admission and queue/role decoding; the previous
        # owner's retirement call alone is stubbed, as declared above.
        for area,event,role in [(1<<n,0,n)for n in range(7)]+[(0,1<<n,r-1)for n,r in enumerate((8,9,10,11,9,10,12))]:
            m.tags=[0xfe,0xe6,0xa6,0xee];m.calls=[]
            for name,value in dict(SelectedCharacter=19,TnVariant=variant,OperMode=1,
                    XgAudioCharacter=255,RgAudioCharacter=255,AreaMusicQueue=area,
                    EventMusicQueue=event,GamePauseStatus=0,CrossoverMenuState=0).items():field(name,value)
            execute(m,s['JPaPre'],s,hooks=True)
            assert m.calls and m.calls[-1][:2]==('Init',TRACKS[role]-1)
            assert m[s['XgAudioCharacter']]==p['parameters']['owner'] and m[s['RgAudioCharacter']]==19
            assert m.tags[3]==p['parameters']['e_tag'] and m[s['TnVariant']]==variant
            assert m[s['AreaMusicQueue']]==m[s['EventMusicQueue']]==0
            counts['shared_cue']+=1
        for playing in(0,1):
            for kind in(0,1):
                for name,value in dict(CrossoverMenuState=8,SoundTestPlaying=playing,
                        SoundTestKind=kind,SoundTestReserved=19,RgAudioCharacter=19,
                        XgAudioCharacter=p['parameters']['owner']).items():field(name,value)
                c=execute(m,s['JMenuOwner'],s)
                assert bool(c.p&1)==bool(playing and not kind)
                counts['menu']+=1
    return dict(counts)


def actual_player_checks(image,p):
    """Run the existing authenticated player with its two raw score fixtures.

    This adds host adapter evidence, not root's new packed reader or lease.
    """
    import study_tmnt_player_1212 as Player
    pp=Player.program();M=Player.M;T=M.T;s=p['symbols']
    assert pp['APIs']==dict(Init=s['TnNativeInit'],Play=s['TnNativePlay'],Poll=s['TnNativePoll'])
    assert p['helper']['images']['TN_HOST_HELPER']==image[off(50,p['parameters']['helper_pc']):off(50,p['parameters']['helper_pc'])+82]
    class ActualBus(Bus):
        def __init__(self):
            super().__init__(image);self.port=True;self.events=[];self.physical=[];self.polling=False;self.status_reads=0
            self.c_view=bytearray(pp['view']);at=p['parameters']['helper_pc']-0xc000
            self.c_view[at:at+82]=p['helper']['images']['TN_HOST_HELPER']
        def __getitem__(self,at):
            if isinstance(at,int):
                if at==0x4015:self.status_reads+=1
                if 0x8000<=at<0xa000 and self.tags[0]==pp['tags'][0]:return pp['raw_images'][0][at-0x8000]
                if 0xa000<=at<0xc000 and self.tags[1]==pp['tags'][1]:return pp['raw_images'][1][at-0xa000]
                if 0xc000<=at<0xe000 and self.tags[2]==s['TnCTag']:return self.c_view[at-0xc000]
            return super().__getitem__(at)
        def __setitem__(self,at,value):
            if isinstance(at,int):
                a=s['GuestNativeApu']
                if a<=at<a+16:self.events.append((0x4000+at-a,value))
                elif at==s['GuestNativeEnable']and not self.polling:self.events.append((0x4015,value))
                elif 0x4010<=at<=0x4013:
                    self.events.append((at,(value-0xf2)&255 if at==0x4012 else value));self.physical.append((at,value))
                elif at==0x4015:self.physical.append((at,value))
            return super().__setitem__(at,value)
    _,_,data,_=T.original();calls=0;intents=0;polls=0;max_cycles=0
    for role,track in enumerate(TRACKS):
        m=ActualBus();old=T.Memory(data);m[s['CurrentBankC']]=0xa6
        m[3],m[4]=0xa7,0x59;m[0x7400:0x74bc]=b'\xa5'*188
        for tick in range(17):
            m[s['JMode']]=p['parameters']['modes'][0 if not tick else 1]
            m[s['JParam']]=role;m[s['GuestMixMask']]=(0,8,15,255)[tick&3]
            loan=bytes((n*37+role+tick)&255 for n in range(14));m[0xde:0xec]=loan
            m.events=[];m.physical=[]
            T.call(old,0xc000 if not tick else 0x8644,track-1 if not tick else 0)
            c=execute(m,s['JTnBridge'],s,registers=(0,0,0,0x20))
            assert T.projected(old)==T.projected(m),('Actual player canonical188',role,tick)
            assert old.events==m.events,('Actual player ordered intents',role,tick,old.events,m.events)
            assert bytes(m[0xde:0xec])==loan and(m[3],m[4])==(0xa7,0x59)
            assert m.tags==[0xfe,0xe6,0xa6,0xee]and m[s['CurrentBankC']]==0xa6
            calls+=1;intents+=len(m.events);max_cycles=max(max_cycles,c.processorCycles)
    m=ActualBus();m[s['CurrentBankC']]=0xa6;m.polling=True
    for enable in range(256):
        for status in(0,16,255):
            m[s['JMode']]=p['parameters']['modes'][2];m[s['GuestNativeEnable']]=enable
            combined=enable|8;m[s['GuestCombinedEnable']]=combined;m.status=status
            m.events=[];m.physical=[];m.status_reads=0;m[0xde:0xec]=bytes(range(14));m[3],m[4]=0xa7,0x59
            execute(m,s['JTnBridge'],s)
            ended=bool(enable&16)and not(status&16)
            assert m[s['GuestNativeEnable']]==(enable&15 if ended else enable)
            assert m[s['GuestCombinedEnable']]==(combined&15 if ended else combined)
            assert not m.events and not m.physical and m.status_reads==bool(enable&16)
            assert bytes(m[0xde:0xec])==bytes(range(14))and(m[3],m[4])==(0xa7,0x59)
            assert m.tags==[0xfe,0xe6,0xa6,0xee]
            polls+=1
    return dict(passed=True,actual_player_APIs=calls,ordered_original_intents=intents,
        roles=12,Play_per_role=16,actual_Poll_cases=polls,host_plus_API_peak=max_cycles,
        private188_exact=True,DE_EB_and_03_04_restored=True,clear188_before_every_Init=True,
        A_E6_lower_FE_C_caller_E110_exact=True,Poll_no_hardware_write_or_retrigger=True,
        scope='Actual frozen player, original score fixtures, 12 Init +192 Play and 768 all-enable Poll cases. Packed score reader, actual DMA and normal-NMI/IRQ remain excluded.',
        bindings={Path(f).name:H(Path(f).read_bytes())for f in(Player.__file__,M.__file__,T.__file__)})


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=0,Downloads_writes=0,physical_lease_granted=False)
    if OUT.exists():
        old=json.loads(OUT.read_bytes());q['prior_failures']=old.get('prior_failures',[])
        if old.get('failure'):q['prior_failures'].append(old['failure'])
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=parent();assert H(raw)==PARENT
        p=program();rows=plan(raw);image=apply_rows(raw,rows)
        assert apply_rows(image,rows,True)==raw and inverse(image)==raw
        q.update(parent_SHA256=PARENT,candidate_host_only_SHA256=H(image),inverse_exact=True,
            sizes={k:[len(v),SLOTS[k][1]]for k,v in p['a']['images'].items()},
            helper_bytes=len(p['helper']['images']['TN_HOST_HELPER']),bridge_bytes=len(p['bridge']['images']['TN_E_BRIDGE']),
            helper_returned_half_open=[p['parameters']['helper_pc']+len(p['helper']['images']['TN_HOST_HELPER']),0xc76f],
            parameters=p['parameters'],symbols={k:p['symbols'][k]for k in('JTnBridge','TnHostDispatch','JTnInit','TnVariant')},
            journal=[dict(bank=r['bank'],PC=r['PC'],bytes=len(r['after']),before=H(r['before']),after=H(r['after']),conditional=r['conditional'])for r in rows])
        save();q['gate'],q['padding']=gate_checks(raw,image,p);save()
        q['adapters']=adapter_checks(image,p)
        save();q['actual_player']=actual_player_checks(image,p)
        q['bindings']={Path(f).name:H(Path(f).read_bytes())for f in(__file__,Base.__file__,Current.__file__)}
        q.update(passed=True,scope='Actual assembled A102 admission/type/role decoding, menu owner, conditional C50 scratch-loan dispatcher and E110 bank trampoline, plus actual frozen player calls using original score fixtures. Previous-owner retirement and external player are explicit hooks only in the separately labeled isolated adapter fixtures. No packed-reader/sample integration, arbitrary padding read closure, IRQ/NMI safety, DMC DMA, pause waveform or gameplay claim. No ROM written.')
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print(json.dumps(dict(passed=int(q['passed']),helper=q.get('helper_bytes',0),bridge=q.get('bridge_bytes',0)),separators=(',',':')),flush=True)


if __name__=='__main__':main()
