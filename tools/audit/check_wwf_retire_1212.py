"""Current WWF wrapper retirement and existing scratch0 liveness proof.

One numeric aggregate, original/reference images and private-RAM poison stay
in memory. No ROM/Downloads/emulator/Git writer. Registered full-cookie WWF
admission is retained; arbitrary corrupted entry/stream/stack is excluded.
"""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import check_shared_wwf_readmapped_extent_1203 as Extent
import audit_wrestler_music_1212 as Audit
import check_mario_native_music_1211 as Flat

ROOT,T,N,H=Audit.ROOT,Flat.T,Flat.N,Audit.H
ROM=Audit.ROM
PIN='fea5fdd8ef33c03c50d0ddc17308f8005bd58ec3945c78688ed479b84b0d3feb'
OUT=ROOT/'build/wwf-retire-1212/receipt.json'
SIZES=T.SIZES
BRANCH={'BCC','BCS','BEQ','BMI','BNE','BPL','BVC','BVS'}
LO,HI,SCRATCH=0xa077,0xa097,0xbfa7
SY={}


def walk(program,starts):
    heads={r['pc']:r for r in program['instructions']};data=program['images']['AUDIO']
    at=program['symbols']['WfAudio_E5E9']-0xa000
    dispatch=[int.from_bytes(data[at+2*i:at+2*i+2],'little')for i in range(16)]
    pending=list(starts);seen=set()
    while pending:
        pc=pending.pop()
        if pc in seen:continue
        assert pc in heads,('Linked control escaped instruction heads',hex(pc))
        seen.add(pc);r=heads[pc];op,mode,v=r['op'],r['mode'],r.get('operand');size=SIZES[mode]
        if op in BRANCH:
            # The source assembler reports resolved absolute branch targets.
            target=v
            pending.extend((pc+size,target))
        elif op=='JSR':pending.extend((pc+size,v))
        elif op=='JMP':
            if mode=='ind':
                assert v==SCRATCH+7;pending.extend(dispatch)
            else:pending.append(v)
        elif op not in('RTS','RTI'):pending.append(pc+size)
    return seen,heads,dispatch


