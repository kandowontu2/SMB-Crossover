"""Bounded source proof of frozen C116 eight-byte space funding only."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,itertools,json,traceback
import study_jay_c116_shared_pointer_1221 as P
import verify_native_relocation as NES

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
J=lambda v:json.dumps(v,sort_keys=True,separators=(',',':')).encode()
KEY='C116_shared_pointer_source_qualification_1221'
POSITIVE_SHA='c197f802482e9571c8dbfa662218d5057788d4e889941c647c0a7ddb67a5cd3e'
CHILD='dacd09a23a7b93e37139bd317300fefabcd9cfcae2ab630847de8f1ebdfbef4b'
CANONICAL='f612e5c5e77197b7f0d8025e795c536cf25ae09d5215b2b8933dd1f840d6fc4c'


def seed(parent,name='VIC VIPER'):
    identity=P.R.Probe.I.Current.Cadence.Previous.roster(parent)[name]
    m=P.R.full_menu(parent,identity['slot'])
    for _ in range(identity['cycle']):
        P.N.put(m,NmiDisable=255);P.T.Q.P.O.UI.key(m,32)
        m.budget_selected_name=P.T.Q.P.O.UI.menu_name(m)[0];P.R.Probe.I.Hot.normal_nmi(m)
    assert m.budget_selected_name==name
    m.capture_irq=True;P.N.put(m,NmiDisable=255);P.T.Q.P.O.UI.key(m,8)
    assert m.irq_witness
    return (*P.capture(m),m.irq_witness)


class Flat(list):
    def __init__(self,values):super().__init__(values);self.writes=[]
    def __setitem__(self,at,value):
        assert isinstance(at,int)
        self.writes.append((at,value));list.__setitem__(self,at,value)


class CPU(NES.NesMPU):
    cycletime=list(NES.NesMPU.cycletime);cycletime[0xce]=6


FULL=bytes((0x20,0x22,28))+bytes(range(28))+bytes((0x23,0xc0,8))+bytes((0xaa,)*8)+b'\0'
ATTR=bytes((0x23,0xc0,8))+bytes((0xaa,)*8)+bytes((0x23,0x46,20))+bytes((0x24,)*20)+b'\0'


def domains():
    common=dict(DisableScreenFlag=0,GameEngineSubroutine=7,InvHudPhysical=0)
    return [(name,dict(common,X5HudChrUpper=upper,InvHudActive=active,VRAM_Buffer_AddrCtrl=control,
        VRAM_Buffer1_Offset=len(packet)-1),packet)for name,upper,active,control,packet in(
        ('full-active0-control0',0x85,0,0,FULL),('attribute-active1-control0',0x83,1,0,ATTR),
        ('attribute-active3-control0',0x83,3,0,ATTR),('attribute-active255-control0',0x83,255,0,ATTR),
        ('native-control6',0x85,3,6,FULL),('cancel-control7',0x85,0,7,FULL))]


def finite(parent,child,before,after,checkpoint):
    with P.T.context(),patch.object(P.T.W,'ControllerBus',P.Bus),patch.object(P.N,'Bus',P.Bus),\
         patch.object(P.N,'NesMPU',P.CPU),patch.object(P.T.Q.P.O.UI.F,'NesMPU',P.CPU):
        saved,regs,owner=seed(parent)
    assert P.physical(saved)[0]==0
    template=list(saved);assert template[P.OWNER]==P.physical(saved)[1]
    states=[];boundaries=[];counts=Counter();write_domain=set();savings=[];heads=[set(),set()]
    for raw,program in((parent,before),(child,after)):
        memory=Flat(template);start=P.C.off(116,0xc000)
        list.__setitem__(memory,slice(0xc000,0xe000),raw[start:start+8192])
        states.append((memory,CPU(memory=memory,pc=P.C.PRE),program))
        boundaries.append(program['symbols']['PnPaletteScreenUpdate'])
    assert boundaries==[0xc000,0xc000]
    previous=[set(),set()]
    def one(fields,packet,pointer,flags=regs[3],sp=regs[4],axy=None):
        results=[]
        for side,(m,c,program)in enumerate(states):
            for at in previous[side]:list.__setitem__(m,at,template[at])
            modified={0,1,0x771};list.__setitem__(m,0x771,0)
            for name,value in fields.items():
                at=program['symbols'][name];list.__setitem__(m,at,value);modified.add(at)
            for i,value in enumerate(packet):list.__setitem__(m,0x4af+i,value);modified.add(0x4af+i)
            list.__setitem__(m,0,pointer&255);list.__setitem__(m,1,pointer>>8)
            m.writes=[];c.a,c.x,c.y=axy or tuple(regs[:3]);c.p,c.sp,c.pc=flags,sp,P.C.PRE;c.processorCycles=0
            for _ in range(160):
                if c.pc==boundaries[side]:break
                assert P.C.PRE<=c.pc<program['symbols']['PreEnd'],('Owned guard or unchanged boundary only',hex(c.pc))
                assert m[c.pc]!=0x20,'No external call in the all-pointer component domain'
                heads[side].add(c.pc);c.step()
            else:raise AssertionError('Finite guard bound')
            written={at for at,value in m.writes};write_domain.update(written)
            assert written<={0,1,0x73ed,0x5df5},('Declared native writes before unchanged boundary',written)
            previous[side]=modified|written
            results.append((tuple(P.T.regs(c)),tuple(m.writes),tuple((at,m[at])for at in sorted(written)),c.processorCycles))
        assert results[0][:3]==results[1][:3],('Raw AXYP/SP/PC and every native write',fields,pointer,flags,sp,results)
        savings.append(results[0][3]-results[1][3])
    rows=domains()
    for name,fields,packet in rows:
        for pointer in range(65536):one(fields,packet,pointer)
        counts[name]=65536;checkpoint(dict(passed=False,completed_pointer_domains=dict(counts),partial=True))
        print('C116_POINTER_DOMAIN',name,65536,flush=True)
    factor=0
    for name,fields,packet in(rows[0],rows[2]):
        for flags in range(256):
            for sp in range(256):one(fields,packet,0x4af,flags,sp);factor+=1
    axy_cases=0
    for name,fields,packet in rows:
        for pointer in(0,0x4af):
            for value in range(256):one(fields,packet,pointer,axy=(value,value^0x55,value^0xaa));axy_cases+=1
    assert sum(counts.values())==393216 and factor==131072 and axy_cases==3072
    return dict(passed=True,pointer_domains=dict(counts),pointer_cases=sum(counts.values()),rawP_SP_cases=factor,
        all256rawP_by_all256SP_for_full_and_attribute=True,all256_A_X_Y_factor_cases=axy_cases,
        full_raw_AXYP_SP_PC_and_every_native_write_exact=True,all_other_native_memory_literal_by_write_domain=True,
        write_addresses=sorted(write_domain),unchanged_callback_boundary=0xc000,ordered_IO_writes_before_boundary=0,
        component_cycle_saving_range=[min(savings),max(savings)],reached_heads=[len(q)for q in heads],
        actual_entry_registers=regs,physical_InvHudActive_owner=[0,P.OWNER&8191],unmasked_actual_IRQ_owner=owner,
        decimal_model='NES ADC/SBC ignore D while raw D remains unchanged; local CE timing6, global table literal.',
        scope='Genuine initialized normal-NMI entry/template. Every pointer stops at the same unchanged PnPaletteScreenUpdate entry, with no external call or fabricated return frame. Complete real continuations are separate. RawP/SP/AXY factors are explicit component inputs, not natural interrupt frames.')


def interrupt(c,parent,child):
    views=[];minimum=255;io=[]
    for raw in(parent,child):
        m=P.R.Fork.clone(c.memory);P.Transport.Q.swap(m,raw);m.trace_enabled=False;m.capture_irq=False
        for window,tag in enumerate(m.rawtags):
            if tag&128:
                base=0x8000+window*8192;at=P.C.off(tag&127,base)
                list.__setitem__(m,slice(base,base+8192),raw[at:at+8192])
        cpu=P.CPU(memory=m,pc=c.pc);cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=c.a,c.x,c.y,c.p,c.sp
        before=P.T.regs(cpu);live=P.T.peek(m,0x101+cpu.sp,0x200);smc=P.T.peek(m,0x15a,0x17b)
        owner=P.physical(m);start=len(m.joint_io_writes);read_start=len(m.joint_reads);cpu.nmi()
        for _ in range(200000):
            if(cpu.pc,cpu.sp)==(c.pc,c.sp):break
            minimum=min(minimum,cpu.sp);assert m[cpu.pc],('NMI BRK',P.T.point(cpu));cpu.step()
        else:raise AssertionError('Actual source NMI return bound')
        assert P.T.regs(cpu)==before and P.T.peek(m,0x101+cpu.sp,0x200)==live
        assert P.T.peek(m,0x15a,0x17b)==smc and P.physical(m)==owner,('NMI physical owner/SMC',P.T.point(c))
        views.append((P.T.peek(m,0,0x100),P.T.peek(m,0x101+cpu.sp,0x8000),tuple(map(bytes,m.ram)),
            tuple(m.rawtags),m.low_bank,tuple(m.chr_latches),m.upper,bytes(m.vram),m.ppu_addr,m.ppuctrl,m.toggle,m.buffer))
        io.append((m.joint_io_writes[start:],m.joint_reads[read_start:]))
    assert views[0]==views[1]and io[0]==io[1],('Parent/child exact source NMI effect',P.T.point(c))
    return minimum


def actual(parent,child,before,after):
    cuts={};checking=False;stats=Counter();minimum=255;owners=set();hardware=set()
    class Watch(P.CPU):
        def step(self):
            nonlocal minimum,checking
            m=self.memory
            if checking and getattr(m,'trace_enabled',False):
                tag,pc=P.T.point(self);program=m.trace_program
                if tag==244 and P.C.PRE<=pc<program['symbols']['PreEnd']:
                    assert self.p&4,('Reached actual guard IRQ masked',hex(pc),self.p)
                    ctrl=m.ppuctrl
                    minimum=min(minimum,self.sp);owners.add(m.low_bank);hardware.add(ctrl&128)
                    key=(H(m.bundle['raw']),pc,P.physical(m)[1],m[0x774],m[0x73ed],m[0x4ae],m[0x775],m[0xf])
                    if key not in cuts:
                        prior=(P.T.regs(self),self.processorCycles,P.physical(m),tuple(m.rawtags))
                        self.irq();assert prior==(P.T.regs(self),self.processorCycles,P.physical(m),tuple(m.rawtags))
                        checking=False
                        try:nmi_minimum=interrupt(self,parent,child)
                        finally:checking=True
                        minimum=min(minimum,nmi_minimum)
                        cuts[key]=dict(PC=pc,AXYP_SP=list(P.T.regs(self)),low_bank=m.low_bank,
                            physical_owner=[m.low_bank,P.OWNER&8191],hardware_CTRL=ctrl,
                            masked_IRQ_executed=True,source_NMI_raw_ABI_state_IO_owner_exact=True)
                    stats['head_visits']+=1
            return super().step()
    actual_rows=[];structured=[];savings=[]
    with P.T.context(),patch.object(P.T.W,'ControllerBus',P.Bus),patch.object(P.N,'Bus',P.Bus),\
         patch.object(P.N,'NesMPU',Watch),patch.object(P.T.Q.P.O.UI.F,'NesMPU',Watch),patch.object(P,'CPU',Watch):
        bases={}
        for name in('MARIO','HULK HOGAN','RASH','MINI MARIO','VIC VIPER'):
            memory,regs,owner=seed(parent,name);bases[name]=(memory,regs)
            checking=True
            a=P.invoke(memory,regs,parent,before,{},None,True);b=P.invoke(memory,regs,child,after,{},None,True)
            checking=False;saved=P.compare(a,b);savings.append(saved)
            actual_rows.append(dict(source=name,saved_cycles=saved,child=b[2],whole_normal_NMI=True))
        memory,regs=bases['VIC VIPER'];inputs=[]
        for active,control,count,screen,engine in itertools.product((0,1,3,255),(0,6,7),(41,42,43,83,84),(0,1),(7,8)):
            inputs.append((dict(X5HudChrUpper=0x85,InvHudActive=active,VRAM_Buffer_AddrCtrl=control,
                VRAM_Buffer1_Offset=count,GameEngineSubroutine=engine,DisableScreenFlag=screen,InvHudPhysical=0),FULL))
        for prefix,tail,upper in itertools.product((0,6,31),(0,20),(0,1,2,3)):
            packet=(bytes((0x21,0x80,prefix-3))+bytes(range(prefix-3))if prefix else b'')+bytes((0x23,0xc0,8))+bytes((0xaa,)*8)
            if tail:packet+=bytes((0x23,0x46,tail))+bytes((0x24,)*tail)
            inputs.append((dict(X5HudChrUpper=0x80|(prefix<<2)|upper,InvHudActive=3,VRAM_Buffer_AddrCtrl=0,
                VRAM_Buffer1_Offset=len(packet),GameEngineSubroutine=8,DisableScreenFlag=0,InvHudPhysical=140),packet+b'\0'))
        for control,reload,pending in itertools.product((0,6,7),(0,0x81,0x82),(0,1)):
            inputs.append((dict(X5HudChrUpper=1,InvHudActive=0,VRAM_Buffer_AddrCtrl=control,
                ReloadCHRBank=reload,SelectedCharacter=18,OperMode=1,VvVariant=1,PnBombCapturePending=pending),b'\0'))
        for fields,packet in inputs:
            checking=True
            a=P.invoke(memory,regs,parent,before,fields,packet);b=P.invoke(memory,regs,child,after,fields,packet)
            checking=False;saved=P.compare(a,b);savings.append(saved)
            structured.append(dict(kind='capture'if fields.get('PnBombCapturePending')else'guard',saved_cycles=saved,
                parent_IO_SHA256=a[2]['IO_SHA256'],child_IO_SHA256=b[2]['IO_SHA256'],IO_writes=b[2]['IO_writes']))
    assert owners=={0}and cuts and any(row['kind']=='capture'and row['IO_writes']for row in structured)
    return dict(passed=True,actual_whole_normal_NMI_rows=actual_rows,structured_complete_callbacks=len(structured),
        palette_capture_cases=sum(row['kind']=='capture'for row in structured),
        raw_callback_terminal_AXYP_SP_PC_native_live_stack_all8WRAM_maps_PPU_ordered_IO_exact=True,
        component_cycle_saving_range=[min(savings),max(savings)],all_reached_guard_heads_IRQ_masked=True,
        hardware_NMI_bit_classes=sorted(hardware),low_banks=sorted(owners),minimum_SP=minimum,
        IRQ_masked_and_source_NMI_head_cuts=len(cuts),head_visits=stats['head_visits'],cuts=list(cuts.values()),
        ordered_IO_record_SHA256=H(J(structured)),
        scope='Real initialized inputs/whole normal NMIs; structured complete callbacks retain genuine saved frames. Source NMI cuts execute actual vector/return and preserve raw registers/live stack/all33SMC/low-bank/InvHudActive, with exact parent/child state and ordered I/O. Source cuts do not claim hardware NMI timing or DMC/native qualification.')


def run(output,stage):
    path=output/'receipt.json';outer=json.loads(path.read_bytes());frozen={k:H(J(v))for k,v in outer.items()if k!=KEY}
    assert H(Path(P.__file__).read_bytes())==POSITIVE_SHA
    assert H(J(outer['SMC16_source_qualification']))==CANONICAL
    positive=outer[P.KEY];assert positive['passed']is True and positive['candidate_SHA256']==CHILD
    dependencies=positive['frozen_dependencies']
    for name,digest in dependencies.items():assert H((ROOT/name).read_bytes())==digest,name
    raw,installed=P.Pin.read();parent,child,before,after,journal=P.programs(raw)
    assert H(child)==CHILD and H(parent)==P.PARENT
    q=outer.get(KEY,dict(stages={},history=[]))
    q.update(source_only=True,source_qualified=False,native_qualified=False,installable=False,installed=False,
        ROM_files=0,Mesen=False,DMA_changed=False,typed_SEC_tail_added=False,controller_changed=False,
        source_SHA256=H(Path(__file__).read_bytes()),frozen_component_SHA256=POSITIVE_SHA,
        parent_SHA256=H(parent),candidate_SHA256=H(child),normalized_source_SHA256=H(raw),
        frozen_dependencies=dependencies,canonical_C16_SHA256=CANONICAL,
        preserved_positive_SHA256=H(J(positive)),exact_journal=journal)
    model=Path(__import__(NES.MPU.__module__,fromlist=['MPU']).__file__)
    q['new_proof_inputs']={str(Path(NES.__file__).relative_to(ROOT)):H(Path(NES.__file__).read_bytes()),str(model):H(model.read_bytes())}
    q['stage_bindings']=q.get('stage_bindings',{})
    def save():
        current=json.loads(path.read_bytes());assert {k:H(J(v))for k,v in current.items()if k!=KEY}==frozen
        current[KEY]=q;temporary=path.with_suffix('.tmp')
        temporary.write_text(json.dumps(current,separators=(',',':'))+'\n');temporary.replace(path)
    try:
        if q.get('failure'):
            q['history'].append(dict(failure=q.pop('failure'),source_SHA256=q.get('failed_source_SHA256'),
                stage=q.get('failed_stage'),scope='Failed qualifier/observer attempt, never reclassified as a pass.'))
        if stage in q['stages']:
            q['history'].append(dict(stage=stage,prior_binding=q['stage_bindings'][stage],
                prior_proof_canonical_SHA256=H(J(q['stages'][stage])),prior_passed=q['stages'][stage]['passed'],
                scope='Earlier explicit stage run superseded by a fresh run; original wrapper identity retained.'))
        q['stage_bindings'][stage]=dict(source_SHA256=H(Path(__file__).read_bytes()),installed_SHA256=installed,
            operational_Pin_SHA256=H(Path(P.Pin.__file__).read_bytes()))
        save()
        if stage=='finite':
            def checkpoint(value):q['finite_progress']=value;save()
            q['stages']['finite']=finite(parent,child,before,after,checkpoint);q.pop('finite_progress',None)
        elif stage=='actual':q['stages']['actual']=actual(parent,child,before,after)
        elif stage=='seal':
            assert set(q['stages'])=={'finite','actual'}and all(row['passed']is True for row in q['stages'].values())
            assert all(row['source_SHA256']==q['source_SHA256']for name,row in q['stage_bindings'].items()if name in('finite','actual'))
            q['branch_head_reader_closure']=P.closure(parent,before,after)
            q['IRQ_owner_write_closure']=P.irq_domain(parent)
            q['source_qualified']=True
            q['funding']=dict(reclaimed_bytes=8,body_before=305,body_after=297,fixed_header_bytes=19,
                padding_before_header_bytes=10,final_two_EA_literal=True,standalone_lag_win=False,
                allowed_use='Space funding only; no typed tail or other child composed.')
            q['remaining']='Private source funding only. No native/DMC timing, SEC tail, DMA/controller change, production patch or installation qualification.'
        save()
    except BaseException as error:
        q.update(failure=repr(error)[:6000],traceback=traceback.format_exc()[-6000:],failed_stage=stage,
            failed_source_SHA256=H(Path(__file__).read_bytes()));save();raise
    assert P.Pin.read()[0]==raw
    for name,digest in dependencies.items():assert H((ROOT/name).read_bytes())==digest,name
    if stage=='seal':
        retained=dict(schema='jay-c116-shared-pointer-source-1221/v1',source_only=True,source_qualified=True,
            native_qualified=False,installable=False,installed=False,full_goal_complete=False,
            aggregate=dict(path=path.relative_to(ROOT).as_posix(),SHA256=H(path.read_bytes()),bytes=path.stat().st_size),
            preserved_C16_canonical_SHA256=CANONICAL,preserved_positive_canonical_SHA256=H(J(positive)),proof=q)
        (ROOT/'docs/qa/jay-c116-shared-pointer-source-1221.json').write_text(json.dumps(retained,indent=2)+'\n')
    print('C116_SHARED_POINTER_SOURCE_STAGE',stage,q['source_qualified'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--stage',required=True,choices=('finite','actual','seal'));a=p.parse_args();run(a.output,a.stage)
