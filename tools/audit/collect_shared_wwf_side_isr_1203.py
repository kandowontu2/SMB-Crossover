"""One durable ISR checkpoint; peer stages remain in their existing receipts."""
import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import check_shared_wwf_side_isr_1203 as F

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/shared-wwf-side-isr-1203/receipt.json'
CORE_SHA='6aa2fb2fb7a0ef18deb6c1fedb46e033386f08ef8fe9fc0acae28a9bd1622571'
NAMES=tuple(F.R.NAMES)+('EXCITEBIKE','SONIC','SHINOBI',
    'PORTRAIT:LEONARDO','PORTRAIT:RAPHAEL','PORTRAIT:MICHELANGELO','PORTRAIT:DONATELLO','BOX:BASS')
H=lambda data:sha256(data).hexdigest()


def bindings():
    result={}
    for name,module in tuple(sys.modules.items()):
        filename=getattr(module,'__file__',None)
        if not filename:continue
        path=Path(filename).resolve()
        if path.suffix=='.py'and(path.is_relative_to(ROOT)or name.startswith('py65')):
            key=path.relative_to(ROOT).as_posix()if path.is_relative_to(ROOT)else path.as_posix()
            result[key]=H(path.read_bytes())
    result[Path(__file__).resolve().relative_to(ROOT).as_posix()]=H(Path(__file__).read_bytes())
    for p in('tools/reference/wwf_roster_native_support_v1.s',
              'docs/qa/checkpoints/2026-11-01/wwf-roster-compact-source-v1/source.zip'):
        result[p]=H((ROOT/p).read_bytes())
    return result


def stage(raw,name):
    assert name in NAMES
    assert H(Path(F.__file__).read_bytes())==CORE_SHA
    value=F.qualify(raw,names=(name,))
    assert value['passed']and not value['limited_smoke']
    assert value['rows'][0]['name']==name and value['rows'][0]['cuts']==value['rows'][0]['tested_cuts']
    value['bindings']=bindings()
    value['executed_core_SHA256']=CORE_SHA
    return value


def save(data):
    data['bindings']=bindings()
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open('w',encoding='utf-8',newline='\n')as stream:
        json.dump(data,stream,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    print('WWF_SIDE_ISR_CHECKPOINT '+json.dumps(dict(path=OUT.relative_to(ROOT).as_posix(),
        SHA256=H(OUT.read_bytes()),passed=data['passed'],qualification_complete=data['qualification_complete'],
        completed=list(data['cohorts'])),separators=(',',':')),flush=True)


def load(raw):
    assert H(raw)==F.PARENT and H(Path(F.__file__).read_bytes())==CORE_SHA
    if OUT.exists():
        data=json.loads(OUT.read_text());assert data['parent_SHA256']==F.PARENT
        assert data['candidate_SHA256']==F.CANDIDATE
        return data
    data=dict(passed=False,qualification_complete=False,source_CPU_only=True,Mesen=False,ROM_files=0,
        parent_SHA256=F.PARENT,candidate_SHA256=F.CANDIDATE,
        source_core_SHA256=CORE_SHA,cohorts={},planned_cohorts=list(NAMES),domains=F.domains(raw),
        scope='Six genuine WWF Main side callbacks; actual foreign/C1 Main paths; four Turtle portrait and BassBox sourceAPI callbacks on real ready worlds. IRQ/NMI at every reached changed/pending transport instruction; no fabricated NmiDisable/Main marker.',
        named_scope='Only individually bound SmcImage publications1FF8/9/A/B/C may differ after the interrupted callback. NativeSMC15A..17A, SavedP1FFD and allotherprivate bytes are strict. Each differing publication is overwritten by its exact next-NMI writer before read, then fullprivate state converges.',
        stage_correspondence='Reference injection starts at the original genuine E497/sourceAPI entry; candidate injection at reached changed/pending cuts. Publication differences can reflect this progress difference, not an intrinsic final-side-exit difference.',
        vector_IO_scope="Each vector's ordered effects are exact except source-PC-bound logical-own-A restore values; vector contains no interrupted-A-view reads. ForegroundI/O is compared separately with only five exact old side A transactions removed. No blanket mapper/P/footer mask.")
    save(data);return data


def merge(data,path):
    path=Path(path).resolve();payload=json.loads(path.read_text());found={}
    def visit(value):
        if isinstance(value,dict):
            if(value.get('parent_SHA256')==F.PARENT and value.get('candidate_SHA256')==F.CANDIDATE
               and value.get('passed')and value.get('source_SHA256')==CORE_SHA and not value.get('limited_smoke',True)):
                for row in value.get('rows',[]):
                    assert row['name']in NAMES and row['cuts']==row['tested_cuts']
                    found[row['name']]=dict(value,rows=[row])
            for child in value.values():visit(child)
        elif isinstance(value,list):
            for child in value:visit(child)
    visit(payload);assert found,('No complete bound core stages in peer receipt',path)
    for name,value in found.items():
        assert name not in data['cohorts'],('Never silently relabel/overwrite completed cohort',name)
        data['cohorts'][name]=value
    data.setdefault('peer_sources',{})[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    save(data)


def finalize(data):
    assert set(data['cohorts'])==set(NAMES),('Remaining planned cohorts',set(NAMES)-set(data['cohorts']))
    rows=[v['rows'][0]for v in data['cohorts'].values()]
    assert all(v['passed']and not v['limited_smoke']and v['source_SHA256']==CORE_SHA for v in data['cohorts'].values())
    assert all(q['cuts']==q['tested_cuts']and q['net_owner_full_FmGroups_and_live_marker_preserved']for q in rows)
    data.update(passed=True,qualification_complete=True,
        summary=dict(cohorts=len(rows),cuts=sum(q['cuts']for q in rows),
                     irq=sum(q['vectors'].get('irq',0)for q in rows),nmi=sum(q['vectors'].get('nmi',0)for q in rows),
                     masked_irq=sum(q['vectors'].get('masked_irq',0)for q in rows)),
        no_Mesen_or_native_delivery_claim=True)
    save(data)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--names',nargs='+',choices=NAMES,default=[])
    parser.add_argument('--merge',type=Path,action='append',default=[])
    parser.add_argument('--finalize',action='store_true')
    args=parser.parse_args();ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=F.T.ROM.read_bytes();data=load(raw)
    for name in args.names:
        assert name not in data['cohorts'],('Completed cohort',name)
        data['cohorts'][name]=stage(raw,name);save(data)
    for path in args.merge:merge(data,path)
    if args.finalize:finalize(data)


if __name__=='__main__':main()
