"""Source stage-entry inclusive/exclusive costs after genuine lives loading."""
from pathlib import Path
from hashlib import sha256
import argparse,importlib,json
import check_jay_joined_failures_1215 as J
import study_shared_main_calls_1203 as Trace

H=lambda b:sha256(b).hexdigest()


def run(out,component,name):
    raw=J.F.ROM.read_bytes();image=component.compose(raw);_,_,info=component.reference()
    q=dict(passed=False,source_only=True,Mesen=False,installable=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),
        component_SHA256=H(Path(component.__file__).read_bytes()),name=name,rows=[],
        scope='Genuine menu/lives then source stageMain call graph. Inclusive nested totals must not be summed; no physical-frame cadence claim.')
    out.mkdir(parents=True,exist_ok=True)
    def save():(out/'receipt.json').write_text(json.dumps(q,indent=2)+'\n')
    save()
    with J.fixture(info):
        m=J.F.menu_start(image,name);J.F.ready(m,info['cookie'])
        for index in range(8):
            c=Trace.Calls();main,nmi=J.F.Driver.B.main_step(m,0,c)
            row=dict(update=index,Main_cycles=main,NMI_cycles=nmi,
                completed=Trace.summary(c.closed,28),elided=Trace.summary(c.elided,10),
                exclusive_banks=dict(c.banks),exclusive_top_regions=[dict(tag=t,PC=p,cycles=n)for(t,p),n in c.regions.most_common(16)],
                far=[dict(tag=t,PC=p,calls=n)for(t,p),n in c.far.most_common(20)])
            q['rows'].append(row);save()
            print('JOINED_STAGE_CALLS',name,index,main,nmi,json.dumps(row['completed'][:5]),flush=True)
    q['passed']=True;save()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--component',default='study_jay_mount_marker4_1215');p.add_argument('--name',default='JAY MCCRAY');a=p.parse_args()
    run(a.output,importlib.import_module(a.component),a.name)
