"""Source-only typed C116 return after the complete palette/font wrapper.

The qualified shared-pointer parent leaves exactly ten bytes in its existing
307-byte body. Only an actual admitted Pump gets this private SEC result.
The fixed header, foreign/common return, DMA and controller bytes stay literal.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from functools import lru_cache
from unittest.mock import patch
import argparse,json,traceback
from py65.devices.mpu6502 import MPU
import study_jay_c116_shared_pointer_1221 as P
import music_source_pin_1221 as Pin
import qualify_lives_portrait_isr_1214 as Clone
import verify_native_relocation as NES

ROOT=Path(__file__).resolve().parents[2]
S,Q,C=P.S,P.Sync,P.C
H=lambda b:sha256(b).hexdigest()
J=lambda v:json.dumps(v,sort_keys=True,separators=(',',':')).encode()
KEY='Jay_typed_postwrapper_tail_1221'
FUNDING_SHA='c197f802482e9571c8dbfa662218d5057788d4e889941c647c0a7ddb67a5cd3e'
PARENT='dacd09a23a7b93e37139bd317300fefabcd9cfcae2ab630847de8f1ebdfbef4b'
CANONICAL='f612e5c5e77197b7f0d8025e795c536cf25ae09d5215b2b8933dd1f840d6fc4c'
reference=P.C16.reference


@lru_cache(None)
def programs(raw):
    assert H(Path(P.__file__).read_bytes())==FUNDING_SHA
    original,parent,_,before,_=P.programs(raw)
    assert H(parent)==PARENT
    _,_,info=reference();pump=info['labels']['Pump']
    needle=f'jsr ${pump:04x}\nRestoreA:\n'
    assert before['source'].count(needle)==1
    tail='''TypedRestore:
pla
sta $5115
plp
jsr Pre
TypedSec:
sec
rts
'''
    text=before['source'].replace(needle,f'jsr ${pump:04x}\n'+tail+'RestoreA:\n',1)
    after=C.assembler().assemble(text,{'PRE':(C.PRE,307)})
    code=after['images']['PRE']
    assert len(before['code'])==297 and len(code)==307
    assert after['symbols']['PreEnd']==0xce5b
    after=dict(after,source=text,code=code)
    at=C.off(116,C.PRE);old=parent[at:at+328]
    assert old==before['code'].ljust(307,b'\xea')+C.program()['header']+b'\xea'*2
    replacement=code+old[307:]
    child=parent[:at]+replacement+parent[at+328:]
    assert len(child)==len(parent) and child[:at]==parent[:at] and child[at+328:]==parent[at+328:]
    assert replacement[307:]==old[307:]
    return parent,child,before,after,dict(file_start=at,before_hex=old.hex(),after_hex=replacement.hex())


def compose(raw):return programs(raw)[1]


def parent_compose(raw):return programs(raw)[0]


def inverse(image,raw):
    parent,child,_,_,journal=programs(raw);at=journal['file_start']
    assert image[at:at+328]==child[at:at+328]
    return image[:at]+parent[at:at+328]+image[at+328:]


def closure(parent,before,after):
    old={r['pc']:r for r in before['instructions']};new={r['pc']:r for r in after['instructions']}
    mapping={pc:after['symbols'][name]for name,pc in before['symbols'].items()if name in after['symbols']}
    checked=0
    for name,pc in before['symbols'].items():
        if not name.startswith('Source'):continue
        a,b=old[pc],new[after['symbols'][name]]
        assert (a['op'],a['mode'])==(b['op'],b['mode']),(name,a,b)
        wanted=mapping.get(a['operand'],a['operand'])if a['op']in('JMP','JSR')or a['mode']=='rel'else a['operand']
        assert b['operand']==wanted,(name,a,b,wanted);checked+=1
    lo,hi=after['symbols']['TypedRestore'],after['symbols']['RestoreA']
    rows=[r for r in after['instructions']if lo<=r['pc']<hi]
    assert [r['op']for r in rows]==['PLA','STA','PLP','JSR','SEC','RTS']
    assert rows[1]['operand']==0x5115 and rows[3]['operand']==after['symbols']['Pre']
    assert hi-lo==10
    # The old RestoreA/BridgeDone path is still a separate fallthrough to Pre.
    # Its only new inbound edge is the old branches relocated across the tail.
    assert before['code'][-1:]==after['code'][-1:]
    inbound=[]
    for r in after['instructions']:
        if r['op']in('JMP','JSR')or r['mode']=='rel':
            if lo<=r['operand']<hi:inbound.append(r)
    assert not inbound,inbound
    ext=[]
    for at in range(C.off(116,0xc000),C.off(116,0xc000)+8190):
        pc=0xc000+(at-16)%8192;value=int.from_bytes(parent[at+1:at+3],'little')
        if not C.PRE<=pc<C.PRE_END and parent[at]in(0x20,0x4c,0xad,0xbd,0xb9,0xae,0xbe,0xac,0xbc)and C.PRE<value<0xce5b:
            ext.append([pc,parent[at],value])
    assert not ext,ext
    return dict(passed=True,relocated_semantic_Source_heads=checked,tail_bytes=hi-lo,tail_instructions=rows,
        external_C116_body_operand_leads=ext,only_ingress='Fallthrough from existing exact typed identity/job1 Pump JSR',
        preserved='All common/foreign RestoreA, pointer guards, full palette/font wrapper and its final ASL/BCC remain unchanged instructions.',
        scope='Exact qualified parent function correspondence; imported/RDA closure inherits the frozen V4 and shared-pointer parent proofs.')


def interrupt_cut(original):
    """Execute the real busy NMI and a naturally unmasked nested IRQ."""
    m=Clone.clone(original.memory);m.early=False
    class CPU(NES.NesMPU):
        cycletime=list(NES.NesMPU.cycletime);cycletime[0xce]=6
    cpu=CPU(memory=m,pc=original.pc)
    cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=original.a,original.x,original.y,original.p,original.sp
    before=P.T.regs(cpu);live=P.T.peek(m,0x101+cpu.sp,0x200);smc=P.T.peek(m,0x15a,0x17b)
    storage=Clone.loan(m);maps=(tuple(m.rawtags),m.upper,tuple(m.chr_latches),m.low_bank)
    assert m[0x139]==255 and cpu.p&4
    checkpoint=(P.T.regs(cpu),cpu.processorCycles);cpu.irq()
    assert checkpoint==(P.T.regs(cpu),cpu.processorCycles),'Actual tail-head IRQ is masked'
    cpu.nmi();minimum=cpu.sp;nested=None
    for steps in range(200000):
        if (cpu.pc,cpu.sp)==(before[5],before[4]):break
        minimum=min(minimum,cpu.sp)
        if nested is None and not cpu.p&4:
            saved=P.T.regs(cpu);cpu.irq();irq_minimum=cpu.sp
            for irq_steps in range(2000):
                if (cpu.pc,cpu.sp)==(saved[5],saved[4]):break
                irq_minimum=min(irq_minimum,cpu.sp);assert m[cpu.pc];cpu.step()
            else:raise AssertionError('Nested actual IRQ bound')
            returned=P.T.regs(cpu)
            assert returned[:3]==saved[:3]and returned[4:]==saved[4:]and saved[3]^returned[3]in(0,16),(
                'Nested actual IRQ register/physical-status return',saved,returned)
            nested=dict(steps=irq_steps,minimum_SP=irq_minimum,before=list(saved),after=list(returned),
                raw_status_delta=saved[3]^returned[3],
                B_scope='py65 RTI materializes the nonphysical B bit; every real status flag is exact.')
            minimum=min(minimum,irq_minimum)
        assert m[cpu.pc],('Actual tail busy NMI BRK',P.T.point(cpu));cpu.step()
    else:raise AssertionError('Actual tail busy NMI bound')
    assert P.T.regs(cpu)==before and P.T.peek(m,0x101+cpu.sp,0x200)==live
    assert P.T.peek(m,0x15a,0x17b)==smc and Clone.loan(m)==storage
    returned_maps=(tuple(m.rawtags),m.upper,tuple(m.chr_latches),m.low_bank)
    assert not m.blocked
    forbidden=[(a,v)for a,v in m.joint_io_writes if a in(0x2001,0x2003,0x2004,0x4014)]
    assert not forbidden,('Busy NMI must retain the current render/OAM lifetime',forbidden)
    return dict(passed=returned_maps==maps,AXYP_SP_PC=list(before),minimum_SP=minimum,cycles=cpu.processorCycles,
        masked_IRQ=True,nested_actual_IRQ=nested,steps=steps,
        raw_registers_live_stack_all33SMC_ZP_OAM_queue_WRAM1to3_exact=True,
        maps_before=maps,maps_after=returned_maps,maps_exact=returned_maps==maps,
        hardware_PPUCTRL_at_interrupted_head=original.memory.ppuctrl,
        scope='Forced second NMI at a reached ordinary-NMI head. No hardware reachability/cadence claim; any map delta remains an explicit held gate.')


def constructors(raw,parent,child,program,case):
    name='JAY MCCRAY'if case.endswith('jay')else'STEVE HERMANN'
    variant=({0x76e:1}if name=='JAY MCCRAY'else{0x757:1})if case.startswith('skip')else None
    _,_,info=reference();labels=info['labels'];base=S.Current.CPU
    summaries=[];memories=[]
    class Input:
        @staticmethod
        def read_bytes():return raw
    class Component:
        reference=staticmethod(reference)
        compose=staticmethod(parent_compose)
    for side in('parent','child'):
        state=dict(callback=None,Cwatch=None,callbacks=[],first_C_uses=Counter(),tail_hits=0,pumps=0,
            complete_ASL_BCC=[],minimum_SP=255,tail_minimum_SP=255,carry_transports=Counter(),cuts={})
        class CPU(base):
            cycletime=list(base.cycletime);cycletime[0xce]=6
            def step(self):
                m=self.memory;tag,pc=S.T.point(self);point=(tag,pc)
                state['minimum_SP']=min(state['minimum_SP'],self.sp)
                if pc==0xe3b8 and tag in(0xab,0xed,0xee,0xf7,0xf8,0xfd,0xff):
                    assert state['callback']is None
                    state['callback']=dict(entry_state=[m[0x771],m[0x73f],m.ram[1][0x1fcb],m[0x775],m[0x774]],
                        entry=list(S.T.regs(self)),pump=False,tail=False,ASL=[],BCC=[])
                cb=state['callback']
                if cb is not None:
                    if point==(1,labels['Pump']):cb['pump']=True;state['pumps']+=1
                    if side=='child'and point==(244,program['symbols']['TypedRestore']):
                        assert cb['pump'];cb['tail']=True;state['tail_hits']+=1
                        state['tail_minimum_SP']=min(state['tail_minimum_SP'],self.sp)
                    if side=='child'and cb['tail']and tag==244 and (
                        program['symbols']['TypedRestore']<=pc<program['symbols']['RestoreA']or pc==program['symbols']['Pre']):
                        key=(pc,self.p,self.sp,m[0x775],m.ram[1][labels['ComparePass']&8191],bool(m.ram[1][0x1fc0]))
                        if key not in state['cuts']:state['cuts'][key]=interrupt_cut(self)
                    if point==(244,0xc04c):cb['ASL'].append(self.p&1)
                    if point==(255,0xe058):cb['BCC'].append(self.p&1)
                    if pc==0xe3bb and self.sp==cb['entry'][4]:
                        cb['return']=list(S.T.regs(self));cb['exit_state']=[m[0x771],m[0x73f],m.ram[1][0x1fcb],m[0x775],m[0x774]]
                        if side=='child':
                            assert cb['tail']==cb['pump']
                            if cb['tail']:assert self.p&1
                        state['callbacks'].append(cb);state['callback']=None
                        if cb['pump']:state['Cwatch']=dict(steps=0,entry=self.p&1,tainted=True,saved={})
                if state['Cwatch'] is not None:
                    op,mode=MPU.disassemble[m[pc]];watch=state['Cwatch'];watch['steps']+=1
                    reads=op in('ADC','SBC','ROL','ROR','BCC','BCS','PHP')
                    writes=op in('ADC','SBC','ASL','LSR','ROL','ROR','CMP','CPX','CPY','CLC','SEC','PLP','RTI')
                    if op=='PHP':
                        address=0x100+self.sp
                        assert address not in watch['saved']
                        watch['saved'][address]=(watch['tainted'],self.p&1)
                        state['carry_transports'][(tag,pc,op,watch['tainted'])]+=1
                    elif op=='PLP':
                        address=0x101+self.sp
                        assert address in watch['saved'],('Actual status transport pairing',point,self.sp,watch)
                        tainted,carry=watch['saved'].pop(address)
                        assert m[address]&1==carry,('Saved carry byte was not overwritten',point,address)
                        watch['tainted']=tainted
                        state['carry_transports'][(tag,pc,op,tainted)]+=1
                    elif reads or writes:
                        assert not(reads and watch['tainted']),('Typed C semantically read before overwrite',point,op)
                        if writes:watch['tainted']=False
                    if not watch['tainted']and not any(value[0]for value in watch['saved'].values()):
                        key=(tag,pc,op,reads,writes);state['first_C_uses'][key]+=1
                        state['Cwatch']=None
                    else:assert watch['steps']<1000
                return super().step()
        with patch.object(S.T,'ROM',Input),patch.object(S.Current,'CPU',CPU):
            Component.compose=staticmethod(parent_compose if side=='parent'else compose)
            memory,result=Q.source(Component,name,variant)
        assert state['callback']is None and state['Cwatch']is None
        if variant:assert state['pumps']==state['tail_hits']==0
        elif side=='child':assert state['pumps']==state['tail_hits']>300
        groups=Counter((tuple(r['entry_state']),r['pump'],r['tail'],r['return'][3]&1,tuple(r['ASL']),tuple(r['BCC']))for r in state['callbacks'])
        summaries.append(dict(side=side,result=result,normal_screen_update_calls=len(state['callbacks']),
            pumps=state['pumps'],typed_tail_returns=state['tail_hits'],minimum_SP=state['minimum_SP'],
            tail_entry_minimum_SP=state['tail_minimum_SP'],first_C_uses=[dict(point=list(k[:2]),operation=k[2],reads=k[3],writes=k[4],count=v)for k,v in state['first_C_uses'].items()],
            actual_PHP_PLP_transport=[dict(point=list(k[:2]),operation=k[2],private_C_live=k[3],count=v)for k,v in state['carry_transports'].items()],
            groups=[dict(entry_state=k[0],pump=k[1],tail=k[2],exit_C=k[3],ASL_C=k[4],BCC_C=k[5],count=v)for k,v in groups.items()]))
        memories.append((memory,result,state['callbacks']))
    a,b=memories
    assert len(a[2])==len(b[2])
    changed=0
    for left,right in zip(a[2],b[2]):
        assert left['entry_state']==right['entry_state']and left['pump']==right['pump']and left['exit_state']==right['exit_state']
        assert left['ASL']==right['ASL']and left['BCC']==right['BCC'],'Original palette admission flags are literal'
        x,y=left['return'],right['return']
        if right['tail']:
            assert x[:3]==y[:3]and x[4:]==y[4:] and x[3]|1==y[3]
            changed+=x[3]!=y[3]
        else:assert x==y,('Foreign/common callback raw ABI',left,right)
    # The constructor-level public returns have already passed through the
    # unchanged first carry overwrite, and must match with no status masking.
    qa=dict(result=a[1]['result']);qb=dict(result=b[1]['result'])
    equality=Q.compare_sync((a[0],qa),(b[0],qb),info,info)
    assert a[0].joint_io_writes==b[0].joint_io_writes
    return dict(passed=True,name=name,variant=variant,rows=summaries,
        callback_C_only_changes=changed,comparison=equality,ordered_IO_exact=True,
        palette_ASL_BCC_admission_exact=True,DMA_controller_unchanged=True,
        fresh_tail_instruction_cuts=list(state['cuts'].values()),
        fresh_tail_instruction_cut_maps_exact=all(row['passed']for row in state['cuts'].values())if state['cuts']else None,
        timing='Only the typed return adds14 modeled CPU cycles: JSR6 + SEC2 + RTS6. No scheduling consumer, DMA change or faster wall time is claimed.')


def run(output,stage):
    raw,installed=Pin.read();path=output/'receipt.json';initial=json.loads(path.read_bytes())
    frozen={k:H(J(v))for k,v in initial.items()if k!=KEY}
    assert H(J(initial['SMC16_source_qualification']))==CANONICAL
    source_proof=initial['C116_shared_pointer_source_qualification_1221']
    assert source_proof['source_qualified']and source_proof['candidate_SHA256']==PARENT
    q=initial.get(KEY,dict(source_only=True,source_qualified=False,native_qualified=False,installable=False,
        installed=False,ROM_files=0,Mesen=False,DMA_changed=False,controller_changed=False,stages={}))
    if q.get('failure'):
        q.setdefault('history',[]).append(dict(source_SHA256=q.get('source_SHA256'),failure=q.pop('failure'),
            traceback=q.pop('traceback',None),scope='Superseded observer attempt, no qualification pass'))
    q.update(source_SHA256=H(Path(__file__).read_bytes()),installed_input_SHA256=installed,
        normalized_source_SHA256=H(raw),preserved_C16_canonical_SHA256=CANONICAL,
        funding_proof_canonical_SHA256=H(J(source_proof)),frozen_other_key_count=len(frozen))
    def save():
        current=json.loads(path.read_bytes())
        assert {k:H(J(v))for k,v in current.items()if k!=KEY}==frozen,'Unrelated aggregate keys must remain literal'
        current[KEY]=q;temporary=path.with_suffix('.tmp')
        temporary.write_text(json.dumps(current,separators=(',',':'))+'\n');temporary.replace(path)
    try:
        parent,child,before,after,journal=programs(raw)
        assert inverse(child,raw)==parent
        q.update(parent_SHA256=H(parent),candidate_SHA256=H(child),exact_inverse_to_funding_parent=True,
            layout=dict(body_before=297,body_after=307,new_typed_tail=10,remaining_body_padding=0,
                bridge_before=42,bridge_after=52,guard=255,fixed_header=[0xce5b,0xce6e],
                final_two_EA_literal=True,all_outside_existing_C116_328_literal=True,source=after['source'],journal=journal))
        if stage=='layout':q['stages']['layout']=closure(parent,before,after)
        elif stage=='foreign':q['stages']['foreign']=P.positive(parent,child,before,after)
        else:q['stages'][stage]=constructors(raw,parent,child,after,stage)
        q.setdefault('stage_bindings',{})[stage]=dict(source_SHA256=q['source_SHA256'],candidate_SHA256=H(child))
        q['passed']=all(r.get('passed')for r in q['stages'].values())
        q['remaining']='Private typed C result only. Fresh instruction-cut ISR proof, all actual public callers, native physical DMA/DMC/controller scheduling and any consumer grant remain. No faster-walltime or installation claim.'
        save()
    except BaseException as error:
        q.update(passed=False,failure=repr(error)[:3000],traceback=traceback.format_exc()[-6000:]);save();raise
    assert Pin.read()[0]==raw
    print('JAY_TYPED_POSTWRAPPER',stage,q['candidate_SHA256'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--stage',required=True,choices=('layout','foreign','pending-jay','pending-steve','skip-jay','skip-steve','remaining'))
    args=parser.parse_args()
    if args.stage=='remaining':
        for stage in('pending-steve','skip-jay','skip-steve','foreign'):run(args.output,stage)
    else:run(args.output,args.stage)
