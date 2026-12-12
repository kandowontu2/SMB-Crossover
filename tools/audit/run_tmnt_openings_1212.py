"""Paired same-input MMC5 opening timings with all shared music banks."""
import json
from unittest.mock import patch
import compose_tmnt_joint_1212 as C
import run_tmnt_baseline_1212 as Base

OUT=C.ROOT/'build/tmnt-opening-1212/receipt.json'
PIN='0ccae9e2db61ea462ff40cb7136fb21a31d7d830ce50cf797d3374e3b6f9b144'


def run(image,mode,out):
    assert C.H(image)==PIN
    baseline=json.loads((C.ROOT/'docs/qa/tmnt-baseline-1212.json').read_bytes())
    assert baseline['passed'] and baseline['ROM_SHA256']==C.PARENT
    details=[]
    native=Base.B.Native.run
    def measured(*args,**kw):
        run=native(*args,**kw)
        o=run['receipt']
        if run['passed']:
            details.append({k:o[k] for k in ('inclusive_Main_costs','Main_return_histogram','no_controller_read_frames')})
        return run
    with patch.object(Base.B.Native,'run',measured):
        q=Base.run(image,mode,out)
    q['passed']=False
    try:
        for (name,row),stats in zip(q['cases'].items(),details,strict=True):
            row.update(stats)
            prev=baseline['cases'][name]
            row['parent_lag']=prev['lag']
            row['same_audio']=row['APU_SHA256']==prev['APU_SHA256']
            assert row['same_audio']==(name not in Base.TURTLES),name
            row['delta_lag']=row['lag']-prev['lag']
            if name in Base.TURTLES:
                assert row['measured_Main']==64 and row['lag']<=1,(name,row['lag'])
            else:assert row['delta_lag']==0,(name,row['delta_lag'])
        q['opening_lag_regressions']={k:r['delta_lag']for k,r in q['cases'].items()if r['delta_lag']>0}
        q['scope']='Music integration. Report the added lag frame in 64 on each turtle. Require unchanged audio and lag count on all other controls.'
        q['passed']=True
    finally:out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    return q


if __name__=='__main__':run(C.compose(C.parent()),'candidate',OUT)