def static(raw):
    program,reconstruction=Extent.reconstruct(raw);p=program;s=p['symbols']
    assert(s['WfAudio_E297'],s['WfAudio_E2B6'],s['WfAudioScratch'])==(LO,HI,SCRATCH)
    live,heads,dispatch=walk(p,[s[n]for n in('WfAudio_E22E','WfAudio_E249','WfAudio_E4DE')])
    assert not any(LO<=pc<HI for pc in live)
    incoming=[]
    for pc,r in heads.items():
        op,mode,v=r['op'],r['mode'],r.get('operand')
        target=v if op in BRANCH or op in('JMP','JSR')and mode=='abs'else None
        if target is not None and LO<=target<HI:
            incoming.append(dict(PC=pc,target=target,op=op))
            assert LO<=pc<HI,'Live imported code calls old queue wrapper'
    # Examine all651 linked instruction heads, including old public wrappers.
    # Direct scratch0 is absent. Indexed reads are admitted only through the
    # two known virtual-reader entries with X4/7, never arbitrary X.
    indexed=[];direct=[];writers=[]
    for pc,r in heads.items():
        mode,v,op=r['mode'],r.get('operand'),r['op']
        if v==SCRATCH and mode=='abs':direct.append(r)
        if v in(SCRATCH,SCRATCH+1)and mode=='abx':
            indexed.append(dict(PC=pc,op=op,base=v,X=[4,7],actual=[v+4,v+7]))
            assert op=='LDA'
        if op in('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR')and mode!='acc':
            if mode in('inx','iny','ind'):raise AssertionError(('Imported indirect writer',r))
            if mode in('zpx','zpy'):assert False,('Unqualified low indexed writer',r)
            if mode in('abs','abx','aby')and v<=SCRATCH<v+(256 if mode in('abx','aby')else 1):writers.append(r)
    assert not direct and not writers and len(indexed)==5
    assert all(SCRATCH not in r['actual']for r in indexed)
    helper=(ROOT/'tools/reference/wwf_audio_virtual_read_v2.s').read_text()
    assert 'ldx #4\n bne WfAudioReadCommon' in helper and 'ldx #7\nWfAudioReadCommon:'in helper
    read4=s['WfAudioRead4'];read7=s['WfAudioRead7']
    assert bytes(p['images']['AUDIO'][read4-0xa000:read7-0xa000])==bytes.fromhex('088a48a204d005')
    assert bytes(p['images']['AUDIO'][read7-0xa000:read7-0xa000+5])==bytes.fromhex('088a48a207')
    # Full initialized immutable command graph, including all13 source FX,
    # proves no stream-data alias reaches old code or scratch0.
    graph=Extent.qualify(raw)
    assert graph['actual_mapped_read_range'][0]>=HI and graph['actual_mapped_read_range'][1]<SCRATCH
    b=T.W.Symbols.bundle();names=('WfAudioNativeEntry','WfAudioSavedP','WfAudioSavedSmc','WfState',
        'WfAudioFinishC','WfQueueAudioCue','WfEnv_WfCbAudio09','WfEnv_WfCbAudio0F','WfEnv_WfCbAudio12')
    SY.update({n:T.W.address(b,n)for n in names});SY.update(s)
    packet=Extent.Imported.C.packet(raw);a1=packet[0]
    assert a1[:len(p['images']['AUDIO'])]==p['images']['AUDIO']
    # The only mounted A1 adapter invokes exactly the three retained source
    # music APIs. Its source does not call the four old enqueue wrappers.
    pc=SY['WfAudioNativeEntry'];calls=[];native=[]
    while pc<0xbff2:
        op,mode=Flat.CurrentCPU.disassemble[a1[pc&8191]];n=SIZES[mode]
        v=int.from_bytes(a1[(pc&8191)+1:(pc&8191)+n],'little')if n>1 else None
        native.append((pc,op,mode,v))
        if op=='JSR':calls.append(v)
        assert not(mode=='abs'and v==SCRATCH)
        pc+=n
    assert pc==0xbff2 and set(calls)=={s[n]for n in('WfAudio_E22E','WfAudio_E249','WfAudio_E4DE')}
    assert a1[0x1ff2:0x1ff8]==bytes(Audit.THEMES)
    support=(ROOT/'tools/reference/wwf_roster_native_support_v1.s').read_text()
    assert '.import WfAudio_E22E,WfAudio_E249,WfAudio_E4DE,WfAudioScratch'in support
    assert all(name not in support for name in('WfAudio_E297','WfAudio_E2A7','WfAudio_E2AC','WfAudio_E2B1'))
    return p,packet,dict(passed=True,linked_wrapper=[LO,HI],bytes=HI-LO,
        wrapper_entries={n:s[n]for n in('WfAudio_E297','WfAudio_E2A7','WfAudio_E2AC','WfAudio_E2B1')},
        exact_wrapper_SHA256=H(a1[LO&8191:HI&8191]),retained_active_E2B6=HI,
        live_linked_heads=len(live),all_imported_heads=len(heads),indirect_dispatch_targets=dispatch,
        only_wrapper_internal_edges=incoming,source_reconstruction=reconstruction,
        scratch0=SCRATCH,direct_scratch0_references=0,possible_scratch0_writers=0,
        indexed_virtual_readers=indexed,index_domain_producer_PC=[read4,read7],
        source_stream_read_graph=graph,mounted_native_JSR_targets=sorted(calls),
        source_ownership='Retained full-cookie selected29/HostReady route: mounted native adapter uses3 music APIs; actor callbacks use WfQueueAudioCue, not old public source wrappers.')


