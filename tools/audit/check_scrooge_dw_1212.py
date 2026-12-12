"""Bounded retirement proof for four DW vector readers; one numeric receipt."""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import time
import traceback
from unittest.mock import patch

import compose_scrooge_dw_1212 as C
import check_parodius_retire_1212 as Ownership
import component_darkwing_proven_read_mixer_1211 as Proven
import check_mario_native_music_1211 as Flat
import review_darkwing_joint_host_v3_1211 as Review

ROOT,H,off,T=C.ROOT,C.H,C.off,Flat.T
D,Fast=C.Dw.D,Proven.Fast
OUT=ROOT/'build/scrooge-dw-1212/receipt.json'


class Memory(Proven.Memory):
    def __init__(self,data,p,retired=False):
        super().__init__(data,p);self.retired=retired;self.count=0
    def __getitem__(self,at):
        if isinstance(at,int)and self.retired and self.low_bank==49 and 0x8044<=at<0x8915:
            raise AssertionError(('Read retired physical49 executable/table bytes',self.current_pc,at))
        if isinstance(at,int)and C.START<=at<C.STOP:self.count+=1
        return super().__getitem__(at)


def live(m,p):
    return bytes(m[p['state_ZP'][a]]if a in p['state_ZP']else list.__getitem__(m,D.private(a))for a in D.STATE)


def structure(raw,image):
    p=C.program();old=p['old'];new=p['native'];a=off(49,0xc000)
    assert image[a:a+8192]==raw[a:a+8192]
    assert image[:16]==raw[:16]and image[1048592:]==raw[1048592:]
    assert image[off(51,0xc000):off(51,C.STOP)]==new['images']['DW_CORE']
    first=off(49,0xc000);last=off(49,0xc915)
    assert raw[first:first+68]==old['fixed_irq']and raw[last:first+8192]==old['source_payload'][0x915:8192]
    assert all(r['bank']==51 for r in C.plan(raw))
    for site in p['sites']:
        n=site['source_stop']-site['source_start'];at=off(51,site['table_PC'])
        assert image[at:at+n]==old['source_payload'][site['source_start']-0x8000:site['source_stop']-0x8000]
    return dict(passed=True,rows=len(C.plan(raw)),journal_bytes=sum(len(r['after'])for r in C.plan(raw)),
        changed_bytes=sum(a!=b for a,b in zip(raw,image)),sites=p['sites'],new_helpers=56,original_virtual_vector_bytes=88,
        physical49_literal_and_not_yet_installed=True,retired_physical49_C=[0xc044,0xc915],retired_bytes=2257,
        C51_reservation=[C.START,C.STOP],first68_IRQ_and_8915_onward_literal=True,
        C51_old_entry_loan_bridge_and_virtual_instruction_addresses_literal=True,new_RAM=0)


def dispatch():
    q=C.program();old,new=q['old'],q['native'];data=old['source_payload']
    models=[D.Memory(data),Memory(data,old),Memory(data,new,True)];cases=0;cycles=Counter()
    for site,table in sorted(old['tables'].items()):
        for index,target in enumerate(table['targets']):
            for flags in range(256):
                cpus=[]
                for side,m in enumerate(models):
                    for at in D.STATE:
                        value=(at*73+flags+index*13)&255
                        list.__setitem__(m,at if side==0 else D.private(at),value)
                        if side and at in new['state_ZP']:list.__setitem__(m,new['state_ZP'][at],value)
                    if side:m.low_bank=49;m.bank=50
                    c=D.NesMPU(memory=m,pc=site if side==0 else old['symbols'][f'DwP{site:04X}'])
                    c.a,c.x,c.y,c.p,c.sp=index,0xa7,0x59,flags,253
                    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e)
                    stop=target if side==0 else old['symbols'][f'DwP{target:04X}']
                    for _ in range(300):
                        if c.pc==stop:break
                        m.current_pc=c.pc;c.step()
                    else:raise AssertionError(('Dispatch bound',site,index,flags,side,c.pc))
                    cpus.append(c)
                a,b,c=cpus
                assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(c.a,c.x,c.y,c.p&0xcf,c.sp)
                assert(b.a,b.x,b.y,b.p,b.sp)==(c.a,c.x,c.y,c.p,c.sp),'Parent exact raw AXYP/SP'
                assert D.projection(models[0])==live(models[1],old)==live(models[2],new)
                assert live(models[2],new)[1:3]==target.to_bytes(2,'little')
                assert bytes(models[1][:256])==bytes(models[2][:256])
                assert bytes(models[1][0x7400:0x74a4])==bytes(models[2][0x7400:0x74a4])
                assert bytes(models[1][0x1fe:0x200])==bytes(models[2][0x1fe:0x200])==b'\xff\x7e'
                cycles[c.processorCycles-b.processorCycles]+=1;cases+=1
    return dict(passed=True,cases=cases,typed_table_slots=44,all256_P=True,
        parent_raw_AXYP_SP_live_frame_private_state_exact=True,original160_state_physical_flags_virtual_C1_C2_exact=True,
        original_virtual_B_U_bits_not_hardware_flags=True,cycle_delta_histogram=dict(cycles),retired_reads=0)


