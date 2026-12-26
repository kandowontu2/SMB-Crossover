"""Actual3172 pending-Main input changes; external peripheral only."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import argparse,inspect,json,time,traceback
import qualify_music_c108_caller_continuation_1225 as B
import observe_music_c108_pair_speed_periodic_1225 as Gate
import qualify_music_c108_nonadmitted_1225 as Store

O=Gate.O;H,J=O.H,O.J;KEY='Music_3172_within_Load_input_1225'
BASE='0d3c5e3d5c16ba658a23b71e260c2bb6f1caf42ec2275e0f98e025bb40a331f2'
ORIGINAL_TYPES=O.observer_types;ORIGINAL_INTERRUPT=O.check_interrupt
SCHEDULES=dict(hold={},release_Start={1:0},brief_Right_B_then_release={1:0x41,3:0})


def recording_types(prior,obj,CT,target,reference=None,periodic=True):
    Bus0,CPU0=ORIGINAL_TYPES(prior,obj,CT,target,reference,periodic)
    class Bus(Bus0):
        def __init__(self,*a,**kw):self.input_raw_native={};self.input_events=[];super().__init__(*a,**kw)
    class CPU(CPU0):
        def raw(self,label):
            m=self.memory
            data=CT.peek(m,0,0x17b)+CT.peek(m,0x101+self.sp,0x8000)
            m.input_raw_native[label]=dict(data=data,SP=self.sp,regs=list(CT.regs(self)))
        def step(self):
            m=self.memory
            if not isinstance(m,Bus):return super().step()
            try:result=super().step()
            except O.LoadReturned:self.raw('Load');raise
            if getattr(m,'continuation_stage',None)and(self.pc,self.sp)==(CT.W.address(m.bundle,'IdleLoop')+12,252):
                self.raw(m.continuation_stage)
            return result
    return Bus,CPU


def actual(image,obj,name,target,label,reference=None):
    applied=[];schedule=SCHEDULES[label]
    def interrupt(cpu,z,CT,base_step):
        m=cpu.memory;index=len(m.cadence_effects)
        assert m.cadence.active and m.cadence.pending
        before_pad=m.controller_pad
        if index in schedule:
            # External controller producer only, before this genuine pending
            # hardware edge is serviced; no game byte, stack or clock write.
            m.controller_pad=schedule[index];applied.append(index)
        pad=m.controller_pad;edges=list(m.cadence.pending)
        ORIGINAL_INTERRUPT(cpu,z,CT,base_step)
        assert m.controller_pad==pad
        effect=m.cadence_effects[-1];ports=effect['physical_port_reads']
        assert len(ports)==16
        bits={p:[r['value']for r in ports if r['port']==p]for p in(0x4016,0x4017)}
        assert bits[0x4016]==[(pad>>(7-i))&1 for i in range(8)]and bits[0x4017]==[0]*8
        old,new=effect['native_joypad_before'],effect['native_joypad_after']
        assert new['SavedJoypad1Bits']==pad and new['SavedJoypad2Bits']==0
        assert {k:v for k,v in new.items()if k not in('SavedJoypad1Bits','SavedJoypad2Bits')}=={k:v for k,v in old.items()if k not in('SavedJoypad1Bits','SavedJoypad2Bits')}
        assert not effect['native_clock_differences']
        m.input_events.append(dict(NMI_index=index,edges=edges,external_before=before_pad,external_after=pad,
            all16_serial_reads=ports,actual_native_before=old,actual_native_after=new,
            native_joypad_writer_instructions=effect['actual_joypad_writer_instructions'],
            actual_clock_writer_instructions=effect['actual_clock_writer_instructions']))
    with patch.object(O,'observer_types',recording_types),patch.object(O,'check_interrupt',interrupt):
        m=B.actual(image,obj,name,target,reference=reference,periodic=True)
    assert set(applied)==set(schedule) and len(m.input_events)==len(m.cadence_effects)
    return m


def expected_state(base,raw,label,final_pad):
    """Exact expected native producer result, never written to game memory."""
    expected=dict(base)
    expected['native_joypad']=dict(base['native_joypad'],SavedJoypad1Bits=final_pad,SavedJoypad2Bits=0)
    if 'physical_controller_pad'in expected:expected['physical_controller_pad']=final_pad
    data=bytearray(raw);data[0xdc]=final_pad;data[0xdd]=0
    expected['native_SHA256']=H(data)
    return expected,bytes(data)


def compare(base,m):
    pairs=[('Load',base.continuation_load_record['public'],m.continuation_load_record['public'])]
    pairs.extend((x['stage'],x['public'],y['public'])for x,y in zip(base.continuation_checkpoints,m.continuation_checkpoints))
    details=[]
    for label,left,right in pairs:
        pad=0 # Both prescribed changes finish released before Load returns.
        original=base.input_raw_native[label];actual=m.input_raw_native[label]
        assert original['SP']==actual['SP']and original['regs']==actual['regs']
        expected,raw=expected_state(left,original['data'],label,pad)
        fields=[k for k in expected if expected[k]!=right[k]]
        byte_diffs=[(i,a,b)for i,(a,b)in enumerate(zip(raw,actual['data']))if a!=b]
        if fields or byte_diffs:
            raise O.FirstCounterexample('within_Load_input_public_continuation_difference',dict(stage=label,fields=fields,
                expected={k:expected[k]for k in fields},actual={k:right[k]for k in fields},native_byte_differences=byte_diffs[:32]))
        details.append(dict(stage=label,raw_native_exact=True,public_all_fields_exact=True,
            changed_expected_native_addresses=['00DC=external sampled pad0'],same_regs=actual['regs'],
            FrameCounter=right['FrameCounter'],ScreenTimer=right['ScreenTimer'],native_joypad=right['native_joypad']))
    B.compare(dict(IO=base.continuation_IO,reads=base.continuation_reads),dict(IO=m.continuation_IO,reads=m.continuation_reads),'ordered_postLoad_IO_and_release_reads')
    assert [r['edges']for r in base.cadence_effects]==[r['edges']for r in m.cadence_effects]
    assert len(base.cadence_source_trace)==len(m.cadence_source_trace)
    return details


def run(a):
    start=time.monotonic();assert H(Path(B.__file__).read_bytes())==BASE
    proof_args=SimpleNamespace(output=O.ROOT/'build/music-page-wait-1215',root_reviewed_sha=Gate.CHILD)
    raw,image,p,facade,binding=Gate.reviewed(proof_args)
    target,name=(10,'JAY MCCRAY')if a.stage=='start10'else(11,'STEVE HERMANN')
    path=a.output/'receipt.json';key=KEY+'_'+a.stage;initial=json.loads(path.read_bytes());assert key not in initial
    models=set()
    Frozen=O.importlib.import_module('qualify_music_shared_fetch_context_1221')
    for cls in Frozen.Frames.Q.ISR.Prior.CPU.__mro__:
        if cls is object:continue
        try:f=Path(inspect.getfile(cls)).resolve()
        except TypeError:continue
        if f.is_file():models.add(str(f))
    models.add(str(O.ROOT/'tools/audit/arthur_cache_host_controls_v1.py'));before={f:H(Path(f).read_bytes())for f in sorted(models)}
    q=dict(binding,source_only=True,passed=False,source_qualified=False,native_qualified=False,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),frozen_continuation_SHA256=BASE,stage=a.stage,models_before=before,cases=[],
        controller_contract='Only controller_pad external peripheral changes at actual Phase pending-edge before nativeNMI. Stableall16reads. NativeFF:E000 strobes/ROL produceDC/DD; SavedJoypadBits aliasesDC. No nativeRAM/header/clock/stack/code repair.',
        expected_contract='Held3172 control is independent. Everypublic field and everylive nativebyte compared; only DC expectedvalue is explicitly computed from externalpad, not masked. MenuMain caches/derivedbuttons andclock outputs remainstrict. PostLoad originalCPU andpad0release stayfrozen0d3semantic scope.',
        timing_model='Unchanged89342dots fixed514DMA/instruction-boundary SourcePhase; no new timing model or nativeclaim.')
    def save():
        with patch.object(Store,'KEY',key):Store.save(path,q)
    try:
        base=actual(image,p['obj'],name,target,'hold');q['held_reference']=B.summary(base);save()
        print('INPUT_HELD_REFERENCE_READY',a.stage,len(base.cadence_effects),flush=True)
        for label in('release_Start','brief_Right_B_then_release'):
            m=actual(image,p['obj'],name,target,label,reference=base.cadence_source_trace)
            evidence=compare(base,m)
            q['cases'].append(dict(label=label,schedule=SCHEDULES[label],passed=True,NMI_events=m.input_events,
                exact_continuation=evidence,summary=B.summary(m),minimum_SP=min(r['minimum_SP']for r in m.cadence_effects)))
            save();print('WITHIN_LOAD_INPUT_PASS',a.stage,label,flush=True)
        q['passed']=True
    except BaseException as e:
        q.update(failure=repr(e),traceback=traceback.format_exc()[-9000:])
        if isinstance(e,O.FirstCounterexample):q['first_counterexample']=dict(kind=e.kind,detail=e.detail)
        raise
    finally:
        q['models_after']={f:H(Path(f).read_bytes())for f in sorted(models)};assert q['models_after']==before
        assert H(Path(B.__file__).read_bytes())==BASE
        q['seconds']=round(time.monotonic()-start,3);save()
    print('WITHIN_LOAD_INPUT_COMPLETE',a.stage,q['seconds'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);a.add_argument('--stage',required=True,choices=('start10','start11'));run(a.parse_args())