class Bus(T.AuditBus):
    def __getitem__(self,address):
        if isinstance(address,int)and 0x8000<=address<=0xffff and self.rawtags[(address-0x8000)//8192]==1:
            pc=0xa000+(address&8191)
            if getattr(self,'retire_audio_active',False):
                assert not LO<=pc<HI,('Retired wrapper data read',getattr(self,'retire_where',None),pc)
                assert pc!=SCRATCH,('Scratch0 read',getattr(self,'retire_where',None),pc)
        return super().__getitem__(address)
    def __setitem__(self,address,value):
        if isinstance(address,int)and 0x8000<=address<=0xffff and self.rawtags[(address-0x8000)//8192]==1:
            assert not(getattr(self,'retire_audio_active',False)and(address&8191)==(SCRATCH&8191)),('Scratch0 write',getattr(self,'retire_where',None))
        return super().__setitem__(address,value)


class CPU(Flat.CurrentCPU):
    fetches=0
    def step(self):
        m=self.memory;tag,pc=T.point(self)
        if isinstance(m,Bus):
            m.retire_where=(tag,pc)
            assert not(tag==1 and LO<=pc<HI),('Retired wrapper execution',pc)
            if(tag,pc)==(1,SY.get('WfAudioNativeEntry')):m.retire_audio_active=True
            if(tag,pc)==(3,SY.get('WfAudioFinishC')):m.retire_audio_active=False
            if tag==1:type(self).fetches+=1
        return super().step()


def normalized(m):
    q=list(T.J.state(m));ram=[bytearray(v)for v in q[3]]
    ram[1][LO&8191:HI&8191]=bytes(HI-LO);ram[1][SCRATCH&8191]=0
    q[3]=tuple(bytes(v)for v in ram);return tuple(q)


def equal(pair,cpus,label):
    a,z=pair
    assert normalized(a)==normalized(z),(label,'Complete state excluding only deliberate private changes')
    assert T.regs(cpus[0])==T.regs(cpus[1])and cpus[0].processorCycles==cpus[1].processorCycles
    sp=cpus[0].sp;assert T.peek(a,0x101+sp,0x200)==T.peek(z,0x101+sp,0x200)
    for name in('joint_reads','joint_io_writes','joint_oam_dma','ppu_log','ram_writes'):
        assert getattr(a,name)==getattr(z,name),(label,name)
    assert not a.blocked and not z.blocked


def poison(m,latch):
    m.ram[1][LO&8191:HI&8191]=bytes(HI-LO);m.ram[1][SCRATCH&8191]=latch


def nmi_pair(pair,label):
    cpus=[]
    for m in pair:
        T.clear(m);T.normal_nmi(m)
        c=CPU(memory=m,pc=0x5b00);c.a,c.x,c.y,c.p,c.sp=m.empty_nmi['end'][:5]
        c.processorCycles=m.empty_nmi['cycles'];cpus.append(c)
    equal(pair,cpus,label)


def lifecycle(raw,name,index):
    seed=T.Q.P.start(raw,name);pair=[Flat.clone(seed,raw)for _ in range(2)];latch=index+1
    poison(pair[1],latch);states=0
    phases=[{field:1<<i,'EventMusicQueue'if field=='AreaMusicQueue'else'AreaMusicQueue':0}
        for field in('AreaMusicQueue','EventMusicQueue')for i in range(8)]
    phases += [dict(GamePauseStatus=1,PauseSoundQueue=1),{},dict(GamePauseStatus=0,PauseSoundQueue=2),
        dict(Square1SoundQueue=1,Square2SoundQueue=128,NoiseSoundQueue=1)]
    for fields in phases:
        for m in pair:N.put(m,**fields)
        nmi_pair(pair,(name,fields));assert pair[1].ram[1][SCRATCH&8191]==latch;states+=1
    # Actual channel-specific actor queue semantics (the source adapter's
    # three class values), then whole NMIs; all13 valid source effect entries.
    for effect in range(13):
        for cls,y in((9,0x10),(15,0x18),(18,0x1c)):
            for m in pair:
                m.ram[2][0x500+y]=effect*2;m.ram[2][0x563+y]=effect*2
            nmi_pair(pair,(name,'actorFX',cls,effect));states+=1
    for _ in range(2):
        for m in pair:N.put(m,GamePauseStatus=1)
        nmi_pair(pair,(name,'held pause'));states+=1
    for m in pair:N.put(m,GamePauseStatus=0,SelectedCharacter=0,AreaMusicQueue=1)
    nmi_pair(pair,(name,'release'));states+=1
    assert pair[1].ram[1][SCRATCH&8191]==latch
    return seed,dict(passed=True,name=name,actual_cold_menu_Start=True,normal_NMI_pairs=states,
        actor_effect_entries=13,actor_channel_classes=[9,15,18],poisoned_wrapper_fetch_or_reads=0,
        scratch0=latch,unchanged_hardware_state_cycles_SMC_stack=True)


def direct(m,pc):
    T.clear(m);m.retire_audio_active=True
    c=CPU(memory=m,pc=pc);c.a,c.x,c.y,c.p,c.sp=0xa7,0,0,0x31,224;c.stPushWord(0x5aff)
    for _ in range(30000):
        if(c.pc,c.sp)==(0x5b00,224):break
        assert m[c.pc];c.step()
    else:raise AssertionError('Direct source API bound')
    m.retire_audio_active=False;return c


def all_bytes(seed,raw):
    total=0
    for value in range(256):
        pair=[Flat.clone(seed,raw)for _ in range(2)]
        poison(pair[1],value)
        for m in pair:
            m.raw_page(1,1);m.raw_page(2,2)
        for entry in('WfAudio_E22E','WfAudio_E249','WfAudio_E4DE'):
            if entry=='WfAudio_E249':
                for m in pair:m.ram[1][(SCRATCH&8191)+1]=Audit.THEMES[value%6]
            cpus=[direct(m,SY[entry])for m in pair];equal(pair,cpus,('all256latch',value,entry));total+=1
            assert pair[1].ram[1][SCRATCH&8191]==value
    return dict(passed=True,latch_values=256,original_API_pairs=total,
        hardware_buffer_private_state_AXYP_cycles_live_stack_exact=True,
        scratch0_never_read_or_written=True)


def main():
    q=dict(passed=False,source_only=True,Mesen=False,Git=False,ROM_files=0,Downloads_writes=0,stages={},rows=[])
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        raw=ROM.read_bytes();assert H(raw)==PIN;q['input_SHA256']=PIN
        p,packet,proof=static(raw);q['stages']['source_CFG']=proof;save();print('WWF_RETIRE_STATIC_PASS',LO,HI,SCRATCH,flush=True)
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(T.W,'ControllerBus',Bus))
            stack.enter_context(patch.object(N,'NesMPU',CPU));stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU))
            stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            last=None
            for index,name in enumerate(Audit.ORDER):
                last,row=lifecycle(raw,name,index);q['rows'].append(row);save();print('WWF_RETIRE_LIFECYCLE_PASS',name,flush=True)
            q['stages']['all256_latch']=all_bytes(last,raw);save();print('WWF_RETIRE_ALL256_PASS',flush=True)
        q['bindings']={Path(f).resolve().relative_to(ROOT).as_posix():H(Path(f).read_bytes())for f in
            (__file__,Extent.__file__,Extent.Imported.__file__,Audit.__file__,
             ROOT/'tools/reference/wwf_audio_virtual_read_v2.s',ROOT/'tools/reference/wwf_roster_native_support_v1.s',Extent.SOURCE)}
        q.update(passed=True,retirement_granted=True,retired_A1=[LO,HI],retired_bytes=HI-LO,
            source_preimage_SHA256=proof['exact_wrapper_SHA256'],scratch0_raw_latch_granted=SCRATCH,
            scratch0_is_existing_allocated_byte=True,alternatives=dict(encoded_scratch1=SCRATCH+1,
                decode_request='(byte>>3)-1',existing_proof='docs/qa/wrestler-music-audit-1212.json'),
            private_A1_instruction_fetches=CPU.fetches,
            conditions=['Keep active WfAudio_E2B6 A097 onward unchanged; retire only A077..A097.',
                'Virtual-reader indexed operands based atBFA7/BFA8 remain restricted to X4/7 and preserve X.',
                'Retain full-cookie selected29/HostReady,6 wrestler identities,13 source SFX entries, current borrower/IRQ ABI.',
                'A new selector/package still needs its own source equivalence, authenticated payload update, cold/reacquire and native qualification.',
                'No arbitrary direct wrapper/helper call, corrupted command pointer, stale savestate or unbounded nested stack admission.'])
        assert H(ROM.read_bytes())==PIN
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:
        q['writer_stopped']=True;save();print('WWF_RETIRE_RECEIPT',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