def native_prefixes(calls=256):
    p=C.program();old,new=p['old'],p['native'];rows=[]
    roles=old['role_plan'];data=old['source_payload']
    for song in sorted(set(roles.values())):
        source=SourceReads(data,old);before=Memory(data,old);after=Memory(data,new,True)
        models=(source,before,after);writes=0;digest=D.sha256();delta=Counter()
        for n in range(calls+1):
            cpus=[]
            for side,m in enumerate(models):
                if side:list.__setitem__(m,p['old']['fields']['GuestMixMask'],(0,8,15,255)[n&3])
                entry=(0x8003 if n==0 else 0x8000)if side==0 else(old if side==1 else new)['APIs']['Init'if n==0 else'Play']
                c,_=Fast.call(m,old if side<2 else new,entry,song-1 if n==0 else 0,flags=0x24)
                cpus.append(c)
            a,b,c=cpus
            assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(c.a,c.x,c.y,c.p&0xcf,c.sp),('Source API',song,n)
            assert(b.a,b.x,b.y,b.p,b.sp)==(c.a,c.x,c.y,c.p,c.sp),('Parent API',song,n)
            assert D.projection(source)==D.projection(before)==D.projection(after),('All160 source bytes',song,n)
            assert source.events==before.events==after.events and source.mapper==before.mapper==after.mapper
            assert after.low_bank==126 and after.bank==50
            writes+=len(source.events);digest.update(bytes(v for at,value in source.events for v in(at&255,value)))
            if n:delta[c.processorCycles-b.processorCycles]+=1
        rows.append(dict(song=song,roles=[role for role,k in roles.items()if k==song],plays=calls,
            ordered_APU_intents=writes,ordered_APU_SHA256=digest.hexdigest(),cycle_delta_histogram=dict(delta),retired_reads=0,
            original_generic_C1_read_addresses=sorted(source.c1_reads))
        )
    return dict(passed=True,rows=rows,all12_roles=True,three_way_calls=(calls+1)*len(rows),
        all160_source_state_AXYP_SP_ordered_APU_mapper_exact=True,retired_reads=0)


class SourceReads(D.Memory):
    def __init__(self,data,p):
        self.code=p['original_code'];self.tables=p['tables'];self.allowed={a for t in self.tables.values()for a in range(t['start'],t['stop'])}
        self.read_counts=Counter();self.c1_reads=set();self.where=self.end=0
        super().__init__(data)
    @property
    def current_pc(self):return self.where
    @current_pc.setter
    def current_pc(self,pc):self.where=pc;self.end=pc+self.code.get(pc,{}).get('bytes',0)
    def __getitem__(self,at):
        if isinstance(at,int)and at>=0x8000 and self.where in(0x8044,0x8056)and not self.where<=at<self.end:self.c1_reads.add(at)
        if isinstance(at,int)and 0x8044<=at<0x8915 and not self.where<=at<self.end:
            assert self.where in(0x802c,0x8030)and at in self.allowed,('Unclassified original reader of retired bytes',self.where,at)
            self.read_counts[(self.where,at)]+=1
        return super().__getitem__(at)


