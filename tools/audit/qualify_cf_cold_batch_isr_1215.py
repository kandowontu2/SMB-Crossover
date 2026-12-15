"""Genuine four-owner cold NMI/masked-IRQ cuts for private CF476B batch.

Reuse the frozen initialized cold fixture and exact ISR workspace watcher.
Extend its changed-head watch to GetByte's removed history dispatch too.
No emulator, production edit, allocation or additional output file.
"""
from pathlib import Path
import argparse
import inspect
import json

import qualify_cf_cold_put_isr_1215 as Prior
import study_cf_cold_batch_1215 as Change

H=Change.H


def actual_one():
    text=inspect.getsource(Prior.one)
    assert text.count('Change.program(T.ROM.read_bytes())')==1
    text=text.replace('Change.program(T.ROM.read_bytes())','qualified_program(T.ROM.read_bytes())')
    assert text.count("meta['code_bytes']")==1
    text=text.replace("meta['code_bytes']","meta['candidate_code_bytes']")
    assert text.count("slow=labels['StreamWrap']<=self.pc<=labels['GetExit']")==1
    text=text.replace("slow=labels['StreamWrap']<=self.pc<=labels['GetExit']",
        "slow=labels['GetByte']<=self.pc<=labels['GetExit']")
    scope=dict(vars(Prior),qualified_program=lambda raw:Change.program(raw,True))
    exec(compile(text,__file__+'::actual_initialized_ISR','exec'),scope)
    return scope['one']


def run(output):
    raw=Change.T.ROM.read_bytes();assert H(raw)==Change.PIN
    image,labels,meta=Change.program(raw,True);assert meta['candidate_code_bytes']==476
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,source_qualified=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        prototype_source_SHA256=H(Path(Change.__file__).read_bytes()),
        current_initialized_ISR_fixture_SHA256=H(Path(Prior.__file__).read_bytes()),
        extra_changed_GetByte_entry_cuts=True,rows=[])
    outer['CF_cold_batch_ISR_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save();one=actual_one()
    for name in('BURNS','SMITH','IRON','BEANS'):
        q['rows'].append(one(image,name));save()
        print('CF_BATCH_ISR_OWNER',name,q['rows'][-1]['reached_cuts'],q['rows'][-1]['minimum_SP'],flush=True)
    q['failure']=one(image,'BURNS',True);q['passed']=True
    assert Change.T.ROM.read_bytes()==raw
    save();print('CF_BATCH_ISR_PASSED '+json.dumps(dict(owners=4,
        cuts=sum(r['reached_cuts']for r in q['rows'])+q['failure']['reached_cuts'],
        minimum_SP=min(r['minimum_SP']for r in q['rows']+[q['failure']])),separators=(',',':')),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args();run(a.output)
