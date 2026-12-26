"""Gated6aa continuation adapter; both periodic Start cases must pass first."""
from pathlib import Path
from unittest.mock import patch
import argparse,inspect,json
import qualify_music_c108_caller_continuation_1225 as B
import observe_music_c108_prepub_periodic_1225 as Gate
import qualify_music_c108_nonadmitted_1225 as Store

BASE='0d3c5e3d5c16ba658a23b71e260c2bb6f1caf42ec2275e0f98e025bb40a331f2'
KEY='Music_C108_prepub_caller_continuation_1225'


def reviewed(args):
    raw,image,p,facade,binding=Gate.reviewed(args)
    initial=json.loads((args.output/'receipt.json').read_bytes());proofs={}
    for stage in('start10','start11'):
        key=Gate.PREFIX+stage;row=initial[key]
        assert row['passed']and row['strict_Load_return_passed']and row['candidate_SHA256']==Gate.CHILD
        assert row['source_SHA256']==Gate.H(Path(Gate.__file__).read_bytes())
        assert row['models_before']==row['models_after']
        proofs[key]=Gate.H(Gate.O.COMPACT(row))
    binding.update(periodic_prerequisites=proofs,frozen_continuation_source_SHA256=BASE,
        continuation_projection='Unchanged source-bound ownGameLoadJSR→Confirm relation only at Load boundary. All completedMain/nextInput PC, native clock/input and orderedIO stay strict.',
        semantic_handoff='At actual Load return only, frozen continuation retires phase metadata and finishes ORIGINAL pendingMain CPU/stack; next pad0 release uses established inactive scheduler. No whole-route hardware timing claim.')
    return raw,image,p,binding


def run(args):
    assert Gate.H(Path(B.__file__).read_bytes())==BASE
    scope=dict(vars(B));scope.update(__file__=__file__,KEY=KEY,Gate=Gate,Store=Store,reviewed=reviewed)
    source=inspect.getsource(B.run)
    changes=[('raw,image,p,binding=O.reviewed_inputs(args)','raw,image,p,binding=reviewed(args)'),
        ("positive_keys=[O.PUBLIC_KEY+'_'+s for s in('start10','start11')]","positive_keys=[Gate.PREFIX+s for s in('start10','start11')]"),
        ("C=importlib.import_module(O.CANDIDATE_MODULE);aw=C.A.compose(raw,p['parent'])","aw=Gate.C.F.B.A.compose(raw,p['parent'])"),
        ("        current[key]=q;temp=path.with_suffix('.tmp');temp.write_text(json.dumps(current,separators=(',',':'))+'\\n');temp.replace(path)",
         "        with patch.object(Store,'KEY',key):Store.save(path,q)"),
        ('q.update(semantic_continuation_passed=True,complete_original_Main_and_first_release_exact_against_both_controls=True)',
         'q.update(passed=True,semantic_continuation_passed=True,complete_original_Main_and_first_release_exact_against_both_controls=True)')]
    for old,new in changes:assert source.count(old)==1,old;source=source.replace(old,new)
    digest=Gate.H(source.encode());original_reviewed=scope['reviewed']
    def bound(a):
        raw,image,p,binding=original_reviewed(a);binding['derived_run_SHA256']=digest
        binding['unchanged_functions']={n:Gate.H(inspect.getsource(getattr(B,n)).encode())for n in('old_public','state','types','actual','summary','compare','return_relation','compare_load')}
        return raw,image,p,binding
    scope['reviewed']=bound;exec(compile(source,__file__+'::new6aa-continuation','exec'),scope)
    with patch.object(B.O,'observer_types',Gate.types),patch.object(B.O,'check_interrupt',Gate.interrupt):scope['run'](args)
    assert Gate.H(Path(B.__file__).read_bytes())==BASE
    row=json.loads((args.output/'receipt.json').read_bytes())[KEY+'_'+args.stage]
    assert row['passed']and row['candidate_SHA256']==Gate.CHILD
    print('PREPUB_CONTINUATION_PASS',args.stage,Gate.H(Gate.O.COMPACT(row)),flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);a.add_argument('--stage',required=True,choices=('start10','start11'));a.add_argument('--root-reviewed-sha',required=True);run(a.parse_args())
