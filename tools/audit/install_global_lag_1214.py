"""Install the exact eight-opening-tested visibility and FF candidate."""
import json
import sys
from pathlib import Path
import trace_gb_audio_1214 as T
import compose_ff_echo_lag_1214 as F
import compose_shared_visible_frame_1214 as V
from nightly_patch_guard_v1 import check

OUT=Path('build/global-lag-1214')

def main():
    raw=T.B.ROM.read_bytes()
    accepted='--accepted' in sys.argv
    if accepted:
        import compose_ff_accepted_route_lag_1214 as A
        image=A.compose(raw)
        assert A.inverse(image)==raw
        key='ff_accepted_trial'
        receipts=('build/ff-accepted-route-lag-1214/receipt.json',)
    else:
        image=V.transform(F.compose(raw))
        assert F.inverse(V.transform(image,True))==raw
        key='combined_trial'
        receipts=('build/ff-echo-lag-1214/receipt.json','build/shared-visible-frame-1214/receipt.json')
    q=json.loads((OUT/'dispatch.json').read_bytes())[key]
    assert q['image']==T.H(image) and len(q['rows'])==(6 if accepted else 8)
    for p in receipts:
        assert json.loads(Path(p).read_bytes())['passed']
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    before=check(T.B.ROM)
    assert before['passed']
    roster=T.Q.R.PREV.roster(raw)
    report=dict(parent=T.H(raw),image=T.H(image),before=before,openings={},passed=False)
    try:
        T.B.ROM.write_bytes(image)
        target.write_bytes(image)
        assert target.read_bytes()==T.B.ROM.read_bytes()==image
        report['after']=check(T.B.ROM)
        assert report['after']['passed']
        for name in ('MARIO','FF WHITE MAGE','PRINCE PERSIA'):
            result=T.native(script,T.B.ROM,image,T.Q.controller(image,roster[name],0x25))
            result.pop('audio',None)
            assert result['inclusive_Main_costs']==q['rows'][name]['inclusive_Main_costs']
            report['openings'][name]=result
            print('Installed check',name,flush=True)
        report['passed']=True
        source=json.loads((OUT/'dispatch.json').read_bytes())
        source['accepted_delivery' if accepted else 'delivery']=report
        (OUT/'dispatch.json').write_text(json.dumps(source))
    except BaseException:
        T.B.ROM.write_bytes(raw)
        target.write_bytes(raw)
        raise
    finally:
        script.write_bytes(idle)
    print('Installed',T.H(image),flush=True)

if __name__=='__main__':main()
