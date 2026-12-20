"""Correct A-shadow/title-safe child; old35B bridge remains rejected.

Use the root-owned same-size ScreenIdentity frontend API without editing it.
The exact job==1 comparison is retained. Pump is a returning fixture stub.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from unittest.mock import patch
from itertools import chain
import argparse,json
from py65.devices.mpu6502 import MPU
import study_jay_typed_nmi_bridge_1215 as V1
import study_jay_screen_identity_1215 as Screen
import audit_jay_nmi_a_mapping_1215 as Mapping

C,Current,Transport=V1.C,V1.Current,V1.Transport
Q,R,T,N=Transport.Q,Transport.R,Transport.T,Transport.N
H=lambda b:sha256(b).hexdigest()


@lru_cache(None)
def guard():
    old=V1.guard();source=old['source'];before='Source20:\njmp Native\n'
    assert source.count(before)==1
    source=source.replace(before,'Source20:\nbeq Native\n')
    p=C.assembler().assemble(source,{'PRE':(C.PRE,307)})
    assert len(p['images']['PRE'])==270
    # Source20 is reached only after Source19 BNE FullGeneral falls through.
    rows={r['pc']:r for r in old['instructions']}
    assert rows[old['symbols']['Source19']]['op']=='BNE'
    assert rows[old['symbols']['Source19']]['pc']+2==old['symbols']['Source20']
    return dict(code=p['images']['PRE'],source=source,symbols=p['symbols'],instructions=p['instructions'],
        proof='Only Source20 JMPNative becomes BEQNative: preceding LDA DisableScreenFlag/BNEFullGeneral fallthrough proves Z1. Branch/JMP preserve all flags/registers; same destination.')


def current_frame(raw):
    # Current.reference temporarily installs portrait.program. Use a proxy
    # that leaves Screen.program's own parent-size assertion nonrecursive.
    previous=Current.portrait.program
    def descendant():
        with patch.object(Current.portrait,'program',previous):return Screen.program()
    Current.reference.cache_clear()
    try:
        with patch.object(Current.portrait,'program',descendant):
            image=Current.compose(raw);_,_,info=Current.reference()
    finally:Current.reference.cache_clear()
    assert len(info['frontend_source'])==205
    return image,info


def screen_binding(raw,info):
    fields=info['frontend_labels'];lo=fields['ScreenIdentity'];hi=fields['No']+2
    identity=V1.current_identity(raw,info)
    assert fields['Identity']==lo+7
    source='''.segment "SCREEN_IDENTITY"
ScreenIdentity:
lda $073f
cmp #7
bne No
'''+identity['source'].split('Identity:\n',1)[1]
    source=source.replace('lda $6002\n','Identity:\nlda $6002\n',1)
    p=C.assembler().assemble(source,{'SCREEN_IDENTITY':(lo,64)})
    code=raw[C.off(108,lo):C.off(108,lo)+hi-lo]
    assert p['images']['SCREEN_IDENTITY']==code
    return dict(pc=lo,end=hi,identity_pc=identity['pc'],code=code,SHA256=H(code),valid_return_A=1,
        source_SHA256=H(Path(Screen.__file__).read_bytes()))


def program(identity_pc,pump_pc):
    assert 0xb800<=pump_pc<0xbd00
    source=f'''
Bridge:
php
bit $01
bmi BridgeDone
lda $0145
pha
lda #$ec
sta $5115
jsr ${identity_pc:04x}
bcc RestoreA
sta $5115
lda $bfcb
cmp #1
bne RestoreA
jsr ${pump_pc:04x}
RestoreA:
pla
sta $5115
BridgeDone:
plp
'''
    source=guard()['source'].replace('Pre:\n',source+'Pre:\n',1)
    p=C.assembler().assemble(source,{'PRE':(C.PRE,307)})
    assert p['symbols']['Pre']-C.PRE==37 and len(p['images']['PRE'])==307
    return dict(code=p['images']['PRE'],source=source,symbols=p['symbols'],instructions=p['instructions'])


def compose(raw,identity_pc=None,pump_pc=None):
    p=C.program();at=C.off(116,C.PRE)
    expected=(p['code']+p['header']).ljust(328,b'\xea')
    assert raw[at:at+328]==expected,'Exact current328B parent preimage'
    body=guard()if identity_pc is None else program(identity_pc,pump_pc)
    data=body['code'].ljust(307,b'\xea')+p['header']+b'\xea'*2
    return raw[:at]+data+raw[at+328:]


def inverse(image,parent,identity_pc=None,pump_pc=None):
    expected=compose(parent,identity_pc,pump_pc);at=C.off(116,C.PRE)
    assert image[at:at+328]==expected[at:at+328]
    return image[:at]+parent[at:at+328]+image[at+328:]


def finite(raw,prog):
    class Bus(list):
        def __init__(self):super().__init__([0]*65536);self.tag=0;self.events=[];self.calls=0;self.reads=0
        def __getitem__(self,at):
            if isinstance(at,int)and 0xa000<=at<0xc000:
                if self.tag==0xec:return raw[C.off(108,at)]
                assert self.tag==1
                if at==0xbfcb:self.reads+=1
                if at==0xb800:self.calls+=1
            return super().__getitem__(at)
        def __setitem__(self,at,value):
            if at==0x5115:self.tag=value;self.events.append(value)
            super().__setitem__(at,value)
    m=Bus();m[C.PRE:C.PRE+len(prog['code'])]=prog['code'];m[0xb800:0xb805]=bytes.fromhex('a9aa18b860');cpu=MPU(memory=m)
    m[0x1e1:0x200]=range(31);live=bytes(m[0x1e1:0x200])
    cases=chain(((s,v,mode,7,job,4,tag,tag^127,p)for s in range(256)for v in(0,32,64,96)for mode in(0,1,2,3)for job in(0,1,2,3,128,255)for p in(0x34,0x35,0x74,0x75)for tag in((s+job*29+v)&255,)),
        ((16,v,mode,7,job,4,(v+mode)&255,(v+mode+17)&255,p)for v in range(256)for mode in range(256)for job in(0,1,3,128)for p in(0x34,0x75)),
        ((16,v,1,task,job,4,0xd7,0x8c,p)for v in(32,64)for job in range(256)for task in(6,7,8)for p in range(256)if p&0x30==0x30),
        ((16,32,1,task,1,high,0xd7,0x8c,p)for task in range(256)for high in range(256)for p in(0x34,0x75)),
        ((16,32,1,7,1,4,a,c,0x75)for a in range(256)for c in range(256)),
        ((16,32,0,7,1,0xad,a,c,0x75)for a in range(256)for c in range(256)))
    count=calls=rom_skips=0;cycles={}
    for selected,variant,mode,task,job,high,a_shadow,c_shadow,status in cases:
        for at,value in((0x6002,selected),(0x730b,variant),(0x771,mode),(0x73f,task),(0xbfcb,job),(0x145,a_shadow),(0x7da1,c_shadow),(0,0xaf),(1,high)):
            list.__setitem__(m,at,value)
        before_tag=0x83 if high&128 else a_shadow
        m.tag=before_tag;m.events=[];m.calls=m.reads=0
        cpu.pc=C.PRE;cpu.a=0xf4;cpu.x=19;cpu.y=13;cpu.p=status;cpu.sp=0xe0;cpu.processorCycles=0
        for _ in range(70):
            if cpu.pc==prog['symbols']['Pre']:break
            cpu.step()
        else:raise AssertionError('V2 bridge bound')
        typed=not high&128 and selected==16 and variant&96 in(32,64)and mode==1 and task==7
        assert m.events==([]if high&128 else[0xec,1,a_shadow]if typed else[0xec,a_shadow])
        assert m.reads==int(typed)and m.calls==int(typed and job==1)
        assert m.tag==before_tag and m[0x145]==a_shadow and m[0x7da1]==c_shadow
        assert(cpu.x,cpu.y,cpu.p,cpu.sp)==(19,13,status,0xe0)
        assert m[0:2]==[0xaf,high]and bytes(m[0x1e1:0x200])==live
        key='ROM_skip'if high&128 else'active'if typed and job==1 else'inactive'
        cycles.setdefault(key,set()).add(cpu.processorCycles)
        count+=1;calls+=m.calls;rom_skips+=bool(high&128)
    return dict(passed=True,cases=count,ROM_pointer_skips=rom_skips,Pump_stub_calls=calls,cycles={k:sorted(v)for k,v in cycles.items()},
        exact='Immediate continuation A hardware, independent0145 A and7DA1 C shadows, X/Y/P/SP, pointer00/01 and live caller words. All256 pointer highs/tasks/A shadows/C shadows; exact job==1 rejects every other byte.',
        scope='Actual C108 ScreenIdentity bytes with returning5B Pump stub. ROM pointers preserve an unshadowed hardwareA83 even when0145 and7DA1 differ. Not an actual FIFO qualification.')


def actual_title(base,typed,normal,exact,bind):
    rows=[]
    m=R.full_menu(base,0);N.put(m,NmiDisable=255);public=T.Q.P.O.UI.key(m,64)
    assert(N.get(m,'OperMode'),N.get(m,'CrossoverMenuState'),N.get(m,'OperMode_Task'))==(0,0,0)
    def observe(machine):
        a,b=R.Fork.clone(machine),R.Fork.clone(machine);Q.swap(b,typed)
        results=[]
        for view in(a,b):
            view.bridge_io=[];view.bridge_terminal=None;view.nmi_budget=True
            results.append(normal(view));view.nmi_budget=False
        exact(a,b)
        if machine[0x774]==bind['title_control']:
            assert b.bridge_entry['A']==bind['title_A_tag']and b.bridge_exit['A']==bind['title_A_tag']
            assert b.bridge_entry['A']!=b.bridge_entry['A_shadow']
            rows.append(dict(before=b.bridge_entry,after=b.bridge_exit,cycles=results))
        return normal(machine)
    with patch.object(T.B.Profile,'normal_nmi',observe):
        for frame in range(96):
            T.B.main_step(m,0,R.Probe.I.Hot.Main.Calls())
            if rows and N.get(m,'OperMode_Task')==3:break
    assert rows
    return dict(passed=True,actual_B_public=public,Main_steps=frame+1,TitleData_NMIs=rows,
        scope='Genuine initialized character-select B return, native title initialization and actual TitleData NMI; immediate A continuation and whole NMI state/I/O both checked.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--persist-docs',action='store_true');a=ap.parse_args()
    raw=Current.pending.Inputs.S.T.ROM.read_bytes();base,info=current_frame(raw)
    bind=Mapping.binding(base);screen=screen_binding(base,info);p=program(screen['pc'],0xb800)
    typed=compose(base,screen['pc'],0xb800);only=compose(base)
    assert inverse(typed,base,screen['pc'],0xb800)==base and inverse(only,base)==base
    q=dict(source_only=True,Mesen=False,ROM_files=0,passed=False,installable=False,
        source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),current_screen_frame_SHA256=H(base),candidate_stub_address_SHA256=H(typed),
        native_binding=bind,ScreenIdentity={k:v for k,v in screen.items()if k!='code'},
        guard_bytes=270,bridge_bytes=37,combined_bytes=307,fixed_header=[C.program()['helper'],C.program()['helper']+19],
        guard_one_byte_fold=guard()['proof'],exact_job_comparison=True,LSR_job_assumption_used=False,exact_inverse=True,
        bridge_source=p['source'],prior35B_status='REJECTED: wrongAshadow and noTitleoverride guard')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())if path.exists()else{};outer['Jay_typed_NMI_bridge_v2_1215']=q
    def save():
        a.output.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save();q['guard_HUD']=Transport.hud(base,only);save();print('JAY_BRIDGE_V2_HUD',q['guard_HUD']['cases'],flush=True)
    q['finite']=finite(base,p);save();print('JAY_BRIDGE_V2_FINITE',q['finite']['cases'],flush=True)
    original_bus,original_cpu=R.Bus,R.CPU;compare=Q.Compare.compare;checks=0;boundaries=0
    class Bus(original_bus):
        def __init__(self,*args,**kw):
            self.bridge_io=[];self.bridge_entry=None;self.bridge_exit=None;self.bridge_terminal=None
            super().__init__(*args,**kw)
        def __getitem__(self,at):
            value=super().__getitem__(at)
            if self.nmi_budget and at in(0x2002,0x2007):self.bridge_io.append(('r',at,value))
            return value
        def __setitem__(self,at,value):
            if self.nmi_budget and isinstance(at,int)and(at in(0x2000,0x2001,0x2005,0x2006,0x2007,0x4014)or 0x4000<=at<=0x4017 or 0x5000<=at<=0x5015 or 0x5113<=at<=0x5130 and at!=0x5115):
                self.bridge_io.append(('w',at,value))
            super().__setitem__(at,value)
    class CPU(original_cpu):
        def step(self):
            nonlocal boundaries
            m=self.memory;tag,pc=T.point(self)
            if m.bundle['raw']is typed and tag==0xf4:
                if pc==C.PRE:m.bridge_entry=dict(A=m.rawtags[1],A_shadow=m[0x145],C_shadow=m[0x7da1],pointer=[m[0],m[1]],regs=T.regs(self)[1:5])
                if pc==p['symbols']['Pre']:
                    m.bridge_exit=dict(A=m.rawtags[1],A_shadow=m[0x145],C_shadow=m[0x7da1],pointer=[m[0],m[1]],regs=T.regs(self)[1:5])
                    assert m.bridge_entry==m.bridge_exit,('Immediate bridge continuation',m.bridge_entry,m.bridge_exit)
                    boundaries+=1
            result=super().step()
            if m.nmi_budget and(self.pc,self.sp)==(0x5b00,224):m.bridge_terminal=T.regs(self)
            return result
    def exact(x,y):
        nonlocal checks
        compare(x,y)
        assert x.bridge_io==y.bridge_io,'Ordered PPU/APU/CHR/DMA I/O (temporary A bracket separately checked)'
        assert x.bridge_terminal==y.bridge_terminal
        assert(x.ppu_addr,x.toggle,x.buffer)==(y.ppu_addr,y.toggle,y.buffer)
        assert T.peek(x,0,0x100)==T.peek(y,0,0x100)and T.peek(x,0x4ae,0x504)==T.peek(y,0x4ae,0x504)
        checks+=1
    with patch.object(R,'Bus',Bus),patch.object(R,'CPU',CPU),patch.object(Q.Compare,'compare',exact):
        q['actual_Main_IRQ_imported_E']=Transport.busy_and_imported(base,typed);save();print('JAY_BRIDGE_V2_IMPORTED',flush=True)
        def save_foreign(rows):q['actual_foreign_Main_generic_capture']=rows;save()
        q['actual_foreign_Main_generic_capture']=V1.Prior.Life.foreign(base,typed,save_foreign)
        with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
            q['actual_return_to_title']=actual_title(base,typed,R.Probe.I.Hot.normal_nmi,exact,bind)
    q['strict_full_NMI_comparisons']=checks;q['immediate_A_continuation_checks']=boundaries
    q['passed']=True
    q['scope']='Corrected37B BIT-NmiR1 ROM gate/0145 A-shadow/exactjob1/realScreenIdentity child plus270B guard. Actual Main/IRQ/busyNMI/importedE/generic/capture and B-return/nativeTitleData controls check immediate A and full NMI I/O/state. Pump is still a returning fixture stub; active FIFO/native integration is not qualified.'
    save()
    if a.persist_docs:(C.ROOT/'docs/qa/jay-typed-nmi-bridge-v2-1215.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('JAY_BRIDGE_V2_PASS',H(typed),checks,boundaries,flush=True)


if __name__=='__main__':main()
