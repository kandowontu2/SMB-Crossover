"""Forced-state NMI diagnostics only; ordinary prefix ignores physical edges."""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import argparse,importlib,inspect,json,time,traceback
import study_music_c108_prepub_wait_layout_1225 as C
import qualify_music_c108_prepub_public32_1225 as Public
import observe_music_c108_cadence_1225 as O

ROOT=C.ROOT;H,J=O.H,O.J;KEY='Music_C108_prepub_forced_NMI_heads_1225'
class CapturedWait(Exception):pass
class Failure(RuntimeError):
    def __init__(self,kind,detail):self.kind,self.detail=kind,detail;super().__init__(kind)


def snap(c,CT):
    m=c.memory;get=lambda a:O.physical(m,a);block=lambda a,n:bytes(get(a+i)for i in range(n))
    names=('OperMode','CrossoverMenuState','ReloadCHRBank','VRAM_Buffer_AddrCtrl','SelectedCharacter',
        'InvHudActive','InvHudPhysical','SsChrActive','SsChrPhysical')
    joy=('SavedJoypad1Bits','SavedJoypad2Bits','CrossoverMenuButtons','A_B_Buttons','PreviousA_B_Buttons','Up_Down_Buttons','Left_Right_Buttons','JoypadOverride')
    return dict(regs=list(CT.regs(c)),live_stack=block(0x101+c.sp,255-c.sp).hex(),ZP00_07=block(0,8).hex(),
        SMC33=block(0x15a,33).hex(),maps=list(m.rawtags),banks=list(m.banks),low=m.low_bank,CurrentBank=get(0x145),CurrentBankC=get(0x7da1),
        upper=m.upper,CHR=list(m.chr_latches),lastset=m.lastset,PPU=[m.ppu_addr,m.toggle,m.buffer,m.ppuctrl],PPU_shadow=m.ppu_observer.state(),
        cache=bytes(m.ram[4][0x1ff0:0x1ff4]).hex(),RAM5=H(bytes(m.ram[5])),RAM6=H(bytes(m.ram[6])),
        reader_and_EXT=H(bytes(m.ram[4][0x1a26:0x1bfe])),AUX=H(bytes(m.ram[4][0x1767:0x1780])),SPLIT=H(bytes(m.ram[4][0x1943:0x1956])),
        publisher_inputs=dict(CHR12=block(0x147,12).hex(),X5_modes_upper=block(0x73e0,15).hex(),native={n:CT.N.get(m,n)for n in names}),
        native_joypad={n:CT.N.get(m,n)for n in joy},FrameCounter=CT.N.get(m,'FrameCounter'),ScreenTimer=CT.N.get(m,'ScreenTimer'),
        busy=get(0x139),disable=get(0x775),mirror_mask=get(0x77a),DMC=m.probe_dmc,IRQ_enabled=m.probe_irq,IRQ_line=m.probe_irq_line)


PROTECTED=('regs','live_stack','SMC33','maps','banks','low','CurrentBank','CurrentBankC','upper','CHR','lastset',
    'cache','RAM5','RAM6','reader_and_EXT','AUX','SPLIT','publisher_inputs','disable')


