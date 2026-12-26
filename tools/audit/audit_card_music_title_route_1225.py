"""Actual current reset/title source route, then frozen-plan title callers.

Eight-bank existing peripheral model; no native cadence claim or ROM output.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,copy,traceback
import qualify_visible_boot_splash_1214 as Boot
import check_card_music_bpl_routes_1225 as Route
from verify_native_relocation import NesMPU

ROOT=Path(__file__).resolve().parents[2]
KEY='AEC2_card_music_title_route_1225'
H=lambda b:sha256(b).hexdigest()
T=Route.T
def point(c):
    tag,pc=T.point(c)
    return(tag&127 if tag>=0 else tag,pc)


def wait_vblank(c,step=None):
    # Idle executes unchanged while waiting for the next modeled vblank.
    dots=c.processorCycles*3;frame=dots//Boot.FRAME
    edge=frame*Boot.FRAME+Boot.VSTART
    if edge<=dots:edge+=Boot.FRAME
    while c.processorCycles*3<edge:(step or c.step)()


class Bus(Boot.ClockBus):
    def __init__(self,*a,**kw):
        self.track_prefix=True;self.changed_reads=[];self.actor=None
        super().__init__(*a,**kw)
    def __getitem__(self,i):
        value=super().__getitem__(i)
        if isinstance(i,int)and i>=0x8000:
            tag=self.rawtags[(i-0x8000)//8192]
            if tag&128:
                at=16+(tag&127)*8192+(i&8191)
                if self.track_prefix and(at==Route.Plan.PTR_AT or Route.Plan.CODE_AT<=at<Route.Plan.CODE_AT+32):
                    self.changed_reads.append((getattr(self,'point',None),i,at,value))
        if self.actor:self.actor.read(i,value)
        return value
    def __setitem__(self,i,v):
        if self.actor:self.actor.write(i,v)
        return super().__setitem__(i,v)


class CPU(NesMPU):
    def step(self):
        m=self.memory;m.clock=self.processorCycles;m.point=point(self)
        assert m[self.pc],('Current reset/title BRK',m.point,self.sp)
        return super().step()


def native_nmi(c,bound=200000):
    m=c.memory;entry=T.regs(c);assert m[0x139]==0 and m.ppuctrl&128
    wait_vblank(c);entry=T.regs(c)
    c.nmi()
    for _ in range(bound):
        if(c.pc,c.sp)==(entry[5],entry[4]):break
        c.step()
    else:raise AssertionError(('title NMI bound',T.point(c)))
    assert T.regs(c)==entry


def seed(raw):
    # Native reset starts from explicit cold zeroed WRAM. Disable only the
    # predecessor constructor's preloaded-cache fixture; actual reset below
    # executes every current constructor instruction and produces all8banks.
    with patch.object(Boot.Hot,'boot_banks',lambda unused:(tuple(bytes(8192)for _ in range(4)),{})):
        m=Bus(dict(T.W.Symbols.bundle(),raw=raw))
    reset=int.from_bytes(raw[16+127*8192+0x1ffc:16+127*8192+0x1ffe],'little')
    c=CPU(memory=m,pc=reset);m.actor=None
    history=[];nmis=0;entries=[];prefix_steps=0
    for steps in range(7000000):
        p=point(c)
        if p==(3,0xb62c)and m[0x771]==0 and m[0x73f]==11:break
        if p==(126,0x82b2)and m[0x139]==0 and m.ppuctrl&128:
            native_nmi(c);nmis+=1
        if point(c)==(126,0x82d9):
            state=Route.Exit.state(m)
            if not history or history[-1]!=state:history.append(state)
        if p in((126,0x87a6),(126,0x8746),(3,0xb21e)):
            entries.append(dict(point=p,task=m[0x773],screen_task=m[0x73f],Y=c.y))
        c.step();prefix_steps+=1
        # Observer logs only; emulated fields, CPU and physical banks persist.
        if steps%10000==9999:
            for name in('writes','ram_writes','ppu_log','joint_reads','joint_io_writes'):
                getattr(m,name,[]).clear()
    else:raise AssertionError(('Actual reset/title bound',T.point(c),Route.Exit.state(m)))
    assert not m.changed_reads,('Candidate bytes read before titlefork',m.changed_reads[:8])
    assert len(m.ram)==8 and m[0x771]==0 and m[0x773]==1 and m[0x139]==255
    m.track_prefix=False
    return c,dict(reset_PC=f'{reset:04X}',source_steps=prefix_steps,source_cycles=c.processorCycles,
        scheduled_normal_NMIs=nmis,phase_history=history,title_dispatch_entries=entries,
        fork_point=point(c),fork_registers=T.regs(c),fork_state=Route.Exit.state(m),
        changed_candidate_bytes_read_before_fork=0,all8_WRAM=True,
        RAM4_7_SHA256=[H(bytes(v))for v in m.ram[4:8]],
        initialization='Explicit all-zero cold WRAM/peripheral model then actual installed Reset. No native RAM or SMC repair during execution; current reset produces its own initialized state.',
        timing_scope='Existing ClockBus models PPUSTATUS polling for actual visible boot. Source NMI invoked at modeled vblank after actual waiting Idle with native0139=0/PPUCTRL enabled, advancing the sameCPU through unchanged Idle instructions. Continuous pending-edge history during Main, periodic raster and DMA/DMC stalls are unqualified.')


class Observer:
    def __init__(self,c,label):
        self.c,self.m,self.label=c,c.memory,label;self.m.actor=self
        self.phase='titleTask11';self.ledger=[];self.queues=[];self.calls=[];self.ptr=False;self.ptrreads=[];self.ptrkill=None
        self.head=None;self.public=[];self.indirect=None;self.task14=[]
    def read(self,i,value):
        if self.ptr and i==9:
            self.ptrreads.append(dict(phase=self.phase,point=self.head,value=value))
            raise AssertionError(('Title pointer semantic read after ownJMP',self.label,self.head,value))
    def write(self,i,v):
        if not isinstance(i,int):return
        if i==9 and self.ptr:
            assert self.head==(126,0x8a14)and self.m[7]+256*self.m[8]==0x879d
            assert self.c.y==1 and self.c.a==0xa6 and self.m[0x879e:0x87a0]==[0xa6,0x87]
            self.ptrkill=dict(point=self.head,source_word='126:879E',new_target='87A6',new_value=v,
                no_suffix_reads=len(self.ptrreads)==0,registers=T.regs(self.c));self.ptr=False
        if i==0x101:self.queues.append(dict(phase=self.phase,point=self.head,value=v))
        if 0x2000<=i<=0x5130:self.ledger.append(dict(phase=self.phase,point=self.head,address=i,value=v))
    def step(self):
        c=self.c;m=self.m;self.head=point(c)
        if self.head==(126,0x8d8b):self.calls.append(dict(phase=self.phase,point=self.head,Mode=m[0x771],Y=c.y))
        target=0xb63b if self.label=='baseline'else 0xb63c
        if self.head==(3,target):
            assert m[9]+256*m[10]==target and c.y==26 and c.a==0xb6
            assert c.p&0x82==0x80
            self.indirect=dict(own_target=f'{target:04X}',scratch_low=m[9],scratch_high=m[10],
                JumpEngine='126:8A1B JMP($0009)',entry=T.regs(c),Y=26)
            self.ptr=True
        if self.head==(3,0xb645):self.task14.append(dict(entry=T.regs(c),AFA_entry=True))
        c.step()
    def until(self,predicate,bound=250000):
        for _ in range(bound):
            if predicate():return
            self.step()
        raise AssertionError(('Title successor bound',self.label,self.phase,T.point(self.c)))
    def nmi(self):
        c=self.c;entry=T.regs(c);assert self.m[0x139]==0 and self.m.ppuctrl&128
        self.phase='NMI-before-'+str(self.m[0x73f]);wait_vblank(c,self.step);entry=T.regs(c);c.nmi()
        self.until(lambda:(c.pc,c.sp)==(entry[5],entry[4]))
        assert T.regs(c)==entry


def compare(seedcpu,candidate):
    old=seedcpu;newmem=T.N.fork(old.memory);newmem.bundle=dict(newmem.bundle,raw=candidate)
    for slot,tag in enumerate(newmem.rawtags):
        if tag&128:newmem.raw_page(slot,tag)
    new=CPU(memory=newmem,pc=old.pc)
    for k in('a','x','y','p','sp','processorCycles'):setattr(new,k,getattr(old,k))
    pair=[Observer(old,'baseline'),Observer(new,'candidate')];rows=[]
    for task in(11,12,13,14):
        snapshots=[];returns=[]
        for r in pair:
            assert r.m[0x771]==0 and r.m[0x773]==1 and r.m[0x73f]==task
            r.phase='titleTask'+str(task)
            r.until(lambda:(r.c.pc,r.c.sp)==(0x82be,252));returns.append(T.regs(r.c));snapshots.append(Route.snapshot(r.m))
            r.public.append(dict(task=task,registers=T.regs(r.c),state=Route.Exit.state(r.m)))
        d=Route.differences(*snapshots)
        rows.append(dict(task=task,public_registers=returns,raw_deltas=d))
        assert returns[0]==returns[1],('Title public return differs',task,returns)
        # Retain every raw delta. Only the already-owned live pointer value,
        # dead native stack and rarecall transport can differ here.
        bad=[x for x in d['native']if int(x['address'],16)not in(9,0x7ff4,0x7ff5,0x7ff6)
            and not 0x17b<=int(x['address'],16)<=0x100+returns[0][4]]
        assert not bad and not d['WRAM']and not d['VRAM']and not d['other'],('Title nontransport state differs',task,bad,d['other'])
        for r in pair:
            r.phase='Idle-after-title'+str(task);r.until(lambda:(r.c.pc,r.c.sp)==(0x82b2,253)and r.m[0x139]==0)
            r.nmi()
    # Same CPUs continue through the native PrimarySetup entry far enough to
    # retire the final task14 Y at the unconditional GameLoop LDY7.
    for r in pair:
        r.phase='PrimarySetup-prefix';r.until(lambda:point(r.c)==(126,0x8303))
        assert r.ptrkill and not r.ptr and not r.ptrreads and r.task14
    return dict(passed=True,rows=rows,runners=[dict(label=r.label,public=r.public,
        queue_writes=r.queues,GetAreaMusic_calls=r.calls,task14=r.task14,
        pointer_owned_dispatch=r.indirect,pointer_retirement=r.ptrkill,
        pointer_suffix_reads=r.ptrreads,ordered_IO_SHA256=H(json.dumps(r.ledger,separators=(',',':')).encode()))for r in pair],
        title_Y_contract='Mode0 GetAreaMusic preservesY. Actual Task11/12/13/14 public AXYP/SP/PC match; full authored UpdateNumber executes onTask14. LastY is overwritten8301 before PrimarySetup semantics.',
        pointer_contract='OwnTask12 target3B/3C is used by its corresponding native JMP09 once. The remaining09 byte has no read/copy through actual titleNMI/Idle and is overwritten8A14 by the next Mode0 major dispatcher target87A6. No global mask.',
        no_fields_or_registers_repaired=True,scope='One natural cold-reset source title route. No controller shortcuts, title native phase/audio or arbitrary malformed caller qualification.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    rom=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=rom.read_bytes();assert H(raw)==Route.Plan.PIN
    candidate=Route.Plan.apply(raw,Route.Plan.local_records(raw));assert H(candidate)==Route.CANDIDATE
    q=dict(passed=False,input_SHA256=Route.Plan.PIN,candidate_SHA256=Route.CANDIDATE,
        source_SHA256=H(Path(__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0,new_allocation=False)
    try:
        c,q['actual_reset_title_prefix']=seed(raw);print('TITLE_NATIVE_SOURCE_SEED',q['actual_reset_title_prefix']['source_steps'],flush=True)
        q['comparison']=compare(c,candidate);q['passed']=q['comparison']['passed']
    except Exception as e:q.update(first_counterexample=repr(e),traceback=traceback.format_exc(limit=5))
    q['source_bindings']={p:H((ROOT/p).read_bytes())for p in('tools/audit/qualify_visible_boot_splash_1214.py',
        'tools/audit/study_cf_main_hot_lag_1214.py','tools/audit/study_card_music_bpl_1225.py','src/game.s','src/reset.s')}
    old=json.loads((a.output/'receipt.json').read_bytes()).get(KEY)
    if old:
        assert not old['passed']
        q['previous_attempts']=[dict(receipt=old,classification='Observer used rawtag254/131 as physical126/3 comparisons and never admitted the IdleNMI. This is an observer bound failure, not a changed-game consumer. Retained literally.')]
    with patch.object(Route.Plan,'KEY',KEY):Route.Plan.save(a.output/'receipt.json',q)
    assert H(rom.read_bytes())==Route.Plan.PIN
    print('TITLE_ROUTE',q['passed'],q.get('first_counterexample'),flush=True)


if __name__=='__main__':main()
