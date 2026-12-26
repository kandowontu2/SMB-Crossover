"""Exact3172 adapter around frozen1c140 periodic observer; source only.

The frozen snapshot, interrupt protection, source sequence and full public
comparison stay unchanged. Fresh layout/public32/reader hashes gate execution.
"""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from hashlib import sha256
import argparse,inspect,json,time,traceback
import observe_music_c108_cadence_1225 as O
import study_music_c108_pair_speed_layout_1225 as S
import qualify_music_c108_nonadmitted_1225 as Store

H=O.H
OBSERVER='1c14003507fcf0163f3b3e09d2cedd63c08810f098eebb40632520f7d8ff7c16'
CHILD='3172d1925fa36f9b1dc5e19d8251914f01daafbc7a4ddd1c015a7c42dc6836b7'
SOURCE='cdbbad30c0dd133c507d14a669d5c0f07228e6651b558c21b9756575f95a972f'
LAYOUT_KEY='Music_C108_paired_speed_layout_1225'
LAYOUT='c144701ed8e6ea0fb7cbd36eafc245ad19d1a69f2032021f2eff4b47bd6376b0'
FALLBACK_KEY='Music_C108_paired_speed_public32_1225'
FALLBACK='6c49b3b02fc8c4e72968985e937bc86098317891e3ec5d67aad4e9db6b4eca26'
READER_KEY='Music_C108_paired_speed_reader_exclusion_1225'
READER='66333e63430482f1ac6298c981a4535b186a783859f7d11f164e46c62aba8558'
PREFIX='Music_C108_paired_speed_periodic_'


def reviewed(args):
    assert args.root_reviewed_sha==CHILD,'Exact root-reviewed candidate required before any execution'
    assert H(Path(O.__file__).read_bytes())==OBSERVER and H(Path(S.__file__).read_bytes())==SOURCE
    receipt=json.loads((args.output/'receipt.json').read_bytes())
    for key,digest in((LAYOUT_KEY,LAYOUT),(FALLBACK_KEY,FALLBACK),(READER_KEY,READER)):
        assert H(O.COMPACT(receipt[key]))==digest,(key,'Fresh prerequisite hash differs')
    assert receipt[FALLBACK_KEY]['passed']and receipt[FALLBACK_KEY]['cases']==32
    assert receipt[READER_KEY]['passed']and receipt[READER_KEY]['layout_candidate_SHA256']==CHILD
    assert receipt[LAYOUT_KEY]['candidate_SHA256']==CHILD
    assert receipt[FALLBACK_KEY]['candidate_SHA256']==CHILD
    assert receipt[FALLBACK_KEY]['frozen_candidate_source_SHA256']==SOURCE
    facade=SimpleNamespace(A=S.B.A,program=S.program,local_records=S.B.local_records,apply=S.B.apply)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==facade.A.PIN
    p=facade.program();records,grant=facade.local_records(raw,p);image=facade.apply(raw,records)
    assert H(image)==CHILD and facade.apply(image,records,True)==raw and grant['maximum_bytes']==206
    return raw,image,p,facade,dict(candidate_SHA256=CHILD,module_SHA256=SOURCE,frozen_observer_SHA256=OBSERVER,
        layout_key=LAYOUT_KEY,layout_SHA256=LAYOUT,fallback_key=FALLBACK_KEY,fallback_SHA256=FALLBACK,
        reader_key=READER_KEY,reader_SHA256=READER,serializer='Compact insertion-order JSON subtree',
        adapter_only='ModuleAPI facade and reviewed exact candidate/prerequisite constants; no frozen observer/protection/comparison changes.')


