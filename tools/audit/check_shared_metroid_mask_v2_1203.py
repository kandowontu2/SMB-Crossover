"""Fresh execution of frozen semantic/Main tests with the explicitV2 binding.

No old passing primitive result is relabelled. Scoped module references are
declared here; original tests/constructor and failedV1 evidence stay exact.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import ctypes
import json
import os

import compose_shared_metroid_mask_selector_v2_1203 as C
import check_shared_metroid_mask_selector_1203 as Leaf
import check_shared_metroid_mask_integration_1203 as Main
import study_shared_metroid_mask_inputs_1203 as Inputs

H=lambda b:sha256(b).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument('--stage',choices=('finite','Main'),required=True)
    p.add_argument('--names',nargs='+',default=['ROGUE DAWN']);a=p.parse_args()
    raw=C.Old.Parent.Begin.ROM.read_bytes();assert H(raw)==C.PARENT;image=C.compose(raw)
    result=json.loads(Inputs.OUT.read_text());assert not result['passed']
    if 'rejected_V1'not in result['stages']:
        assert result['construction']['candidate_SHA256']=='2f64071b2fe05e7b375b35cfbb66cde09a0428c669b506cd8d2c55e6e9d64878'
        result['stages']['rejected_V1']=dict(passed=False,rejected=True,
            candidate_SHA256=result['construction']['candidate_SHA256'],
            composer_SHA256=H(Path(C.Old.__file__).read_bytes()),
            leaf_finite_stage='finite',
            concrete_counterexample='15 source SFX pointer words publish default-handlerD4EE. OldD4EE=RTS60; V1D4EE=INYc8. Cold integration then reaches BRK; no candidate was emitted.',
            cold_probe_source_SHA256=H(Path(Main.__file__).read_bytes()),
            full_cold_pass_claim=False)
    with patch.object(Leaf,'C',C),patch.object(Main,'C',C):
        if a.stage=='finite':
            key='finite_V2';assert key not in result['stages']
            result['stages'][key]=Leaf.finite(raw,image)
            print(json.dumps(dict(stage=key,**result['stages'][key])),flush=True)
        else:
            for name in a.names:
                key='Main_V2_'+name;assert key not in result['stages']
                result['stages'][key]=Main.qualify(raw,image,name)
                row=result['stages'][key]
                print(json.dumps(dict(stage=key,passed=True,updates=row['updates'],savings=row['cycle_saving_histogram'],masks=row['masks'])),flush=True)
    result['construction_V2']=C.describe(raw)
    for k,v in Inputs.bindings().items():
        assert k not in result['bindings']or result['bindings'][k]==v,(k,'Historical source changed')
        result['bindings'][k]=v
    for m in(C,Leaf,Main):
        q=Path(m.__file__).resolve();result['bindings'][q.relative_to(C.ROOT).as_posix()]=H(q.read_bytes())
    result['V2_test_binding']='Frozen Leaf.finite/Main.qualify executed freshly with scoped Leaf.C=V2 and Main.C=V2; no candidate globals or old sources mutated.'
    Inputs.OUT.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
    print(json.dumps(dict(receipt_SHA256=H(Inputs.OUT.read_bytes()),stage_count=len(result['stages']))),flush=True)


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    main()