def normal_probe(original,Native,CT,Fork,target):
    m=Fork.clone(original.memory);m.in_probe=False;m.probe_IO=[];m.probe_reads=Counter();m.probe_ports=[];m.probe_native=[];m.probe_DMA=0
    c=Native(memory=m,pc=original.pc);c.a,c.x,c.y,c.p,c.sp=original.a,original.x,original.y,original.p,original.sp
    c.processorCycles=original.processorCycles
    before=snap(c,CT);assert before['regs'][3]&4 and before['busy']==0 and before['disable']==1
    assert before['PPU'][3]&128 and not before['PPU_shadow'][-1]&0x18 and not before['DMC']
    m.in_probe=True;initial=c.processorCycles;c.nmi();least=c.sp
    for steps in range(200000):
        if(c.pc,c.sp)==(before['regs'][5],before['regs'][4]):break
        least=min(least,c.sp);c.step()
    else:raise Failure('forced_NMI_return_bound',dict(target=target,before=before,point=CT.point(c)))
    m.in_probe=False;after=snap(c,CT)
    row=dict(target=target,point=CT.point(original),before=before,after=after,minimum_SP=least,steps=steps,
        CPU_cycles=c.processorCycles-initial,DMA_upper_cycles=m.probe_DMA*514,IRQ_delivery='No asynchronous IRQ delivery; foreground I1, renderer off; actual5204/5203 state and writes recorded.',
        IO=m.probe_IO,read_domains=dict(m.probe_reads),physical_controller_reads=m.probe_ports,
        native_writes=m.probe_native,
        ZP_differences={str(i):[bytes.fromhex(before['ZP00_07'])[i],bytes.fromhex(after['ZP00_07'])[i]]for i in range(8)if bytes.fromhex(before['ZP00_07'])[i]!=bytes.fromhex(after['ZP00_07'])[i]},
        ZP_contract='All8 callerZP saved on the actual genuine stack before enable. Publisher measured path has no ZP addressing; descriptor/helper through wait reads no00..07 until restoringall8. Native NmiR0/1/2 and anyother savedZP scratch are recorded, never repaired.',
        timing_scope='Explicitly forced CPU.nmi at a reached instruction head, no physical reachability or periodic phase claim.')
    diff=[k for k in PROTECTED if before[k]!=after[k]]
    if diff:raise Failure('forced_NMI_clobbered_live_publisher',dict(fields=diff,row=row))
    if after['busy']!=255 or after['DMC']or after['PPU_shadow'][-1]&0x18:
        raise Failure('forced_normal_NMI_native_gate',dict(row=row))
    assert least>0x7a
    return row