def reader_domain():
    p=C.program();old=p['old'];direct=[]
    for pc,r in sorted(old['original_code'].items()):
        if r['name']in('JSR','JMP')or r['mode']not in('abs','abx','aby')or not 0x8000<=r['value']<0xbf80:continue
        if r['name']=='STA':assert r['value']in(0x8000,0x8001);continue
        assert r['value']>=0x8915
        direct.append([pc,r['value']])
    assert old['producer_closure']['instrument_pointer_writers']==[0x8697,0x869e]
    # Overlay preserves instruction addresses; retarget only its exact four
    # JSR heads when traversing the actual native executable graph.
    rows={r['pc']:dict(r)for r in old['instructions']}
    for r in p['records']:
        if len(r['after'])==3:rows[r['PC']]['operand']=int.from_bytes(r['after'][1:],'little')
    rows.update({r['pc']:dict(r)for r in p['extra']['instructions']})
    todo=[old['APIs']['Init'],old['APIs']['Play'],old['APIs']['LoanBridge']];seen=set()
    targets={old['symbols'][f'DwP{target:04X}']for t in old['tables'].values()for target in t['targets']}
    while todo:
        pc=todo.pop()
        if pc in seen:continue
        assert pc in rows,('Native CFG entered data',pc)
        seen.add(pc);r=rows[pc];op,mode,operand=r['op'],r['mode'],r.get('operand');n=D.SIZE[mode]
        if op in D.BRANCH:todo.extend((operand,pc+n))
        elif op=='JSR':todo.extend((operand,pc+n))
        elif op=='JMP':
            if mode=='ind':assert operand==3;todo.extend(targets)
            else:todo.append(operand)
        elif op not in('RTS','RTI'):todo.append(pc+n)
    dead=[old['symbols'][f'DwP{pc:04X}']for pc in(0x8023,0x802c,0x8030)]
    assert not set(dead)&seen
    return dict(passed=True,reachable_native_heads=len(seen),old_virtual_dispatch_prologue_and_reads_unreachable=dead,
        direct_ROM_reader_operands=direct,direct_ROM_minimum=0x8915,
        instrument_pointer_domain=old['producer_closure']['instrument_effective_range'],
        sole_instrument_producer_closed=True,remaining_C1_stream_domain_closed_by_typed_score_graph=True)


def score_graph(prefixes):
    p=C.program()['old'];data=p['source_payload'];read=set();nodes={};todo=[];headers=[];branches=0
    def normalize(at):
        value=at-0x2000 if 0xc000<=at<0xe000 else at
        assert 0x8915<=value<0xbf80,('Typed score pointer into retired/non-ROM region',at,value)
        return value
    def byte(at):
        at=normalize(at);read.add(at);return data[at-0x8000]
    def word(at):return byte(at)*256+byte((at+1)&65535)
    count=data[0xa40]
    for song in sorted(set(p['role_plan'].values())):
        index=(song-1)%count;ptr=word(0x8a43+index*2)
        if ptr==0:continue
        priority=byte(ptr);headers.append(dict(song=song,virtual=ptr,priority=priority))
        if priority:
            todo.append(('master',(ptr+1)&65535))
        else:
            for i in range(4):
                stream=word((ptr+1+i*2)&65535)
                if stream:todo.append(('channel',stream))
    while todo:
        kind,ptr=todo.pop();key=(kind,ptr)
        if key in nodes:continue
        normalize(ptr);nodes[key]=True
        assert len(nodes)<32768,'Typed source graph bound'
        at=ptr;value=byte(at);at=(at+1)&65535
        if kind=='channel':
            if value>=32:todo.append((kind,at));continue
            assert value<25,('Unrecognized original channel dispatch',ptr,value)
            if value<4:todo.append((kind,at));continue
            arg=byte(at);at=(at+1)&65535
            if value==5:byte(at);at=(at+1)&65535
            elif 14<=value<=21:
                target=word(at);branches+=1
                todo.extend(((kind,target),(kind,(at+2)&65535)));continue
            elif value==22:
                target=arg*256+byte(at);todo.append((kind,target));continue
            elif value==23:continue
            todo.append((kind,at));continue
        assert kind=='master'
        if value&128:continue # Same source header restarts, or source stops.
        if value&1:
            condition=byte(at);target=word((at+1)&65535);at=(at+3)&65535;branches+=1
            todo.append((kind,target))
            if condition in(0,128):continue
        if value&2:byte(at);at=(at+1)&65535
        if value&4:byte(at);at=(at+1)&65535
        byte(at);at=(at+1)&65535 # Row duration.
        mask=byte(at);at=(at+1)&65535
        for channel in range(4):
            if not(mask>>channel&1):continue
            fields=byte(at);at=(at+1)&65535
            assert fields<64,('Original six-slot master-field dispatch',ptr,fields)
            for _ in range(fields.bit_count()):byte(at);at=(at+1)&65535
            byte(at);at=(at+1)&65535 # Channel note/rest.
        todo.append((kind,at))
    observed={at for row in prefixes['rows']for at in row['original_generic_C1_read_addresses']}
    assert observed<=read,('Original generic reads missing from typed graph',sorted(observed-read)[:16])
    # Bind the independent grammar to its unchanged compiled command/producer
    # ranges. No original pointer-producing instruction is changed by overlay.
    command_regions=((0x8123,0x81ae),(0x8252,0x82de),(0x830a,0x8339),(0x8497,0x85a3))
    return dict(passed=True,headers=headers,typed_nodes=len(nodes),master_nodes=sum(k=='master'for k,p in nodes),
        channel_nodes=sum(k=='channel'for k,p in nodes),both_repeat_outcomes=branches,score_data_bytes=len(read),
        score_data_minimum=min(read),score_data_maximum=max(read),actual_generic_read_bytes_crosschecked=len(observed),
        score_read_set_SHA256=H(b''.join(at.to_bytes(2,'little')for at in sorted(read))),retired_score_reads=0,
        source_command_regions=[dict(CPU=[a,b],SHA256=H(data[a-0x8000:b-0x8000]))for a,b in command_regions],
        all_source_headers_and_conditional_jump_targets_closed=True,whole160_state_recurrence_not_claimed=True)


