"""Joint byte composition and current cold/Main/NMI semantic controls.

Individual entry/ISR/reader proofs are separate required gates. Normalize
only the exact immutable FF packet/cookie representation. Retired cells are
named and watched, not claimed equal or hidden by a broad history mask.
"""
from pathlib import Path
from hashlib import sha256
import json
from unittest.mock import patch

import compose_shared_lag_pair_1204 as C
import check_ff_empty_contact_models_1204 as F

T=F.T
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/shared-lag-pair-source-1204/receipt.json'
H=lambda b:sha256(b).hexdigest()
NAMES=['FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF',
       'ROGUE DAWN','SAMUS ARAN','MINI MARIO','MARIO']
ALLOWED_RETIRED={0x1c8,0x1c9,0x1ca,0x1cb,0x1cc,0x1ce,0x1cf,0x1d0}


def cohort(raw,image,name):
    models=[T.Q.P.start(code,name)for code in(raw,image)]
    saved=[];retired=set();rows=[]
    for i,pad in enumerate([0]*4+[1]*4+[0x40]+[0]*4):
        ends=[];costs=[]
        for m in models:
            T.clear(m);trace=T.Trace();main,nmi=T.B.main_step(m,pad,trace)
            ends.append(trace.end);costs.append(main)
        if name.startswith('FF '):
            dead=F.equal(models,raw,image,('Joint',name,i,pad),ends)
        else:
            T.equal(*models,('Joint',name,i,pad),ends)
            sp=ends[0][4]
            dead=[a for a in range(0x17b,0x101+sp)if list.__getitem__(models[0],a)!=list.__getitem__(models[1],a)]
            for m in models:m.ff_dead.update(dead)
        assert set(dead)<=ALLOWED_RETIRED,('New joint retired cell',name,dead)
        retired.update(dead);saved.append(costs[0]-costs[1])
        rows.append(dict(index=i,pad=pad,source_Main=costs,saved=costs[0]-costs[1]))
    assert not any(m.ff_dead_reads for m in models)
    return dict(passed=True,name=name,Main_pairs=len(rows),rows=rows,
        retired_cells=sorted(retired),retired_reads_before_overwrite=[m.ff_dead_reads for m in models],
        remaining_retired=[sorted(m.ff_dead)for m in models],
        saved_histogram={str(v):saved.count(v)for v in sorted(set(saved))})


if __name__=='__main__':
    raw=C.ROM.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert C.inverse(image)==raw
    q=dict(passed=False,source_CPU_only=True,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),construction=C.describe(raw),
        source_components_fully_qualified=False,rows={},
        scope='Joint current cold/menu/Start and13 Main+normalNMI controls per8 identities. Individual full entry/ISR/reader gates remain separate. Not native lag, stage-clear, or full-powerup qualification.',
        source_SHA256={Path(m.__file__).relative_to(ROOT).as_posix():H(Path(m.__file__).read_bytes())for m in(C,F,T)},
        checker_SHA256=H(Path(__file__).read_bytes()))
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context(),patch.object(T.W,'ControllerBus',F.WatchBus):
            for name in NAMES:
                q['rows'][name]=cohort(raw,image,name);save()
                print('JOINT_LAG_MODELS '+json.dumps(dict(name=name,passed=True,
                    saved=q['rows'][name]['saved_histogram'])),flush=True)
        q['passed']=True
    except BaseException as e:q['failure']=repr(e);raise
    finally:
        save();assert C.ROM.read_bytes()==raw
        print('JOINT_LAG_MODELS_RECEIPT '+H(OUT.read_bytes()),flush=True)
