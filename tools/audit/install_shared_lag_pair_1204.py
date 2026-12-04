"""Direct nightly replacement followed by exact actual-path native replay.

No backup files or release assets. On failure restore the parent held in
process memory, including the shared queue ROM; retain the failed receipt.
"""
from pathlib import Path
import json
import sys
from unittest.mock import patch

import run_shared_lag_pair_native_1204 as N

C=N.C
ROOT=N.ROOT
SOURCE=ROOT/'docs/qa/shared-lag-pair-source-1204.json'
PRIVATE=ROOT/'docs/qa/shared-lag-pair-private-native-1204.json'


if __name__=='__main__':
    proof=json.loads(SOURCE.read_bytes());private=json.loads(PRIVATE.read_bytes())
    assert proof['passed']and proof['qualification_complete']and proof['candidate_SHA256']==N.PIN
    assert private['passed']and private['candidate_SHA256']==N.PIN and not private['Downloads']
    for p,h in proof['bindings'].items():assert C.H(Path(p).read_bytes())==h,p
    raw=C.ROM.read_bytes();assert C.H(raw)==C.PARENT
    image=C.compose(raw);assert C.H(image)==N.PIN and C.inverse(image)==raw
    target,script=N.SHARED/'candidate.nes',N.SHARED/'controller.lua'
    assert set(N.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    previous=script.read_bytes();guard=N.check(C.ROM);assert not guard['matching_patch_files']
    report=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=N.PIN,
        source_proof=dict(path=SOURCE.relative_to(ROOT).as_posix(),SHA256=C.H(SOURCE.read_bytes())),
        private_proof=dict(path=PRIVATE.relative_to(ROOT).as_posix(),SHA256=C.H(PRIVATE.read_bytes())),
        pre_patch_guard=guard,source_SHA256={Path(m.__file__).relative_to(ROOT).as_posix():C.H(Path(m.__file__).read_bytes())for m in(C,N)},
        installer_SHA256=C.H(Path(__file__).read_bytes()),no_backups=True,no_releases=True,captures=0,
        scope='FF/Rogue CPU reductions with eight actual Downloads opening replays identical to private scripts/results. Native Rogue14→11lag; FF64/96 unchanged. Broader lag/stage/powerup goals remain unfinished.')
    try:
        C.ROM.write_bytes(image);target.write_bytes(image)
        assert C.ROM.read_bytes()==target.read_bytes()==image
        report['post_patch_guard']=N.check(C.ROM)
        assert not report['post_patch_guard']['matching_patch_files']
        report['installed']=True
        with patch.object(sys,'argv',[N.__file__,'--downloads']):N.main()
        actual=json.loads(N.OUT.read_bytes());report['actual_native']=actual
        assert actual['passed']and actual['Downloads']
        assert [c['name']for c in actual['cases']]==[c['name']for c in private['cases']]
        for a,b in zip(actual['cases'],private['cases']):
            assert a['result']['receipt_SHA256']==b['result']['receipt_SHA256'],('Actual native result',a['name'])
            assert a['result']['script_SHA256']==b['result']['script_SHA256'],('Actual controller bytes',a['name'])
        assert C.ROM.read_bytes()==target.read_bytes()==image
        report['final_patch_guard']=N.check(C.ROM)
        assert not report['final_patch_guard']['matching_patch_files']
        report['passed']=True
    except BaseException as e:
        report['failure']=repr(e)
        if N.OUT.exists():report.setdefault('actual_native',json.loads(N.OUT.read_bytes()))
        C.ROM.write_bytes(raw);target.write_bytes(raw);report['installed']=False
        assert N.check(C.ROM)==guard
        raise
    finally:
        script.write_bytes(previous)
        N.OUT.write_text(json.dumps(report,separators=(',',':'))+'\n')
        assert set(N.SHARED.iterdir())=={target,script,N.OUT}
        print('SHARED_LAG_DELIVERY '+json.dumps(dict(passed=report['passed'],installed=report['installed'],
            SHA256=C.H(N.OUT.read_bytes()))),flush=True)
