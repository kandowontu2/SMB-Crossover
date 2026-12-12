"""Paired unchanged music families against the exact87fc Pit parent.

Adapt the frozen shared-Pit source observer without editing it. All fixtures
remain in memory and only one numeric aggregate is written by the runner.
"""
from contextlib import ExitStack
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_scrooge_area_1212 as C
import check_pit_shared_1212 as Previous
import check_parodius_retire_1212 as Ownership

ROOT,H,T,N,CPU,IRQ=C.ROOT,C.H,Previous.T,Previous.N,Previous.CPU,Previous.IRQ
OUT=ROOT/'build/scrooge-shared-1212/receipt.json'
PARENT='87fc96a965f63c8fa6df511476916fa3cf354eb1c9970e527a1c2d2401cd7bf0'
NAMES=('PIT','GB PIT',*Previous.NAMES)


def main():
    before=Ownership.bindings();before[Path(__file__).relative_to(ROOT).as_posix()]=H(Path(__file__).read_bytes())
    q=dict(passed=False,source_only=True,Mesen=False,Git=False,ROM_files=0,Downloads_writes=0,bindings=before,rows=[])
    if OUT.exists():
        previous=json.loads(OUT.read_bytes());q['prior_failures']=previous.get('prior_failures',[])
        if previous.get('failure'):q['prior_failures'].append(dict(receipt_SHA256=H(OUT.read_bytes()),failure=previous['failure']))
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=C.parent();assert H(raw)==PARENT==C.PARENT
        image=C.compose(raw);assert C.inverse(image)==raw
        q.update(parent_SHA256=H(raw),candidate_SHA256=H(image));q['fixed_IRQ']=IRQ.fixed(raw,image)
        clone=raw[C.off(49,0x8000):C.off(49,0x8044)]
        assert clone==raw[C.off(126,0x8000):C.off(126,0x8044)]and H(clone)==IRQ.IRQ_SHA
        assert image[C.off(49,0x8000):C.off(49,0x8044)]==clone
        q['fixed_IRQ']['Darkwing_lower49_exact_IRQ_clone']=H(clone);save()
        with ExitStack()as stack:
            stack.enter_context(patch.object(Previous,'C',C));stack.enter_context(T.context())
            stack.enter_context(patch.object(N,'NesMPU',CPU));stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU))
            stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi));stack.enter_context(patch.object(IRQ,'CPU',CPU))
            for name in NAMES:
                q['running']=name;save();q['rows'].append(Previous.family(raw,image,name));save()
                print('SCROOGE_SHARED_PASS '+name+' '+str(q['rows'][-1]['NMI_pairs'])+' '+str(q['rows'][-1]['IRQ_vectors']),flush=True)
        assert all(H((ROOT/name).read_bytes())==digest for name,digest in before.items())
        q.pop('running',None);q.update(passed=True,bindings_unchanged_at_end=True,
            scope='13 unchanged music families against87fc: independent actual cold/menu/Start and explicit area/event/SFX/pause APIs, selected actual IRQ cuts. Scrooge playback, new DW-helper exhaustive IRQ and gameplay are qualified separately.')
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('SCROOGE_SHARED_RECEIPT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
