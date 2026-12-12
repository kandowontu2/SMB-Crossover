"""Current FF transport: source/ZP census, actual callbacks, timing and IRQ.

Dead hardware-stack history differs because14 loan pushes disappear. It is
reported separately; live stack, SMC, complete application/WRAM state and
ordered hardware/private-WRAM events remain exact. One aggregate, no ROM.
"""
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
import json
import traceback
from unittest.mock import patch

import compose_ff_transport_1212 as C
import check_pit_shared_1212 as Shared
import check_ff_joint_host_addon_v2_1211 as V

ROOT,H,off,T,N=C.ROOT,C.H,C.off,Shared.T,Shared.N
Core=C.FF.Core
OUT=ROOT/'build/ff-transport-1212/receipt.json'
STOP=(0x5b00,224)


def census(raw,p):
    ff=p['ff'];s=ff['core']['symbols'];rows={}
    for part in (ff['core'],ff['selector']):
        for r in part['instructions']:
            if r['mode'] in Core.SIZES:rows[r['pc']]=r
    todo=[s['FfPB000'],s['FfNativeInit'],s['FfHostDispatch'],ff['selector']['symbols']['FfClassSelect']]
    seen=set();zp=[];absolute_low=[]
    while todo:
        pc=todo.pop()
        if pc in seen:continue
        assert pc in rows,('FF CFG left authenticated code',hex(pc))
        seen.add(pc);r=rows[pc];op,mode,value=r['op'],r['mode'],r.get('operand');n=Core.SIZES[mode]
        assert raw[off(47,pc):off(47,pc)+n]==bytes(r['data']) if 'data' in r else True
        assert op not in('TXS','RTI','BRK')
        if op=='TSX':assert s['FfHostDispatch']<=pc<s['FfHostDispatch']+46
        if mode in('zpg','zpx','zpy','inx','iny'):
            assert mode in('zpg','iny') and value in(0xe3,0xe4),('Unexpected native FF ZP',r)
            zp.append(dict(PC=pc,op=op,mode=mode,address=value))
        if op not in('JSR','JMP') and mode in('abs','abx','aby','ind') and value is not None:
            end=value+(255 if mode in('abx','aby') else 0)
            assert not any(a<0x2000 and 0xde<=(a&0x7ff)<=0xeb for a in range(value,end+1)),('Native loan alias',r)
            if op in('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'):
                assert not max(value,ff['symbols']['JZpImage'])<=min(end,ff['symbols']['JZpImage']+13),('Driver cannot modify imported image',r)
            if value<0x2000:
                assert mode=='abx' and value==0x102 and op in('LDA','STA') and pc>=s['FfHostDispatch'],('Only local dispatch status frame',r)
                absolute_low.append(r)
        if op in Core.BRANCH:todo.extend((value,pc+n))
        elif op=='JSR':todo.extend((value,pc+n))
        elif op=='JMP':assert mode=='abs';todo.append(value)
        elif op!='RTS':todo.append(pc+n)
    boundaries=((s['FfRead10'],s['FfRead18']),(s['FfRead18'],s['FfWrite4000']))
    reader_rows=[]
    for start,end in boundaries:
        blob=raw[off(47,start):off(47,end)]
        assert len(blob)==69 and blob.startswith(bytes.fromhex('08a5e348a5e448'))
        assert blob.endswith(bytes.fromhex('6885e46885e328ad647460'))
        assert all(any(lo<=r['PC']<hi for lo,hi in boundaries) for r in zp)
        reader_rows.append(dict(C=[start,end],SHA256=H(blob),input_E3_E4_only_saved_then_overwritten_and_restored=True))
    assert len(absolute_low)==2
    dispatch=raw[off(47,s['FfHostDispatch']):off(47,s['FfHostDispatch'])+46]
    assert bytes.fromhex('0848babd0201290409209d0201') in dispatch
    _,bank=Core.original();original=Core.decode(bank)
    assert len(original)==370
    return dict(passed=True,reachable_C47_heads=len(seen),native_ZP_sites=zp,only_native_ZP=[0xe3,0xe4],
                locally_preserving_readers=reader_rows,all_other12_loan_cells_unreferenced=True,
                no_absolute_mirror_or_indexed_ZP_alias=True,only_stack_index_is_current_dispatch_PHP_status=True,
                original370_heads_stack_return_addresses_only=True,
                source_virtual_RAM_is_private_7400_7464=True,all14_JZpImage_values_unchanged_by_driver=True,
                scope='Named Init/Play/class selector/typed4-or5 dispatch closure; caller scratch input only traverses reader PHA/PLA pairs.')


