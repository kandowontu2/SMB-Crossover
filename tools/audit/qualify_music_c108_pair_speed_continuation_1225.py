"""Exact3172 adapter of corrected0d3 original-Main continuation observer.

The only PC relation remains the emitted JSR's own Confirm label. Full Main
and next pad0 release retain the frozen raw state and ordered I/O comparison.
"""
from pathlib import Path
from unittest.mock import patch
import argparse,inspect,json
import qualify_music_c108_caller_continuation_1225 as B
import observe_music_c108_pair_speed_periodic_1225 as Gate
import qualify_music_c108_nonadmitted_1225 as Store

H=Gate.H
BASE='0d3c5e3d5c16ba658a23b71e260c2bb6f1caf42ec2275e0f98e025bb40a331f2'
KEY='Music_C108_paired_speed_caller_continuation_1225'
PERIODIC={'start10':'b1ec7e5e3d371bc0624cb78aac3bbfa60f9e1912acaaaad1b47ebb0db98bbee6',
    'start11':'49c7c90c244961421608b1a58b33bc69715899f985f51509d1c7ea9babec17c1'}


def reviewed(args):
    raw,image,p,facade,binding=Gate.reviewed(args)
    initial=json.loads((args.output/'receipt.json').read_bytes())
    for stage,digest in PERIODIC.items():
        key=Gate.PREFIX+stage
        assert H(Gate.O.COMPACT(initial[key]))==digest and initial[key]['passed']
    binding.update(frozen_continuation_observer_source_SHA256=BASE,
        periodic_prerequisites={Gate.PREFIX+s:h for s,h in PERIODIC.items()},
        unchanged_continuation_functions={n:H(inspect.getsource(getattr(B,n)).encode())for n in
            ('old_public','state','types','actual','summary','compare','return_relation','compare_load')},
        no_new_projection='Only source-bound own_GameLoad_JSR_Confirm at Load-return PC; no completed Main PC projection or new native/clock/I/O/peripheral mask.')
    return raw,image,p,binding


def run(args):
    assert H(Path(B.__file__).read_bytes())==BASE
    scope=dict(vars(B));scope.update(__file__=__file__,KEY=KEY,Gate=Gate,Store=Store,reviewed=reviewed)
    source=inspect.getsource(B.run)
    replacements=[('raw,image,p,binding=O.reviewed_inputs(args)','raw,image,p,binding=reviewed(args)'),
        ("positive_keys=[O.PUBLIC_KEY+'_'+s for s in('start10','start11')]","positive_keys=[Gate.PREFIX+s for s in('start10','start11')]"),
        ("C=importlib.import_module(O.CANDIDATE_MODULE);aw=C.A.compose(raw,p['parent'])","aw=Gate.S.B.A.compose(raw,p['parent'])"),
        ("        current[key]=q;temp=path.with_suffix('.tmp');temp.write_text(json.dumps(current,separators=(',',':'))+'\\n');temp.replace(path)",
         "        with patch.object(Store,'KEY',key):Store.save(path,q)"),
        ('q.update(semantic_continuation_passed=True,complete_original_Main_and_first_release_exact_against_both_controls=True)',
         'q.update(passed=True,semantic_continuation_passed=True,complete_original_Main_and_first_release_exact_against_both_controls=True)')]
    for old,new in replacements:
        assert source.count(old)==1,old;source=source.replace(old,new)
    derived=H(source.encode());original_reviewed=scope['reviewed']
    def bound_reviewed(a):
        raw,image,p,binding=original_reviewed(a);binding['new_derived_run_SHA256']=derived
        return raw,image,p,binding
    scope['reviewed']=bound_reviewed
    exec(compile(source,__file__+'::3172-continuation-run','exec'),scope)
    with patch.multiple(B.O,CANDIDATE=Gate.CHILD,CANDIDATE_MODULE=Gate.S.__name__,
        FALLBACK_SHA=Gate.FALLBACK,CLOSURE_SHA=Gate.READER):scope['run'](args)
    assert H(Path(B.__file__).read_bytes())==BASE
    row=json.loads((args.output/'receipt.json').read_bytes())[KEY+'_'+args.stage]
    assert row['passed']and row['candidate_SHA256']==Gate.CHILD
    print('SPEED_CONTINUATION_FROZEN',args.stage,H(Gate.O.COMPACT(row)),flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path)
    a.add_argument('--stage',choices=('start10','start11'),required=True)
    a.add_argument('--root-reviewed-sha',required=True);run(a.parse_args())
