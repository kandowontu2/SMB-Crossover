"""Clock the isolated C55 change on its pinned input with the single Mesen queue."""
import json
from pathlib import Path
from unittest.mock import patch

import input_ryu_music_cycles_1212 as Bridge
import run_ryu_music_native_1211 as N

C,B,H=Bridge.Check.C,N.B,N.H
OUT=C.ROOT/'build/ryu-cycles-native-1212/receipt.json'
PIN='71a8800c256b60810f24697844ae155ced8e2e462521ec107d6d498f8aad427d'


def main():
    installed=B.ROM.read_bytes()
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script} and target.read_bytes()==installed
    guard=B.check(B.ROM)
    idle=script.read_bytes()
    assert not guard['matching_patch_files'] and idle.startswith(b'-- Shared Mesen queue idle.')
    base_path=C.ROOT/'docs/qa/ryu-music-native-1212.json'
    baseline=json.loads(base_path.read_bytes())
    assert baseline['passed'] and baseline['candidate_SHA256']==C.BASE_TRIAL
    with Bridge.context() as recovery:
        raw=C.parent()
        image=C.compose(raw)
        assert H(image)==PIN and C.inverse(image)==raw
        roster=B.O.G.Current.Cadence.Previous.roster(image)
        with patch.object(N,'C',C):
            text={name:N.controller(image,roster[name]) for name in N.Baseline.NAMES}
    q=dict(passed=False,installed=False,ROM_SHA256=H(installed),parent_SHA256=C.PARENT,
           candidate_SHA256=PIN,baseline_trial=C.BASE_TRIAL,bridge=recovery,cases=[],captures=0,
           bindings={str(Path(p).resolve()):H(Path(p).read_bytes()) for p in
                     (__file__,C.__file__,Bridge.__file__,N.__file__,B.__file__,B.Native.__file__,base_path)},
           scope='Two controller-only trial openings. Uses the Ryu branch on a5679b5b, no changes to Downloads.')
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        target.write_bytes(image)
        for ref in baseline['cases']:
            name=ref['name']
            script.write_bytes(text[name].encode())
            r=B.Native.run(script,target,B.SHARED/'capture',PIN,120,long_no_capture=True)
            obs=r.pop('receipt')
            assert r['passed'] and not r['images'] and not r['outputs_written'],obs['reason']
            with patch.object(N,'C',C):
                replay=N.replay(obs,False)
            a,z=ref['original'],replay
            q['cases'].append(dict(name=name,original=z,prior=a,result=r))
            print('RYU_NATIVE_TIMING',name,a['native_lag_NMI'],z['native_lag_NMI'],a['max_API_cycles'],z['max_API_cycles'],flush=True)
            save()
        assert len(q['cases'])==2 and all(H(Path(k).read_bytes())==v for k,v in q['bindings'].items())
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:580]
        raise
    finally:
        script.write_bytes(idle)
        target.write_bytes(installed)
        assert B.ROM.read_bytes()==target.read_bytes()==installed and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}
        save()
        print('RYU_TRIAL',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
