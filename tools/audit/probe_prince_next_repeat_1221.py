"""Two fresh repeats plus the exact already-observed bundle start; no PNGs."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import compose_lives_next_1221 as Component
import probe_lives_shared_controls_1221 as Controls

ROOT=Path(__file__).resolve().parents[2]


def run(out):
    first_path=ROOT/'docs/qa/lives-next-native-1221.json';blob=first_path.read_bytes();first=json.loads(blob)
    assert first['passed']and len(first['controls'])==12
    baseline=json.loads((ROOT/'docs/qa/lives-next-baseline-1221.json').read_bytes())['controls']['PRINCE PERSIA']
    q=dict(passed=False,private_only=True,installable=False,full_goal_complete=False,PNG_files_retained=0,
        candidate_SHA256=first['candidate_SHA256'],parent_SHA256=Component.PARENT,
        composer_SHA256=Component.H(Path(Component.__file__).read_bytes()),producer_SHA256=Component.H(Path(__file__).read_bytes()),
        reused_first_run_receipt=dict(path=str(first_path.relative_to(ROOT)),SHA256=Component.H(blob)),
        runs=[first['controls']['PRINCE PERSIA']])
    for _ in range(2):
        with patch.object(Controls,'NAMES',('PRINCE PERSIA',)):result=Controls.run(out,Component)
        assert result['passed']and result['candidate_SHA256']==q['candidate_SHA256']
        q['runs'].append(result['controls']['PRINCE PERSIA'])
    q['checks']=[dict(pictures=row['image_hashes']==baseline['image_hashes'],
        names=row['menu_name_tiles']==baseline['menu_name_tiles']and row['stage_top_name_row']==baseline['stage_top_name_row'],
        same_card_interval=row['lives_to_stage_frames']==baseline['lives_to_stage_frames']==139,
        confirm_to_card_134=row['qm']['confirm_to_lives_frames']==134)for row in q['runs']]
    q['passed']=all(all(check.values())for check in q['checks'])
    data=(json.dumps(q,indent=2)+'\n').encode();(out/'receipt.json').write_bytes(data)
    (ROOT/'docs/qa/prince-next-repeat-1221.json').write_bytes(data)
    assert q['passed'],q['checks']
    print('PRINCE_NEXT_THREE_STARTS',q['candidate_SHA256'],[r['qm']['confirm_to_lives_frames']for r in q['runs']],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
