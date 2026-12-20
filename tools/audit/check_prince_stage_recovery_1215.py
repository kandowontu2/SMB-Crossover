"""Run the existing five-stage lifetime and fault fixtures against the new pair."""
import json
import sys
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import check_prince_stage_pages_1215 as gate
import qualify_prince_byte_lifetime_1215 as lifetime
import qualify_prince_byte_mount_faults_1215 as mount
import qualify_prince_byte_restore_faults_1215 as faults

build=gate.build

class Receipt:
    def __truediv__(self,name):
        assert name=='receipt.json'
        return self
    def read_bytes(self):
        return b'{}'
    def write_text(self,text):
        self.result=json.loads(text)

def run(name):
    raw=gate.I.T.ROM.read_bytes()
    parent=build.H(raw)
    assert parent=='dadb04cf7958196ea2eed50f708340f2ae59c90a8bf8ef3b751957ad5c8b80bb'
    data=json.loads(gate.OUT.read_bytes())
    q=data['prince_stage_pages_1215']
    assert q['parent']==parent and q['image']==build.H(build.compose(raw))
    assert q['source']==build.H(Path(build.__file__).read_bytes())
    fixture=dict(lifetime=lifetime,mount=mount,faults=faults)[name]
    trial=SimpleNamespace(Build=build.codec.Build,P=build.P,H=build.H,compose=build.compose,
                          inspect=build.inspect,__file__=build.__file__)
    with patch.object(fixture,'Change',trial),patch.object(trial.Build.C,'INSTALLED',parent),patch.object(gate.I.Base,'Transport',gate.I.Transport),patch.object(gate.I.Cold.C,'compatibility',trial.Build.compatibility):
        result=fixture.run(Receipt())
    assert result['passed'] and result['candidate_SHA256']==q['image']
    q[name]=result
    gate.OUT.write_text(json.dumps(data))

if __name__=='__main__':
    for arg in sys.argv[1:]:
        run(arg)
