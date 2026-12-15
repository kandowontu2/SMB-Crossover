"""Full current CF four-form transactions, retirement and real faults/retry.

Reuse exact existing cold fixture/checkers with the private476B child.
No emulator, production source edit, extra allocation or ROM artifact.
"""
from pathlib import Path
import argparse
import inspect
import json

import study_cf_cold_batch_1215 as Change
import qualify_cf_cold_put_loops_1215 as Forms
import qualify_cf_cold_put_actual_faults_1215 as Faults

H=Change.H


def forms(raw,image,save):
    text=inspect.getsource(Forms.forms)
    assert text.count('1046925')==1
    text=text.replace('1046925','214708')
    scope=dict(vars(Forms));exec(compile(text,__file__+'::four_current_forms','exec'),scope)
    return scope['forms'](raw,image,save)


def run(output,stage):
    raw=Change.T.ROM.read_bytes();assert H(raw)==Change.PIN
    image,labels,meta=Change.program(raw,True);assert meta['candidate_code_bytes']==476
    path=output/'receipt.json';outer=json.loads(path.read_bytes());key='CF_cold_batch_transaction_1215'
    q=outer.get(key,{})
    if q.get('candidate_SHA256')!=H(image):q={}
    q.update(parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        prototype_source_SHA256=H(Path(Change.__file__).read_bytes()),
        reused_fixture_sources={Path(p).name:H(Path(p).read_bytes())for p in(Forms.__file__,Faults.__file__)},
        source_only=True,Mesen=False,ROM_files=0,source_qualified=False)
    outer[key]=q
    def save(row):q[stage]=row;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    if stage=='forms':
        def progress(rows):save(dict(passed=False,rows=rows))
        save(forms(raw,image,progress))
    else:save(Faults.run(raw,image,save))
    assert Change.T.ROM.read_bytes()==raw
    print('CF_BATCH_TRANSACTION_PASSED',stage,flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--stage',required=True,choices=('forms','faults'));a=ap.parse_args();run(a.output,a.stage)
