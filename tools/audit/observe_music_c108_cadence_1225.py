"""UNEXECUTED scaffold: genuine Start, periodic normal NMI, first mismatch.

Root must review the exact candidate, fallback32 and C108 reader closure before
calling this module. No current-ROM NMI enable, ROM output or installation API.
The phase model is source-only and resolves MMIO at instruction boundaries.
"""
from pathlib import Path
from hashlib import sha256
from dataclasses import dataclass,field
from collections import Counter
from unittest.mock import patch
import argparse,importlib,inspect,json,traceback

ROOT=Path(__file__).resolve().parents[2]
KEY='Music_C108_periodic_Start_scaffold_1225'
PUBLIC_KEY='Music_C108_periodic_public_final_1225'
CANDIDATE='bc1c87a07acca526c37ffd1527a5681fa936700c3a7c4584ceb5d07d192546f9'
CANDIDATE_MODULE='study_music_c108_pulse_alternative_1225'
FRAME_DOTS=89342
VBLANK_DOTS=6820
H=lambda data:sha256(data).hexdigest()
J=lambda value:json.dumps(value,sort_keys=True,separators=(',',':')).encode()
COMPACT=lambda value:json.dumps(value,separators=(',',':')).encode()
FALLBACK_SHA='55f6bfe3876dc308aaa0b73bd245b808cb274c660436598560c233c89b354324'
CLOSURE_SHA='abfbcb566ca533e34066bb9bcf0fed301d86363adb4532e7a0bedea97753c888'


class FirstCounterexample(RuntimeError):
    def __init__(self,kind,detail):
        self.kind,self.detail=kind,detail
        super().__init__(kind)


class UnboundTiming(RuntimeError):pass
class LoadReturned(Exception):pass


@dataclass
class PPUShadow:
    """Observe t/v/fine-X/w without writing the game's peripheral state."""
    t:int=0
    v:int=0
    fine_x:int=0
    w:int=0
    control:int=0
    mask:int=0
    def read_status(self):self.w=0
    def write(self,address,value):
        if address==0x2000:
            self.control=value;self.t=(self.t&0x73ff)|((value&3)<<10)
        elif address==0x2001:self.mask=value
        elif address==0x2005:
            if not self.w:self.t=(self.t&0x7fe0)|(value>>3);self.fine_x=value&7
            else:self.t=(self.t&0x0c1f)|((value&7)<<12)|((value&0xf8)<<2)
            self.w^=1
        elif address==0x2006:
            if not self.w:self.t=(self.t&0x00ff)|((value&0x3f)<<8)
            else:self.t=(self.t&0x7f00)|value;self.v=self.t
            self.w^=1
        elif address==0x2007:self.data_access()
    def data_access(self):self.v=(self.v+(32 if self.control&4 else 1))&0x7fff
    def state(self):return self.t,self.v,self.fine_x,self.w,self.control,self.mask


@dataclass
class Phase:
    """A normal-NMI origin anchors 89,342-dot blank-rendering frames.

    CPU costs, NMI entry and actual OAM DMA stalls advance this clock. The
    observer neither changes FrameCounter/ScreenTimer nor invents input reads.
    DMC-on or raster-enabled spans stop as unbound timing rather than passing.
    """
    dots:int=0
    next_edge:int=FRAME_DOTS
    vblank_flag:bool=True
    pending:list=field(default_factory=list)
    active:bool=False
    enabled_span:bool=False
    in_nmi:bool=False
    hardware_on:bool=False
    dmc_on:bool=False
    irq_enabled:bool=False
    irq_line:int=0
    normal_origin:int=0
    events:list=field(default_factory=list)
    admission_at_step:tuple=(False,255)
    def edge(self,kind,dots):
        event=dict(kind=kind,dots=dots,hardware_enabled_at_edge=True,enabled_span_at_edge=self.enabled_span,
            I_at_instruction_start=self.admission_at_step[0],busy_at_instruction_start=self.admission_at_step[1])
        self.pending.append(event);self.events.append(event)
    def normal_origin_now(self):
        if self.active:raise UnboundTiming('The setup normal-NMI scheduler must never repair139 or reset phase during an active Load')
        self.events.append(dict(kind='preLoad_source_scheduler_normal_NMI_origin',dots=self.dots,
            earlier_unserviced_modeled_edges=len(self.pending)))
        self.normal_origin=self.dots;self.next_edge=self.dots+FRAME_DOTS
        self.vblank_flag=True;self.pending=[]
    def advance(self,cycles,mask):
        if self.enabled_span and self.dmc_on:raise UnboundTiming('Active DMC DMA is not modeled or silently omitted')
        if self.enabled_span and self.hardware_on and self.irq_enabled and mask&0x18:
            raise UnboundTiming('Rendering-enabled MMC5 IRQ phase needs its separately bound PPU-fetch model')
        target=self.dots+3*cycles
        while self.next_edge<=target:
            self.vblank_flag=True
            if self.hardware_on:self.edge('periodic',self.next_edge)
            self.next_edge+=FRAME_DOTS
        self.dots=target
        if (self.dots-self.normal_origin)%FRAME_DOTS>=VBLANK_DOTS:self.vblank_flag=False
    def status(self,value):
        result=(value&0x7f)|(0x80 if self.vblank_flag else 0)
        self.vblank_flag=False
        return result
    def control(self,value):
        new=bool(value&128)
        if new and not self.hardware_on and self.vblank_flag:
            self.edge('PPUCTRL_rising_edge',self.dots)
        self.hardware_on=new