class Recorder(V.Recorder):
    def __init__(self,p,new):
        self.p=p['ff'];self.s=dict(self.p['symbols']);self.s['JCallBridge']=self.s['JFfCallBridge']
        self.ff=self.p['core']['symbols'];_,self.bank=Core.original()
        self.original=self.pending=self.bridge=self.callback=None
        self.inits=[];self.plays=self.stores=self.bridge_returns=self.status_callbacks=0;self.digest=Core.sha256()
        self.writer={self.ff[f'FfWrite{a:04X}']:a for a in Core.program(self.bank)['APU_store_targets']}
        self.new=new;self.transport=p
    def result(self):
        assert self.pending is self.bridge is self.callback is None
        return dict(original_requests=self.inits,original_play_calls=self.plays,ordered_APU_intents=self.stores,
                    trace_SHA256=self.digest.hexdigest(),caller14_ZP_and_C_preserved=self.bridge_returns,
                    all100_source_state_and_play_AXYP_exact=True,source_status_AXYP_and_scoreA_preserved=self.status_callbacks)
    def watch(self,c):
        m=c.memory;tag,pc=T.point(c)
        if self.callback and(pc,c.sp)==self.callback['stop']:
            assert(c.a,c.x,c.y,c.p&0xcf)==self.callback['AXYP']
            assert m.rawtags[1]==0xb0;self.callback=None;self.status_callbacks+=1
        if self.bridge and(pc,c.sp)==self.bridge['stop']:
            row=self.bridge
            assert T.peek(m,0xde,0xec)==row['ZP'] and T.peek(m,0x15a,0x17b)==row['SMC']
            assert T.peek(m,row['live_start'],0x200)==row['live']
            assert m.rawtags[2]==row['C'] and N.get(m,'CurrentBankC')==row['C'] and m.rawtags[1]==0xe6
            self.bridge=None;self.bridge_returns+=1
        if tag in(0xed,0xee) and pc==self.s['JCallBridge']:
            assert self.bridge is None
            ret=list.__getitem__(m,0x101+c.sp)|list.__getitem__(m,0x102+c.sp)<<8
            self.bridge=dict(stop=((ret+1)&65535,c.sp+2),ZP=T.peek(m,0xde,0xec),C=m.rawtags[2],
                             SMC=T.peek(m,0x15a,0x17b),live_start=0x101+c.sp,live=T.peek(m,0x101+c.sp,0x200))
        returned=(tag==0xaf and pc==self.transport['symbols']['FfTransportCoreReturn']) if self.new else(tag in(0xed,0xee) and pc==self.s['JCoreReturn'])
        if returned and self.pending:
            row=self.pending
            assert row['actual']==row['events'],('Original FF APU',row['kind'])
            assert T.peek(m,0x7400,0x7464)==Core.projected(self.original,False)
            if row['kind']=='play':
                a=row['cpu'];assert(c.a,c.x,c.y,c.p&0xcf)==(a.a,a.x,a.y,a.p&0xcf),('Original FF AXYP',c.pc)
            self.stores+=len(row['actual'])
            for address,value in row['actual']:self.digest.update(bytes((address-0x4000,value)))
            self.pending=None
        if tag!=0xaf:return
        assert m.rawtags[1]==0xb0
        if pc==self.ff['FfNativeInit']:
            assert self.pending is None
            self.original=Core.Memory(self.bank);self.original[0x4b]=c.a;self.inits.append(c.a)
            self.pending=dict(kind='init',events=[],actual=[])
        elif pc==self.ff['FfPB000']:
            assert self.pending is None and self.original is not None
            assert(c.x,c.y)==(0,0) and not(c.p&0xcb)
            a,_,_=Core.call(self.original,Core.START,p=c.p)
            self.pending=dict(kind='play',cpu=a,events=list(self.original.events),actual=[]);self.plays+=1
        if pc in self.writer:
            assert self.pending is not None;self.pending['actual'].append((self.writer[pc],c.a))
        if pc==self.ff['FfHostStatus']:
            assert self.callback is None
            ret=list.__getitem__(m,0x101+c.sp)|list.__getitem__(m,0x102+c.sp)<<8
            self.callback=dict(stop=((ret+1)&65535,c.sp+2),AXYP=(c.a,c.x,c.y,c.p&0xcf))


