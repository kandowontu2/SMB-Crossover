"""Root-only diagnostic parent/candidate openings; never install a candidate."""
from pathlib import Path
import json

import compose_shared_rogue_coin_walk_1204 as C
import run_metadata_openings_1202 as O
import run_stdout_mesen_1110 as Native
from nightly_patch_guard_v1 import check

ROOT=Path(__file__).resolve().parents[2]
SHARED=ROOT/'build/smb2-flag-native-1113'
OUT=SHARED/'rogue-coin-diagnostic.json'


if __name__=='__main__':
    raw=C.ROM.read_bytes();assert C.H(raw)==C.PARENT
    image=C.compose(raw);assert C.H(image)==C.CANDIDATE and C.inverse(image)==raw
    target,script=SHARED/'candidate.nes',SHARED/'controller.lua'
    assert set(SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    guard=check(C.ROM);assert not guard['matching_patch_files']
    previous=script.read_bytes();rows=O.G.Current.Cadence.Previous.roster(raw)
    q=dict(passed=False,diagnostic_only=True,delivery_qualified=False,cases=[],
        parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
        source_SHA256=C.H(Path(__file__).read_bytes()),captures=0)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        for phase,rom,names in [('parent',raw,['ROGUE DAWN']),
                ('candidate',image,['ROGUE DAWN','SAMUS ARAN','MARIO'])]:
            target.write_bytes(rom)
            for name in names:
                text=O.controller(O.G.Current.current_observer_image(raw),rows[name])
                pin=O.G.Current.Cadence.Previous.Timing.PIN
                assert text.count(pin)==1
                script.write_bytes(text.replace(pin,C.H(rom),1).encode())
                result=Native.run(script,target,SHARED/'capture',C.H(rom),100,long_no_capture=True)
                q['cases'].append(dict(phase=phase,name=name,result=result));save()
                assert result['passed']and not result['images']and not result['outputs_written']
                print('ROGUE_COIN_NATIVE '+json.dumps(dict(phase=phase,name=name,
                    lag=result['receipt']['native_lag_NMI'],frames=result['receipt']['inclusive_video_frames'],
                    receipt_SHA256=result['receipt_SHA256'])),flush=True)
        q['passed']=True
    except BaseException as e:q['failure']=repr(e);raise
    finally:
        save();script.write_bytes(previous);target.write_bytes(raw)
        assert C.ROM.read_bytes()==target.read_bytes()==raw and check(C.ROM)==guard
        assert set(SHARED.iterdir())=={target,script,OUT}
        print('ROGUE_COIN_NATIVE_RECEIPT '+C.H(OUT.read_bytes()),flush=True)