def physical(m,address):
    """Observe an existing mapped byte; no mapper write or state repair."""
    if address>=0x8000:
        tag=m.rawtags[(address-0x8000)//8192]
        if not tag&128:return m.ram[tag&7][address&8191]
    if 0x6000<=address<0x8000 and m.low_bank:return m.ram[m.low_bank][address&8191]
    return list.__getitem__(m,address)


def snapshot(cpu,z,CT):
    m=cpu.memory
    read=lambda address:physical(m,address)
    block=lambda address,length:bytes(read(address+i)for i in range(length))
    reader=lambda address,length:bytes(m.ram[4][(address+i)&8191]for i in range(length))
    joy_names=('SavedJoypad1Bits','SavedJoypad2Bits','CrossoverMenuButtons','A_B_Buttons',
        'PreviousA_B_Buttons','Up_Down_Buttons','Left_Right_Buttons','JoypadOverride')
    joy={name:CT.N.get(m,name)for name in joy_names if name in m.bundle['syms']}
    return dict(regs=list(CT.regs(cpu)),live_stack=block(0x101+cpu.sp,255-cpu.sp).hex(),
        live_ZP04_07=block(4,4).hex(),SMC33=block(0x15a,33).hex(),
        counters=bytes(m.ram[4][0x1a26:0x1a2c]).hex(),Index=m.ram[4][(z['Index']+1)&8191],
        Lower=reader(z['Lower'],24).hex(),Meta=reader(z['Meta'],24).hex(),
        RefillCall=reader(z['RefillCall']+1,2).hex(),ReadSite0=reader(z['ReadSite0']+1,2).hex(),
        EXT466=H(bytes(m.ram[4][0x1a2c:0x1bfe])),AUX25=H(bytes(m.ram[4][0x1767:0x1780])),
        SPLIT19=H(bytes(m.ram[4][0x1943:0x1956])),
        cache_header=bytes(m.ram[4][0x1ff0:0x1ff4]).hex(),
        partial_RAM5=H(bytes(m.ram[5])),partial_RAM6=H(bytes(m.ram[6])),
        maps=list(m.rawtags),low_bank=m.low_bank,CurrentBank=read(0x145),CurrentBankC=read(0x7da1),
        PPU_cursor=[m.ppu_addr,m.toggle,m.buffer,m.ppuctrl],PPU_t_v_x_w=m.cadence_ppu.state()[:4],
        physical_PPUMASK=m.cadence_ppu.mask,
        CHR=list(m.chr_latches),upper=m.upper,lastset=m.lastset,
        FrameCounter=CT.N.get(m,'FrameCounter'),ScreenTimer=CT.N.get(m,'ScreenTimer'),
        native_joypad=joy,physical_controller_pad=getattr(m,'controller_pad',None),
        NmiDisable=read(0x139),DisableScreenFlag=read(0x775),Mirror_PPUMASK=read(0x77a))


PROTECTED=('regs','live_stack','live_ZP04_07','SMC33','counters','Index','Lower','Meta','RefillCall',
    'ReadSite0','EXT466','AUX25','SPLIT19','cache_header','partial_RAM5','partial_RAM6','maps','low_bank',
    'CurrentBank','CurrentBankC','DisableScreenFlag')
STREAM_CONTEXT=('PPU_cursor','PPU_t_v_x_w','CHR','upper','lastset')


def public_return(cpu,obj,CT):
    """Validate owned physical bytes, then project only their compiled storage."""
    m=cpu.memory;z=obj['symbols'];actual=bytes(m.ram[4][0x1a2c:0x1bfe])
    expected=obj['images']['EXT'].ljust(466,b'\0');assert len(actual)==len(expected)==466
    mutable=set(range(z['Lower']-0xda2c,z['Lower']-0xda2c+24))
    mutable.update((z['Index']+1-0xda2c,z['RefillCall']+1-0xda2c,z['RefillCall']+2-0xda2c,z['ReadSite0']+1-0xda2c))
    bad=[(i,a,b)for i,(a,b)in enumerate(zip(actual,expected))if i not in mutable and a!=b]
    if bad:raise FirstCounterexample('public_final_static_EXT_mutation',dict(differences=bad[:24]))
    own=lambda at,n:bytes(m.ram[4][(at+i)&8191]for i in range(n))
    callback=int.from_bytes(own(z['RefillCall']+1,2),'little')
    if callback not in(0xd9e1,z['Refill']):raise FirstCounterexample('public_final_reader_callback',dict(value=callback))
    entry=int.from_bytes(own(z['ReadSite0']+1,2),'little')
    allowed=(z['Fetch'],z['Pulse'])if 'Pulse'in z else(z['Fetch'],)
    if entry not in allowed:raise FirstCounterexample('public_final_token_reader',dict(value=entry))
    if 'Pulse'in z:
        assert z['Pulse']>>8==z['Fetch']>>8 and z['Pulse']&255!=z['Fetch']&255
        assert entry==z['Pulse'],'Actual admitted Start must retain its declared Pulse operand'
    aux=bytes(m.ram[4][0x1767:0x1780]);split=bytes(m.ram[4][0x1943:0x1956])
    if aux[-1:]!=b'\0'or split!=obj['images']['SPLIT']:
        raise FirstCounterexample('public_final_AUX_or_SPLIT_static_bytes',dict(AUX=aux.hex(),SPLIT=split.hex()))
    ram=[]
    for bank,data in enumerate(m.ram):
        copy=bytearray(data)
        if bank==4:
            copy[0x1a2c:0x1bfe]=bytes(466);copy[0x1767:0x1780]=bytes(25);copy[0x1943:0x1956]=bytes(19)
        ram.append(H(copy))
    native=CT.peek(m,0,0x17b)+CT.peek(m,0x101+cpu.sp,0x8000)
    state=dict(regs=list(CT.regs(cpu)),native_SHA256=H(native),all8RAM_SHA256=ram,
        logical_reader=dict(Index=own(z['Index']+1,1).hex(),Lower=own(z['Lower'],24).hex(),Meta=aux[:24].hex(),
            callback='Refill'if callback==z['Refill']else'Native',counters=bytes(m.ram[4][0x1a26:0x1a2c]).hex()),
        maps=list(m.rawtags),banks=list(m.banks),low_bank=m.low_bank,CurrentBank=physical(m,0x145),CurrentBankC=physical(m,0x7da1),
        PPU=[m.ppu_addr,m.toggle,m.buffer,m.ppuctrl],PPU_shadow=m.cadence_ppu.state(),
        CHR=list(m.chr_latches),upper=m.upper,lastset=m.lastset,VRAM_SHA256=H(bytes(m.vram)),
        native_joypad=snapshot(cpu,z,CT)['native_joypad'],FrameCounter=CT.N.get(m,'FrameCounter'),ScreenTimer=CT.N.get(m,'ScreenTimer'))
    detail=dict(validated_static_EXT_bytes=466-len(mutable),declared_mutable_offsets=sorted(mutable),
        AUX_padding_and_SPLIT19_exact=True,token_reader='PulseThenFetch'if 'Pulse'in z else'Fetch',
        inactive_stack_exclusion=[0x17b,0x101+cpu.sp],
        projection='Only physical RAM4 EXT466/AUX25/SPLIT19 after static validation and logical reader comparison. No native RAM, clock, input, output-score or peripheral state repair/mask.')
    return state,detail


def check_interrupt(cpu,z,CT,base_step):
    """Hold the actual caller CPU/stack while its genuine normal NMI runs."""
    m=cpu.memory;phase=m.cadence
    if phase.in_nmi:raise FirstCounterexample('reachable_nested_NMI',dict(edges=phase.pending,point=CT.point(cpu)))
    if not all(edge['enabled_span_at_edge']and edge['I_at_instruction_start']and edge['busy_at_instruction_start']==0
        for edge in phase.pending):
        raise UnboundTiming('A latched modeled edge arose outside the requested normal-NMI admission; busy/entry timing remains unbound: '+repr(phase.pending))
    edges=phase.pending;phase.pending=[]
    before=snapshot(cpu,z,CT);io_start=len(m.cadence_io);writes_start=len(m.cadence_native_writes)
    pads_start=len(m.cadence_pad_reads);reads_start=len(m.cadence_nmi_reads);phase.in_nmi=True
    m.cadence_interrupt_entry=dict(edges=edges,before=before)
    cpu.nmi();minimum=cpu.sp
    try:
        for steps in range(200000):
            if(cpu.pc,cpu.sp)==(before['regs'][5],before['regs'][4]):break
            minimum=min(minimum,cpu.sp)
            if phase.pending:raise FirstCounterexample('reachable_nested_NMI',dict(edges=phase.pending,point=CT.point(cpu)))
            base_step(cpu)
        else:raise FirstCounterexample('normal_NMI_return_bound',dict(point=CT.point(cpu)))
    finally:phase.in_nmi=False
    after=snapshot(cpu,z,CT)
    clock_addresses={CT.W.address(m.bundle,name):name for name in('FrameCounter','ScreenTimer')}
    clock_writes=[dict(row,name=clock_addresses[row['address']])for row in m.cadence_native_writes[writes_start:]
        if row['address']in clock_addresses]
    joy_addresses={CT.W.address(m.bundle,name):name for name in before['native_joypad']}
    joy_writes=[dict(row,name=joy_addresses[row['address']])for row in m.cadence_native_writes[writes_start:]
        if row['address']in joy_addresses]
    effect=dict(edges=edges,before=before,after=after,minimum_SP=minimum,
        IO=m.cadence_io[io_start:],steps=steps,
        native_clock_differences={name:[before[name],after[name]]for name in('FrameCounter','ScreenTimer')if before[name]!=after[name]},
        actual_clock_writer_instructions=clock_writes,
        native_joypad_before=before['native_joypad'],native_joypad_after=after['native_joypad'],
        actual_joypad_writer_instructions=joy_writes,physical_port_reads=m.cadence_pad_reads[pads_start:],
        physical_NMI_read_domains=m.cadence_nmi_reads[reads_start:],
        stream_context_differences={name:[before[name],after[name]]for name in STREAM_CONTEXT if before[name]!=after[name]},
        next_reference_source_read=m.cadence_reference[len(m.cadence_source_trace)]if m.cadence_reference is not None
            and len(m.cadence_source_trace)<len(m.cadence_reference)else None,
        clock_contract='Retain actual values and NMI writer PCs/opcodes. A clock/control delta alone is not corruption; no observer repair and no blanket temporal equality.')
    m.cadence_effects.append(effect)
    differences=[key for key in PROTECTED if before[key]!=after[key]]
    if differences:raise FirstCounterexample('normal_NMI_clobbered_live_decoder',dict(fields=differences,effect=effect))
    if effect['stream_context_differences']:m.cadence_last_stream_effect=effect
    if after['NmiDisable']!=255:
        raise FirstCounterexample('normal_NMI_busy_publication',effect)


def observer_types(prior,obj,CT,target,reference=None,periodic=True):
    """Factory only; creation and execution remain behind reviewed_inputs."""
    z=obj['symbols'];NativeCPU=prior.CPU
    class Bus(prior.Bus):
        def __init__(self,*args,**kwargs):
            self.cadence=Phase();self.cadence_ppu=PPUShadow();self.cadence_io=[];self.cadence_effects=[]
            self.cadence_call=None;self.cadence_return=None;self.cadence_dma=0;self.cadence_point=None
            self.cadence_native_writes=[];self.cadence_opcode=None
            self.cadence_reference=reference;self.cadence_source_trace=[];self.cadence_last_stream_effect=None
            self.cadence_pad_reads=[]
            self.cadence_nmi_reads=[];self.cadence_interrupt_entry=None
            self.cadence_load_ingresses=[]
            super().__init__(*args,**kwargs)
        def __getitem__(self,at):
            source_before=None
            if isinstance(at,int)and self.cadence.in_nmi:
                bank=offset=None
                if 0x6000<=at<0x8000 and self.low_bank:bank,offset=self.low_bank,at&8191
                elif at>=0x8000:
                    tag=self.rawtags[(at-0x8000)//8192]
                    if not tag&128:bank,offset=tag&7,at&8191
                owned=bank==4 and(0x1a26<=offset<0x1bfe or 0x1767<=offset<0x1780 or 0x1943<=offset<0x1956)
                if bank in(5,6)or owned:
                    row=dict(point=self.cadence_point,address=at,physical_bank=bank,physical_offset=offset,
                        access='opcode_or_operand'if self.cadence_point and at in range(self.cadence_point[1],self.cadence_point[1]+3)else'data',
                        clock=self.cadence.dots,opcode=self.cadence_opcode)
                    self.cadence_nmi_reads.append(row)
                    raise FirstCounterexample('NMI_consumed_partial_score_or_live_decoder_storage',
                        dict(access=row,interrupt_entry=self.cadence_interrupt_entry))
            if at==0x2007 and self.cadence.active and not self.cadence.in_nmi and self.cadence_point:
                tag,pc=self.cadence_point
                stream=tag==4 and(z['Fetch']<=pc<z['Lower']or z['LiteralFast']<=pc<z['LiteralSlow']or 0xd9e1<=pc<0xda26)
                if stream:
                    if self.cadence_ppu.mask&0x18:
                        raise FirstCounterexample('visible_rendering_during_compressed_source_read',
                            dict(point=self.cadence_point,PPUMASK=self.cadence_ppu.mask,clock=self.cadence.dots))
                    address=self.ppu_addr
                    slot=address//1024
                    if self.lastset:slot=8+slot%4
                    physical_bank=self.chr_latches[slot]if address<8192 else None
                    source_before=(address,physical_bank,32 if self.ppuctrl&4 else 1)
            value=super().__getitem__(at)
            if at in(0x4016,0x4017)and self.cadence.active:
                self.cadence_pad_reads.append(dict(point=self.cadence_point,port=at,value=value,
                    clock=self.cadence.dots,in_NMI=self.cadence.in_nmi))
            if at==0x2002:
                self.cadence_ppu.read_status()
                if self.cadence.active:value=self.cadence.status(value)
                else:self.cadence.vblank_flag=False
            elif at==0x2007:self.cadence_ppu.data_access()
            if source_before is not None:
                address,physical_bank,increment=source_before
                row=(address,value,physical_bank,increment);index=len(self.cadence_source_trace)
                self.cadence_source_trace.append(row)
                if self.cadence_reference is not None:
                    expected=self.cadence_reference[index]if index<len(self.cadence_reference)else None
                    if row!=expected:
                        raise FirstCounterexample('compressed_source_sequence_diverged',dict(index=index,
                            actual=row,expected=expected,point=self.cadence_point,clock=self.cadence.dots,
                            previous_reads=self.cadence_source_trace[max(0,index-4):index],
                            preceding_NMI_stream_effect=self.cadence_last_stream_effect))
            return value
        def __setitem__(self,at,value):
            if isinstance(at,int):
                value&=255
                if self.cadence.active or self.cadence.in_nmi:
                    if 0x2000<=at<0x6000:self.cadence_io.append((self.cadence_point,at,value,self.cadence.in_nmi,self.cadence.dots))
                    if at<0x8000:self.cadence_native_writes.append(dict(point=self.cadence_point,address=at,value=value,
                        in_NMI=self.cadence.in_nmi,opcode=self.cadence_opcode))
                if at in(0x2000,0x2001,0x2005,0x2006,0x2007):self.cadence_ppu.write(at,value)
                if at==0x2000:
                    self.cadence.control(value)
                    if not value&128 and self.cadence_point and self.cadence_point[0]==0xec \
                        and z.get('MusicExit',0)<=self.cadence_point[1]<z.get('BlockingExit',0):
                        self.cadence.enabled_span=False
                elif at==0x4014:self.cadence_dma+=514
                elif at==0x4015:self.cadence.dmc_on=bool(value&16)
                elif at==0x5203:self.cadence.irq_line=value
                elif at==0x5204:self.cadence.irq_enabled=bool(value&128)
            return super().__setitem__(at,value)
    class CPU(NativeCPU):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
        def nmi(self):
            m=self.memory
            if not isinstance(m,Bus):return super().nmi()
            before=self.processorCycles;result=super().nmi()
            m.cadence.advance(self.processorCycles-before,m.cadence_ppu.mask)
            return result
        def one(self):
            m=self.memory
            if not isinstance(m,Bus):return super().step()
            m.cadence_point=CT.point(self)
            m.cadence_opcode=bytes(physical(m,(self.pc+i)&65535)for i in range(3)).hex()
            m.cadence.admission_at_step=(bool(self.p&4),physical(m,0x139))
            before=self.processorCycles;result=super().step()
            elapsed=self.processorCycles-before+m.cadence_dma;m.cadence_dma=0
            m.cadence.advance(elapsed,m.cadence_ppu.mask)
            return result
        def step(self):
            m=self.memory
            if not isinstance(m,Bus):return super().step()
            m.cadence_point=CT.point(self)
            if 'Pulse'in z and m.cadence_point==(4,z['Pulse']):m.cadence.enabled_span=True
            if m.cadence.active and m.cadence.pending:
                if periodic:check_interrupt(self,z,CT,CPU.one)
                else:raise FirstCounterexample('blocking_control_unexpected_hardware_NMI_edge',dict(edges=m.cadence.pending))
            if CT.point(self)==(0x8e,z['LoadIfNeeded'])and self.a==target:
                fields=[physical(m,a)for a in(0x771,0x7307,0x4af,0x774,0x146,0x775,0x77a,0x2fb)]
                m.cadence_load_ingresses.append(dict(point=CT.point(self),regs=list(CT.regs(self)),fields=fields,
                    names=['OperMode','CrossoverMenuState','queue_head','AddrCtrl','ReloadCHRBank','DisableScreenFlag','Mirror_PPUMASK','pending_OAM']))
                if fields[:7]==[0,2,0,0,0,0,0x1e]and not fields[7]&128:
                    assert m.cadence_call is None
                    if m.cadence.pending:raise UnboundTiming('Preexisting modeled NMI edge at actual Load entry; phase boundary must be bound before injection: '+repr(m.cadence.pending))
                    m.cadence_call=snapshot(self,z,CT)
                    word=physical(m,0x101+self.sp)|(physical(m,0x102+self.sp)<<8)
                    m.cadence_return=((word+1)&65535,(self.sp+2)&255)
                    m.cadence.active=True
            if m.cadence_return==(self.pc,self.sp):
                m.cadence_final=snapshot(self,z,CT)
                m.cadence_public_final,m.cadence_public_validation=public_return(self,obj,CT)
                raise LoadReturned(m)
            return self.one()
    return Bus,CPU


def reviewed_inputs(args):
    """No composer, fixture or receipt write occurs without all three gates."""
    if args.root_reviewed_sha!=CANDIDATE:
        raise SystemExit('Unexecuted scaffold: root must review and explicitly authorize this exact candidate first.')
    fallback=json.loads(args.fallback_receipt.read_bytes())
    if args.fallback_key:fallback=fallback[args.fallback_key]
    closure=json.loads(args.reader_closure.read_bytes())
    if args.reader_closure_key:closure=closure[args.reader_closure_key]
    if H(COMPACT(fallback))!=FALLBACK_SHA:
        raise SystemExit('Fallback32 insertion-order compact hash differs from the frozen proof.')
    if H(COMPACT(closure))!=args.reader_closure_sha:
        raise SystemExit('C108 reader-closure canonical hash differs from the root-reviewed binding.')
    cases=fallback.get('cases');case_count=len(cases)if isinstance(cases,list)else cases
    if not(fallback.get('passed')and case_count==32):
        raise SystemExit('Separate current-candidate nonadmitted fallback32 has not passed.')
    if fallback.get('candidate_SHA256')!=CANDIDATE or not closure.get('passed'):
        raise SystemExit('Current candidate/fresh C108 reader-closure binding is missing.')
    if closure.get('layout_candidate_SHA256')!=CANDIDATE:
        raise SystemExit('C108 closure belongs to another candidate.')
    module=importlib.import_module(CANDIDATE_MODULE)
    layout=json.loads((ROOT/'docs/qa/music-c108-layout-1225.json').read_bytes())
    assert layout['candidate_SHA256']==CANDIDATE
    assert H(Path(module.__file__).read_bytes())==layout['source_SHA256']==fallback['frozen_candidate_source_SHA256']
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert H(raw)==module.A.PIN and len(raw)==2097168
    p=module.program();records,grant=module.local_records(raw,p);image=module.apply(raw,records)
    assert H(image)==CANDIDATE and module.apply(image,records,True)==raw
    assert grant['maximum_bytes']==206
    return raw,image,p,dict(candidate_SHA256=CANDIDATE,module_SHA256=H(Path(module.__file__).read_bytes()),
        fallback_path=str(args.fallback_receipt),fallback_key=args.fallback_key,fallback_SHA256=H(COMPACT(fallback)),
        reader_closure_path=str(args.reader_closure),reader_closure_key=args.reader_closure_key,reader_closure_SHA256=H(COMPACT(closure)),
        proof_serializer='UTF8 json.dumps(subtree,separators=(comma,colon)), retained insertion order')


def actual_start(image,obj,name,target,reference=None,periodic=True):
    """Actual initialized native Select/Start; no fabricated decode frame."""
    Frozen=importlib.import_module('qualify_music_shared_fetch_context_1221')
    Admission=importlib.import_module('audit_jay_start_admission_1215')
    prior=Frozen.Frames.Q.ISR.Prior;CT=prior.T;N,W=prior.N,prior.W
    Bus,CPU=observer_types(prior,obj,CT,target,reference,periodic);ordinary=prior.Base.Profile.normal_nmi
    def normal(m):
        if m.cadence.active:raise UnboundTiming('Setup callback attempted a native139 repair during an active Load')
        m.cadence.events.append(dict(kind='existing_setup_scheduler_139_write',before=physical(m,0x139),after=0,
            scope='Established source pre-Main fixture only; never used by periodic in-Load injection'))
        m.cadence.normal_origin_now()
        return ordinary(m)
    result=None;machine=None
    with CT.context(),patch.object(W,'ControllerBus',Bus),patch.object(N,'NesMPU',CPU),\
         patch.object(CT.Q.P.O.UI.F,'NesMPU',CPU),patch.object(CT.B.Profile,'normal_nmi',normal),\
         patch.object(CT.Q.P.E,'Cold',prior.Long.LongCold),patch.object(Admission.R,'Bus',Bus),\
         patch.object(Admission.R,'CPU',CPU),patch.object(Admission.N,'Bus',Bus),patch.object(Admission.N,'NesMPU',CPU):
        try:
            identities=Admission.R.Probe.I.Current.Cadence.Previous.roster(image)
            machine=Admission.R.full_menu(image,0)
            # Existing pre-admission B/title fixture and actual serial Main
            # navigation. No field/cursor/counter repair occurs during Load.
            Admission.N.put(machine,NmiDisable=255)
            CT.Q.P.O.UI.key(machine,64)
            Admission.title_ready(machine);Admission.open_select(machine)
            navigation=Admission.navigate(machine,name,identities,image)
            machine.cadence_navigation=navigation
            CT.B.main_step(machine,16,Admission.R.Probe.I.Hot.Main.Calls())
            for _ in range(80):CT.B.main_step(machine,0,Admission.R.Probe.I.Hot.Main.Calls())
        except LoadReturned as done:result=done.args[0]
    if result is None:raise FirstCounterexample('serial_Start_did_not_reach_admitted_Load',dict(name=name,target=target,
        observed_ingresses=getattr(machine,'cadence_load_ingresses',[])))
    if periodic and not result.cadence_effects:raise FirstCounterexample('no_periodic_normal_NMI_observed',dict(name=name,target=target))
    return result


def run(args):
    raw,image,p,binding=reviewed_inputs(args)
    target,name=(10,'JAY MCCRAY')if args.stage=='start10'else(11,'STEVE HERMANN')
    source=Path(__file__);path=args.output/'receipt.json';initial=json.loads(path.read_bytes())
    key=PUBLIC_KEY+'_'+args.stage
    frozen={k:H(J(v))for k,v in initial.items()if k!=key}
    previous=initial.get(key,{})
    history=list(previous.get('histories',[]))
    if previous.get('first_counterexample')or previous.get('observer_or_unbound_timing_failure'):
        history.append({key:previous[key]for key in('source_SHA256','candidate_SHA256','stage','first_counterexample',
            'observer_or_unbound_timing_failure','traceback')if key in previous})
    Frozen=importlib.import_module('qualify_music_shared_fetch_context_1221')
    native=Frozen.Frames.Q.ISR.Prior.CPU
    model_files=set();dynamic_models=[]
    for cls in native.__mro__:
        if cls is object:continue
        try:model=Path(inspect.getfile(cls)).resolve()
        except TypeError:
            dynamic_models.append(cls.__module__+'.'+cls.__name__);continue
        if model.is_file():model_files.add(str(model))
        else:dynamic_models.append(cls.__module__+'.'+cls.__name__)
    model_files.add(str(ROOT/'tools/audit/arthur_cache_host_controls_v1.py'))
    model_hashes={name:H(Path(name).read_bytes())for name in sorted(model_files)}
    first=initial[KEY];first_doc=ROOT/'docs/qa/music-c108-start10-diagnostic-1225.json'
    q=dict(binding,source_only=True,scaffold_was_unexecuted_until_root_gate=True,source_qualified=False,
        native_qualified=False,Mesen=False,ROM_files=0,installed=False,passed=False,
        source_SHA256=H(source.read_bytes()),stage=args.stage,histories=history,CPU_and_peripheral_model_files_before=model_hashes,
        dynamic_model_classes=dynamic_models,
        first_positive_preserved=dict(aggregate_key=KEY,canonical_SHA256=H(J(first)),
            QA_path=first_doc.relative_to(ROOT).as_posix(),QA_SHA256=H(first_doc.read_bytes()),
            source_SHA256=first['source_SHA256'],normal_NMIs=len(first['normal_NMIs']),
            scope='Exact original19-NMI diagnostic and its two setup histories remain literal; its final mapped-reader metadata limitation is retained.'),
        timing_model=dict(frame_dots=FRAME_DOTS,CPU_cycles_per_frame='89342/3',vblank_dots=VBLANK_DOTS,
            MMIO_alignment='instruction boundary; not subcycle hardware qualification',DMA=514,
            DMA_representation='Fixed514 upper-envelope phase cost, not actual513/514 parity; CPU.processorCycles remains instruction-only.',
            DMC='stop if enabled; no assumed zero steals',IRQ='I1 decoder; raster with rendering enabled stops as unbound'))
    def save():
        current=json.loads(path.read_bytes());assert {k:H(J(v))for k,v in current.items()if k!=key}==frozen
        current[key]=q;temp=path.with_suffix('.tmp');temp.write_text(json.dumps(current,separators=(',',':'))+'\n');temp.replace(path)
    try:
        candidate=importlib.import_module(CANDIDATE_MODULE)
        control=candidate.A.compose(raw,p['parent'])
        baseline=actual_start(control,p['parent']['after'],name,target,periodic=False)
        q.update(blocking_control_entry=baseline.cadence_call,blocking_control_final=baseline.cadence_final,
            blocking_control_public_final=baseline.cadence_public_final,
            blocking_control_public_validation=baseline.cadence_public_validation,
            blocking_control_Load_ingresses=baseline.cadence_load_ingresses,
            blocking_control_source_read_count=len(baseline.cadence_source_trace),
            blocking_control_source_sequence_SHA256=H(J(baseline.cadence_source_trace)));save()
        m=actual_start(image,p['obj'],name,target,reference=baseline.cadence_source_trace)
        if len(m.cadence_source_trace)!=len(baseline.cadence_source_trace):
            raise FirstCounterexample('compressed_source_read_count',dict(parent=len(baseline.cadence_source_trace),child=len(m.cadence_source_trace)))
        q.update(normal_NMIs=m.cadence_effects,entry=m.cadence_call,final=m.cadence_final,
            blocking_control_entry=baseline.cadence_call,blocking_control_final=baseline.cadence_final,
            compressed_source_sequence_SHA256=H(J(m.cadence_source_trace)),compressed_source_read_count=len(m.cadence_source_trace))
        q['phase_events']=m.cadence.events
        q.update(candidate_public_final=m.cadence_public_final,candidate_public_validation=m.cadence_public_validation,
            candidate_Load_ingresses=m.cadence_load_ingresses)
        differences=[name for name in baseline.cadence_public_final if baseline.cadence_public_final[name]!=m.cadence_public_final[name]]
        if differences:
            raise FirstCounterexample('complete_Load_public_final_difference',dict(fields=differences,
                parent={name:baseline.cadence_public_final[name]for name in differences},
                child={name:m.cadence_public_final[name]for name in differences}))
        q['public_final_comparison_passed']=True
        # Final native/audio temporal differences require their explicit caller
        # contract, not blanket masks or patched FrameCounter/ScreenTimer values.
        q['remaining']='Actual Load return boundary compared. Complete following Main/caller input/audio continuation, broader phase/fault/native gates and hardware timing remain. No automatic promotion.'
    except FirstCounterexample as error:
        q['first_counterexample']=dict(kind=error.kind,detail=error.detail)
        q['CPU_and_peripheral_model_files_after']={name:H(Path(name).read_bytes())for name in sorted(model_files)}
        assert q['CPU_and_peripheral_model_files_after']==model_hashes;save();raise
    except BaseException as error:
        q.update(observer_or_unbound_timing_failure=repr(error),traceback=traceback.format_exc()[-8000:],
            CPU_and_peripheral_model_files_after={name:H(Path(name).read_bytes())for name in sorted(model_files)})
        assert q['CPU_and_peripheral_model_files_after']==model_hashes;save();raise
    q['CPU_and_peripheral_model_files_after']={name:H(Path(name).read_bytes())for name in sorted(model_files)}
    assert q['CPU_and_peripheral_model_files_after']==model_hashes
    save()


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--stage',required=True,choices=('start10','start11'))
    parser.add_argument('--root-reviewed-sha',default='UNREVIEWED')
    parser.add_argument('--fallback-receipt',type=Path,default=ROOT/'docs/qa/music-c108-nonadmitted-1225.json')
    parser.add_argument('--fallback-key')
    parser.add_argument('--reader-closure',type=Path,default=ROOT/'docs/qa/music-c108-readers-1225.json');parser.add_argument('--reader-closure-key')
    parser.add_argument('--reader-closure-sha',default=CLOSURE_SHA)
    run(parser.parse_args())
