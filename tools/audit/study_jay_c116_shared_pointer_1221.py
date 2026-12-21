"""Positive-only C116 pointer-check sharing; no DMA/tail/controller change."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,itertools,json,traceback
from py65.disassembler import Disassembler
from py65.devices.mpu6502 import MPU
import music_source_pin_1221 as Pin
import study_jay_context_smc16_1221 as C16
import study_jay_typed_nmi_bridge_v4_1215 as Bridge
import qualify_jay_quota_reset_1215 as Sync
import qualify_menu_nmi_header_transport_1215 as Transport

ROOT=Path(__file__).resolve().parents[2]
S=Sync.S;R,T,N=Transport.R,Transport.T,Transport.N
C=Bridge.C;H=lambda b:sha256(b).hexdigest()
KEY='C116_shared_pointer_positive_1221'
PARENT='152f76a636cdf2418d0e34f04baba6c7df7471f7d803fe9175fe0836b32e8e85'
OWNER=0x7d9e


def programs(raw):
    class Input:
        @staticmethod
        def read_bytes():return raw
    with patch.object(S.T,'ROM',Input):
        parent=C16.compose(raw);_,_,info=C16.reference()
    assert H(parent)==PARENT
    before=Bridge.program(info['frontend_labels']['ScreenIdentity'],info['labels']['Pump'])
    text=before['source']
    block='''Source44:
lda NmiR0
Source45:
cmp #<VRAM_Buffer1
Source46:
Long46:
bne Cancel
Source47:
lda NmiR1
Source48:
cmp #>VRAM_Buffer1
Source49:
Long49:
bne Cancel
Source50:
jmp Attr
'''
    assert text.count(block)==1
    text=text.replace(block,'Source50:\nbeq FullGeneral\n')
    for original,alias in ((26,44),(27,45),(28,46),(29,47),(30,48),(31,49)):
        marker=f'Source{original}:\n';assert text.count(marker)==1
        text=text.replace(marker,marker+f'Source{alias}:\n',1)
    marker='Source32:\n';assert text.count(marker)==1
    text=text.replace(marker,'ReloadActive:\nlda InvHudActive\nbne Attr\n'+marker,1)
    after=C.assembler().assemble(text,{'PRE':(C.PRE,307)})
    assert len(before['code'])==305 and len(after['images']['PRE'])==297
    at=C.off(116,C.PRE);old=parent[at:at+328]
    header=C.program()['header']
    assert old==before['code'].ljust(307,b'\xea')+header+b'\xea'*2
    new=after['images']['PRE'].ljust(307,b'\xea')+header+b'\xea'*2
    child=parent[:at]+new+parent[at+328:]
    assert len(child)==len(parent)and child[:at]==parent[:at]and child[at+328:]==parent[at+328:]
    assert old[307:]==new[307:]and after['symbols']['Bridge']==C.PRE
    after=dict(after,code=after['images']['PRE'],source=text)
    return parent,child,before,after,dict(file_start=at,before_hex=old.hex(),after_hex=new.hex())


def closure(parent,before,after):
    old={r['pc']:r for r in before['instructions']};new={r['pc']:r for r in after['instructions']}
    mapping={pc:after['symbols'][name]for name,pc in before['symbols'].items()if name in after['symbols']}
    checked=0
    for name,pc in before['symbols'].items():
        if not name.startswith('Source'):continue
        a,b=old[pc],new[after['symbols'][name]]
        if name=='Source50':
            assert(a['op'],a['operand'])==('JMP',before['symbols']['Attr'])
            assert(b['op'],b['operand'])==('BEQ',after['symbols']['FullGeneral'])
            continue
        assert(a['op'],a['mode'])==(b['op'],b['mode']),(name,a,b)
        wanted=mapping.get(a['operand'],a['operand'])if a['op']in('JMP','JSR')or a['mode']=='rel'else a['operand']
        assert b['operand']==wanted,(name,a,b,wanted)
        checked+=1
    # Source50's new back-edge is dominated by CMP#0 / untaken BNE Cancel.
    a=old[before['symbols']['Source42']];b=old[before['symbols']['Source43']]
    assert(a['op'],a['operand'],b['op'],b['operand'])==('CMP',0,'BNE',before['symbols']['Cancel'])
    assert b['pc']+2==before['symbols']['Source44']
    external=[]
    for at in range(C.off(116,0xc000),C.off(116,0xc000)+8190):
        pc=0xc000+(at-16)%8192;value=int.from_bytes(parent[at+1:at+3],'little')
        if not C.PRE<=pc<C.PRE_END and parent[at]in(0x20,0x4c,0xad,0xbd,0xb9,0xae,0xbe,0xac,0xbc)and C.PRE<value<C.program()['helper']:
            external.append((pc,parent[at],value))
    assert not external,external
    assert parent[C.off(126,0x804e):C.off(126,0x804e)+3]==bytes.fromhex('4c5bce')
    gateway=bytes.fromhex('a9cd48a92748a9f44cc580')
    assert parent.find(gateway,C.off(93,0xc000),C.off(93,0xc000)+8192)>=0
    return dict(passed=True,unchanged_semantic_heads=checked,shared_aliases=[[26,44],[27,45],[28,46],[29,47],[30,48],[31,49]],
        new_edges=dict(BEQ_FullGeneral=after['symbols']['FullGeneral']-after['symbols']['Source50']-2,
            BNE_Attr=after['symbols']['Attr']-after['symbols']['ReloadActive']-5),
        external_C116_body_operand_leads=external,public_CD28_and_header_CE5B_literal=True,
        scope='Current exact function CFG/read-operand correspondence. Shared paths additionally require stable physical InvHudActive; imported/RDA reader closure inherits frozen V4 proof, not a new global inventory.')


def physical(m):
    bank=m.low_bank
    return bank,(m.ram[bank][OWNER&8191]if bank else list.__getitem__(m,OWNER))


def irq_domain(parent):
    memory=[0]*65536;memory[0x8000:0xa000]=parent[C.off(126,0x8000):C.off(126,0x8000)+8192]
    cpu=MPU(memory=memory);dis=Disassembler(cpu);pc=0x8000;rows=[];writes=[]
    while pc<=0x8043:
        size,text=dis.instruction_at(pc);op,mode=MPU.disassemble[memory[pc]]
        assert op not in('JSR','JMP','BCC','BCS','BEQ','BNE','BMI','BPL','BVC','BVS','BRK','RTS'),(pc,text)
        if op in('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR')and mode not in('acc','imp'):
            address=memory[pc+1]|memory[pc+2]<<8 if size==3 else memory[pc+1]
            writes.append(address);assert address in(0x2005,0x2006,0x5128,0x137),(pc,text)
        rows.append([pc,text]);pc+=size
    assert pc==0x8044 and rows[-1]==[0x8043,'RTI']
    return dict(passed=True,physical_PRG126=[0x8000,0x8044],SHA256=H(bytes(memory[0x8000:0x8044])),
        one_straightline_path=rows,nonstack_write_addresses=sorted(set(writes)),no_InvHudActive_or_5113_write=True)


def irq_owner(c):
    assert not c.p&4
    m=R.Fork.clone(c.memory);m.trace_enabled=False;m.capture_irq=False
    cpu=N.NesMPU(memory=m,pc=c.pc)
    cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=c.a,c.x,c.y,c.p,c.sp
    initial=T.regs(cpu);bank,value=physical(m);live=T.peek(m,0x101+cpu.sp,0x200)
    assert bank==0
    cpu.irq();assert T.point(cpu)==(254,0x8000)
    heads=[]
    for _ in range(128):
        if(cpu.pc,cpu.sp)==(c.pc,c.sp):break
        heads.append(T.point(cpu));cpu.step()
    else:raise AssertionError('Actual IRQ owner bound')
    assert T.regs(cpu)==initial and T.peek(m,0x101+cpu.sp,0x200)==live
    assert physical(m)==(bank,value)
    writes=[(a,v)for a,v in m.writes if not 0x100<=a<0x200]
    assert all(a in(0x2005,0x2006,0x5128,0x137)for a,v in writes),writes
    return dict(passed=True,actual_entry=list(initial),physical_owner=[bank,OWNER&8191],
        IRQ_heads=heads,write_domain=sorted({a for a,v in writes}),low_bank_before_after=[bank,m.low_bank],
        InvHudActive_before_after=[value,physical(m)[1]],no_owner_or_5113_write=True)


class Bus(R.Bus):
    def __init__(self,*args,**kwargs):
        self.trace_enabled=False;self.capture_irq=False;self.irq_witness=None;self.expect_active=False
        self.guard_active=None;self.active_reads=[];self.masked_IRQ=0;self.callback_return=None;self.callback_regs=[]
        super().__init__(*args,**kwargs)
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if self.trace_enabled and at==OWNER and self.expect_active:
            bank,actual=physical(self);assert bank==0 and actual==value
            self.active_reads.append([self.trace_pc,bank,OWNER&8191,value]);self.expect_active=False
        return value


class CPU(R.CPU):
    cycletime=list(R.CPU.cycletime);cycletime[0xce]=6
    def step(self):
        m=self.memory
        if isinstance(m,Bus):
            if m.capture_irq and m.irq_witness is None and not self.p&4:
                m.capture_irq=False;m.irq_witness=irq_owner(self)
            if m.trace_enabled:
                tag,pc=T.point(self);p=m.trace_program
                if m.callback_return==(self.pc,self.sp):m.callback_regs.append(list(T.regs(self)))
                if tag==244:
                    if pc==C.PRE:
                        m.callback_return=(((m[0x101+self.sp]|m[0x102+self.sp]<<8)+1)&65535,(self.sp+2)&255)
                    if pc in(p['symbols']['Source5'],p['symbols'].get('ReloadActive',-1)):
                        code=bytes(m[pc+i]for i in range(3))
                        assert code==bytes.fromhex('ad9e7d'),('Observed InvHudActive load opcode',T.point(self),code.hex(),H(m.bundle['raw']))
                        assert self.p&4,'Actual guard IRQ masked'
                        before=(T.regs(self),self.processorCycles,physical(m),tuple(m.rawtags))
                        self.irq()
                        assert before==(T.regs(self),self.processorCycles,physical(m),tuple(m.rawtags))
                        m.masked_IRQ+=1
                        bank,value=physical(m);assert bank==0
                        if pc==p['symbols']['Source5']:m.guard_active=value
                        else:assert value==m.guard_active,'Stable actual physical InvHudActive reload'
                        m.trace_pc=pc;m.expect_active=True
        return super().step()


def capture(m):
    N.put(m,NmiDisable=0)
    c=CPU(memory=m,pc=0x5b00);c.sp,c.p=224,0x31;c.a,c.x,c.y=0x55,0x71,0x97;c.nmi()
    for _ in range(200000):
        if T.point(c)==(244,C.PRE):return m,list(T.regs(c))
        assert m[c.pc];c.step()
    raise AssertionError('Real normal-NMI C116 entry not reached')


def invoke(seed,registers,raw,program,fields,packet,finish_nmi=False):
    m=R.Fork.clone(seed);Transport.Q.swap(m,raw)
    # The fork is already executing C116. Refresh each currently ROM-mapped
    # cached window, rather than waiting for a later mapper write to reload it.
    for window,tag in enumerate(m.rawtags):
        if tag&128:
            base=0x8000+window*8192;at=C.off(tag&127,base)
            list.__setitem__(m,slice(base,base+8192),raw[at:at+8192])
    assert bytes(m[C.PRE+i]for i in range(307))==program['code'].ljust(307,b'\xea')
    for name,value in fields.items():
        address=program['symbols'].get(name)
        if address is None:address=T.W.address(m.bundle,name)
        m[address]=value
    if packet is not None:
        m[0x4af:0x4af+len(packet)]=packet;m[0],m[1]=0xaf,4
    m.trace_program=program;m.trace_enabled=True;m.capture_irq=False;m.irq_witness=None
    m.active_reads=[];m.masked_IRQ=0;m.callback_regs=[];m.guard_active=None;m.callback_return=None
    c=CPU(memory=m,pc=registers[5]);c.a,c.x,c.y,c.p,c.sp=registers[:5]
    for _ in range(200000):
        if m.callback_regs and(not finish_nmi or(c.pc,c.sp)==(0x5b00,224)):break
        assert m[c.pc],('Callback BRK',T.point(c));c.step()
    else:raise AssertionError('Complete callback bound')
    assert len(m.callback_regs)==1 and not m.expect_active,('Callback observer terminal',fields,
        len(m.callback_regs),m.expect_active,m.active_reads,T.point(c),m.callback_return)
    m.trace_enabled=False
    return m,c,dict(callback_AXYP_SP_PC=m.callback_regs[0],terminal=list(T.regs(c)),cycles=c.processorCycles,
        InvHudActive_reads=m.active_reads,masked_IRQ_checks=m.masked_IRQ,
        IO_SHA256=H(json.dumps(m.joint_io_writes,separators=(',',':')).encode()),IO_writes=len(m.joint_io_writes))


def compare(a,b):
    ma,ca,qa=a;mb,cb,qb=b
    assert qa['callback_AXYP_SP_PC']==qb['callback_AXYP_SP_PC']and T.regs(ca)==T.regs(cb),'Raw callback/terminal AXYP/SP/PC'
    # Only inactive stack return bytes from relocated JSR sites may differ.
    ranges=((0,0x100),(0x101+ca.sp,0x8000))
    differences=[i for lo,hi in ranges for i in range(lo,hi)if list.__getitem__(ma,i)!=list.__getitem__(mb,i)]
    assert not differences,('All native/live stack',differences[:16])
    assert tuple(map(bytes,ma.ram))==tuple(map(bytes,mb.ram)),'All physical WRAM'
    assert(ma.rawtags,ma.low_bank,ma.upper,ma.chr_latches)==(mb.rawtags,mb.low_bank,mb.upper,mb.chr_latches)
    assert(ma.vram,ma.ppu_addr,ma.toggle,ma.buffer)==(mb.vram,mb.ppu_addr,mb.toggle,mb.buffer)
    assert ma.joint_io_writes==mb.joint_io_writes and ma.joint_reads==mb.joint_reads
    assert not ma.blocked and not mb.blocked
    return qa['cycles']-qb['cycles']


def positive(parent,child,before,after):
    identities=R.Probe.I.Current.Cadence.Previous.roster(parent)
    actual=[];seeds={};owner=None
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
        for name in('MARIO','HULK HOGAN','RASH','MINI MARIO','VIC VIPER'):
            identity=identities[name];m=R.full_menu(parent,identity['slot'])
            for _ in range(identity['cycle']):
                N.put(m,NmiDisable=255);T.Q.P.O.UI.key(m,32)
                m.budget_selected_name=T.Q.P.O.UI.menu_name(m)[0];R.Probe.I.Hot.normal_nmi(m)
            # menu_name reads the unconsumed packet, which normal NMI clears.
            assert m.budget_selected_name==name,('Initialized queued menu identity',name,m.budget_selected_name,identity)
            m.capture_irq=True;N.put(m,NmiDisable=255);T.Q.P.O.UI.key(m,8)
            assert m.irq_witness;owner=owner or m.irq_witness
            seed,regs=capture(m);seeds[name]=(seed,regs)
            for data,prog in((parent,before),(child,after)):
                assert data[C.off(126,0x8000):C.off(126,0x8044)]==parent[C.off(126,0x8000):C.off(126,0x8044)]
            left=invoke(seed,regs,parent,before,{},None,True);right=invoke(seed,regs,child,after,{},None,True)
            saved=compare(left,right);actual.append(dict(source=name,target=T.Q.P.O.UI.menu_name(seed)[0],saved_cycles=saved,child=right[2]))
        full=bytes((0x20,0x22,28))+bytes(range(28))+bytes((0x23,0xc0,8))+bytes((0xaa,)*8)+b'\0'
        inputs=[]
        for active,control,count,screen,engine in itertools.product((0,3),(0,6,7),(41,42,43,83,84),(0,1),(7,8)):
            inputs.append((dict(X5HudChrUpper=0x85,InvHudActive=active,VRAM_Buffer_AddrCtrl=control,
                VRAM_Buffer1_Offset=count,GameEngineSubroutine=engine,DisableScreenFlag=screen,InvHudPhysical=0),full))
        for prefix,tail,upper in itertools.product((0,6,31),(0,20),(0,1,2,3)):
            packet=(bytes((0x21,0x80,prefix-3))+bytes(range(prefix-3))if prefix else b'')+bytes((0x23,0xc0,8))+bytes((0xaa,)*8)
            if tail:packet+=bytes((0x23,0x46,tail))+bytes((0x24,)*tail)
            inputs.append((dict(X5HudChrUpper=0x80|(prefix<<2)|upper,InvHudActive=3,VRAM_Buffer_AddrCtrl=0,
                VRAM_Buffer1_Offset=len(packet),GameEngineSubroutine=8,DisableScreenFlag=0,InvHudPhysical=140),packet+b'\0'))
        # Full callback palette-capture cases retain a genuine normal-NMI frame.
        for control in(0,6,7):
            inputs.append((dict(X5HudChrUpper=1,InvHudActive=0,VRAM_Buffer_AddrCtrl=control,
                SelectedCharacter=18,OperMode=1,VvVariant=1,PnBombCapturePending=1),b'\0'))
        seed,regs=seeds['VIC VIPER'];savings=[];reloads=0;masked=0;capture_writes=0
        for fields,packet in inputs:
            left=invoke(seed,regs,parent,before,fields,packet);right=invoke(seed,regs,child,after,fields,packet)
            savings.append(compare(left,right));reloads+=sum(r[0]==after['symbols']['ReloadActive']for r in right[2]['InvHudActive_reads'])
            masked+=right[2]['masked_IRQ_checks'];capture_writes+=sum(at==0x2006 for at,value in right[0].joint_io_writes)
        assert reloads and masked and owner
    return dict(passed=True,actual_normal_NMI_rows=actual,structured_callback_cases=len(inputs),
        component_cycle_saving_range=[min(savings),max(savings)],actual_extra_InvHudActive_reloads=reloads,
        actual_masked_IRQ_checks=masked,unmasked_IRQ_owner_witness=owner,palette_address_writes=capture_writes,
        raw_AXYP_SP_maps_PPU_ordered_IO_native_live_stack_all8WRAM_exact=True,
        scope='Five genuine initialized input/whole-normal-NMI continuations plus structured full/attribute/control/palette-capture inputs at the genuine C116 entry CPU/stack frame. Component inputs are not claimed as natural controller histories. Inactive retired page1 return bytes alone may differ.')


def run(output):
    raw,installed=Pin.read();path=output/'receipt.json';outer=json.loads(path.read_bytes())
    frozen={k:H(json.dumps(v,sort_keys=True,separators=(',',':')).encode())for k,v in outer.items()if k!=KEY}
    q=dict(source_only=True,positive_only=True,source_qualified=False,native_qualified=False,installable=False,installed=False,
        ROM_files=0,Mesen=False,DMA_changed=False,typed_SEC_tail_added=False,controller_changed=False,
        source_SHA256=H(Path(__file__).read_bytes()),installed_input_SHA256=installed,normalized_SHA256=H(raw))
    prior=outer.get(KEY,{})
    if prior.get('failure'):
        q['history']=prior.get('history',[])+[dict(source_SHA256=prior.get('source_SHA256'),candidate_SHA256=prior.get('candidate_SHA256'),
            failure=prior['failure'],scope='Superseded positive-study fixture/observer attempt, not a source equivalence pass')]
    status=json.loads((ROOT/'docs/qa/jay-c16-dma-status-1221.json').read_bytes())['preserved_source_qualification']['value']
    dependencies={**status['source_parent_hashes_rechecked'],**status['new_source_code_hashes'],**status['proof_harness_hashes']}
    def frozen_sources():
        for name,digest in dependencies.items():assert H((ROOT/name).read_bytes())==digest,name
    frozen_sources();q['frozen_dependencies']=dependencies
    def save():
        current=json.loads(path.read_bytes())
        assert {k:H(json.dumps(v,sort_keys=True,separators=(',',':')).encode())for k,v in current.items()if k!=KEY}==frozen
        current[KEY]=q;temporary=path.with_suffix('.tmp')
        assert temporary.parent.resolve()==output.resolve()and temporary!=path
        temporary.write_text(json.dumps(current,separators=(',',':'))+'\n');temporary.replace(path)
    try:
        parent,child,before,after,journal=programs(raw)
        q.update(parent_SHA256=H(parent),candidate_SHA256=H(child),layout=dict(before_bytes=305,after_bytes=297,
            guard_before=263,guard_after=255,bridge_literal_bytes=42,reclaimed_bytes=8,
            padding_before_fixed_header=[after['symbols']['PreEnd'],0xce5b],fixed_header=[0xce5b,0xce6e],
            final_two_EA_literal=True,all_outside_C116_328_literal=True,source=after['source'],journal=journal))
        q['closure']=closure(parent,before,after);q['IRQ_static_owner_closure']=irq_domain(parent)
        save();print('C116_SHARED_POINTER_LAYOUT',H(child),flush=True)
        q['positive']=positive(parent,child,before,after);q['passed']=True
        q['remaining']='Positive source study only. No typed SEC tail, DMA/controller alteration, broad final ISR/native/DMC qualification, timing delivery or installation claim.'
        save()
    except BaseException as error:
        q.update(passed=False,failure=repr(error)[:6000],traceback=traceback.format_exc()[-6000:]);save();raise
    frozen_sources();assert Pin.read()[0]==raw
    print('C116_SHARED_POINTER_POSITIVE',q['candidate_SHA256'],q['positive']['structured_callback_cases'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path);run(parser.parse_args().output)