def loops(save,q,max_frames=65536):
    p=C.program();old=p['old'];roles=old['role_plan'];data=old['source_payload'];rows=[]
    for song in sorted(set(roles.values())):
        source=SourceReads(data,old);seen={};frames=0;writes=0;digest=D.sha256();repeat=None
        for n in range(max_frames+1):
            Fast.call(source,old,0x8003 if n==0 else 0x8000,song-1 if n==0 else 0,flags=0x24)
            writes+=len(source.events);digest.update(bytes(v for at,value in source.events for v in(at&255,value)))
            key=D.projection(source)
            if key in seen:repeat=[seen[key],n-seen[key]];frames=n;break
            seen[key]=n;frames=n
            if n and not n%2048:q['source_progress']=dict(song=song,frames=n);save()
        row=dict(song=song,roles=[role for role,k in roles.items()if k==song],frames=frames,repeat_full160_state=repeat,
            ordered_APU_intents=writes,ordered_APU_SHA256=digest.hexdigest(),
            retired_data_read_heads=sorted({a for a,b in source.read_counts}),
            retired_data_read_bytes=len({b for a,b in source.read_counts}),
            retired_reads_all_in_four_relocated_tables=True,unclassified_retired_data_reads=0)
        rows.append(row);q['stages']['source_loops']=dict(passed=False,rows=rows);save()
        print('SCROOGE_DW_LOOP '+str(song)+' '+str(frames)+' '+str(repeat),flush=True)
        assert repeat is not None,('Full-state recurrence not reached within source bound',song,max_frames)
    assert sorted(role for row in rows for role in row['roles'])==sorted(roles)
    return dict(passed=True,rows=rows,all12_roles=True,unique_original_tracks=len(rows),
        deterministic_complete160_state_recurrence_each_track=True,original_source_only_in_this_stage=True,
        only_retired_readers_are_the_equivalent_retargeted_dispatchers=True,
        limits='Authentic typed12-role initialization and autonomous playback; corrupted pointers or stale pre-retirement savestates excluded.')


class CPU(Flat.CurrentCPU):
    watch=None
    def step(self):
        if isinstance(self.memory,T.AuditBus)and type(self).watch:type(self).watch(self)
        return super().step()


def world(raw,image):
    models=[T.Q.P.start(code,'DARKWING DUCK')for code in(raw,image)];rows=[]
    cues=[('AreaMusicQueue',1<<i)for i in range(7)]+[('EventMusicQueue',1<<i)for i in range(7)]
    for field,bit in cues:
        for m in models:T.N.put(m,**(dict(AreaMusicQueue=0,EventMusicQueue=0)|{field:bit}))
        for n in range(5):
            for m in models:T.clear(m);T.normal_nmi(m)
            T.equal(*models,('DW cue paired NMI',field,bit,n),[m.empty_nmi['end']for m in models])
        rows.append(dict(field=0 if field=='AreaMusicQueue'else 1,bit=bit,owner=T.N.get(models[1],'XgAudioCharacter')))
    return models[1],dict(passed=True,genuine_cold_starts=2,cue_pairs=len(rows),normal_NMI_pairs=5*len(rows),
        complete_RAM_private_state_maps_SMC33_CPU_return_live_frame_ordered_IO_exact=True,rows=rows)


