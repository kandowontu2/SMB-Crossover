"""Ryu8266 moved-score execution, consumer/admission and area variety proof.

One continued aggregate. IRQ/Main publication and hardware lifetime belong to
root/reviewer; no ROM, emulator, per-case artifacts or new retirement grant.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import traceback
from unittest.mock import patch

import compose_ryu_joint_host_1211 as C
import check_ryu_joint_host_1211 as Host
import check_shared_music_long_match_1204 as Lz

T=Host.T
PIN='8266e495710c55dc5f9a699f6ca42fd87c48c5fa2a0d5ae960ef36f9d831f066'
COMPOSER='b755dd4200ba1d0a57b637a7ee580dcd8e7eab5b54866d2e7a396a134458314a'


def moved_streams(raw,image):
    # The full executable Byte/Lz/RawByte image stays literal. Only the two
    # typed roots and encoded physical locations change.
    a,z=C.off(38,0xc854),C.off(38,0xcbc5)
    assert raw[a:z]==image[a:z]
    placements={r['id']:r for r in C.authority()['packing']['placements']};rows=[]
    for identity in (13,15):
        spec=placements[identity];start,stop=spec['new_span'];blob=raw[start:stop]
        assert C.H(blob)==spec['SHA256']
        model=Lz.LogicalDecoder(blob,True)
        while model.pos<len(blob)or model.remaining:model.byte()
        expected=bytes(model.output);assert C.H(expected)==C.authority()['records'][identity]['decoded_SHA256']
        new_at=C.MOVES[identity]
        roots=[tuple(spec['new_root']),((new_at-16)//8192,0xa000+((new_at-16)&8191))]
        memories=[Lz.Memory(b)for b in(raw,image)];cpus=[Lz.NesMPU(memory=m)for m in memories]
        for m,(bank,pc)in zip(memories,roots):
            Lz.seed(m,bank,pc,position=0x7400);m[0xe1]=0;m[0xe0]=0x73
        cursor=Lz.LogicalDecoder(blob,True);cycles=[0,0];crosses=[0,0];pairs=Counter();raw_reads=[0,0];carry_differences=[]
        for index,value in enumerate(expected):
            before=cursor.pos;assert cursor.byte()==value
            for side,(m,c)in enumerate(zip(memories,cpus)):
                m.reads=[];m.maps=[];m.writes=[]
                cycles[side]+=Lz.call(c,0xcaff,flags=0x31,x=0x85,y=0x6a)
                assert (c.a,c.x,c.y,c.sp,c.pc)==(value,0x85,0x6a,0xe7,Lz.STOP)
                assert m[0xe9]==value and m[0xe2]==cursor.remaining
                assert(m[0xe3]|m[0xe4]<<8)==0x7400+((index+1)&2047)
                bank,pc=roots[side];end,_,_=Lz.fetch_expected(bank,pc,cursor.pos)
                assert(m[0x6f39],m[0xde]|m[0xdf]<<8)==end
                _,reads,maps=Lz.fetch_expected(*Lz.ptr_after(bank,pc,before),cursor.pos-before)
                assert m.reads==reads and m.maps==maps,('Moved stream exact read/map ledger',identity,index,side)
                assert all(at in Lz.WORK or 0x7400<=at<0x7c00 or 0x17b<=at<0x200 for at,value in m.writes)
                crosses[side]+=len(m.maps);raw_reads[side]+=len(m.reads)
            pairs[f'{cpus[0].p:02X}/{cpus[1].p:02X}']+=1
            difference=(cpus[0].p^cpus[1].p)&0xcf
            assert difference in(0,1),('Moved stream flags beyond C',identity,index,cpus[0].p,cpus[1].p)
            if difference:carry_differences.append(dict(decoded_index=index,value=value,old_P=cpus[0].p,new_P=cpus[1].p,encoded_position=cursor.pos))
        assert raw_reads==[len(blob),len(blob)]
        assert T.peek(memories[0],0x7400,0x7c00)==T.peek(memories[1],0x7400,0x7c00)
        row=dict(id=identity,passed=True,decoded_bytes=len(expected),decoded_SHA256=C.H(expected),
            encoded_bytes=len(blob),encoded_SHA256=C.H(blob),roots=roots,raw_reads=raw_reads,
            actual_mapper_boundary_crossings=crosses,Byte_cycles=cycles,physical_P_pairs=dict(pairs),
            primitive_C_differences=carry_differences,
            all_actual_CPU_bytes_history_AXY_SP_and_DIZVN_exact=True,all_per_byte_typed_cursors_and_read_map_ledgers_exact=True,
            primitive_C_not_claimed_equal=bool(carry_differences))
        rows.append(row);print('RYU_MOVED_STREAM '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,rows=rows,original_current_decoder_code_literal=True,
        actual_complete_retained13_15_streams_executed=True,no_native_timing_claim=True)


def whole_legacy_ticks(raw,image):
    """Execute both moved consumers to their first complete encoded loop.

    For every returned Byte, record the first subsequent carry overwrite/read.
    A differing primitive C is accepted only when that actual caller kills it
    before a carry-dependent operation, and complete Tick output also matches.
    """
    s=dict(C.program()['symbols']);placements={r['id']:r for r in C.authority()['packing']['placements']};rows=[]
    bundle=T.W.Symbols.bundle()
    for name in('XgMusicApu','XgAudioSelection','XgAudioDepth','XgAudioDelay'):
        if name not in s:s[name]=T.W.address(bundle,name)
    write_c={'CLC','SEC','CMP','CPX','CPY','ASL','LSR'}
    read_c={'ADC','SBC','ROL','ROR','BCC','BCS'}
    for identity,area_bit in((13,4),(15,6)):
        spec=placements[identity];roots_at=[spec['new_span'][0],C.MOVES[identity]]
        memories=[Lz.Memory(b)for b in(raw,image)];cpus=[Lz.NesMPU(memory=m)for m in memories]
        for m,code in zip(memories,(raw,image)):
            list.__setitem__(m,slice(0xe000,0x10000),code[C.off(127,0xe000):C.off(127,0xe000)+8192])
            for name,value in(('SelectedCharacter',9),('OperMode',1),('GamePauseStatus',0),('XgAudioCharacter',255),
                ('AreaMusicQueue',1<<area_bit),('EventMusicQueue',0),('GuestMixMask',0)):
                m[s[name]]=value
            m[0x145]=0x9d;m.tag=0x9d
        seen=[set(),set()];apu_count=0;carry_cases=[];caller_kills=Counter();frame=0
        for frame in range(1,10001):
            outputs=[];events=[]
            for side,(m,c)in enumerate(zip(memories,cpus)):
                for index in range(16):m[s['GuestNativeDirty']+index]=0
                m.reads=[];m.maps=[];m.writes=[]
                c.pc,c.sp,c.a,c.x,c.y,c.p=0xc854,0xe7,0xa7,0x59,0x83,0x31;c.stPushWord(Lz.STOP-1)
                pending=None;live=[];calls=[]
                for _ in range(100000):
                    if(c.pc,c.sp)==(Lz.STOP,0xe7):break
                    if pending and(c.pc,c.sp)==pending['return']:
                        item=dict(return_PC=c.pc,A=c.a,P=c.p,first_C=None,PHP_before_C_kill=False)
                        calls.append(item);live.append(item);pending=None
                    opcode=m[c.pc];name,mode=c.disassemble[opcode]
                    if live:
                        if name in write_c or name in read_c:
                            for item in live:item['first_C']=[c.pc,name,'write'if name in write_c else'read']
                            live=[]
                        elif name=='PHP':
                            for item in live:item['PHP_before_C_kill']=True
                    if opcode==0x20 and (m[c.pc+1]|m[c.pc+2]<<8)==0xcaff:
                        assert pending is None;pending={'return':(c.pc+3,c.sp)}
                    c.step()
                else:raise AssertionError(('Actual legacy Tick bound',identity,side,frame,hex(c.pc)))
                assert pending is None
                outputs.append((c.a,c.x,c.y,c.p&0xcf,c.sp));events.append(calls)
                at=roots_at[side];seen[side].update(a-at for a in m.reads if at<=a<at+spec['bytes'])
            assert outputs[0]==outputs[1],('Actual retained Tick AXYP/SP',identity,frame,outputs)
            assert [(x['return_PC'],x['A'])for x in events[0]]==[(x['return_PC'],x['A'])for x in events[1]]
            for old,new in zip(*events):
                if (old['P']^new['P'])&1:
                    assert old['first_C']==new['first_C']and old['first_C'][2]=='write',('Carry observed before kill',identity,frame,old,new)
                    assert not old['PHP_before_C_kill']and not new['PHP_before_C_kill'],('Carry published to stack before kill',identity,frame,old,new)
                    caller_kills[tuple(old['first_C'])]+=1
                    carry_cases.append(dict(frame=frame,return_PC=old['return_PC'],A=old['A'],old_P=old['P'],new_P=new['P'],first_C=old['first_C']))
            old,new=memories
            hardware=[[(at,value)for at,value in m.writes if 0x4000<=at<=0x4017]for m in memories]
            assert hardware[0]==hardware[1],('Actual retained Tick hardware',identity,frame)
            apu_count+=len(hardware[0])
            for base,count in((s['GuestNativeApu'],16),(s['GuestNativeDirty'],16),(s['XgMusicApu'],16),(0x7400,2048)):
                assert T.peek(old,base,base+count)==T.peek(new,base,base+count),('Actual retained Tick image/history',identity,frame,base)
            for name in('GuestNativeEnable','GuestCombinedEnable','XgAudioCharacter','XgAudioSelection','XgAudioEvent','XgAudioDelay','XgAudioDepth'):
                assert old[s[name]]==new[s[name]],('Actual retained Tick scalar',identity,frame,name)
            if all(len(values)==spec['bytes']for values in seen):break
        else:raise AssertionError(('Complete moved consumer not reached',identity,[len(v)for v in seen]))
        row=dict(passed=True,id=identity,actual_Tick_calls=frame,complete_encoded_bytes_seen=[len(v)for v in seen],
            ordered_physical_status_writes=apu_count,all_Tick_AXYP_SP_images_history_enable_exact=True,
            differing_Byte_C_lifetimes=carry_cases,first_C_overwrite_histogram=[dict(PC=pc,op=op,count=n)for(pc,op,kind),n in caller_kills.items()],
            no_differing_C_read_or_PHP_before_kill=True)
        rows.append(row);print('RYU_RETAINED_TICK '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,rows=rows,actual_native_current_Tick_entry=0xc854,actual_Byte_entry=0xcaff,
        source_scope='Authentic family9 area4/6 noSFX/unpaused typed decoder arena, complete first encoded cycle; no full NMI or waveform claim.')


def consumers(raw,image):
    q=C.authority();uses=[];retired=set(C.RETIRED);source_selectors=C.Joint.selectors()
    assert len(source_selectors)==252
    for record in q['records']:
        if record['id']not in retired:continue
        assert record['owners']==[10]
        for use in record['uses']:
            assert use['family']==10
            index=63*use['table']+28+use['role']
            assert source_selectors[index]==record['id']
            uses.append(dict(record=record['id'],selector_index=index,**use))
    placements={r['id']:r for r in q['packing']['placements']}
    for identity,row in placements.items():
        if identity in retired:continue
        at=C.MOVES.get(identity,row['new_span'][0]);size=row['bytes']
        assert C.H(image[at:at+size])==row['SHA256']
        bank=(at-16)//8192;pc=0xa000+((at-16)&8191)
        root=(image[C.off(38,0xc0fc+identity)],image[C.off(38,0xc0fc+66+identity)]|image[C.off(38,0xc0fc+132+identity)]<<8)
        assert root==(bank,pc),('Every retained actual consumer descriptor',identity,root,(bank,pc))
    row=placements[8];lo,hi=row['new_span']
    assert image[lo:hi]==raw[lo:hi]==bytes.fromhex('001500feff')
    return dict(passed=True,retired_ids=sorted(retired),pure_family10_selector_uses=uses,
        all43_retained_actual_descriptor_roots_and_encoded_scores_exact=True,
        shared_record8_source_and_root_retained=True,
        source_pool_authority='docs/qa/kirby-bank-lease-review-1211.json',
        inherited_nonmusic_reader_scope=q['reader_review']['old_nonmusic_reader_scope'],
        limits='Pure-record consumer ownership plus actual gate/admission tests below; no arbitrary malformed pointers or stale pre-retirement savestates.')


def family_gate(raw,image):
    p=C.program();s=p['symbols'];entry=0xcbc5
    a=C.off(38,entry);assert raw[a:a+3]==image[a:a+3]==bytes((0xad,s['SelectedCharacter']&255,s['SelectedCharacter']>>8))
    stops={0x5b00,s['JEntry'],T.W.address(T.W.Symbols.bundle(),'StNativeFromFamily')}
    models=[T.FlatBus(code)for code in(raw,image)]
    for m,code in zip(models,(raw,image)):
        m[0xc000:0xe000]=code[C.off(38,0xc000):C.off(38,0xc000)+8192];m.rawtags[2]=0xa6
    cpus=[T.Strict.Strict(memory=m)for m in models];ordinary=0;admitted=0;delta=Counter()
    cases=((who,variant,fm,flags)for who in range(32)for variant in(0,1,255)for fm in(0,8)for flags in range(256))
    for who,variant,fm,flags in cases:
        results=[]
        for m,c in zip(models,cpus):
            m[s['SelectedCharacter']]=who;m[s['DarkwingVariant']]=variant;m[s['FmAlts']]=fm;m.writes.clear()
            c.pc,c.a,c.x,c.y,c.p,c.sp=entry,(who+flags)&255,flags^who,(flags*3+who)&255,flags,224
            c.processorCycles=0;c.stPushWord(0x5aff)
            for _ in range(100):
                if c.pc in stops:break
                c.step()
            else:raise AssertionError('Current family gate bound')
            results.append((c.a,c.x,c.y,c.p&0xcf,c.sp,c.pc))
        assert T.peek(models[0],0x1dd,0x200)==T.peek(models[1],0x1dd,0x200)
        if who==10:
            assert cpus[1].pc==s['JEntry']and cpus[1].a==0xe6 and (cpus[0].x,cpus[0].y)==(cpus[1].x,cpus[1].y)
            assert [(at,value)for at,value in models[1].writes if at>=0x2000]==[(0x5115,0xe6)]
            admitted+=1
        else:
            assert results[0]==results[1]and models[0].writes==models[1].writes,('Retained family gate ABI',who,variant,fm,flags)
            ordinary+=1;delta[cpus[1].processorCycles-cpus[0].processorCycles]+=1
    # Close everyFM byte for the retired family without multiplying the
    # unchanged retained-case matrix. The new route does not access FmAlts.
    m=models[1];c=cpus[1];fm_cases=0
    for fm in range(256):
        for flags in range(256):
            m[s['SelectedCharacter']]=10;m[s['FmAlts']]=fm;m.writes.clear()
            c.pc,c.a,c.x,c.y,c.p,c.sp=entry,0xa7,0x59,0x83,flags,224;c.stPushWord(0x5aff)
            for _ in range(100):
                if c.pc==s['JEntry']:break
                c.step()
            else:raise AssertionError('AllFM raw10 admission bound')
            assert(c.a,c.x,c.y,c.sp)==(0xe6,0x59,0x83,221)
            assert [(at,value)for at,value in models[1].writes if at>=0x2000]==[(0x5115,0xe6)];fm_cases+=1
    return dict(passed=True,actual_CBC5_entry=entry,all256P=True,ordinary_retained_pairs=ordinary,
        raw10_new_admission_pairs=admitted,all256_FM_times_all256_P_raw10=fm_cases,
        inputA_killed_by_identical_LDA=True,selected_domain=list(range(32)),DW_variants=[0,1,255],
        retained_return_register_flags_live_stack_mapper_exact=True,legacy_cycle_deltas=dict(delta))


def stack_admission(image):
    s=C.program()['symbols'];model=T.FlatBus(image);at=C.off(102,0xa000)
    model[0xa000:0xc000]=image[at:at+8192];c=T.Strict.Strict(memory=model);counts=Counter()
    for sp in(0x80,0xc0,0xdd):
        for saved in range(256):
            for ret in(0xc856,0xc865,0xc756):
                c.pc,c.a,c.x,c.y,c.p,c.sp=s['JEntry'],0xe6,0x25,0x61,saved,sp
                model[0x101+sp]=saved;model[0x102+sp]=ret&255;model[0x103+sp]=ret>>8
                before=T.peek(model,0x101+sp,0x104+sp);model.writes.clear()
                stop=s['JPre']if ret==0xc856 else ret+1
                for _ in range(20):
                    if c.pc==stop:break
                    c.step()
                else:raise AssertionError('JEntry source admission bound')
                assert c.sp==sp+3 and c.y==0x61 and T.peek(model,0x101+sp,0x104+sp)==before
                if ret==0xc856:assert not model.writes;counts['firstC856']+=1
                else:
                    assert c.a==6 and c.x==sp and c.p&0xcf==saved&0xcf
                    assert model.writes==[(0x5115,0x9d)];counts['later_or_wrong_high']+=1
    return dict(passed=True,cases=dict(counts),all256_savedP=True,SP=[0x80,0xc0,0xdd],
        C856_first_call_only=True,C865_and_C756_rejected=True)


class CPU(Host.CPU):
    recorder=None
    observe=None
    def step(self):
        if type(self).observe:type(self).observe(self)
        return super().step()


def ancestry_and_variety(image):
    s=C.program()['symbols'];points=Counter();entries=Counter();roles=[]
    _,_,playlist=Host.B.source()
    def watch(c):
        m=c.memory;tag,pc=T.point(c)
        if tag==0xa6 and pc in(0xc9c6,0xca74,0xcbc5,0xcbc8):
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8;points[(pc,ret)]+=1
        if tag==0xe6 and pc==s['JEntry']:
            ret=m[0x102+c.sp]|m[0x103+c.sp]<<8;assert ret==0xc856;entries[ret]+=1
    CPU.observe=watch
    try:
        m=T.Q.P.start(image,'RYU HAYABUSA')
        for _ in range(4):T.normal_nmi(m)
        # Six actual cue paths, each starting from a fresh declared source
        # state and executing64 complete normalNMIs with the original oracle.
        for index,name in enumerate(('normal','water','underground','castle','sky_bonus','intro')):
            r=Host.Recorder();CPU.recorder=r
            T.N.put(m,XgAudioCharacter=255,AreaMusicQueue=1<<index,EventMusicQueue=0)
            for _ in range(65):T.clear(m);T.normal_nmi(m)
            row=r.result();argument=C.program()['host_tracks'][index]
            assert row['original_Init_arguments_zero_based']==[argument]
            roles.append(dict(area=name,role=index+1,NSF_track=argument+1,
                source_song=playlist['types'][Host.B.ROLES[index]]['song'],
                source_state270_SHA256=C.H(Host.B.projection(r.reference)),**row))
            CPU.recorder=None
    finally:CPU.observe=None;CPU.recorder=None
    assert entries and set(entries)=={0xc856}
    assert all(ret==0xc856 and pc in(0xc9c6,0xca74,0xcbc8)for pc,ret in points),points
    assert len({r['NSF_track']for r in roles})==6
    assert len({r['trace_SHA256']for r in roles})==6
    return dict(passed=True,first_tail_chain=[0xc854,0xc9c6,0xca74,0xcbc8],first_stack_return=0xc856,
        actual_family_points=[dict(PC=pc,return_word=ret,count=n)for(pc,ret),n in sorted(points.items())],
        all_observed_first_entries=dict(entries),six_distinct_source_tracks_and_APU_prefixes=True,
        per_area=roles,scope='Actual registered cue APIs with source oracle; no complete tune recurrence or natural stage transitions claimed.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=('streams','admission','variety','all'),default='all');args=ap.parse_args()
    assert C.H(Path(C.__file__).read_bytes())==COMPOSER
    raw=C.parent();image=C.compose(raw);assert C.H(image)==PIN
    q=json.loads(C.OUT.read_bytes());assert q['candidate_SHA256']==PIN and q.get('nonnull_stages_passed')
    own=str(Path(__file__).resolve())
    if q.get('error'):
        q.setdefault('rejected_continuation_attempts',[]).append(dict(receipt_SHA256=C.H(C.OUT.read_bytes()),
            source_SHA256=q['bindings'].get(own),error=q['error'],
            disposition='RawByte bank-crossing C counterexample retained; all other fields matched. Current run records it explicitly and requires actual caller first-C-kill plus complete Tick equivalence.'if'physical Byte flags'in q['error']else'Unqualified continuation; exact failure retained. Candidate binary unchanged.'))
        q.pop('error',None);q.pop('traceback',None)
    for path,digest in q['bindings'].items():
        if path!=own:assert C.H(Path(path).read_bytes())==digest
    for path in(__file__,Host.__file__,Lz.__file__):q['bindings'][str(Path(path).resolve())]=C.H(Path(path).read_bytes())
    if C.parent.__module__!=C.__name__:
        path=Path(sys.modules[C.parent.__module__].__file__).resolve()
        q['bindings'][str(path)]=C.H(path.read_bytes())
        q['in_memory_parent_recovery']=dict(module=C.parent.__module__,source_SHA256=C.H(path.read_bytes()),
            recovered_parent_SHA256=C.H(raw),claim='Exact c3ba recovered; source results remain8266, not the later installed class-playlist image.')
    q['writer_stopped']=False
    def save():C.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        if args.phase in('streams','all'):
            q['stages']['moved_score_execution']=moved_streams(raw,image);save()
            q['stages']['moved_score_actual_Ticks']=whole_legacy_ticks(raw,image);save()
            q['stages']['retired_consumer_roots']=consumers(raw,image);save()
        if args.phase in('admission','all'):
            q['stages']['actual_family_gate']=family_gate(raw,image);save();print('RYU_GATE_PASS',flush=True)
            q['stages']['stack_admission']=stack_admission(image);save();print('RYU_STACK_ADMISSION_PASS',flush=True)
        if args.phase in('variety','all'):
            with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
                q['stages']['actual_ancestry_and_area_variety']=ancestry_and_variety(image);save();print('RYU_AREA_VARIETY_PASS',flush=True)
        assert all(C.H(Path(path).read_bytes())==digest for path,digest in q['bindings'].items())
        q['writer_stopped']=True;save();print('RYU_ADMISSION '+C.H(C.OUT.read_bytes()),flush=True)
    except Exception as error:
        q['error']=repr(error);q['traceback']=traceback.format_exc();save();raise
    finally:CPU.observe=None;CPU.recorder=None


if __name__=='__main__':main()
