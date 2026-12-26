"""Bind independent original-publisher flags before any Steve forced cut."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import diagnose_music_c108_prepub_nmi_heads_1225 as D
import audit_music_c108_publisher_entry_flags_1225 as Flags

H,J=D.H,D.J;KEY='Music_C108_prepub_original_flag_binding_1225'


def run(a):
    path=a.output/'receipt.json';d=json.loads(path.read_bytes());proof=d[Flags.KEY]
    assert proof['passed']and not proof['semantic_entry_flag_consumers']
    assert H(Path(Flags.__file__).read_bytes())==proof['source_SHA256']
    jay_key=D.KEY+'_start10';jay=d[jay_key];assert jay['passed']and len(jay['rows'])==195
    for r in jay['rows']:
        Flags.assert_inputs(r['before']['publisher_inputs']);Flags.assert_inputs(r['after']['publisher_inputs'])
    binding=dict(source_only=True,static_domain_binding=True,source_SHA256=H(Path(__file__).read_bytes()),
        original_flag_proof_key=Flags.KEY,original_flag_proof_compact_SHA256=H(D.O.COMPACT(proof)),
        first_forced_Jay_key=jay_key,first_forced_Jay_compact_SHA256=H(D.O.COMPACT(jay)),
        retrospective_actual_input_checks=195,first_forced_Jay_record_literal=True,
        contract='Independent originalpublisher CFG covers actual inputMode12 without84/85. No incoming flag consumer controls mapping/data/returnA; P echo is private/outerPLP. Steve requires samepredicate BEFORE everyCPU.nmi. No broad producer or hardware claim.')
    if KEY not in d:
        old=path.read_bytes();end=old.rfind(b'}');extra=json.dumps(KEY).encode()+b':'+json.dumps(binding,separators=(',',':')).encode()
        temp=path.with_suffix('.tmp');temp.write_bytes(old[:end]+b','+extra+old[end:]);temp.replace(path)
    else:assert d[KEY]==binding
    if a.bind_only:return
    original_probe=D.normal_probe;original_actual=D.actual
    def guarded_probe(original,Native,CT,Fork,target):
        before=D.snap(original,CT)
        try:Flags.assert_inputs(before['publisher_inputs'])
        except AssertionError:
            raise D.Failure('actual_publisher_inputs_outside_independent_flag_domain',dict(target=target,before=before))
        return original_probe(original,Native,CT,Fork,target)
    def guarded_actual(image,p,target,name,q,save):
        q['independent_original_publisher_flag_guard']=dict(binding,guard_before_every_forced_NMI=True)
        return original_actual(image,p,target,name,q,save)
    with patch.object(D,'normal_probe',guarded_probe),patch.object(D,'actual',guarded_actual):D.run(a)
    current=json.loads(path.read_bytes());assert H(D.O.COMPACT(current[jay_key]))==binding['first_forced_Jay_compact_SHA256']


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);a.add_argument('--stage',default='start11',choices=('start11',));a.add_argument('--bind-only',action='store_true');run(a.parse_args())