def actual(image,p,target,name,q,save):
    Frozen=importlib.import_module('qualify_music_shared_fetch_context_1221');A=importlib.import_module('audit_jay_start_admission_1215')
    prior=Frozen.Frames.Q.ISR.Prior;CT=prior.T;N,W=prior.N,prior.W;Base=prior.CPU;z=p['obj']['symbols']
    seen=set();rows=[];complete=False
    class Bus(prior.Bus):
        def __init__(self,*a,**kw):
            self.in_probe=False;self.probe_point=None;self.probe_opcode=None;self.ppu_observer=O.PPUShadow()
            self.probe_dmc=False;self.probe_irq=False;self.probe_irq_line=0;self.probe_IO=[];self.probe_reads=Counter();self.probe_ports=[];self.probe_native=[];self.probe_DMA=0
            self.admitted=False;self.prepub=False;self.prepub_ZP=None;self.prefix_hw_on_cycles=0;self.prefix_ingress=None;self.saved_ZP_proof=None
            super().__init__(*a,**kw)
        def __getitem__(self,at):
            value=super().__getitem__(at)
            if at==0x2002:self.ppu_observer.read_status()
            elif at==0x2007:self.ppu_observer.data_access()
            if self.in_probe and isinstance(at,int):
                if at>=0x8000:
                    tag=self.rawtags[(at-0x8000)//8192];domain=('ROM'if tag&128 else'RAM')+str(tag&127)
                    self.probe_reads[domain+(':fetch'if self.probe_point and at in range(self.probe_point[1],self.probe_point[1]+3)else':data')]+=1
                elif 0x6000<=at<0x8000:self.probe_reads['lowRAM'+str(self.low_bank)]+=1
                if at in(0x4016,0x4017):self.probe_ports.append(dict(point=self.probe_point,port=at,value=value))
            return value
        def __setitem__(self,at,value):
            if isinstance(at,int):
                value&=255
                if self.in_probe:
                    if 0x2000<=at<0x6000:self.probe_IO.append(dict(point=self.probe_point,address=at,value=value))
                    if at<0x8000:self.probe_native.append(dict(point=self.probe_point,address=at,value=value,opcode=self.probe_opcode))
                    if at==0x4014:self.probe_DMA+=1
                if at in(0x2000,0x2001,0x2005,0x2006,0x2007):self.ppu_observer.write(at,value)
                if at==0x4015:self.probe_dmc=bool(value&16)
                elif at==0x5204:self.probe_irq=bool(value&128)
                elif at==0x5203:self.probe_irq_line=value
            return super().__setitem__(at,value)
    class CPU(Base):
        def __init__(self,*a,**kw):super().__init__(*a,**kw);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
        def step(self):
            m=self.memory
            if not isinstance(m,Bus):return super().step()
            point=CT.point(self);tag,pc=point;m.probe_point=point;m.probe_opcode=bytes(O.physical(m,(pc+i)&65535)for i in range(3)).hex()
            if not m.in_probe:
                if point==(0x8e,z['LoadIfNeeded'])and self.a==target:
                    fields=[O.physical(m,a)for a in(0x771,0x7307,0x4af,0x774,0x146,0x775,0x77a,0x2fb)]
                    if fields[:7]==[0,2,0,0,0,0,30]and not fields[7]&128:
                        m.admitted=True;m.prefix_ingress=dict(fields=fields,regs=list(CT.regs(self)))
                if m.admitted and point==(0xec,z['MusicPublishWait']):
                    assert m.ram[4][0x1ff0]==99+(target-10)
                    assert m[0x139]==255 and m[0x775]==0 and not m.ppuctrl&128
                    for bank,digest in q['expected_completed_score_outputs'].items():assert H(bytes(m.ram[int(bank)]))==digest
                    m.prepub=True;m.prepub_ZP=bytes(O.physical(m,i)for i in range(8))
                if m.prepub and point==(0xec,z['NativePublisher']):
                    saved=bytes(O.physical(m,0x103+self.sp+i)for i in range(8));assert saved==m.prepub_ZP
                    m.saved_ZP_proof=dict(saved_stack8=saved.hex(),callerZP=m.prepub_ZP.hex(),SP=self.sp)
                if m.prepub and point==(0xec,z['FinalNativeWait']):
                    assert m[0x139]==0 and m.ppuctrl&128 and m[0x775]==1
                    # Test the actual rearmed wait head as one final forced cut;
                    # stop the original before polling, without a139 fixup.
                    key=(point,self.x,m.upper)
                    if key not in seen:seen.add(key);rows.append(normal_probe(self,CPU,CT,A.R.Fork,target));q['rows']=rows;save()
                    m.actual_wait_snapshot=snap(self,CT)
                    raise CapturedWait(m)
                if m.prepub and((tag==0xec and z['NativePublisher']<=pc<z['NativePublisher']+16)or tag==0xbe):
                    key=(point,self.x,m.upper)
                    if key not in seen:
                        seen.add(key);row=normal_probe(self,CPU,CT,A.R.Fork,target);rows.append(row)
                        q['rows']=rows;save()
            before=self.processorCycles;result=super().step()
            if m.admitted and not m.in_probe and m.ppuctrl&128:m.prefix_hw_on_cycles+=self.processorCycles-before
            return result
    ordinary=prior.Base.Profile.normal_nmi
    def normal(m):
        assert not m.admitted
        return ordinary(m)
    machine=None
    with CT.context(),patch.object(W,'ControllerBus',Bus),patch.object(N,'NesMPU',CPU),patch.object(CT.Q.P.O.UI.F,'NesMPU',CPU),\
         patch.object(CT.B.Profile,'normal_nmi',normal),patch.object(CT.Q.P.E,'Cold',prior.Long.LongCold),\
         patch.object(A.R,'Bus',Bus),patch.object(A.R,'CPU',CPU),patch.object(A.N,'Bus',Bus),patch.object(A.N,'NesMPU',CPU):
        identities=A.R.Probe.I.Current.Cadence.Previous.roster(image);machine=A.R.full_menu(image,0)
        A.N.put(machine,NmiDisable=255);CT.Q.P.O.UI.key(machine,64);A.title_ready(machine);A.open_select(machine)
        navigation=A.navigate(machine,name,identities,image)
        try:
            CT.B.main_step(machine,16,A.R.Probe.I.Hot.Main.Calls())
            for _ in range(80):CT.B.main_step(machine,0,A.R.Probe.I.Hot.Main.Calls())
        except CapturedWait as done:machine=done.args[0];complete=True
    if not complete:raise Failure('actual_prefix_did_not_reach_final_wait',dict(target=target))
    return dict(rows=rows,entry=machine.prefix_ingress,saved_ZP=machine.saved_ZP_proof,navigation=navigation,
        prefix_hardware_on_instruction_cycles=machine.prefix_hw_on_cycles,final_wait_entry=machine.actual_wait_snapshot,
        cuts_scope='Reached C108 NativePublisher descriptor/return heads, BE publisher heads including every actual5130/512x write-state, and rearmedFinalNativeWait. RAM mapper-transition cuts are outside this limited diagnostic.',
        scope='Ordinary actual serial CPU prefix; no automatic NMI/IRQ edge generation/delivery during admitted Load. All physical prefix edges are ignored/unbound. Original pending Main is held at actual rearmed FinalNativeWait and never continued.')


def run(a):
    start=time.monotonic();assert H(Path(C.__file__).read_bytes())==Public.SOURCE
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==C.F.B.A.PIN
    p=C.program();records,grant,parent,image=C.local_records(raw,p);assert H(image)==Public.CHILD
    path=a.output/'receipt.json';initial=json.loads(path.read_bytes());public=initial[Public.KEY]
    assert public['passed']and public['cases']==32 and public['candidate_SHA256']==H(image)
    closure=json.loads((ROOT/'build/music-page-wait-1215/receipt.json').read_bytes())['Music_C108_prepub_wait_reader_exclusion_1225']
    assert closure['passed']and closure['layout_candidate_SHA256']==H(image)
    assert H(O.COMPACT(closure))=='50db21a4d07e88bd41ab4a167c3b9e2ebc5c24b3a32df36ab473e1baa0227e80'
    key=KEY+'_'+a.stage;assert key not in initial
    q=dict(source_only=True,forced_state_only=True,passed=False,source_qualified=False,native_qualified=False,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),candidate_SHA256=H(image),candidate_source_SHA256=Public.SOURCE,
        public32_canonical_compact_SHA256=H(O.COMPACT(public)),stage=a.stage,rows=[],
        static_reader_canonical_compact_SHA256=H(O.COMPACT(closure)),
        no_periodic_or_hardware_claim=True,prefix_edges='No automaticphysical edge generation/delivery; explicitlyignored, not a hardware-reachable history.',
        ordinary_scheduler='Established pre-Main fixture sets139=0 then executes nativeNMI. No scheduler/game writes during admitted prefix or probes.')
    frozen={k:H(J(v))for k,v in initial.items()}
    target,name=(10,'JAY MCCRAY')if a.stage=='start10'else(11,'STEVE HERMANN')
    q['expected_completed_score_outputs']={str(r['bank']):r['output_SHA256']for r in C.F.zero_low_data(raw,p['before'])['rows']if r['tag']==target}
    Frozen=importlib.import_module('qualify_music_shared_fetch_context_1221');models=set();dynamic=[]
    for cls in Frozen.Frames.Q.ISR.Prior.CPU.__mro__:
        if cls is object:continue
        try:f=Path(inspect.getfile(cls)).resolve()
        except TypeError:dynamic.append(cls.__name__);continue
        if f.is_file():models.add(str(f))
        else:dynamic.append(cls.__name__)
    models.add(str(ROOT/'tools/audit/arthur_cache_host_controls_v1.py'))
    q['model_files_before']={f:H(Path(f).read_bytes())for f in sorted(models)};q['dynamic_model_classes']=dynamic
    def save():
        current=json.loads(path.read_bytes());assert {k:H(J(v))for k,v in current.items()if k!=key}==frozen
        current[key]=q;t=path.with_suffix('.tmp');t.write_text(json.dumps(current,separators=(',',':'))+'\n');t.replace(path)
    try:
        result=actual(image,p,target,name,q,save);q.update(result,passed=True)
    except BaseException as e:
        q.update(failure=repr(e),traceback=traceback.format_exc()[-8000:])
        if isinstance(e,Failure):q['first_counterexample']=dict(kind=e.kind,detail=e.detail)
        q['model_files_after']={f:H(Path(f).read_bytes())for f in sorted(models)};assert q['model_files_after']==q['model_files_before']
        q['seconds']=round(time.monotonic()-start,3);save();raise
    q['model_files_after']={f:H(Path(f).read_bytes())for f in sorted(models)};assert q['model_files_after']==q['model_files_before']
    q['seconds']=round(time.monotonic()-start,3);save();print('PREPUB_FORCED_HEADS',a.stage,len(q['rows']),q['seconds'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);a.add_argument('--stage',required=True,choices=('start10','start11'));run(a.parse_args())
