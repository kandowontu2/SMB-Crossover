"""Resume individually validated ISR cuts within the existing single receipt."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import argparse,json
import os
import qualify_prince_immediate_1221 as Q


class ValidatedCutYield(Exception):pass


def run(a):
    path=a.output/'receipt.json';before=json.loads(path.read_text());stage=a.stage
    prior=before['qualification'].get(stage,{})
    assert not prior.get('passed'),'Completed ISR gate is frozen'
    if prior:
        assert prior['candidate_SHA256']==before['candidate_SHA256']
        assert prior['source_SHA256']==Q.C.H(Path(Q.ISR.__file__).read_bytes())
        assert prior['composer_SHA256']==Q.C.H(Path(Q.C.__file__).read_bytes())
        assert not prior.get('failure')or 'ValidatedCutYield'in prior['failure']['error']
    rows=prior.get('cuts',[]);initial=len(rows)
    prefix_hash=Q.C.H(json.dumps(rows,sort_keys=True,separators=(',',':')).encode())
    adapt=Q.adapt
    def atomic_write(value):
        temporary=path.with_name('receipt.json.tmp')
        temporary.write_text(value);os.replace(temporary,path)
    class AtomicReceipt:
        def read_bytes(self):return path.read_bytes()
        def write_text(self,value):atomic_write(value)
    class AtomicOutput:
        def __truediv__(self,name):assert name=='receipt.json';return AtomicReceipt()
    def resume(module,changes):
        assert module is Q.ISR
        changes=list(changes)+[
            ('cuts=[])','cuts=list(PRIOR_VALIDATED_CUTS))'),
            ('revision[key]=q;reached=set();counts=Counter();minimum=255',
             "revision[key]=q;reached={(r['role'],r['stream'],r['PC'],tuple(r['state']))for r in q['cuts']};counts=Counter(r['role']for r in q['cuts']);minimum=min((r['minimum_SP']for r in q['cuts']),default=255)"),
            ("q['cuts'].append(dict(role=role,stream=phase,PC=pc,state=state,X=self.x,Y=self.y,**row))",
             "q['cuts'].append(dict(role=role,stream=phase,PC=pc,state=state,X=self.x,Y=self.y,**row))\n                            if len(q['cuts'])-PRIOR_CUT_COUNT>=NEW_CUT_BUDGET:\n                                save();raise ValidatedCutYield()"),
        ]
        worker=adapt(module,changes)
        worker.__globals__.update(PRIOR_VALIDATED_CUTS=rows,PRIOR_CUT_COUNT=initial,
            NEW_CUT_BUDGET=a.new_cuts,ValidatedCutYield=ValidatedCutYield)
        return worker
    pending=False
    try:
        with patch.object(Q,'adapt',resume):Q.run(SimpleNamespace(output=AtomicOutput(),stage=stage))
    except ValidatedCutYield:pending=True
    outer=json.loads(path.read_text());proof=outer['qualification'][stage]
    history=proof.setdefault('validated_prefix_history',[])
    history.extend(prior.get('validated_prefix_history',[]))
    history.append(dict(prefix_cuts=initial,prefix_cut_list_SHA256=prefix_hash,
        resulting_cuts=len(proof['cuts']),resume_adapter_SHA256=Q.C.H(Path(__file__).read_bytes()),
        base_wrapper_SHA256=Q.C.H(Path(Q.__file__).read_bytes()),pending=pending))
    proof['resume_adapter_SHA256']=Q.C.H(Path(__file__).read_bytes())
    if pending:
        assert not proof['passed']
        outer.setdefault('qualification_errors',{}).pop(stage,None)
        proof.pop('failure',None)
        proof['pending']='Only successful per-cut IRQ/NMI rows retained; full gate is still incomplete.'
    else:assert proof['passed']
    atomic_write(json.dumps(outer,indent=2)+'\n')
    print('PRINCE_ISR_RESUMED',stage,'pending'if pending else'passed',initial,len(proof['cuts']),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--stage',choices=('isr-none','isr-matched','isr-ordinary'),required=True)
    p.add_argument('--new-cuts',type=int,default=4000);run(p.parse_args())
