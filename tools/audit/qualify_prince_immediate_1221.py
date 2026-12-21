"""Scoped operand/fault/ISR gates in one existing source aggregate."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from collections import Counter
import argparse,inspect,json,traceback
import study_prince_flag_immediate_1221 as C
import check_prince_match_stack_faults_1221 as F
import check_prince_match_stack_isr_1221 as ISR
import check_prince_y_cursor_mount_1221 as Mount

ROOT=Path(__file__).resolve().parents[2]
Q=C.Parent.Q


def adapt(module,changes):
    text=inspect.getsource(module.run)
    for old,new in changes:
        assert text.count(old)==1,old
        text=text.replace(old,new)
    scope=dict(vars(module));exec(compile(text,__file__+'::'+module.__name__,'exec'),scope)
    return scope['run']


def fields(raw,image):
    p=C.program();labels=p['labels'];count=labels['TokenCount']+1;flags=labels['FlagBits']+1
    code=p['main'];stores=[];pc=0xc000
    from py65.disassembler import Disassembler
    from py65.devices.mpu6502 import MPU
    memory=[0]*65536;memory[pc:pc+len(code)]=code;d=Disassembler(MPU(memory=memory))
    while pc<0xc000+168:
        length,_=d.instruction_at(pc)
        if memory[pc]==0x8d and memory[pc+1]+256*memory[pc+2]==flags:stores.append(pc)
        pc+=length
    assert len(stores)==3 and pc==0xc000+168
    events=Counter();taint=False;count_ready=False;flags_ready=False
    streams=[];main_states={};count_values=set();flag_values=set()
    writers={0xa9,0xa5,0xb5,0xad,0xbd,0xb9,0xa1,0xb1,0x8a,0x98,0x68}
    readers={0x85,0x95,0x8d,0x9d,0x99,0x81,0x91,0xaa,0xa8,0x48,
        0x69,0x65,0x75,0x6d,0x7d,0x79,0x61,0x71,0xe9,0xe5,0xf5,0xed,0xfd,0xf9,0xe1,0xf1,
        0x29,0x25,0x35,0x2d,0x3d,0x39,0x21,0x31,0x09,0x05,0x15,0x0d,0x1d,0x19,0x01,0x11,
        0x49,0x45,0x55,0x4d,0x5d,0x59,0x41,0x51,0xc9,0xc5,0xd5,0xcd,0xdd,0xd9,0xc1,0xd1,0x0a,0x2a,0x4a,0x6a}
    class CPU(Q.TimedCPU):
        def step(self):
            nonlocal taint,count_ready,flags_ready
            m=self.memory;mon=Q.Cold.monitor;pc=self.pc
            active=mon and mon.active and mon.active['index']!=2 and m.rawtags[2]==2
            if active:
                op=m[pc];target=m[pc+1]+256*m[pc+2]if op in(0x8e,0x8d,0xce)else None
                if target==count and op==0x8e:
                    assert not taint and self.x==0
                    count_ready=flags_ready=False;events['typed_entries']+=1
                    streams.append(mon.active['index'])
                if 0xc000<=pc<0xc0a9:
                    state=(mon.active['index'],m[count],m[flags],self.p&0xc3,self.y==0,self.y==255)
                    main_states.setdefault(pc,set()).add(state)
                    count_values.add(m[count]);flag_values.add(m[flags])
                if taint:
                    assert op not in readers,('Dispatch A consumed before overwrite',hex(pc),hex(op))
                    if op in writers:taint=False;events['dispatch_A_overwrites']+=1
                if target==count:
                    if op==0x8e:assert self.x==0;count_ready=True;events['count_initializers']+=1
                    elif op==0x8d:assert self.a==4 and count_ready;events['group_reloads']+=1
                    elif op==0xce:assert count_ready and 1<=m[count]<=4;events['count_decrements']+=1
                if pc==labels['TokenCount']:assert count_ready and 0<=m[count]<=4;events['immediate_counter_reads']+=1
                if pc==labels['FlagBits']:assert flags_ready;events['immediate_flag_reads']+=1
                if pc in stores:
                    if pc==stores[0]:assert count_ready and m[count]==0;flags_ready=True;events['flag_initializers']+=1
                    else:assert flags_ready;events['paired_flag_commits']+=1
                if pc==labels['Done']:assert self.a==0 and not taint;events['A0_Done_entries']+=1
            result=super().step()
            if active and pc in stores[1:]:taint=True
            return result
    with patch.object(Q.Base,'CPU',CPU),patch.object(Q.Base,'Transport',C.Parent.Parent.Parent.Parent.I.Transport),\
        patch.object(Q.Base.Change,'inspect',C.inspect),\
        patch.object(Q.Cold.C,'compatibility',C.Parent.Parent.Parent.Codec.Build.compatibility):
        model,row=Q.Base.cold(image)
    diagnostics=dict(counts=dict(events),streams=streams,taint=taint,count_ready=count_ready,flags_ready=flags_ready)
    assert not taint and events['typed_entries']==events['count_initializers']==events['A0_Done_entries']==3,diagnostics
    assert streams==[0,3,1],diagnostics
    assert events['paired_flag_commits']==events['dispatch_A_overwrites']==events['immediate_counter_reads']==events['immediate_flag_reads']==6156,diagnostics
    return dict(passed=True,counts=dict(events),all_counter_and_flag_reads_after_actual_initialization=True,
        all_changed_dispatch_A_values_overwritten_before_any_read=True,Done_A0_proved_at_all_three_entries=True,
        typed_entry_initializer='Actual STX TokenCount+1 after dictionary X wraps to0; base monitor is active before this reached store.',
        typed_entry_streams=streams,main_states_per_head={str(pc):len(values)for pc,values in main_states.items()},
        full_count_values=sorted(count_values),full_flag_values=sorted(flag_values),
        main_used=168,main_owner=169,source_cold=row)


def warm(models,raw,image):
    assert len(models)==2
    rows=[];cpus=[]
    with Mount.T.context(),patch.object(Mount.N,'NesMPU',Mount.CPU),\
        patch.object(Mount.T.Q.P.O.UI.F,'NesMPU',Mount.CPU):
        for model in models:
            Mount.F.watch(model);cpu,row=Mount.F.Old.call(model,0xae00)
            assert cpu.p&1 and model.cursor_entries==0 and row['PPU_reads']==0
            cpus.append(cpu);rows.append(row)
    assert all(getattr(cpus[0],key)==getattr(cpus[1],key)for key in('a','x','y','p','sp'))
    Q.Base.compare(*models,C.inspect(raw),C.inspect(image))
    return dict(passed=True,rows=rows,zero_PPU_reads_and_decoder_entries=True,
        raw_public_AXYP_SP_and_complete_initialized_state_exact=True)


def run(a):
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    assert outer['passed']and outer['source_SHA256']==C.H(Path(C.__file__).read_bytes())
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();image=C.compose(raw)
    assert C.H(raw)==outer['parent_SHA256']and C.H(image)==outer['candidate_SHA256']
    proofs=outer.setdefault('qualification',{});stage=a.stage
    proxy=SimpleNamespace(P=C.Parent.Parent.P,Parent=C.Parent.Parent.Parent,program=C.program,
        inspect=C.inspect,compose=C.compose,H=C.H,__file__=C.__file__)
    bound=(ROOT/'build/prince-match-cursor-1221/receipt.json').read_bytes()
    targets=json.loads(bound)['stack_revision']['whole']['child']['proof']['match_fault_targets']
    proof_key=('matched_output_faults'if stage=='fault-matched'else'ordinary_output_faults'if stage=='fault-ordinary'
               else'mount_and_validator'if stage=='mount'else'ISR_'+stage.removeprefix('isr-'))
    seed={'stack_revision':{'whole':{'child':{'proof':{'match_fault_targets':targets}}}}}
    def save():
        outer['qualification_wrapper_SHA256']=C.H(Path(__file__).read_bytes())
        temporary=path.with_name('receipt.json.tmp')
        temporary.write_text(json.dumps(outer,indent=2)+'\n');temporary.replace(path)
    class Receipt:
        def read_text(self):return json.dumps(seed)
        def write_text(self,value):
            parsed=json.loads(value);group=parsed.get('stack_revision',parsed)
            proofs[stage]=group[proof_key]if proof_key in group else parsed[proof_key];save()
    class Output:
        def __truediv__(self,name):assert name=='receipt.json';return Receipt()
    try:
        if stage=='fields':proofs[stage]=fields(raw,image);save()
        else:
            if stage.startswith('fault-')or stage.startswith('isr-'):
                module=F if stage.startswith('fault-')else ISR
                changes=[('raw,installed=Input.read();parent=C.Parent.compose(raw);image=C.compose(parent)',
                    'parent=CURRENT_RAW;installed=H(parent);image=C.compose(parent)')]
                if module is ISR:
                    changes.extend([
                        ('if mon and mon.active and m.rawtags[2]==2:',
                         "if mon and m.rawtags[2]==2 and(mon.active or self.pc==0xc000 and len(mon.completed)<4):"),
                        ("phase=mon.active['index'];pc=self.pc",
                         "phase=mon.active['index']if mon.active else C.P.ORDER[len(mon.completed)];pc=self.pc"),
                    ])
                    changes.append(("if pc==labels['Match']or labels['Long']<=pc<0xc0a9:",
                        "if 0xc000<=pc<0xc0a9:\n                        role='immediate_main';state=(self.sp,self.p&0xc3,m[labels['TokenCount']+1],m[labels['FlagBits']+1],m[labels['EndLow']+1],m[labels['EndHigh']+1],self.y==0,self.y==255)\n                    if role is None and(pc==labels['Match']or labels['Long']<=pc<0xc0a9):"))
                worker=adapt(module,changes)
            else:
                module=Mount
                worker=adapt(module,[('raw,installed=Input.read();image=C.compose(raw);old,new=C.inspect(raw),C.inspect(image)',
                    'raw=CURRENT_RAW;installed=H(raw);image=C.compose(raw);old,new=C.inspect(raw),C.inspect(image)')])
            worker.__globals__.update(C=proxy,CURRENT_RAW=raw)
            args=SimpleNamespace(output=Output(),kind=stage.removeprefix('fault-'),fault=stage.removeprefix('isr-'))
            models=[];fresh=Mount.N.fresh
            def keep(*args,**kwargs):
                model=fresh(*args,**kwargs);models.append(model);return model
            with patch.object(F,'C',proxy),patch.object(F.F,'C',proxy),patch.object(Mount,'C',proxy):
                if stage=='mount':
                    with patch.object(Mount.N,'fresh',keep):worker(args)
                    proofs['warm']=warm(models,raw,image)
                    proofs['warm']['wrapper_SHA256']=C.H(Path(__file__).read_bytes())
                else:worker(args)
        assert proofs[stage]['passed']
        if stage.startswith('isr-'):
            main=[row for row in proofs[stage]['cuts']if row['role']=='immediate_main']
            heads=Counter(row['PC']for row in main)
            coverage=dict(main_cuts=len(main),main_heads=sorted(heads),
                full_count_values=sorted({row['state'][2]for row in main}),
                full_flag_values=sorted({row['state'][3]for row in main}),
                all_live_EndLow_EndHigh_operand_values_in_state=True)
            if stage=='isr-none':
                expected=proofs['fields']['main_states_per_head']
                missing={pc:(needed,heads[int(pc)])for pc,needed in expected.items()if heads[int(pc)]<needed}
                assert not missing,('Full main operand-state coverage',missing)
                assert {row['stream']for row in main if row['PC']==0xc000}=={0,3,1}
                assert coverage['full_count_values']==proofs['fields']['full_count_values']
                assert coverage['full_flag_values']==proofs['fields']['full_flag_values']
                coverage['all_diagnostic_full_main_states_covered']=True
                coverage['all_three_actual_C000_entries_covered']=True
            proofs[stage]['operand_state_coverage']=coverage
        proofs[stage]['wrapper_SHA256']=C.H(Path(__file__).read_bytes())
        proofs[stage]['target_specs_source_SHA256']=C.H(bound)
        outer.setdefault('qualification_errors',{}).pop(stage,None)
        save();print('PRINCE_IMMEDIATE_GATE',stage,'passed',flush=True)
    except BaseException as error:
        outer.setdefault('qualification_errors',{})[stage]=dict(error=repr(error),traceback=traceback.format_exc());save();raise
    finally:assert (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--stage',required=True,choices=('fields','fault-matched','fault-ordinary','mount','isr-none','isr-matched','isr-ordinary'));run(p.parse_args())
