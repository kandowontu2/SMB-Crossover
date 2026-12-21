"""Exact final bundle: repeat Prince starts and compare original display."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import probe_lives_shared_controls_1221 as Controls
import compose_lives_incremental_match_1221 as Component

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()


def run(out):
    source=json.loads((ROOT/'build/prince-match-cursor-1221/receipt.json').read_bytes())['stack_revision']['source_qualification']
    assert source['passed']and source['source_hashes']['study_prince_match_stack_1221.py']==H(Path(Component.Match.__file__).read_bytes())
    assert json.loads((ROOT/'docs/qa/music-token-copy-1221.json').read_bytes())['qualified']
    baseline=json.loads((ROOT/'docs/qa/shared-chr-lives-1221.json').read_bytes())['controls']['PRINCE PERSIA']
    result=dict(passed=False,source_SHA256=H(Path(__file__).read_bytes()),
        component_SHA256=H(Path(Component.__file__).read_bytes()),runs=[],PNG_files_retained=0,
        baseline_confirm_to_lives_frames=baseline['qm']['confirm_to_lives_frames'],installed_unchanged=True)
    try:
        for index in range(3):
            with patch.object(Controls,'NAMES',('PRINCE PERSIA',)):
                observed=Controls.run(out,Component)
            q=observed['controls']['PRINCE PERSIA'];qm=q['qm']
            checks=dict(native_passed=observed['passed'],canonical_display=q['display']['passed'],
                pictures_exact=q['image_hashes']==baseline['image_hashes'],
                lives_interval_unchanged=q['lives_to_stage_frames']==baseline['lives_to_stage_frames'],
                faster_than_Y_cursor=qm['confirm_to_lives_frames']<140,
                fewer_precard_misses=qm['controller_frame_phases']['before_lives']['input_free_frames']<
                    baseline['qm']['controller_frame_phases']['before_lives']['input_free_frames'])
            result['runs'].append(dict(checks=checks,candidate_SHA256=observed['candidate_SHA256'],
                parent_SHA256=observed['parent_SHA256'],control=q))
            assert all(checks.values()),checks
            print('PRINCE_MATCH_NATIVE',index+1,qm['confirm_to_lives_frames'],checks,flush=True)
        result['passed']=True
    finally:
        out.mkdir(parents=True,exist_ok=True)
        (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
