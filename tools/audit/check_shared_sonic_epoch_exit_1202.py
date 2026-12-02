"""Source-only qualification for the scoped Sonic epoch exit.

Default stages print compact stdout only. No ROM, fixture, capture or build
receipt is written. Every comparison keeps all footers and stored SP bytes.
Only exact compiled code and the complete cookie fingerprint are normalized.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,as_completed
from hashlib import sha256
import importlib
import json
import multiprocessing
from pathlib import Path
import sys
from unittest.mock import patch

import compose_shared_sonic_epoch_exit_1202 as C
import compose_shared_ff_four_lane_auth_1202 as FF
import check_shared_callback_joint_1130 as J
import check_shared_header_pair_1130 as Shared
import profile_current_cpu_pages_1130 as P

ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
H=lambda data:sha256(data).hexdigest()
N,W,B=J.N,J.W,J.B
PADS=(0,0,1,1,129,129,0,64,0)
RAM_CODE=((0x1A7A,bytes.fromhex('4c82b0'),bytes.fromhex('4cafda')),
          (0x1AAF,b'\xff'*148,C.program()['images']['EXIT']))
REVIEW='check_shared_sonic_epoch_exit_review_1202'


def parent(raw=None):
    raw=ROM.read_bytes()if raw is None else bytes(raw)
    if H(raw)==C.CANDIDATE:raw=C.inverse(raw)
    assert H(raw)==C.PARENT
    return raw


def context():
    return patch.multiple(W,ControllerBus=J.ObservedBus)


def state(m,known=False):
    values=list(J.state(m));ram=[bytearray(b)for b in values[3]]
    if not hasattr(m,'epoch_exit_new'):
        packet=H(C.Snapshot.payload(m.bundle['raw']))
        assert packet in(C.PARENT_PACKET,C.PACKET)
        m.epoch_exit_new=packet==C.PACKET
    new=m.epoch_exit_new
    cookie=C.COOKIE if new else C.OLD_COOKIE
    loaded=all(bytes(ram[b][0x1FE0:0x1FF0])==cookie for b in(2,3))
    if loaded:m.epoch_exit_known_loaded=True
    if loaded or known or getattr(m,'epoch_exit_known_loaded',False):
        for at,old,changed in RAM_CODE:
            expected=changed if new else old
            assert bytes(ram[2][at:at+len(expected)])==expected,('Immutable experiment code',hex(at))
            ram[2][at:at+len(old)]=old
        if new:
            delta=bytes(a^b for a,b in zip(C.OLD_COOKIE,C.COOKIE))
            for bank in(2,3):
                header=bytes(ram[bank][0x1FE0:0x1FF0])
                # Preserve actual all-zero invalidation and every error bit
                # relative to the correctly compiled cookie.
                if any(header):
                    ram[bank][0x1FE0:0x1FF0]=bytes(a^b for a,b in zip(header,delta))
    values[3]=tuple(map(bytes,ram))
    # SHORTRAM continues into page1: native floatey/score state, IRQ fields
    # and NmiDisable139 are live globals. Check them independently from the
    # actual live CPU-stack range, rather than treating page1 as dead stack.
    values.append(J.Strict.peek(m,0x100,0x140))
    return tuple(values)


def equal(old,new,regs=None,label='',known=False):
    assert state(old,known)==state(new,known),(label,'all physical state')
    if regs is not None:
        assert regs[0]==regs[1],(label,'AXYP/SP/PC',regs)
        sp=regs[0][4]
        assert J.Strict.peek(old,0x101+sp,0x200)==J.Strict.peek(new,0x101+sp,0x200),(label,'live stack')
    assert old.joint_reads==new.joint_reads,(label,'ordered hardware reads')
    # Removed/added mapper transactions are individually audited by Trace.
    keep=lambda m:[(a,v)for a,v in m.joint_io_writes if a not in(0x5115,0x5116)]
    assert keep(old)==keep(new),(label,'ordered other hardware writes')
    assert old.joint_oam_dma==new.joint_oam_dma,(label,'OAM DMA')
    assert old.ram_writes==new.ram_writes,(label,'ordered WRAM writes')


class Trace:
    def __init__(self,capture=False):
        self.end=None;self.scope=None;self.transactions=[]
        self.capture=capture;self.seed=None;self.stop=None

    def run(self,c,stop):
        self.stop=stop;m=c.memory
        for _ in range(3000000):
            if(c.pc,c.sp)==stop:
                assert self.scope is None
                self.end=(c.a,c.x,c.y,c.p,c.sp,c.pc)
                return
            pt=J.Strict.point(c)
            if pt==(2,C.HOOK):
                assert self.scope is None
                if self.capture and self.seed is None:self.seed=Shared.clone(c)
                self.scope=dict(target=0xD100+m[0x107+c.sp],oldC=m[0x101+c.sp],
                    begin=len(m.joint_io_writes))
            if self.scope and pt==(2,self.scope['target']):
                actual=m.joint_io_writes[self.scope['begin']:]
                new=H(C.Snapshot.payload(m.bundle['raw']))==C.PACKET
                expected=[(0x5115,3)]if new else[
                    (0x5116,3),(0x5116,self.scope['oldC']),(0x5115,0xC1),(0x5116,2),(0x5115,3)]
                assert actual==expected,('Scoped mapper transaction',actual,expected)
                self.transactions.append(actual);self.scope=None
            c.step()
        raise AssertionError(('Complete Main bound',J.Strict.point(c),c.sp,stop))


def endpoint(c,point,sp,bound=20000):
    for _ in range(bound):
        if(J.Strict.point(c),c.sp)==(point,sp):
            return(c.a,c.x,c.y,c.p,c.sp,c.pc)
        c.step()
    raise AssertionError(('Callback bound',J.Strict.point(c),c.sp,point,sp))


def public(m,row,a=0,x=0,y=0,p=0x31):
    m[0x16A]=a;m[0x16C:0x16E]=(0xB08C+3*row).to_bytes(2,'little')
    c=N.NesMPU(memory=m,pc=0x15A)
    c.a,c.x,c.y,c.p,c.sp=0xC1,x,y,p,224;c.stPushWord(0x5AFF)
    result=endpoint(c,(-1,0x5B00),224,2000000)
    return c,result


def ownership(raw):
    image=C.compose(raw)
    assert C.inverse(image)==raw and C.transform(raw)==image
    allowed={i for at,old,_ in C.static_extents()for i in range(at,at+len(old))}
    changed={i for i,(a,b)in enumerate(zip(raw,image))if a!=b}
    assert changed<=allowed
    oldff=FF.inverse(raw)
    assert H(oldff)==C.Snapshot.CANDIDATE
    assert FF.transform(C.transform(oldff))==image
    assert C.transform(FF.transform(oldff))==image
    assert C.inverse(FF.inverse(image))==oldff
    ffbytes={i for at,old,_ in FF.static_extents()for i in range(at,at+len(old))}
    assert not allowed&ffbytes
    # All eligibility predicates and the old fallback/stamp remain exact.
    oldpage=C.Snapshot.page(raw,334);newpage=C.Snapshot.page(image,334)
    assert oldpage[0x240:0x27A]==newpage[0x240:0x27A]
    assert oldpage[0x27D:0x288]==newpage[0x27D:0x288]
    assert oldpage[0x343:0x380]==newpage[0x343:0x380]==b'\xff'*61
    return dict(passed=True,exact_inverse=True,FF_both_orders_and_disjoint=True,
        extents=[dict(file=at,bytes=len(old),old_SHA256=H(old),new_SHA256=H(new))
            for at,old,new in C.static_extents()],worker_bytes=148,
        all_old_epoch_predicates_misses_and_stamp_exact=True,
        no_new_RAM_cache_or_native_code=True,all_native_except_full_Sonic_cookie_exact=True)


def main_profiles(raw,names=('SONIC','SUPER SONIC','MARIO','FF FIGHTER')):
    image=C.compose(raw);rows=[]
    with J.strict_context(),context():
        for name in names:
            models=[P.start(code,name)for code in(raw,image)]
            assert state(models[0])==state(models[1]),(name,'real cold menu/Start endpoint')
            samples=[]
            for pad in PADS:
                traces=[Trace(),Trace()];cost=[]
                for m,t in zip(models,traces):
                    J.clear(m);cost.append(B.main_step(m,pad,t)[0])
                equal(*models,[t.end for t in traces],(name,pad))
                assert len(traces[0].transactions)==len(traces[1].transactions)
                saved=cost[0]-cost[1];calls=len(traces[0].transactions)
                assert saved==calls*23
                if name in('SONIC','SUPER SONIC'):assert(calls,saved)==(13,299)
                else:assert(calls,saved)==(0,0)
                samples.append(dict(pad=pad,saved=saved,fast_calls=calls))
            rows.append(dict(name=name,samples=samples))
            print('EPOCH_MAIN '+json.dumps(rows[-1],separators=(',',':')),flush=True)
    return dict(passed=True,rows=rows,paired_Main=len(names)*len(PADS),
        genuine_cold_menu_Start=True,exact_AXYP_stack_state_WRAM_OAM_IO=True,
        each_changed_mapper_transaction_audited=True,footer_masks=0)


def callback_seed(raw):
    with J.strict_context(),context():
        models=[P.start(code,'SONIC')for code in(raw,C.compose(raw))]
        found=[]
        for m in models:
            records=[];step=J.Strict.Strict.step
            def watch(c):
                if J.Strict.point(c)==(0xC1,0xA738)and not records:
                    records.append(Shared.clone(c))
                return step(c)
            with patch.object(J.Strict.Strict,'step',watch):B.main_step(m,0,Trace())
            assert len(records)==1;found.append(records[0])
        return found


def faults(raw):
    seeds=callback_seed(raw)
    assert state(seeds[0].memory)==state(seeds[1].memory)
    fields=[(0xC119,0),(0xC11A,0),(0xC11B,0),(0xC3F0,0),(0x5FFF,0)]
    fields +=[(W.address(seeds[0].memory.bundle,n),1)for n in('GamePauseStatus','TimerControl')]
    fields +=[(W.address(seeds[0].memory.bundle,'GameEngineSubroutine'),v)for v in(0,1,4,7)]
    fields +=[(W.address(seeds[0].memory.bundle,'FrameCounter'),v)for v in(0,255)]
    cases=[('valid',None)]+[('field',v)for v in fields]
    cases +=[('header',(b,i))for b in(2,3)for i in range(16)]
    cases +=[('P',v)for v in range(256)]+[('A',v)for v in range(256)]
    cases +=[('clock',v)for v in(0,255)]
    groups=Counter();deltas=Counter()
    with J.strict_context(),context():
        for kind,arg in cases:
            pair=[Shared.clone(c)for c in seeds]
            for c in pair:
                m=c.memory
                if kind=='field':
                    at,value=arg
                    if at>=0xC000:m.ram[2][at&8191]=value
                    else:m[at]=value
                elif kind=='header':
                    bank,byte=arg;m.ram[bank][0x1FE0+byte]^=0x80
                elif kind=='P':m[0x10B+c.sp]=arg
                elif kind=='A':m[0x10A+c.sp]=arg
                elif kind=='clock':
                    m[W.address(m.bundle,'FrameCounter')]=arg
                    m.ram[2][0x11B]=m.ram[2][0x3F0]=arg
                m.raw_page(2,m.rawtags[2]);J.clear(m)
            begin=[c.processorCycles for c in pair]
            ends=[endpoint(c,(0xC1,0xAB70),c.sp+11)for c in pair]
            equal(pair[0].memory,pair[1].memory,ends,(kind,arg),known=True)
            delta=(pair[1].processorCycles-begin[1])-(pair[0].processorCycles-begin[0])
            deltas[delta]+=1;groups[kind]+=1
    return dict(passed=True,cases=len(cases),groups=dict(groups),new_minus_old_cycles=dict(deltas),
        all256_Co_P_and_A=True,all32_header_bytes=True,
        poison_semantics='Exact baseline cached/full-auth behavior, not a new unconditional rejection policy.',
        old_Ready_HaveEpoch_engine_pause_timer_epoch_and_wrap_misses_preserved=True,
        known_loaded_cookie_error_bits_exact=True,footer_masks=0)


def lifecycle(raw):
    image=C.compose(raw);rows=[]
    with J.strict_context(),context():
        for name in('SONIC','SUPER SONIC'):
            seeds=[P.start(code,name)for code in(raw,image)]
            for event in('Fresh','Powerup','Death','Scene'):
                models=[N.fork(m)for m in seeds]
                for m in models:J.clear(m);state(m)
                if event in('Fresh','Scene'):
                    row=15 if event=='Fresh'else 19
                    outs=[public(m,row)[1]for m in models]
                elif event=='Powerup':
                    begins=[N.invoke(m,'GuestBeginPowerup',a=0,x=0,y=0)for m in models]
                    assert[{k:o[k]for k in('A','X','Y','P')}for o in begins][0]==[
                        {k:o[k]for k in('A','X','Y','P')}for o in begins][1]
                    outs=[public(m,33)[1]for m in models]
                else:
                    outs=[N.invoke(m,'KillPlayer',a=0,x=0,y=0)for m in models]
                    outs=[tuple(o[k]for k in('A','X','Y','P'))for o in outs]
                assert outs[0]==outs[1]
                assert state(models[0])==state(models[1]),(name,event,'callback state')
                counts=[]
                for _ in range(4):
                    traces=[Trace(),Trace()]
                    for m,t in zip(models,traces):J.clear(m);B.main_step(m,0,t)
                    equal(*models,[t.end for t in traces],(name,event,'Main'))
                    counts.append(len(traces[1].transactions))
                rows.append(dict(name=name,event=event,following_Main=4,fast_calls=counts))
    return dict(passed=True,rows=rows,source_callbacks_not_natural_pickups=True,
        exact_callback_and_following_Main_state=True,footer_masks=0)


def inject(c,kind):
    stop=(c.pc,c.sp);before=(c.a,c.x,c.y,c.p,c.sp);begin=c.processorCycles
    if kind=='IRQ':
        assert not c.p&4;c.irq()
    else:c.nmi()
    for _ in range(300000):
        if(c.pc,c.sp)==stop:break
        c.step()
    else:raise AssertionError(('ISR bound',kind,J.Strict.point(c),stop))
    assert(c.a,c.x,c.y,c.p&0xEF,c.sp)==(before[0],before[1],before[2],before[3]&0xEF,before[4])
    return c.processorCycles-begin


def interrupts(raw,names=('SONIC','SUPER SONIC')):
    rows=[]
    with J.strict_context(),context():
        for name in names:
            seeds=[];stop=None
            for code in(raw,C.compose(raw)):
                m=P.start(code,name);trace=Trace(capture=True);J.clear(m);B.main_step(m,0,trace)
                assert trace.seed is not None
                seeds.append(trace.seed);stop=trace.stop
            assert seeds[0].memory[0x139]==seeds[1].memory[0x139]==255
            probe=Shared.clone(seeds[1]);cuts=[]
            target=0xD100+probe.memory[0x107+probe.sp]
            for _ in range(500):
                pt=J.Strict.point(probe)
                if pt==(2,target):break
                if pt[0]==2 and C.ORIGIN<=probe.pc<C.END:cuts.append(Shared.clone(probe))
                probe.step()
            else:raise AssertionError('Cut capture bound')
            assert len(cuts)==len({c.pc for c in cuts})==55
            for kind in('IRQ','NMI'):
                base=Shared.clone(seeds[0]);J.clear(base.memory);inject(base,kind)
                bt=Trace();bt.run(base,stop)
                for age,cut in enumerate(cuts):
                    c=Shared.clone(cut);J.clear(c.memory);cycles=inject(c,kind)
                    ct=Trace();ct.run(c,stop)
                    # An interrupted prefix is partial, so its mapper writes
                    # are assessed through exact final maps and ISR restoration.
                    equal(base.memory,c.memory,[bt.end,ct.end],(name,kind,hex(cut.pc)))
                    pair=[N.fork(base.memory),N.fork(c.memory)]
                    traces=[Trace(),Trace()]
                    for m,t in zip(pair,traces):J.clear(m);B.main_step(m,1,t)
                    equal(*pair,[t.end for t in traces],(name,kind,hex(cut.pc),'next Main'))
                    rows.append([name,kind,cut.pc,cycles])
                print('EPOCH_ISR '+json.dumps(dict(name=name,kind=kind,cuts=len(cuts)),separators=(',',':')),flush=True)
    return dict(passed=True,cases=len(rows),rows=rows,all55_executed_instruction_boundaries=True,
        current_Main_and_next_real_NMI_Main_exact=True,footer_or_stored_SP_masks=0,
        local_P_comparison_excludes_only_nonphysical_B_bit=True,
        normal_public_worker_reachability_is_separate_review=True)


def bindings():
    modules=(C,FF,C.Snapshot,C.Epoch,J,J.Strict,J.Scan,P,Shared,N,W,
             importlib.import_module(C.assemble.__module__))
    paths={Path(__file__).resolve()}
    for module in modules:
        path=getattr(module,'__file__',None)
        if path:paths.add(Path(path).resolve())
    for cls in(N.NesMPU,W.ControllerBus,P.O.UI.F.NesMPU,J.Strict.ORIGINAL_MPU):
        for base in cls.__mro__:
            module=sys.modules.get(base.__module__)
            if getattr(module,'__file__',None):paths.add(Path(module.__file__).resolve())
    paths.update((ROOT/'src/mmc5.s',ROOT/'src/memory.s',ROOT/'src/guest_powerups.s',
        ROOT/'tools/reference/sonic_current_auth_epoch_1122.s',
        ROOT/'tools/audit/check_shared_sonic_snapshot_ingress_1202.py',
        ROOT/'docs/qa/shared-sonic-snapshot-activation-source-1202.json'))
    return{p.as_posix():H(p.read_bytes())for p in sorted(paths)}


def qualify(raw=None,stage='all',names=None):
    raw=parent(raw);image=C.compose(raw)
    if stage=='ownership':result=ownership(raw)
    elif stage=='main':result=main_profiles(raw,tuple(names)if names else('SONIC','SUPER SONIC','MARIO','FF FIGHTER'))
    elif stage=='faults':result=faults(raw)
    elif stage=='lifecycle':result=lifecycle(raw)
    elif stage=='ISR':result=interrupts(raw,tuple(names)if names else('SONIC','SUPER SONIC'))
    elif stage=='review':result=importlib.import_module(REVIEW).qualify(raw,image)
    elif stage=='all':
        result={'ownership':ownership(raw)};stage_provenance={}
        # One bounded parent owns these source-only child processes. Workers
        # return aggregates in RAM; they create no per-stage output files.
        with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn'))as pool:
            pending={pool.submit(qualify,raw,stage):stage for stage in('main','faults','lifecycle','ISR','review')}
            for future in as_completed(pending):
                name=pending[future];record=future.result()
                assert record['passed']and record['stage']==name
                assert(record['parent_SHA256'],record['candidate_SHA256'])==(C.PARENT,C.CANDIDATE)
                for path,digest in record['bindings'].items():assert H(Path(path).read_bytes())==digest
                result[name]=record['result'];stage_provenance[name]=record['bindings']
                print('EPOCH_STAGE '+json.dumps(dict(stage=name,passed=True),separators=(',',':')),flush=True)
        assert all(v['passed']for v in result.values())
    else:raise ValueError(stage)
    sources=bindings()
    if stage in('all','review'):
        review_result=result['review']if stage=='all'else result
        for path,digest in review_result.get('bindings',review_result.get('source_SHA256',{})).items():
            assert H(Path(path).read_bytes())==digest;sources[path]=digest
    if stage=='all':
        for source_map in stage_provenance.values():sources.update(source_map)
    return dict(passed=True,stage=stage,complete_source_qualification=stage=='all',
        parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,source_CPU_only=True,Mesen=False,
        result=result,bindings=sources,
        stage_provenance=stage_provenance if stage=='all'else None,
        inherited_indexed_range_checker_SHA256='33fcd7a4f10901309f46887934befd0adcf9de32c96e7c3594bd06e8dc018788',
        native_reserved_0100_013f_explicit=True,
        superseded_unaccepted_aggregate=dict(SHA256='eb79c3fbe332669d226ab806944db822653537fc7641d0bcfea4f2b28eaba669',
            reason='Inherited comparator omitted native0100..013F. No runtime bytes changed.'),
        footer_or_stored_SP_masks=0,files_written=0,ROM_copies=0,
        scope='Source CPU only; no native cadence/full-route or delivery claim. Native tests require the complete all-stage proof.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage',choices=('all','ownership','main','faults','lifecycle','ISR','review'),default='ownership')
    p.add_argument('--names',nargs='+')
    p.add_argument('--receipt',type=Path)
    args=p.parse_args()
    proof=qualify(stage=args.stage,names=args.names)
    if args.receipt is not None:
        expected=(ROOT/'build/shared-sonic-epoch-exit-1202/receipt.json').resolve()
        assert args.stage=='all'and proof['complete_source_qualification']
        assert args.receipt.resolve()==expected and not expected.exists()
        expected.parent.mkdir(parents=True,exist_ok=True)
        proof['files_written']=1
        expected.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
        print('SONIC_EPOCH_SOURCE '+json.dumps(dict(passed=True,
            parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
            checker_SHA256=H(Path(__file__).read_bytes()),
            receipt_SHA256=H(expected.read_bytes()),bytes=expected.stat().st_size,
            complete_source_qualification=True),separators=(',',':')),flush=True)
    else:print('SONIC_EPOCH_SOURCE '+json.dumps(proof,separators=(',',':')),flush=True)


if __name__=='__main__':main()