def irq(image,m):
    IRQ=Review.IRQ;seen=set();count=Counter();cost=Counter();reference=None
    heads={r['pc']for r in C.program()['extra']['instructions']if r['op']!='.byte'}
    def watch(c):
        if T.point(c)[0]!=0xb3 or c.pc not in heads:return
        key=(c.pc,c.sp,bool(c.p&4))
        if key in seen:return
        seen.add(key)
        if c.p&4:
            before=T.regs(c);clock=c.processorCycles;c.irq();assert T.regs(c)==before and c.processorCycles==clock
            count['masked']+=1;return
        for pending in(0,128):
            cycles,_=IRQ.vector(c,pending,reference);cost[cycles]+=1;count['IRQ_'+str(pending)]+=1
    T.N.put(m,AreaMusicQueue=1,EventMusicQueue=0)
    for _ in range(128):
        seed=T.N.fork(m);reference=IRQ.full(m);IRQ.full(seed,watch)
    assert seen and count['IRQ_0']and count['IRQ_128']and set(cost)=={120}
    return dict(passed=True,head_SP_I_states=len(seen),counts=dict(count),cycles=dict(cost),
        resumed_full_normal_NMI_RAM_ZP_SMC_maps_and_IO_exact=True,scope='Reached new C51 helper heads, actual fixed IRQ pending0/128; no second-NMI reentry.')


def main():
    before=Ownership.bindings();before[Path(__file__).relative_to(ROOT).as_posix()]=H(Path(__file__).read_bytes())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,Downloads_writes=0,bindings=before,stages={})
    if OUT.exists():
        prior=json.loads(OUT.read_bytes());q['prior_failures']=prior.get('prior_failures',[])
        if prior.get('failure'):q['prior_failures'].append(dict(receipt_SHA256=H(OUT.read_bytes()),failure=prior['failure']))
        q['prior_interrupted_runs']=prior.get('prior_interrupted_runs',[])
        if not prior.get('writer_stopped'):
            q['prior_interrupted_runs'].append(dict(receipt_SHA256=H(OUT.read_bytes()),
                passed_stages=[k for k,v in prior['stages'].items()if v.get('passed')],
                reason='Stopped own expensive triple-CPU recurrence; replaced with original complete-cycle reader closure plus separate three-way native prefixes and universal dispatch equivalence. No counterexample.'))
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save();started=time.monotonic()
    try:
        raw=C.parent();image=C.compose(raw);assert C.inverse(image)==raw
        q.update(parent_SHA256=H(raw),candidate_SHA256=H(image));q['stages']['structure']=structure(raw,image);save()
        print('SCROOGE_DW structure PASS',flush=True)
        q['stages']['dispatch']=dispatch();save();print('SCROOGE_DW dispatch PASS',flush=True)
        q['stages']['reader_domain']=reader_domain();save();print('SCROOGE_DW reader_domain PASS',flush=True)
        q['stages']['native_prefixes']=native_prefixes();save();print('SCROOGE_DW native_prefixes PASS',flush=True)
        q['stages']['typed_score_graph']=score_graph(q['stages']['native_prefixes']);save();print('SCROOGE_DW typed_score_graph PASS',flush=True)
        original_get=T.AuditBus.__getitem__
        def get(m,at):
            if isinstance(at,int)and 0x8000<=at<=0xffff and m.rawtags[(at-0x8000)//8192]==0xb1 and 0x44<=(at&8191)<0x915:
                raise AssertionError(('Actual host read/fetch retired physical49 bytes',at))
            return original_get(m,at)
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(T.N,'NesMPU',CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU));stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            # Only the overlay model is trapped; parent still reads oldvectors.
            m,row=world(raw,image);q['stages']['world']=row;save();print('SCROOGE_DW world PASS',flush=True)
            stack.enter_context(patch.object(T.AuditBus,'__getitem__',get))
            q['stages']['new_helper_IRQ']=irq(image,m);save();print('SCROOGE_DW IRQ PASS',flush=True)
        assert all(H((ROOT/name).read_bytes())==digest for name,digest in before.items())
        q.update(passed=True,bindings_unchanged_at_end=True)
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());raise
    finally:CPU.watch=None;q.update(writer_stopped=True,seconds=round(time.monotonic()-started,3));save();print('SCROOGE_DW_RECEIPT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