class CPU(Shared.CPU):
    recorder=None
    def step(self):
        if type(self).recorder:type(self).recorder.watch(self)
        return super().step()


def equal(pair,label,endpoints):
    T.equal(*pair,label,endpoints)
    sp=endpoints[0][4]
    dead={a for a in range(0x100,0x200) if list.__getitem__(pair[0],a)!=list.__getitem__(pair[1],a)}
    assert all(0x17b<=a<0x101+sp for a in dead),('Only dead call-stack history may differ',label,sorted(dead))
    return dead


def full(m,recorder,watch=None):
    CPU.recorder=recorder
    try:return Shared.full(m,watch)
    finally:CPU.recorder=None


def openings(raw,image,name,p):
    pair=[];recorders=[]
    for i,blob in enumerate((raw,image)):
        r=Recorder(p,bool(i));CPU.recorder=r
        try:m=T.Q.P.start(blob,name)
        finally:CPU.recorder=None
        pair.append(m);recorders.append(r)
    dead=equal(pair,(name,'cold/menu/Start'),[m.joint_last_Main for m in pair])
    assert recorders[0].result()==recorders[1].result()
    return pair,recorders,dead


def primitive(raw,image,p):
    pair,recorders,dead=openings(raw,image,'FF FIGHTER',p)
    # These fixture calls exercise the public FF transport with every outerP,
    # arbitrary native scratch/image bytes, both actual E mirrors and valid
    # evolving driver state. They do not stand in for the real NMI cases below.
    s=p['ff']['symbols'];entry=p['symbols']['JFfCallBridge'];cost=Counter();cases=0
    CPU.recorder=None
    for bank in p['E_banks']:
        for flags in range(256):
            cpus=[]
            for m in pair:
                T.clear(m);m.raw_page(3,bank|128)
                for i,z in enumerate(range(0xde,0xec)):list.__setitem__(m,z,(flags*37+i*19+11)&255)
                for i in range(14):list.__setitem__(m,s['JZpImage']+i,(flags*53+i*7+23)&255)
                list.__setitem__(m,s['JMode'],4 if flags%16==0 else 5)
                list.__setitem__(m,s['JParam'],0x44)
                c=CPU(memory=m,pc=entry);c.a,c.x,c.y,c.p,c.sp=0xa7,37,91,flags,224;c.stPushWord(0x5aff)
                before=T.peek(m,0xde,0xec);live=T.peek(m,0x1e1,0x200);smc=T.peek(m,0x15a,0x17b)
                T.execute(c,STOP,bound=100000)
                assert T.peek(m,0xde,0xec)==before and T.peek(m,0x1e1,0x200)==live and T.peek(m,0x15a,0x17b)==smc
                cpus.append(c)
            dead.update(equal(pair,('allP transport',bank,flags),[T.regs(c) for c in cpus]))
            delta=cpus[0].processorCycles-cpus[1].processorCycles
            assert delta==385,('Exact FF transport saving',bank,flags,delta)
            cost[delta]+=1;cases+=1
    return dict(passed=True,cases=cases,outer_P_values=256,E_banks=list(p['E_banks']),
                native_DE_EB_and_JZpImage_each_byte_cover_all256=True,cycle_savings=dict(cost),
                exact_AXYP_PC_SP_live_stack_SMC_all_application_WRAM_and_hardware=True,
                dead_stack_history_addresses=sorted(dead),dead_stack_history_is_not_raw_equal=True,
                all14_ordered_image_writes_preserved=True)


