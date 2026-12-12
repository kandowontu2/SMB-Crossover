"""Correct the cold fixture boundary for held DW V2 owner/admission review.

The authenticated start helper already runs several opening Main/NMI calls.
Exclude those bootstrap calls from the finite post-start observer counters;
ownership then deliberately reacquires before its five measured NMIs.
"""
import json
from pathlib import Path
import sys
from unittest.mock import patch

import continue_darkwing_joint_v2_review_1211 as Run

SELF=Path(__file__).resolve();SHA=Run.C.H(SELF.read_bytes())
BASE_SHA='31954e6b1f6e20ea404cd9376314dc56427dd108e1e1ccc51056a97e9fd9883b'


def main():
    # The original continuation source and all retained stage writers remain
    # checked even though this fixture adapter becomes the current writer.
    old_path=Run.SELF;old_sha=Run.LOADED;assert old_sha==BASE_SHA
    out=Run.V.OUT;q=json.loads(out.read_bytes());Run.bindings(q)
    history=q.setdefault('continuation_history',[])
    history.append(dict(receipt_SHA256=Run.C.H(out.read_bytes()),
        bindings=q.get('continuation_bindings',{}),
        stages_SHA256={name:Run.digest(value)for name,value in q['stages'].items()},
        fixture_failure=q.get('failure'),
        correction='Exclude start() bootstrap observer calls; owner fixture forces fresh post-start reacquisition. Production bytes unchanged.'))
    q['continuation_bindings'][str(SELF.relative_to(Run.C.ROOT)).replace('\\','/')]=SHA
    out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    original_bindings=Run.bindings
    def verify_all(value):
        count=original_bindings(value)
        for row in value.get('continuation_history',[]):
            for name,h in row['bindings'].items():assert Run.C.H((Run.C.ROOT/name).read_bytes())==h
        assert Run.C.H(old_path.read_bytes())==old_sha
        return len({*value.get('bindings',{}),*value.get('continuation_bindings',{}),
            *(name for row in value.get('continuation_history',[])for name in row['bindings'])})
    Run.bindings=verify_all;Run.SELF=SELF;Run.LOADED=SHA
    start=Run.T.Q.P.start
    def cold_start(image,name):
        recorder,watch=Run.CPU.recorder,Run.CPU.watch
        Run.CPU.recorder=Run.CPU.watch=None
        try:m=start(image,name)
        finally:Run.CPU.recorder,Run.CPU.watch=recorder,watch
        if '--stage'in sys.argv and sys.argv[sys.argv.index('--stage')+1]=='owner'and name=='DARKWING DUCK':
            Run.T.N.put(m,XgAudioCharacter=255)
        return m
    with patch.object(Run.T.Q.P,'start',cold_start):Run.main()


if __name__=='__main__':main()
