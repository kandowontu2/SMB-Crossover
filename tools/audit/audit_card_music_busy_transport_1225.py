"""Bounded real-caller busy-NMI/catchup transport; no native phase claim."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,traceback
import audit_card_music_dispatch_transport_1225 as Batch

ROOT=Path(__file__).resolve().parents[2]
KEY='AEC2_card_music_busy_catchup_transport_1225'
H=lambda b:sha256(b).hexdigest()
T,Route,Y=Batch.T,Batch.Route,Batch.Y
NAMES=('MARIO','SCROOGE MCDUCK','KIRBY','OCTOPUS')


class Runner(Batch.Runner):
    def __init__(self,m,label):
        super().__init__(m,label);self.interrupts=[];self.catchups=[]
    def interrupt_cut(self,kind):
        c=self.c;entry=Y.regs(c);oldphase=self.phase;oldskip=self.m[0x13a]
        assert self.m[0x139]==255 and self.m.ppuctrl&128
        if kind=='IRQ':assert not c.p&4
        self.begin(('NMI'if kind=='NMI'else'IRQ')+'-busy-cut')
        self.head=dict(physical_PRG=Y.point(c)[0],PC=f'{c.pc:04X}',kind='hardware-NMI',actual_interrupt=kind)
        self.in_step=self.cov.enabled=True
        try:self.p.interrupt(c,kind)
        finally:self.in_step=self.cov.enabled=False
        self.until(lambda:(c.pc,c.sp)==(entry[5],entry[4]))
        assert Y.regs(c)==entry and self.m[0x139]==255 and self.audio_stop is None
        assert self.m[0x13a]==((oldskip+1)&255 if kind=='NMI'else oldskip)
        self.interrupts.append(dict(kind=kind,entry=entry,returned=Y.regs(c),NmiDisable=255,
            NmiSkipped_before=oldskip,NmiSkipped_after=self.m[0x13a],Y_origin_live=self.p.y,
            pointer_origin_live=self.ptr.active,PPUCTRL=self.m.ppuctrl,
            scope='Instruction-boundary source interrupt. NMI enabled and busy flag native-owned; exact raster/pending-edge time is unbound. IRQ is conservative I-clear actual-handler coverage, not an assertion that this screen has a pending IRQ.'))
        self.begin(oldphase)
    def finish(self,catchup=False):
        stop=0x82d0 if catchup else 0x82be
        self.until(lambda:(self.c.pc,self.c.sp)==(stop,252));self.count+=1
    def catchup(self,target):
        self.begin('Idle-catchup-branch')
        self.until(lambda:self.c.pc==0x82c4)
        before=dict(registers=Y.regs(self.c),NmiSkipped=self.m[0x13a],VRAM_AddrCtrl=self.m[0x774],
            task=Route.Exit.state(self.m))
        self.until(lambda:self.c.pc==0x82c7)
        assert not self.c.p&1 and self.m[0x774]not in(3,6)
        self.until(lambda:self.c.pc==0x82d9)
        self.catchups.append(dict(before=before,entry=Y.regs(self.c),target=target,
            actual_taken_branch='82C7 BCS not taken; 82CD JSR82D9',native_fields_repaired=False))
        self.begin('Main-'+target)


def case(raw,image,name,label,cut):
    m,route,phases=Route.capture(image,name);r=Runner(m,label)
    get,put=T.AuditBus.__getitem__,T.AuditBus.__setitem__
    def read(bus,i):
        value=get(bus,i);r.cov.access(bus,i,'read')
        if bus is m and r.in_step:r.ptr.bus_read(i)
        return value
    def write(bus,i,v):
        r.cov.access(bus,i,'write');r.cov.mapping(bus,i,v)
        if bus is m:
            r.write(i,v)
            if r.in_step and r.head and r.head['kind']=='hardware-NMI':r.ptr.hardware_write(i)
        return put(bus,i,v)
    with patch.object(T.AuditBus,'__getitem__',read),patch.object(T.AuditBus,'__setitem__',write):
        r.nmi('Task10');r.main('Task10');r.idle('Task10')
        r.nmi('Task11')
        if cut==12:
            r.main('Task11');r.idle('Task11');r.nmi('Task12')
        r.begin('Main-Task'+str(cut));r.until(lambda:Y.point(r.c)==(126,0x8353))
        assert r.m[0x139]==255 and r.m[0x771]==1
        if not r.p.active:r.start_y(label+' Task'+str(cut)+' returnY'+str(r.c.y))
        r.interrupt_cut('NMI');r.interrupt_cut('IRQ');r.finish()
        if cut==11:
            r.catchup('Task12');r.until(lambda:Y.point(r.c)==(126,0x8353))
            assert len(r.y_proofs)==1 and not r.p.active
            r.start_y(label+' catchupTask12 returnY'+str(r.c.y));r.finish(catchup=True)
            r.idle('Task12');r.nmi('Setup');r.begin('Main-Setup-prefix')
        else:r.catchup('Setup-prefix')
        r.until(lambda:r.ptr.dead is not None)
    assert len(r.y_proofs)==2 and not r.p.active and not r.ptr.consumer and r.ptr.authorized_jump
    assert r.count==3 and not r.cov.violations
    return dict(passed=True,name=name,label=label,busy_cut_Task=cut,route_seed_Main=route,
        interrupt_cuts=r.interrupts,actual_catchup_branches=r.catchups,Y_proofs=r.y_proofs,
        pointer=dict(events=r.ptr.events,dispatches=r.ptr.dispatches,sole_own_dispatch=r.ptr.authorized_jump,
            complete_overwrite=r.ptr.dead,first_semantic_consumer=r.ptr.consumer),
        native_fields_repaired=False,registers_repaired=False,same_CPU_and_stack=True,
        complete_Mains=r.count,final_registers=Y.regs(r.c),final_state=Route.Exit.state(m),
        queue_writes=r.queue_events,audio_calls=r.audio_calls,
        all_writes_SHA256=H(json.dumps(r.writes,separators=(',',':')).encode()),
        coverage=dict(initial_PRG_tags=r.initial_tags,initial_6000_WRAM_bank=0,
            high_WRAM_maps=0,high_WRAM_accesses=0,mapper_writes=r.cov.maps,
            counts=[dict(phase=p,kind=k,bank=b,count=n)for(p,k,b),n in sorted(r.cov.accesses.items())],
            scope='Native mode3/6000bank0; actual map/read/write exclusion4..7, not an8bank snapshot.'),
        scope='Transport/first-use proof only on initialized real-caller continuations. One source busyNMI actually increments013A and triggers the native single-catchup branch. No invented skip flag, no extra tick assertion, no schedule/audio equivalence or native physical phase qualification.')


def bindings(raw):
    off=lambda b,p:16+b*8192+(p&8191)
    specs=((126,0x82b2,39,'Idle normal and singlecatchup caller'),(127,0xedc4,16,'Current gates both VRAM control3 and6'),
        (127,0xe33c,63,'NMI Y/save and busy route'),(127,0xe403,18,'Current NMI register/C-bank restoration'),
        (126,0x8000,68,'Complete native IRQ handler'),(126,0x8353,24,'Current native Mainend transport'))
    return [dict(physical_PRG=b,PC=f'{p:04X}',bytes=n,hex=raw[off(b,p):off(b,p)+n].hex(),
        SHA256=H(raw[off(b,p):off(b,p)+n]),role=role)for b,p,n,role in specs]


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('names',nargs='*');a=p.parse_args()
    rom=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=rom.read_bytes();assert H(raw)==Route.Plan.PIN
    candidate=Route.Plan.apply(raw,Route.Plan.local_records(raw));assert H(candidate)==Route.CANDIDATE
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());previous=outer.get(KEY)
    if previous and previous['source_SHA256']!=H(Path(__file__).read_bytes()):
        assert not previous['passed']
        previous=dict(receipt=previous,classification='Observer stop-PC defect: catchup returns82D0, normal returns82BE; no game semantic consumer or repair. Initial failure retained.')
    else:previous=None
    q=(outer.get(KEY)if previous is None else None)or dict(passed=False,
        input_SHA256=Route.Plan.PIN,candidate_SHA256=Route.CANDIDATE,source_SHA256=H(Path(__file__).read_bytes()),
        source_only=True,Mesen=False,ROM_files=0,new_allocation=False,rows={},bindings=bindings(raw))
    if previous:q['previous_attempts']=[previous]
    assert q['source_SHA256']==H(Path(__file__).read_bytes())
    names=a.names or NAMES;assert set(names)<=set(NAMES)
    with patch.object(Route.Plan,'KEY',KEY):
        for name in names:
            if name in q['rows']:continue
            rows=[]
            try:
                for cut in(11,12):
                    for label,image in(('baseline',raw),('candidate',candidate)):
                        row=case(raw,image,name,label,cut);rows.append(row)
                        print('BUSY_TRANSPORT',name,label,cut,row['passed'],flush=True)
                q['rows'][name]=dict(passed=True,cases=rows)
            except Exception as e:
                q['rows'][name]=dict(passed=False,cases=rows,first_counterexample=repr(e),traceback=traceback.format_exc(limit=5))
                Route.Plan.save(path,q);print('BUSY_TRANSPORT_STOP',q['rows'][name]['first_counterexample'],flush=True);break
            Route.Plan.save(path,q)
        q['passed']=set(q['rows'])==set(NAMES)and all(x['passed']for x in q['rows'].values())
        Route.Plan.save(path,q)
    assert H(rom.read_bytes())==Route.Plan.PIN


if __name__=='__main__':main()