def family(raw,image,name,p):
    pair,recorders,dead=openings(raw,image,name,p)
    cost=Counter();minimum=255;vectors=0;cut_rows=[];source_frames=0
    rows=[]
    phases=[('ground',dict(AreaMusicQueue=1,EventMusicQueue=0),64)]
    phases += [(role,dict(AreaMusicQueue=area,EventMusicQueue=event),2) for role,(area,event) in Shared.Flat.ROLES.items() if role!='ground']
    phases += [('effects',dict(Square1SoundQueue=1,Square2SoundQueue=128,NoiseSoundQueue=1),4),
               ('pause',dict(GamePauseStatus=1,PauseSoundQueue=1),4),
               ('resume',dict(GamePauseStatus=0,PauseSoundQueue=2),4),
               ('release',dict(SelectedCharacter=0,AreaMusicQueue=1,EventMusicQueue=0),2)]
    shim_heads={r['pc'] for r in p['instructions']}
    for phase,fields,ticks in phases:
        for i in range(ticks):
            for m in pair:
                if i==0:N.put(m,**fields)
            seed=N.fork(pair[1]) if name=='FF FIGHTER' and phase in('ground','underground','resume') and i==1 else None
            before=recorders[1].bridge_returns
            cpus=[full(m,r) for m,r in zip(pair,recorders)]
            dead.update(equal(pair,(name,phase,i),[T.regs(c) for c in cpus]))
            count=recorders[1].bridge_returns-before
            delta=cpus[0].processorCycles-cpus[1].processorCycles
            assert delta==385*count,('NMI cost tied to actual FF calls',name,phase,i,delta,count)
            cost[delta]+=1;source_frames+=1
            minimum=min(minimum,cpus[1].shared_summary['minimum_SP'])
            assert recorders[0].result()==recorders[1].result()
            if seed is not None:
                seen=set();masked=set()
                def watch(c):
                    nonlocal vectors
                    if T.point(c)[0]!=0xaf or c.pc not in shim_heads:return
                    key=(c.pc,c.x,c.sp,bool(c.p&4))
                    if key in seen:return
                    seen.add(key)
                    if c.p&4:
                        a=T.regs(c);clock=c.processorCycles;c.irq();assert T.regs(c)==a and c.processorCycles==clock
                        masked.add(key);return
                    for pending in(0,128):
                        clock,_=Shared.IRQ.vector(c,pending,cpus[1]);assert clock==120;vectors+=1
                    cut_rows.append(dict(phase=phase,PC=c.pc,X=c.x,SP=c.sp,P=c.p))
                replay=full(seed,None,watch)
                assert T.regs(replay)==T.regs(cpus[1]) and T.J.state(seed)==T.J.state(pair[1])
    return dict(passed=True,name=name,actual_cold_menu_Start=True,NMI_pairs=source_frames,cycle_savings=dict(cost),
                source=recorders[1].result(),all100_source_state_and_original_ordered_APU_exact=True,
                all_private_WRAM_writes_and_hardware_exact=True,all33_SMC_and_live_stack_exact=True,
                dead_stack_history_addresses=sorted(dead),dead_stack_history_not_raw_equal=True,
                minimum_SP=minimum,IRQ_vectors=vectors,IRQ_cuts=cut_rows)


