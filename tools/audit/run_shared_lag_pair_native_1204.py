"""Root-only joint native openings in the existing two-file queue.

Private mode is diagnostic until component proofs are sealed. Downloads mode
only verifies already-installed bytes; this file has no install operation.
"""
from pathlib import Path
import argparse
import json

import compose_shared_lag_pair_1204 as C
import run_metadata_openings_1202 as O
import run_stdout_mesen_1110 as Native
from nightly_patch_guard_v1 import check

ROOT=Path(__file__).resolve().parents[2]
SHARED=ROOT/'build/smb2-flag-native-1113'
OUT=SHARED/'shared-lag-pair-native.json'
PIN='c6dd7b4d91c5eb5b928efbcbfa92ec5c504931880c5490a8bed6c3e44194e4ba'
NAMES=['FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF',
       'ROGUE DAWN','SAMUS ARAN','MINI MARIO','MARIO']


def controller(raw,row):
    text=O.controller(O.G.Current.current_observer_image(raw),row)
    pin=O.G.Current.Cadence.Previous.Timing.PIN
    assert text.count(pin)==1
    return text.replace(pin,PIN,1)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--downloads',action='store_true');args=ap.parse_args()
    installed=C.ROM.read_bytes()
    if args.downloads:
        assert C.H(installed)==PIN
        raw=C.inverse(installed);image=installed
    else:
        raw=installed;assert C.H(raw)==C.PARENT
        image=C.compose(raw);assert C.H(image)==PIN and C.inverse(image)==raw
    target,script=SHARED/'candidate.nes',SHARED/'controller.lua'
    assert set(SHARED.iterdir())=={target,script}and target.read_bytes()==installed
    guard=check(C.ROM);assert not guard['matching_patch_files']
    previous=script.read_bytes();rows=O.G.Current.Cadence.Previous.roster(raw)
    q=dict(passed=False,diagnostic_only=True,delivery_qualified=False,Downloads=args.downloads,
        parent_SHA256=C.PARENT,candidate_SHA256=PIN,cases=[],captures=0,
        source_SHA256=C.H(Path(__file__).read_bytes()))
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        target.write_bytes(image)
        for name in NAMES:
            script.write_bytes(controller(raw,rows[name]).encode())
            path=C.ROM if args.downloads else target
            result=Native.run(script,path,SHARED/'capture',PIN,100,long_no_capture=True)
            q['cases'].append(dict(name=name,result=result));save()
            assert result['passed']and not result['images']and not result['outputs_written']
            print('JOINT_LAG_NATIVE '+json.dumps(dict(name=name,Downloads=args.downloads,
                lag=result['receipt']['native_lag_NMI'],frames=result['receipt']['inclusive_video_frames'],
                receipt_SHA256=result['receipt_SHA256'])),flush=True)
        q['passed']=True
    except BaseException as e:q['failure']=repr(e);raise
    finally:
        save();script.write_bytes(previous);target.write_bytes(installed)
        assert C.ROM.read_bytes()==target.read_bytes()==installed and check(C.ROM)==guard
        assert set(SHARED.iterdir())=={target,script,OUT}
        print('JOINT_LAG_NATIVE_RECEIPT '+C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
