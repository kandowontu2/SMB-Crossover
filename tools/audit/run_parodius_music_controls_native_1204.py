"""Native old-music controls and Parodius parent cadence; one shared queue."""
from pathlib import Path
import json

import run_parodius_music_smoke_native_1204 as B


def main():
    raw=B.C.ROM.read_bytes();assert B.H(raw)==B.C.PARENT
    image=B.C.compose(raw);assert B.H(image)==B.PIN and B.C.inverse(image)==raw
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    guard=B.check(B.C.ROM);assert not guard['matching_patch_files']
    old_script=script.read_bytes()
    rows=B.Opening.G.Current.Cadence.Previous.roster(raw)
    q=dict(passed=False,diagnostic_only=True,candidate_SHA256=B.PIN,parent_SHA256=B.H(raw),
        cases=[],source_SHA256=B.H(Path(__file__).read_bytes()),
        controller_source_SHA256=B.H(Path(B.__file__).read_bytes()),captures=0)
    def save():B.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        for phase,rom,names in [('parent-cadence',raw,['PENTAROU','OCTOPUS','TWINBEE']),
                ('candidate-legacy',image,['MARIO','BASS','RYU HAYABUSA'])]:
            target.write_bytes(rom)
            for name in names:
                script.write_text(B.controller(raw,rows[name],rom),encoding='utf-8')
                result=B.Native.run(script,target,B.SHARED/'capture',B.H(rom),100,long_no_capture=True)
                q['cases'].append(dict(phase=phase,name=name,result=result));save()
                assert result['passed'],result['receipt'].get('reason')
                assert not result['images']and not result['outputs_written']
                audio=result['receipt']['audio']
                assert audio['ticks']==0 and not audio['acquires']
                print('PARODIUS_NATIVE_CONTROL '+json.dumps(dict(phase=phase,name=name,
                    passed=True,lag=result['receipt']['native_lag_NMI'],
                    receipt_SHA256=result['receipt_SHA256'])),flush=True)
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e);raise
    finally:
        save();script.write_bytes(old_script);target.write_bytes(raw)
        assert B.C.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.C.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script,B.OUT}
        print('PARODIUS_CONTROL_RECEIPT '+B.H(B.OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