def foreign(raw,image,name,p):
    pair,recorders,dead=openings(raw,image,name,p)
    for label,fields in (('ground',dict(AreaMusicQueue=1,EventMusicQueue=0)),('cave',dict(AreaMusicQueue=4,EventMusicQueue=0)),
                         ('effects',dict(Square1SoundQueue=1,Square2SoundQueue=128,NoiseSoundQueue=1)),
                         ('pause',dict(GamePauseStatus=1)),('resume',dict(GamePauseStatus=0,PauseSoundQueue=2))):
        for m in pair:N.put(m,**fields)
        cpus=[]
        for m,r in zip(pair,recorders):
            if name=='LEONARDO':
                # The older Pit fixture admits only lower126/49. The current
                # turtle source legitimately maps104/107. Use the existing
                # generic frame runner; do not alter its actual mapper/I state.
                CPU.recorder=r
                try:
                    with patch.object(Shared.IRQ,'CPU',CPU):cpus.append(Shared.IRQ.full(m))
                finally:CPU.recorder=None
            else:cpus.append(full(m,r))
        dead.update(equal(pair,(name,label),[T.regs(c) for c in cpus]))
        assert cpus[0].processorCycles==cpus[1].processorCycles
    assert not dead and recorders[1].bridge_returns==0
    return dict(passed=True,name=name,NMI_pairs=5,cycles_and_entire_live_and_dead_stack_exact=True,no_FF_transport_calls=True)


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,Git=False,Downloads_writes=0,stages={},families=[],foreign=[])
    own=Path(__file__).relative_to(ROOT).as_posix()
    if OUT.exists():
        prior=json.loads(OUT.read_bytes())
        if prior.get('parent_SHA256')==C.PARENT and prior.get('bindings'):
            assert all(name==own or H((ROOT/name).read_bytes())==digest for name,digest in prior['bindings'].items())
            q=prior
            if q['bindings'][own]!=H(Path(__file__).read_bytes()):
                q.setdefault('observer_revisions',[]).append(dict(prior_checker=q['bindings'][own],prior_receipt=H(OUT.read_bytes()),
                    retained_stages=list(q['stages']),retained_families=[r['name'] for r in q['families']],
                    retained_foreign=[r['name'] for r in q['foreign']],prior_failure=q.get('failure'),
                    change='Only Leonardo uses the existing generic NMI runner because its legitimate104/107 lower views postdate the Pit-only whitelist. Candidate and all completed cases unchanged.'))
            q.pop('failure',None);q['passed']=False
    q['writer_stopped']=False
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=C.parent();assert H(raw)==C.PARENT
        p=C.program();image=C.compose(raw);assert C.inverse(image)==raw
        q.update(parent_SHA256=H(raw),candidate_SHA256=H(image),funding=p['funding'],
                 journal=[dict(bank=r['bank'],PC=r['PC'],bytes=len(r['after']),before_SHA256=H(r['before']),after_SHA256=H(r['after']),
                               before=r['before'].hex(),after=r['after'].hex(),role=r['role']) for r in C.plan(raw)],
                 A102_unchanged=True,E43_unchanged=True)
        assert raw[off(102,0xa000):off(102,0xa000)+8192]==image[off(102,0xa000):off(102,0xa000)+8192]
        assert raw[off(43,0xe000):off(43,0xe000)+8192]==image[off(43,0xe000):off(43,0xe000)+8192]
        q['stages']['ZP_census']=census(raw,p);save();print('FF_TRANSPORT_CENSUS_PASS',q['candidate_SHA256'],q['journal'],flush=True)
        paths=[Path(__file__),Path(C.__file__),Path(C.Base.__file__),Path(C.FF.__file__),Path(C.FF.FF.__file__),
               Path(C.FF.FF.Compact.__file__),Path(V.__file__),Path(V.Frozen.__file__),Path(Shared.__file__),
               ROOT/'docs/qa/ff-space-1212.json',ROOT/'docs/qa/tmnt-joint-1212.json']
        q['bindings']={path.relative_to(ROOT).as_posix():H(path.read_bytes()) for path in paths}
        q['stages']['fixed_IRQ']=Shared.IRQ.fixed(raw,image)
        with ExitStack() as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(N,'NesMPU',CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU));stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            stack.enter_context(patch.object(Shared,'CPU',CPU))
            if 'allP_transport' not in q['stages']:
                q['stages']['allP_transport']=primitive(raw,image,p);save();print('FF_TRANSPORT_ALLP_PASS',flush=True)
            for name in C.FF.NAMES:
                if any(r['name']==name for r in q['families']):continue
                q['families'].append(family(raw,image,name,p));save();print('FF_TRANSPORT_FAMILY_PASS',name,flush=True)
            for name in ('MARIO','DARKWING DUCK','SCROOGE MCDUCK','OCTOPUS','KIRBY','PIT','ROGUE DAWN','HULK HOGAN','LEONARDO'):
                if any(r['name']==name for r in q['foreign']):continue
                q['foreign'].append(foreign(raw,image,name,p));save();print('FF_TRANSPORT_FOREIGN_PASS',name,flush=True)
        assert sum(r['IRQ_vectors'] for r in q['families'])>0,'Actual I-clear FF transport IRQ cuts required'
        assert all(H((ROOT/name).read_bytes())==digest for name,digest in q['bindings'].items())
        q.update(passed=True,measured_cycles_saved_per_FF_Init_or_Play=385,new_RAM=0,
                 unchanged_local_preserve_readers=True,all14_JZpImage_write_events_preserved=True,
                 unavoidable_difference='Removed14 stack-loan pushes and shallower descendant call frames change dead hardware-stack write history; no raw stack-write-log equivalence is claimed.',
                 future_stack_argument='New shim has no indexed/indirect stack reads or TXS. Authentic FF original code uses stack only for returns; port readers save inputs before reading them back, and balanced dispatch/writer frames consume only locally pushed data. E return tail consumes the same savedC and live callerword; existing nonnested registered interrupt/frame contract applies.',
                 limits=['No native Mesen cadence or60fps result is claimed.','No arbitrary mode, malformed source pointers, wrapped stack or pre-change save-state admission.'])
    except BaseException as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());raise
    finally:
        CPU.recorder=None;q['writer_stopped']=True;save();print('FF_TRANSPORT_RECEIPT',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
