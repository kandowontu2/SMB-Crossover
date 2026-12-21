"""Root-only final bundle controls; one aggregate, no saved PNG files."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import compose_lives_next_1221 as Component
import probe_lives_shared_controls_1221 as Controls

ROOT=Path(__file__).resolve().parents[2]
NAMES=('MARIO','MINI MARIO','PRINCE PERSIA','MEGA MAN','SAMUS ARAN','LINK',
    'BURNS','SMITH','IRON','BEANS','ZELDA II LINK','OCTOPUS')


def run(out):
    rows={};bindings={}
    for name in('lives-incremental-match-controls-1221','cf-fallthrough-installed-1221','clear-current-installed-1221'):
        path=ROOT/'docs/qa'/(name+'.json');blob=path.read_bytes();old=json.loads(blob)
        assert old['passed']and old['candidate_SHA256']==Component.PARENT
        bindings[str(path.relative_to(ROOT))]=Component.H(blob)
        for key,value in old['controls'].items():
            if key in rows:assert all(rows[key][k]==value[k]for k in('image_hashes','menu_name_tiles','stage_top_name_row','lives_to_stage_frames'))
            rows[key]=value
    baseline=ROOT/'docs/qa/lives-next-baseline-1221.json'
    baseline.write_text(json.dumps(dict(passed=True,candidate_SHA256=Component.PARENT,controls=rows,source_receipts=bindings),indent=2)+'\n')
    raw=Controls.Lives.T.B.ROM.read_bytes();proof=Component.disjoint_proof(raw)
    with patch.object(Controls,'NAMES',NAMES):q=Controls.run(out,Component,baseline)
    q.update(private_only=True,installable=False,full_goal_complete=False,
        composer_SHA256=Component.H(Path(Component.__file__).read_bytes()),producer_SHA256=Component.H(Path(__file__).read_bytes()),
        baseline_source_receipts=bindings,disjoint_source_delta_proof=proof,
        scope='Twelve real fresh menu selections, exact final pictures/names/card intervals,24 physical stage frames and16 Main completions. Overall loading/idle lag remains open; source qualification and actual Downloads delivery are separate.')
    blob=(json.dumps(q,indent=2)+'\n').encode();(out/'receipt.json').write_bytes(blob)
    (ROOT/'docs/qa/lives-next-native-1221.json').write_bytes(blob)
    print('LIVES_NEXT_NATIVE',q['candidate_SHA256'],len(q['controls']),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
