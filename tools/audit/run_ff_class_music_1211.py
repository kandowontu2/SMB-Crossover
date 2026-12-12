"""Controller-only FF class music checks, using the shared Mesen queue."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch
import compose_ff_class_music_1211 as C
import run_ff_music_native_1211 as N

PIN = '470ba0d6115bb0a65901cdf27979ecda68fb81e2bc1196ec0aefe0fca5ca756d'
OUT = C.ROOT/'build/ff-class-music-native-1211/receipt.json'


def run(mode, out=OUT):
    source = {str(Path(p).resolve()):C.H(Path(p).read_bytes()) for p in
              (__file__, C.__file__, N.__file__, N.Base.__file__, N.Base.Native.__file__)}
    assert C.H(C.compose(C.parent())) == PIN
    if mode == 'downloads':
        assert C.H(N.Base.ROM.read_bytes()) == PIN
    report = dict(passed=False, candidate_SHA256=PIN, parent_SHA256=C.PARENT,
                  mode=mode, cases=[], bindings=source, captures=0)
    def save():
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report,separators=(',',':'))+'\n')
    def consume(menu):
        q = json.loads(out.read_bytes())
        assert q['passed'] and q['candidate_SHA256'] == PIN and q['mode'] == mode
        for item in q['cases']:
            result = item['result']
            obs = result.pop('receipt')
            case = dict(name=item['name'], result=result, original_source=item['original_source'])
            report['cases'].append(case)
            calls = obs['ff']['calls']
            if menu:
                assert len(obs['results']) == 41
                case['rows'] = obs['results']
                for i in range(4):
                    group = [v for v in calls if v['hero'] == 37+i]
                    requested = [v['regs'][0] for v in group if v['kind']=='init']
                    assert requested == [C.track(i,1)], ('Menu class',i,requested)
                    row = obs['results'][37+i]
                    assert row['ticks']==row['nmis'] and row['static_frames']==30
            else:
                assert obs['script_RAM_writes']==0 and obs['measured_Main']==64
                i = C.NAMES.index(item['name'])
                requested = [v['regs'][0] for v in calls if v['kind']=='init']
                assert requested and set(requested) == {C.track(i,1)}, (i,requested)
                case.update(requested=requested, ground=C.TRACKS[requested[0]],lag=obs['native_lag_NMI'])
            save()
    try:
        with patch.multiple(N, C=C, OUT=out, MENU_OUT=out):
            for menu in (False,True):
                N.run(mode,C.NAMES,menu)
                consume(menu)
        assert all(C.H(Path(p).read_bytes())==h for p,h in source.items())
        assert len(report['cases'])==5
        report['passed']=True
    except BaseException as error:
        report['failure']=repr(error)
        if out.exists():
            prior=json.loads(out.read_bytes())
            report['last_result']=dict(error=prior.get('failure'),cases=[v.get('name') for v in prior.get('cases',[])])
        raise
    finally:
        save()
    return report


if __name__=='__main__':
    run('candidate')