def run(args):
    begun=time.monotonic();raw,image,p,facade,binding=reviewed(args);path=args.output/'receipt.json';key=PREFIX+args.stage
    initial=json.loads(path.read_bytes());prior=initial.get(key,{})
    history=list(prior.get('histories',[]))
    if prior.get('first_counterexample')or prior.get('observer_or_unbound_timing_failure'):
        history.append({k:prior[k]for k in('source_SHA256','first_counterexample','observer_or_unbound_timing_failure','traceback')if k in prior})
    target,name=(10,'JAY MCCRAY')if args.stage=='start10'else(11,'STEVE HERMANN')
    Frozen=O.importlib.import_module('qualify_music_shared_fetch_context_1221');native=Frozen.Frames.Q.ISR.Prior.CPU
    models=set();dynamic=[]
    for cls in native.__mro__:
        if cls is object:continue
        try:model=Path(inspect.getfile(cls)).resolve()
        except TypeError:dynamic.append(cls.__module__+'.'+cls.__name__);continue
        if model.is_file():models.add(str(model))
        else:dynamic.append(cls.__module__+'.'+cls.__name__)
    models.add(str(O.ROOT/'tools/audit/arthur_cache_host_controls_v1.py'))
    model_hashes={name:H(Path(name).read_bytes())for name in sorted(models)}
    q=dict(binding,source_only=True,passed=False,source_qualified=False,native_qualified=False,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),stage=args.stage,target=target,histories=history,
        CPU_and_peripheral_model_files_before=model_hashes,dynamic_model_classes=dynamic,
        timing_model=dict(frame_dots=O.FRAME_DOTS,vblank_dots=O.VBLANK_DOTS,alignment='instruction boundary',DMA='Fixed514 upper envelope',
            DMC='Stop if enabled',IRQ='No assumed rendering-enabled raster model'),
        unchanged_checks=dict(PROTECTED=list(O.PROTECTED),STREAM_CONTEXT=list(O.STREAM_CONTEXT),snapshot_function_SHA256=H(inspect.getsource(O.snapshot).encode()),
            public_return_function_SHA256=H(inspect.getsource(O.public_return).encode()),actual_start_function_SHA256=H(inspect.getsource(O.actual_start).encode())))
    def save():
        with patch.object(Store,'KEY',key):Store.save(path,q)
    try:
        # The old observer's review/run front end is deliberately not called:
        # this adapter owns fresh3172 bindings and the new output namespace.
        with patch.multiple(O,CANDIDATE=CHILD,CANDIDATE_MODULE=S.__name__,FALLBACK_SHA=FALLBACK,CLOSURE_SHA=READER):
            control=facade.A.compose(raw,p['parent'])
            baseline=O.actual_start(control,p['parent']['after'],name,target,periodic=False)
            q.update(blocking_control_entry=baseline.cadence_call,blocking_control_final=baseline.cadence_final,
                blocking_control_public_final=baseline.cadence_public_final,blocking_control_public_validation=baseline.cadence_public_validation,
                blocking_control_source_reads=len(baseline.cadence_source_trace),blocking_control_source_SHA256=H(O.J(baseline.cadence_source_trace)))
            save();print('SPEED_PERIODIC_CONTROL_READY',target,len(baseline.cadence_source_trace),flush=True)
            m=O.actual_start(image,p['obj'],name,target,reference=baseline.cadence_source_trace)
            if len(m.cadence_source_trace)!=len(baseline.cadence_source_trace):
                raise O.FirstCounterexample('compressed_source_read_count',dict(parent=len(baseline.cadence_source_trace),child=len(m.cadence_source_trace)))
            q.update(normal_NMIs=m.cadence_effects,entry=m.cadence_call,final=m.cadence_final,phase_events=m.cadence.events,
                compressed_source_read_count=len(m.cadence_source_trace),compressed_source_sequence_SHA256=H(O.J(m.cadence_source_trace)),
                candidate_public_final=m.cadence_public_final,candidate_public_validation=m.cadence_public_validation,
                candidate_Load_ingresses=m.cadence_load_ingresses)
            differences=[field for field in baseline.cadence_public_final if baseline.cadence_public_final[field]!=m.cadence_public_final[field]]
            if differences:
                raise O.FirstCounterexample('complete_Load_public_final_difference',dict(fields=differences,
                    parent={field:baseline.cadence_public_final[field]for field in differences},child={field:m.cadence_public_final[field]for field in differences}))
            q.update(passed=True,public_final_comparison_passed=True,normal_NMI_count=len(m.cadence_effects),
                remaining='First single-phase source periodic Start only. Full following Main/caller, phase sweep, faults/retirement and native tests remain; no native execution or installation authorized here.')
    except O.FirstCounterexample as error:
        q['first_counterexample']=dict(kind=error.kind,detail=error.detail);raise
    except BaseException as error:
        q.update(observer_or_unbound_timing_failure=repr(error),traceback=traceback.format_exc()[-10000:]);raise
    finally:
        q['CPU_and_peripheral_model_files_after']={name:H(Path(name).read_bytes())for name in sorted(models)}
        assert q['CPU_and_peripheral_model_files_after']==model_hashes
        assert H(Path(O.__file__).read_bytes())==OBSERVER and H(Path(S.__file__).read_bytes())==SOURCE
        q['seconds']=round(time.monotonic()-begun,3);save()
    assert H(Path(__file__).read_bytes())==q['source_SHA256']
    print('SPEED_PERIODIC_PASSED',args.stage,q['normal_NMI_count'],q['compressed_source_read_count'],q['seconds'],flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--stage',choices=('start10','start11'),required=True)
    ap.add_argument('--root-reviewed-sha',required=True);run(ap.parse_args())
