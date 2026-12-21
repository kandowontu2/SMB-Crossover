"""Root-only seventeen-launch adapter; retain original baseline provenance."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import probe_lives_shared_controls_1221 as Probe
import component_music_pair_copy_funded_1221 as Component

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
BASELINE=ROOT/'docs/qa/music-literal-batch-native-1221.json'
BASELINE_SHA='48cc5df48d61aba61c8b7fbd3d207c1b7eeaefd21f04ec9239f532dd917dd831'
NAMES=('MARIO','SUNNY','BURNS','MINI MARIO','GRANT','SYPHA','ALUCARD',
       'CELESTE MARIO','ARTHUR','GETSU FUMA','SHINOBI','JAY MCCRAY',
       'STEVE HERMANN','MR GIMMICK','SONIC','SUPER SONIC','GB PIT')


def run(out):
    blob=BASELINE.read_bytes();assert H(blob)==BASELINE_SHA
    baseline=json.loads(blob);assert baseline['passed']and set(baseline['controls'])==set(NAMES)
    assert baseline['candidate_SHA256']=='eb201b4054cd091ac5a72ebd9c299730454b1b9c4dc263d6b89bb27a9f3287b5'
    with patch.object(Probe,'NAMES',NAMES):result=Probe.run(out,Component,BASELINE)
    result.update(observer_wrapper_SHA256=H(Path(__file__).read_bytes()),
        expected_control_names=list(NAMES),baseline_receipt_SHA256=BASELINE_SHA,
        baseline_scope='Retained measured EB controls; actual new parent is E55. No E55 baseline rerun or relabelling.',
        prior_attempts=[dict(stage='wrong_default_roster_before_baseline_compare',unified_session_id=43696,
            exit_code=1,error="KeyError: PRINCE PERSIA",completed_launches=7,
            comparison_completed=False,retained_native_result=False,
            scope='Prior command transcript only; seven default-roster launches completed before the baseline lookup failed. No native pass receipt was produced.')])
    (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    assert H(BASELINE.read_bytes())==BASELINE_SHA
    print('PAIR_NATIVE_17_PASSED',Component.CHILD,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
