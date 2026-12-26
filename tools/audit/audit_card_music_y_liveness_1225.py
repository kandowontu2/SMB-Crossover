"""Original Task11 Y provenance and WRAM-map exclusion; no BPL execution."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json,copy
from verify_native_relocation import NesMPU
import check_card_music_bpl_routes_1225 as Route

ROOT=Path(__file__).resolve().parents[2]
KEY='AEC2_card_music_Y_first_use_1225'
T=Route.T
H=lambda b:sha256(b).hexdigest()


def point(c):return((c.memory.rawtags[(c.pc-0x8000)//8192]&127)if c.pc>=0x8000 else-1,c.pc)
def regs(c):return(c.a,c.x,c.y,c.p,c.sp,c.pc)


class Provenance:
    def __init__(self):
        self.active=False;self.a=False;self.x=False;self.y=False;self.nz=False;self.stack={}
        self.events=[];self.consumer=None;self.dead=None;self.phase='setup';self.steps=0;self.current_mn=None;self.current_mode=None
    def start(self,c,label):
        self.active=True;self.y=True;self.events.append(dict(kind='origin',label=label,point=point(c),registers=regs(c)))
    def event(self,c,kind,**kw):
        self.events.append(dict(kind=kind,phase=self.phase,point=point(c),registers=regs(c),**kw))
    def interrupt(self,c,kind):
        sp=c.sp
        self.stack[0x100+sp]=False;self.stack[0x100+((sp-1)&255)]=False
        self.stack[0x100+((sp-2)&255)]=self.nz
        c.nmi()if kind=='NMI'else c.irq()
    def step(self,c):
        op=c.memory[c.pc];mn,mode=c.disassemble[op];sp=c.sp
        assert op and mn!='???',('Unsupported source opcode',point(c),op,mn)
        self.current_mn,self.current_mode=mn,mode
        yread=self.y and(mode in('aby','iny')or mn in('CPY','STY','INY','DEY'))
        aread=self.a and(mn in('ADC','SBC','AND','ORA','EOR','CMP','BIT','STA')or mn in('ASL','LSR','ROL','ROR')and mode=='acc')
        xread=self.x and(mode in('abx','zpx','inx')or mn in('CPX','STX','INX','DEX','TXS'))
        flagread=self.nz and mn in('BEQ','BNE','BMI','BPL')
        if self.active and(yread or aread or xread or flagread):
            self.consumer=dict(phase=self.phase,point=point(c),registers=regs(c),opcode=f'{op:02X}',mnemonic=mn,
                reason='Y/index'if yread else'A fromY'if aread else'X fromY'if xread else'NZ fromY')
            return False
        if self.active and mn in('TYA','TAY','PHA','PLA','PHP','PLP','LDY'):
            relevant=(mn=='TYA'and self.y)or(mn=='TAY'and(self.a or self.y))or(mn=='PHA'and self.a)or(mn=='PLA'and self.stack.get(0x100+((sp+1)&255),False))or(mn=='LDY'and self.y)
            if relevant:self.event(c,'transport_or_overwrite',mnemonic=mn,Y_origin=self.y,A_origin=self.a,
                live_stack_origin_addresses=[f'{a:04X}'for a,v in self.stack.items()if v and a>0x100+sp])
        if mn=='PHA':self.stack[0x100+sp]=self.a
        elif mn=='PHP':self.stack[0x100+sp]=self.nz
        elif mn=='PLA':self.a=self.stack.get(0x100+((sp+1)&255),False);self.nz=self.a
        elif mn=='PLP':self.nz=self.stack.get(0x100+((sp+1)&255),False)
        elif mn=='JSR':
            self.stack[0x100+sp]=False;self.stack[0x100+((sp-1)&255)]=False
        elif mn=='RTI':self.nz=self.stack.get(0x100+((sp+1)&255),False)
        elif mn=='TYA':self.a=self.y;self.nz=self.a
        elif mn=='TAY':self.y=self.a;self.nz=self.y
        elif mn=='TAX':self.x=self.a;self.nz=self.x
        elif mn=='TXA':self.a=self.x;self.nz=self.a
        elif mn=='TSX':self.x=False;self.nz=False
        elif mn=='LDY':self.y=False;self.nz=False
        elif mn=='LDX':self.x=False;self.nz=False
        elif mn=='LDA':
            # The observed save/restore idiom uses PLA. A non-PLA stack reload
            # is deliberately unsupported rather than silently untainted.
            if self.active and any(v for a,v in self.stack.items()if a>0x100+sp)and mode in('abs','abx','aby'):
                lo=c.memory[(c.pc+1)&65535];hi=c.memory[(c.pc+2)&65535];address=lo+256*hi
                if mode=='abx':address=(address+c.x)&65535
                if mode=='aby':address=(address+c.y)&65535
                self.a=self.stack.get(address,False)
            else:self.a=False
            self.nz=self.a
        elif mn in('CMP','CPX','CPY','ADC','SBC','AND','ORA','EOR','BIT','INC','DEC','ASL','LSR','ROL','ROR','INX','DEX','INY','DEY'):
            self.nz=False
        c.step();self.steps+=1
        live=any(v for a,v in self.stack.items()if a>0x100+c.sp)
        if self.active and not(self.a or self.x or self.y or self.nz or live)and not self.phase.startswith('NMI')and not self.phase.startswith('IRQ'):
            self.dead=dict(phase=self.phase,after_point=point(c),last_opcode=f'{op:02X}',mnemonic=mn,registers=regs(c));return False
        return True


class Coverage:
    def __init__(self):self.memory=None;self.cpu=None;self.proof=None;self.phase='';self.enabled=False;self.maps=[];self.accesses=Counter();self.violations=[];self.origin_reads=[]
    def access(self,m,i,kind):
        if not self.enabled or m is not self.memory or not isinstance(i,int):return
        p=self.proof
        # py65 incrementsSP before the actual PLA/PLP/RTI memory read.
        if kind=='read'and p and p.active and 0x100+self.cpu.sp<=i<0x200 and p.stack.get(i,False):
            assert p.current_mn in('PLA','PLP','RTI')or p.current_mn=='LDA'and p.current_mode in('abs','abx','aby'),('Unhandled origin stack reader',point(self.cpu),i,p.current_mn,p.current_mode)
            self.origin_reads.append(dict(phase=self.phase,address=f'{i:04X}',mnemonic=p.current_mn))
        if 0x6000<=i<0x8000:bank=list.__getitem__(m,0x5113)&7
        elif i>=0x8000:
            tag=m.rawtags[(i-0x8000)//8192]
            if tag&128:return
            bank=tag&7
        else:return
        self.accesses[self.phase,kind,bank]+=1
        if bank>=4:self.violations.append((self.phase,kind,bank,i,point(self.cpu)))
    def mapping(self,m,i,v):
        if not self.enabled or m is not self.memory:return
        if isinstance(i,int)and(0x5113<=i<=0x5117 or i==0x5100):
            self.maps.append(dict(phase=self.phase,point=point(self.cpu),register=f'{i:04X}',value=v))
            high=i==0x5113 and(v&7)>=4 or i in(0x5114,0x5115,0x5116)and not v&128 and(v&7)>=4
            if high or i==0x5100 and v!=3:self.violations.append(('mapping',i,v,point(self.cpu)))


def run(raw):
    m,route,phases=Route.capture(raw,'MARIO')
    initial=Route.snapshot(m);assert all(t&128 or(t&7)<4 for t in m.rawtags)
    assert list.__getitem__(m,0x5113)&7==0
    c=NesMPU(memory=m,pc=0x82b2);c.sp,c.p=255,0x31;c.stPushWord(0xe33b)
    cov=Coverage();cov.memory,cov.cpu=m,c;proof=Provenance();cov.proof=proof;checkpoints=[]
    get,setitem=T.AuditBus.__getitem__,T.AuditBus.__setitem__
    def read(bus,i):
        value=get(bus,i);cov.access(bus,i,'read');return value
    def write(bus,i,v):
        cov.access(bus,i,'write');cov.mapping(bus,i,v);return setitem(bus,i,v)
    def step():
        cov.phase=proof.phase;cov.enabled=True
        try:return proof.step(c)
        finally:cov.enabled=False
    def until(predicate,bound=200000):
        for _ in range(bound):
            if predicate():return
            if not step():return
        raise AssertionError(('original CPU bound',proof.phase,point(c)))
    def nmi(label):
        proof.phase=label;entry=regs(c);field=m[0x139]
        assert field==0 and m.ppuctrl&128,(label,'actual native NMI admission',field,m.ppuctrl)
        cov.phase=label;cov.enabled=True
        try:proof.interrupt(c,'NMI')
        finally:cov.enabled=False
        until(lambda:(c.pc,c.sp)==(entry[5],entry[4]));assert regs(c)==entry
        checkpoints.append(dict(kind='native_NMI',label=label,entry=entry,return_registers=regs(c),NmiDisable_before=field,
            NmiDisable_after=m[0x139],PPUCTRL=m.ppuctrl,software_NmiDisable_write=False))
    with patch.object(T.AuditBus,'__getitem__',read),patch.object(T.AuditBus,'__setitem__',write):
        nmi('NMI-before-Task10');proof.phase='original-Task10'
        until(lambda:(c.pc,c.sp)==(0x82be,252));checkpoints.append(dict(kind='Task10_Main_return',registers=regs(c),state=Route.Exit.state(m)))
        proof.phase='Idle-after-Task10';until(lambda:(c.pc,c.sp)==(0x82b2,253)and m[0x139]==0)
        nmi('NMI-before-Task11');proof.phase='original-Task11'
        until(lambda:point(c)==(3,0xb62c));assert c.y==24
        proof.start(c,'ActualJumpEngine Task11 Y=2*11+2')
        until(lambda:(c.pc,c.sp)==(0x82be,252));assert not proof.consumer and not proof.dead
        task11=regs(c);assert task11==(0,255,24,50,252,0x82be)
        checkpoints.append(dict(kind='Task11_Main_return',registers=task11,state=Route.Exit.state(m)))
        # Conservative source IRQ cut on a fork of the actual I-clear return.
        # This checks the actual installed vector/handler; no pending raster
        # edge is inferred from this bus's simple status-register model.
        assert not c.p&4
        irqmem=T.N.fork(m);irqcpu=NesMPU(memory=irqmem,pc=c.pc)
        irqcpu.a,irqcpu.x,irqcpu.y,irqcpu.p,irqcpu.sp=c.a,c.x,c.y,c.p,c.sp
        irqproof=copy.deepcopy(proof);irqproof.phase='IRQ-at-Task11-return'
        irqentry=regs(irqcpu);oldm,oldc=cov.memory,cov.cpu;cov.memory,cov.cpu=irqmem,irqcpu;cov.proof=irqproof
        cov.phase=irqproof.phase;cov.enabled=True
        try:irqproof.interrupt(irqcpu,'IRQ')
        finally:cov.enabled=False
        for _ in range(1000):
            if(irqcpu.pc,irqcpu.sp)==(irqentry[5],irqentry[4]):break
            cov.enabled=True
            try:assert irqproof.step(irqcpu)
            finally:cov.enabled=False
        else:raise AssertionError('IRQ return bound')
        assert regs(irqcpu)==irqentry and not irqproof.consumer and irqproof.y
        cov.memory,cov.cpu=oldm,oldc;cov.proof=proof
        irq=dict(passed=True,entry=irqentry,return_registers=regs(irqcpu),Y_origin_preserved=True,
            scope='Actual IRQ handler on an I-clear original-state fork. Pending/hardware raster edge is unbound; conservative extra interrupt coverage, not a native phase claim.')
        proof.phase='Idle-after-Task11';until(lambda:(c.pc,c.sp)==(0x82b2,253)and m[0x139]==0)
        nmi('NMI-after-Task11');assert proof.y and not proof.consumer
        proof.phase='next-original-Main-prefix';until(lambda:False)
    assert not cov.violations
    return dict(passed=proof.dead is not None and proof.consumer is None,route_seed_Main=route,
        original_state_at_seed=Route.digest(initial),checkpoints=checkpoints,events=proof.events,
        first_semantic_consumer=proof.consumer,first_complete_overwrite=proof.dead,IRQ=irq,
        native_fields_repaired=False,CPU_reset_after_start=False,extra_gameplay_updates=0,
        coverage=dict(initial_PRG_tags=initial['maps'],initial_6000_WRAM_bank=0,
            access_counts=[dict(phase=p,kind=k,physical_WRAM=b,count=n)for(p,k,b),n in sorted(cov.accesses.items())],
            mapper_writes=cov.maps,origin_stack_reads=cov.origin_reads,banks4_to7_accesses=0,banks4_to7_maps=0,violations=cov.violations,
            contract='Initialized MMC5mode3 and6000bank0, as set by actual MapperInit. The established4-bank source bus is retained. No mapping or CPU read/write of physicalWRAM4..7 occurs in these evaluated original intervals; their bytes are not snapshotted or compared.',
            prior_candidate_interval='No BPL schedule was rerun. Its only added publicleaf was separately proved49152 times to map ROMA8 then ROMA3, with only nativeRAM/stack writes;32B plan contains no high-WRAM mapping. This is an exclusion proof, not an8-bank state comparison.'),
        narrow_contract='Original initializedMode1/Task11 Mario path, ordinary non-catchup Idle continuation and the observed nativeNMI/carrier-helper branches only. IncomingTask11Y may differ without semantic effect through the next8301 LDY7. This does not authorize global Y masking for otheractors, mode0, other menu/IRQ states, lag-NMI cuts or corrupted/direct entries.',
        scope='Original initializedMario livesTask10/11 CPU, same real stack through Idle, nativeNMI and nextMain prefix. No BPL schedule, otheractor, forced register restoration or native/emulator run.')


def bindings(raw):
    specs=((126,0x8a09,21,'JumpEngine complete native dispatcher'),(3,0xb21e,36,'ScreenRoutines and15 exact native task pointers'),
        (3,0xb645,9,'WriteTopScore fixedAFA call and sharedtail'),(3,0xb826,3,'UpdateNumber relay'),
        (3,0xbe97,18,'Title UpdateNumberAFA prefix'),(3,0xbf3f,24,'Digit path overwrites incomingY viaTAY before indexeduse'),
        (126,0x82b2,39,'IdleLoop complete actual normal/catchup entries'),(126,0x8000,68,'IRQ handler'),
        (127,0xe33c,15,'NMI native A/X/Y stack save'),(127,0xe37b,26,'NMI overwrite of workingY after saving incomingY'),
        (127,0xe066,28,'Actual MapperInit sets mode3 and6000WRAM bank0'),(3,0xbf97,1,'Rejected digit path returns without using incomingY'))
    spans=[]
    for bank,pc,n,role in specs:
        at=16+bank*8192+(pc&8191);b=raw[at:at+n]
        spans.append(dict(physical_PRG=bank,PC=f'{pc:04X}',bytes=n,SHA256=H(b),hex=b.hex(),role=role))
    off=lambda bank,pc:16+bank*8192+(pc&8191)
    assert raw[off(127,0xe066):off(127,0xe066)+28]==bytes.fromhex('a9038d00518d0151a9028d0251a9018d0351a9448d0551a9008d1351')
    assert raw[off(3,0xbf97)]==0x60
    assert raw[off(126,0x8a09):off(126,0x8a09)+21]==bytes.fromhex('0aa8688507688508c8b1078509c8b107850a6c0900')
    assert raw[off(3,0xbf3f):off(3,0xbf3f)+23]==bytes.fromhex('8503204abfa5034a4a4a4a186901290fc906b044480aa8')
    # Complete current IRQ is straight-line and has no Y input at all.
    from py65.disassembler import Disassembler
    memory=[0]*65536;memory[0x8000:0x8044]=raw[off(126,0x8000):off(126,0x8000)+68]
    decoder=Disassembler(NesMPU(memory=memory));pc=0x8000;irq=[]
    while pc<0x8044:
        n,line=decoder.instruction_at(pc);mn,mode=NesMPU.disassemble[memory[pc]]
        assert mn not in('TYA','TAY','LDY','STY','CPY','INY','DEY','JSR','JMP')and mode not in('aby','iny','rel')
        irq.append(dict(PC=f'{pc:04X}',instruction=line));pc+=n
    assert pc==0x8044 and irq[-1]['instruction']=='RTI'
    source=('src/game.s','src/reset.s','src/mmc5.s','src/screen_render.s','src/hud_tail.s',
        'tools/audit/check_card_music_bpl_routes_1225.py','tools/audit/study_card_music_bpl_1225.py')
    return dict(spans=spans,sources={p:H((ROOT/p).read_bytes())for p in source},complete_IRQ_no_Y_input=irq,
        caller_domains='Exact native JumpEngine producesY=2*task+2 for the15-entry ScreenRoutines table: Task11→B62C/Y24, Task12→B63B/Y26, Task14→B645/Y30. Direct or corrupted entries without this native table ancestry are outside the proved contract.',
        WriteTopScore_scope='Native Task14 beginsB645 withLDAFA; current UpdateNumber relay B826→BE97 calls BF3F/BF4A. Low nibbleFA+1&15=11 is rejected before anyYindex; high nibble15+1&15=0 reachesBF55 TAY beforeYindex. This binds incomingY retirement only. The full title/sharedtail ABI and changed BPL schedule remain unqualified.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    assert H(Path(Route.__file__).read_bytes())=='4133a65e605f1ace1f5d1f9970606a7a148e74a32ab5d3aff5b01a7dc7cdbe28'
    rom=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=rom.read_bytes();assert H(raw)==Route.Plan.PIN
    q=dict(input_SHA256=Route.Plan.PIN,source_SHA256=H(Path(__file__).read_bytes()),source_only=True,
        BPL_schedule_executed=False,ROM_files=0,Mesen=False,new_allocation=False)
    q['original_Y_proof']=run(raw);q['bindings']=bindings(raw);q['passed']=q['original_Y_proof']['passed']
    with patch.object(Route.Plan,'KEY',KEY):Route.Plan.save(a.output/'receipt.json',q)
    assert H(rom.read_bytes())==Route.Plan.PIN
    print('ORIGINAL_TASK11_Y',q['passed'],q['original_Y_proof']['first_complete_overwrite'],q['original_Y_proof']['first_semantic_consumer'],flush=True)


if __name__=='__main__':main()
