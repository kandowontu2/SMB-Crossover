"""Compare actual non-TMNT starts, shared NMI calls and IRQ returns."""
from contextlib import ExitStack
import json
from pathlib import Path
from unittest.mock import patch
import compose_tmnt_joint_1212 as C
import check_scrooge_shared_1212 as Shared

OUT=C.ROOT/'build/tmnt-shared-1212/receipt.json'
H,T,N,IRQ,CPU=C.H,Shared.T,Shared.N,Shared.IRQ,Shared.CPU


def main():
    raw=C.parent()
    image=C.compose(raw)
    assert C.inverse(image)==raw
    q=dict(passed=False,source_only=True,parent_SHA256=H(raw),candidate_SHA256=H(image),rows=[],
           bindings={Path(x).name:H(Path(x).read_bytes())for x in (__file__,C.__file__,Shared.__file__,Shared.Previous.__file__)})
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        q['fixed_IRQ']=IRQ.fixed(raw,image)
        assert image[C.off(104,0x8000):C.off(104,0x8044)]==raw[C.off(126,0x8000):C.off(126,0x8044)]
        with ExitStack()as stack:
            stack.enter_context(patch.object(Shared.Previous,'C',C))
            stack.enter_context(T.context())
            for mod,k,v in ((N,'NesMPU',CPU),(T.Q.P.O.UI.F,'NesMPU',CPU),
                            (T.B.Profile,'normal_nmi',T.normal_nmi),(IRQ,'CPU',CPU)):
                stack.enter_context(patch.object(mod,k,v))
            for name in ('SCROOGE MCDUCK',*Shared.NAMES):
                q['running']=name
                save()
                q['rows'].append(Shared.Previous.family(raw,image,name))
                print(name,q['rows'][-1]['NMI_pairs'],q['rows'][-1]['IRQ_vectors'],flush=True)
        del q['running']
        q['passed']=True
    except BaseException as exc:
        q['failure']=repr(exc)[:480]
        raise
    finally:save()


if __name__=='__main__':main()
