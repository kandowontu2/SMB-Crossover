"""Actual parent/addon foreign-world controls, no media or ROM installation."""
import json
from pathlib import Path

import compose_ff_joint_host_addon_1211 as C
import run_kirby_smb3_music_native_1211 as N

B=N.Base
OUT=C.ROOT/'build/ff-music-controls-native-1211/receipt.json'
NAMES=('MINI MARIO','CHIP','KIRBY','SMB3 MARIO','ROGUE DAWN','BASS')


def controller(image,row):
    text=B.controller(image,row,C.H(image))
    return N.once(text,'if bank~=43 and bank~=119 and bank~=120 and bank~=125 and bank~=127 then return end',
        'if bank~=43 and bank~=109 and bank~=110 and bank~=119 and bank~=120 and bank~=125 and bank~=127 then return end')


def main():
    raw=B.ROM.read_bytes();assert C.H(raw)==C.PARENT
    source=Path(C.__file__).read_bytes();image=C.compose(raw)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    original=script.read_bytes();guard=B.check(B.ROM);assert not guard['matching_patch_files']
    roster=B.O.G.Current.Cadence.Previous.roster(raw)
    q=dict(passed=False,parent_SHA256=C.H(raw),candidate_SHA256=C.H(image),cases=[],captures=0,
        source_SHA256=C.H(Path(__file__).read_bytes()),composer_SHA256=C.H(source),Mesen=True,
        scope='Six actual foreign-world cold openings,64Main each, paired parent/addon ordered hardware APU prefixes. No full-stage claim.')
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        for name in NAMES:
            row=dict(name=name,results=[]);q['cases'].append(row)
            for mode,code in(('parent',raw),('candidate',image)):
                target.write_bytes(code);script.write_bytes(controller(code,roster[name]).encode())
                result=B.Native.run(script,target,B.SHARED/'capture',C.H(code),120,long_no_capture=True)
                row['results'].append(dict(mode=mode,result=result));save()
                assert result['passed']and not result['images']and not result['outputs_written']
            observations=[v['result']['receipt']for v in row['results']]
            frames=[v['audio']['frames']for v in observations];count=min(map(len,frames));assert count>=64
            for i in range(count):assert frames[0][i]['events']==frames[1][i]['events'],('Foreign ordered hardware APU',name,i)
            lag=[v['native_lag_NMI']for v in observations];assert lag[0]==lag[1],('Foreign measured lag changed',name,lag)
            row.update(passed=True,exact_APU_prefix_frames=count,lag=lag);save()
            print('FF_FOREIGN_NATIVE '+json.dumps(dict(name=name,passed=True,frames=count,lag=lag),separators=(',',':')),flush=True)
        assert Path(C.__file__).read_bytes()==source
        q['passed']=True
    except BaseException as error:q['failure']=repr(error);raise
    finally:
        script.write_bytes(original);target.write_bytes(raw);save()
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}


if __name__=='__main__':main()
