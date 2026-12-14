"""Actual initialized current-roster NMI independence from foreground M0.

The original empty-actor composer is read-only. This qualification uses the
real eight-bank archive boot/menu/Start producer and actual NMI vectors.
Only the legitimate foreground loop-counter values0..23 andFF are varied.
Hardware writes, timing, all persistent native/WRAM state and raw/live return
frames are compared; M0 itself must be restored to each incoming value.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
import inspect
from pathlib import Path
from unittest.mock import patch

import study_cf_main_hot_lag_1214 as P
import run_global_opening_lag_1129 as Current
import check_celeste_original_api_1212 as CelesteCPU

T=P.Main.T
N=T.N
H=lambda b:sha256(b).hexdigest()
VALUES=(*range(24),255)
COMPOSER=Path('tools/audit/compose_shared_empty_actor_1214.py')
COMPOSER_SHA='0779c29c4f01d80565777a15852b1af391e6bfd8ed39374547c9f88c5e463157'
ACTIVE_NAME=None
LAST_BUS=None
DMC_HELPER=bytes.fromhex('08ae376fe0f0f0038d11402860')


class UnsafeM0(AssertionError):pass


class CurrentAuditCPU(T.Strict.Strict):
    """Keep the source audit, replacing only its obsolete thirteen-EA guard."""
    def step(self):
        m=self.memory
        if not isinstance(m,T.AuditBus):return super().step()
        if T.point(self)[0]==T.C.TAG and T.C.GUARD+43<=self.pc<T.C.END:
            raw=m.bundle['raw'];at=T.C.off(T.C.GUARD+43)
            assert raw[at:at+13]==DMC_HELPER,('Current DMC helper binding',T.point(self))
        op=m[self.pc]
        assert op!=0,('BRK before source execution',T.point(self),self.sp)
        mode=self.disassemble[op][1]
        old=m.audit_fetch
        m.audit_fetch=(self.pc,self.pc+T.SIZES.get(mode,1),T.point(self))
        try:
            if op in(0xb3,0x0b,0x2b,0x4b,0xcb):
                # Current Celeste host explicitly maps its original source
                # core into RAM6 and enables these intentional opcodes.
                assert m.rawtags[2]==6 and 0xc000<=self.pc<0xe000 and m[0x730a]==4 and m[0x6002]==0,('Unexpected undocumented instruction',T.point(self),op)
                m.audit_fetch=(self.pc,self.pc+2,T.point(self))
                return CelesteCPU.CPU.step(self)
            return super().step()
        finally:m.audit_fetch=old


class WatchBus(P.Bus64):
    def __init__(self,*args,**kwargs):
        global LAST_BUS
        self.m0_watch=False;self.m0_access=[];self.m0_written=False
        self.m0_point=None;self.m0_cycle=0;self.hardware=[]
        self.boot_point=None;self.map_history=[]
        super().__init__(*args,**kwargs)
        LAST_BUS=self
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if self.m0_watch and isinstance(at,int)and 0<=at<0x2000 and at&0x7ff==0xb:
            self.m0_access.append(('read',self.m0_point,value,self.m0_written))
        return value
    def __setitem__(self,at,value):
        if self.m0_watch and isinstance(at,int):
            if 0<=at<0x2000 and at&0x7ff==0xb:
                self.m0_access.append(('write',self.m0_point,value,self.m0_written));self.m0_written=True
            if 0x2000<=at<=0x2007 or 0x4000<=at<=0x4017 or 0x5000<=at<=0x5206:
                self.hardware.append((self.m0_cycle,at,value&255))
        result=super().__setitem__(at,value)
        if ACTIVE_NAME=='SUNNY'and at in(0x5115,0x5116):
            self.map_history.append((self.boot_point,at,value,tuple(self.rawtags),self[0x145],self[0x7da1],self[0x6002]))
            self.map_history=self.map_history[-40:]
        return result


def run_nmi(seed,value,busy,queues):
    original=seed if busy else None
    m=N.fork(original.memory if busy else seed)
    assert isinstance(m,WatchBus)
    if busy:
        assert N.get(m,'NmiDisable')&128 and original.pc==0xb6d2 and m.rawtags[1]==0x84
    else:N.put(m,NmiDisable=0)
    N.put(m,**queues)
    m[0xb]=value
    T.clear(m);m.hardware=[];m.m0_access=[];m.m0_written=False
    cpu=N.NesMPU(memory=m,pc=original.pc if busy else 0x5b00)
    cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=(original.a,original.x,original.y,original.p,original.sp)if busy else(0x39,0x57,0xa3,0x31,224)
    stop=cpu.pc,cpu.sp
    before=T.regs(cpu);live=T.peek(m,0x101+cpu.sp,0x200)
    m.m0_watch=True;cpu.nmi();heads=Counter();minimum=cpu.sp
    for steps in range(300000):
        if(cpu.pc,cpu.sp)==stop:break
        m.m0_point=T.point(cpu);m.m0_cycle=cpu.processorCycles
        heads[m.m0_point]+=1;minimum=min(minimum,cpu.sp)
        assert m[cpu.pc],('Initialized NMI BRK',T.point(cpu))
        cpu.step()
    else:raise AssertionError(('Initialized NMI bound',T.point(cpu)))
    m.m0_watch=False
    assert T.regs(cpu)==before and T.peek(m,0x101+cpu.sp,0x200)==live,'Actual raw/live NMI frame'
    if m[0xb]!=value:raise UnsafeM0(('Foreground M0 not restored',value,m[0xb]))
    # Every allocated native byte and every physical WRAM bank is retained.
    # The incoming counter and retired ISR stack are the only excluded bytes.
    native=T.peek(m,0,0xb)+T.peek(m,0xc,0x17b)+T.peek(m,0x101+cpu.sp,0x8000)
    view=(native,tuple(map(bytes,m.ram)),tuple(m.rawtags),m.low_bank,
        tuple(m.chr_latches),m.upper,m.ppu_addr,m.toggle,m.buffer,
        bytes(m.vram),m.ppuctrl,tuple(m.protection),tuple(m.hardware),cpu.processorCycles,
        tuple(sorted(heads.items())))
    assert not m.blocked
    return view,dict(cycles=cpu.processorCycles,instructions=steps,minimum_SP=minimum,
        hardware_writes=len(m.hardware),APU_writes=sum(0x4000<=at<=0x4017 or 0x5000<=at<=0x5015 for _,at,_ in m.hardware),
        M0_reads_before_write=[row for row in m.m0_access if row[0]=='read'and not row[3]],
        M0_all_access=m.m0_access),m


class Capture:
    def __init__(self):self.busy=None;self.end=None
    def run(self,c,stop):
        for _ in range(2500000):
            if(c.pc,c.sp)==stop:
                self.end=T.regs(c);c.memory.joint_last_Main=self.end;return
            if self.busy is None and c.pc==0xb6d2 and c.memory.rawtags[1]==0x84:
                q=N.NesMPU(memory=N.fork(c.memory),pc=c.pc)
                q.a,q.x,q.y,q.p,q.sp=c.a,c.x,c.y,c.p,c.sp
                self.busy=q
            assert c.memory[c.pc],('Captured Main BRK',T.point(c))
            c.step()
        raise AssertionError(('Captured Main bound',T.point(c)))


def qualify_name(raw,name):
    seed=T.Q.P.start(raw,name)
    assert isinstance(seed,WatchBus)
    capture=Capture()
    for _ in range(4):
        T.B.main_step(seed,0,capture)
        if capture.busy is not None:break
    assert capture.busy is not None,(name,'No actual changed classifier context captured')
    patterns=[('quiet',{}),('native_mixed_SFX',{'Square1SoundQueue':128,'Square2SoundQueue':32,'NoiseSoundQueue':2}),
        ('pause',{'GamePauseStatus':1,'PauseSoundQueue':1}),
        ('area_ground',{'AreaMusicQueue':1}),('event_end_level',{'EventMusicQueue':32})]
    for field in('Square1SoundQueue','Square2SoundQueue','AreaMusicQueue','EventMusicQueue'):
        for bit in range(8):patterns.append((field+'_'+str(1<<bit),{field:1<<bit}))
    patterns.extend((('NoiseSoundQueue_1',{'NoiseSoundQueue':1}),('NoiseSoundQueue_2',{'NoiseSoundQueue':2})))
    rows=[];access=Counter();all_heads=set();pairs=0;executions=0
    for busy in(False,True):
        for kind,queues in patterns:
            reference=None;summary=None;no_access=False
            for value in(255,*range(24)):
                view,row,_=run_nmi(capture.busy if busy else seed,value,busy,queues);executions+=1
                if reference is None:reference=view;summary=row
                else:
                    if view!=reference:raise UnsafeM0((name,busy,kind,value,'M0 affects initialized NMI',
                        [index for index,(a,b)in enumerate(zip(reference,view))if a!=b]))
                    pairs+=1
                for operation,point,datum,previously_written in row['M0_all_access']:
                    access[operation,str(point),previously_written]+=1
                    all_heads.add(str(point))
                if not row['M0_all_access']:
                    no_access=True;break
            rows.append(dict(busy=busy,queue_case=kind,M0_values_proven=25,
                proof='No M0 read/write: deterministic trace independent of all incoming values'if no_access else'All25 legitimate input values executed and exact',
                cycles=summary['cycles'],
                minimum_SP=summary['minimum_SP'],hardware_writes=summary['hardware_writes'],APU_writes=summary['APU_writes'],
                M0_reads_before_write=summary['M0_reads_before_write']))
    return dict(name=name,passed=True,proof_version=2,raw=N.get(seed,'SelectedCharacter'),comparisons=pairs,executions=executions,rows=rows,
        input_SHA256=H(raw),
        busy_context=dict(PC=capture.busy.pc,SP=capture.busy.sp,AXYP=[capture.busy.a,capture.busy.x,capture.busy.y,capture.busy.p],
            maps=list(capture.busy.memory.rawtags),NmiDisable=N.get(capture.busy.memory,'NmiDisable'),
            FamilyMainCommit=N.get(capture.busy.memory,'FamilyMainCommit')),
        M0_access_sites=[dict(operation=k,point=p,after_own_write=w,count=n)for(k,p,w),n in sorted(access.items())],
        M0_access_heads=sorted(all_heads),actual_initialized_menu_Start=True,
        hardware_timing_APU_PPU_mapper_persistent_native_all8WRAM_and_instruction_counts_exact=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--limit',type=int)
    ap.add_argument('--names',nargs='*')
    ap.add_argument('--sonic-descendant',action='store_true',help='Bind the exact two-query Sonic-only descendant and replay both Sonic producers.')
    args=ap.parse_args();raw=T.ROM.read_bytes();assert H(COMPOSER.read_bytes())==COMPOSER_SHA
    roster=Current.Cadence.Previous.roster(raw)
    names=args.names or list(roster)
    assert set(names)<=set(roster)
    if args.limit:names=names[:args.limit]
    path=args.output/'receipt.json';outer=json.loads(path.read_text())
    result=outer.setdefault('empty_actor_music_M0_1214',dict(rows=[],blocked=[],passed=False))
    rebind=None
    if result.get('input_SHA256')not in(None,H(raw)):
        if args.sonic_descendant:
            import compose_sonic_two_query_exit_1214 as Sonic
            assert H(Path(Sonic.__file__).read_bytes())=='067b1e5fc3d463958b9ec2a340af4d4fc1a53fd1e36279479014080707a300af'
            baseline=Sonic.inverse(raw,expected_parent=result['input_SHA256'])
            cookie=Sonic.Parent.Packet.COOKIE_AT
            allowed=((Sonic.AT,Sonic.AT+208),(cookie,cookie+16))
            changes=[at for at,(a,b)in enumerate(zip(baseline,raw))if a!=b]
            assert changes and all(any(lo<=at<hi for lo,hi in allowed)for at in changes)
            rebind=dict(baseline_SHA256=H(baseline),current_SHA256=H(raw),
                exact_inverse_reconstructs_baseline=True,changed_bytes=len(changes),
                allowed_file_half_open=allowed,all_other_bytes_identical=True,
                no_NMI_music_APU_or_mapper_dispatch_code_changes=True,
                source_SHA256=H(Path(Sonic.__file__).read_bytes()))
            names=['SONIC','SUPER SONIC']
            result.setdefault('baseline_Sonic_rows',[row for row in result['rows']if row['name']in names and row.get('input_SHA256',result['input_SHA256'])==H(baseline)])
            result['rows']=[row for row in result['rows']if row['name']not in names or row.get('input_SHA256')==H(raw)]
            result['current_descendant_binding']=rebind
            result['baseline_completed_names']=len(set(row['name']for row in result['rows'])|set(row['name']for row in result['baseline_Sonic_rows']))
        else:
            result=dict(rows=[],blocked=[],passed=False);outer['empty_actor_music_M0_1214']=result
    if any(row.get('proof_version')!=2 for row in result['rows']):
        result['previous_exhaustive_rows']=result['rows'];result['rows']=[]
    result.update(input_SHA256=result.get('input_SHA256')if rebind else H(raw),source_SHA256=H(Path(__file__).read_bytes()),
        original_composer_SHA256=COMPOSER_SHA,expected_roster_names=list(roster),
        legitimate_foreground_M0_values=list(VALUES),source_only=True,Mesen=False,ROM_files=0,
        fixture='Actual current eight-bank Sunny archive boot/menu/Start. BusyNMI captures actual classifier CPU/maps/SP/FamilyCommit inside Main; normalNMI uses completed initialized Main. Legal native cue patterns. NoM0access gives exact trace-induction independence without redundant reruns.')
    result['execution_model_bindings']={Path(module.__file__).name:H(Path(module.__file__).read_bytes())for module in(P,T,N,T.Strict,Current,CelesteCPU)}
    if args.sonic_descendant:
        import audit_current_native_m0_1214 as NativeM0
        result['current_native_SFX_static_M0_closure']={str(owner):NativeM0.review(raw,owner=owner)for owner in(31,9)}
        if rebind:
            for owner in(31,9):
                before=NativeM0.review(baseline,owner=owner)
                after=result['current_native_SFX_static_M0_closure'][str(owner)]
                assert before['native_graph']['code_graph_SHA256']==after['native_graph']['code_graph_SHA256']
            rebind['native_SFX_both_selected_branches_graphs_exact']=True
    result['limits']='All101 initialized opening producers and all39 legal cue cases at actual normal/busy entry; source-native SFX control closure is separately bound. This does not relabel observed cue prefixes as an all-score-state imported-driver proof.'
    result['fixture_corrections']=dict(current_PRG9D_A920_DMC_helper=DMC_HELPER.hex(),
        original_guard_source_SHA256=H(inspect.getsource(T.AuditCPU).encode()),
        Celeste_intentional_undocumented_CPU_source_SHA256=H(inspect.getsource(CelesteCPU.CPU).encode()),
        Celeste_scope='Actual core RAM6 C000..DFFF only, native raw0 alternate4. Original source compile enables _IllegalOpcode_=1. Existing authentic CPU semantics reused exactly.')
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save();done={row['name']for row in result['rows']}
    with T.context(),patch.object(T.W,'ControllerBus',WatchBus),patch.object(T.B.Profile,'normal_nmi',P.normal_nmi):
        class TrackingCPU(CurrentAuditCPU):
            def step(self):
                if ACTIVE_NAME=='SUNNY':self.memory.boot_point=(T.point(self),self.sp,self.a,self.x,self.y,self.p)
                return super().step()
        with patch.object(N,'NesMPU',TrackingCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',TrackingCPU):
            for name in names:
                if name in done:continue
                globals()['ACTIVE_NAME']=name
                try:row=qualify_name(raw,name)
                except UnsafeM0 as error:
                    result['unsafe_M0_dependency']=dict(name=name,error=repr(error));result['passed']=False;save();raise
                except Exception as error:
                    blocked=dict(name=name,error=repr(error)[:3000],source_model_gap=True,
                        map_history=LAST_BUS.map_history if name=='SUNNY'and LAST_BUS is not None else[])
                    result.setdefault('blocked',[]).append(blocked);save()
                    print('M0_BLOCKED '+json.dumps(blocked,separators=(',',':')),flush=True)
                    continue
                result['rows'].append(row);done.add(name)
                result['blocked']=[entry for entry in result.get('blocked',[])if entry['name']!=name]
                save()
                print('M0_HANDLER '+json.dumps(dict(name=name,raw=row['raw'],pairs=row['comparisons'],executions=row['executions'],M0_sites=row['M0_access_sites'],completed=len(done),expected=len(roster)),separators=(',',':')),flush=True)
    result['passed']=done==set(roster)
    for row in result['rows']:row.setdefault('input_SHA256',result['input_SHA256'])
    result['all_current_roster_initialized_NMI_M0_independent']=result['passed']
    result['qualified_initialized_NMI_cases']=result['passed']
    result['current_qualified_SHA256']=H(raw)if result['passed']else None
    result['total_NMI_executions']=sum(row['executions']for row in result['rows'])
    result['M0_total_access_sites']=sum(len(row['M0_access_sites'])for row in result['rows'])
    result['all_busy_contexts_genuine_commit1']=all(row['busy_context']['FamilyMainCommit']==1 for row in result['rows'])
    result['total_comparisons']=sum(row['comparisons']for row in result['rows'])
    save();print('M0_STAGE '+json.dumps(dict(passed=result['passed'],completed=len(done),expected=len(roster),receipt_SHA256=H(path.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
