"""Check the unchanged Gradius alternate behind the shared audio dispatch."""
from pathlib import Path
import json

import run_parodius_music_v5_native_1204 as V5

B=V5.B


if __name__=='__main__':
    raw=V5.C.ROM.read_bytes();assert B.H(raw)==V5.C.PARENT
    image=V5.C.compose(raw);assert B.H(image)==V5.PIN and V5.C.inverse(image)==raw
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    guard=B.check(V5.C.ROM);assert not guard['matching_patch_files']
    previous=script.read_bytes()
    q=dict(passed=False,candidate_SHA256=V5.PIN,parent_SHA256=B.H(raw),
        source_SHA256=B.H(Path(__file__).read_bytes()),scope='Vic Viper variant0 natural opening through shared Selected18 audio gate; original Gradius route retained.')
    try:
        row=B.Opening.G.Current.Cadence.Previous.roster(raw)['VIC VIPER']
        target.write_bytes(image);script.write_text(B.controller(raw,row,image),encoding='utf-8')
        result=B.Native.run(script,target,B.SHARED/'capture',V5.PIN,100,long_no_capture=True)
        q['result']=result
        assert result['passed']and not result['images']and not result['outputs_written']
        audio=result['receipt']['audio'];assert audio['ticks']==0 and not audio['acquires']
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e);raise
    finally:
        B.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        script.write_bytes(previous);target.write_bytes(raw)
        assert V5.C.ROM.read_bytes()==target.read_bytes()==raw and B.check(V5.C.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script,B.OUT}
        print('VIC_VIPER_V5 '+json.dumps(dict(passed=q['passed'],SHA256=B.H(B.OUT.read_bytes()))),flush=True)
