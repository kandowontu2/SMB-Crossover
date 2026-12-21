"""Root-only private comparison; retain changed timing instead of losing evidence."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import probe_lives_shared_controls_1221 as Controls
import component_jay_quota92_current_1221 as Component
import probe_jay_fifo_visible_1215 as Visible

ROOT=Path(__file__).resolve().parents[2]


def run(out):
    path=out/'receipt.json'
    previous=json.loads(path.read_bytes())if path.exists()else None
    before=json.loads((ROOT/'docs/qa/music-entry-match-1221.json').read_bytes())
    controls={};comparisons={}
    for name in('JAY MCCRAY','STEVE HERMANN'):
        child=Visible.run(out,Component,name,save_images=False)
        controls[name]=child
        parent=before['controls'][name]
        state=child['receipt']['qm'];phase=state['controller_frame_phases']
        exact=dict(menu=child['image_hashes'][0]==parent['image_hashes'][0],
            ready_card=child['image_hashes'][-1]==parent['image_hashes'][-1],
            names=state['menu_name_tiles']==parent['menu_name_tiles']and state['stage_top_name_row']==parent['stage_top_name_row'])
        timings=dict(parent_first_stage_frame=parent['first_stage_frame'],child_first_stage_frame=state['first_stage_frame'],
            extra_wait_frames=state['first_stage_frame']-parent['first_stage_frame'],parent_input=parent['phase_input'],child_input=phase)
        comparisons[name]=dict(display_exact=exact,timing=timings,unchanged_stage_misses=phase['stage']['input_free_frames']==parent['phase_input']['stage']['input_free_frames'])
    q=dict(private_only=True,installable=False,goal_complete=False,baseline_SHA256=before['candidate_SHA256'],
        parent_SHA256=next(iter(controls.values()))['parent_SHA256'],candidate_SHA256=next(iter(controls.values()))['candidate_SHA256'],controls=controls,
        comparisons=comparisons,producer_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
        comparison_note='Pictures and canonical names must match. Total wait and missed-input counts are reported separately; a longer responsive wait is not a speedup.')
    if previous:q['superseded_generic_observer']=dict(passed=previous.get('passed'),comparisons=previous.get('comparisons'),
        reason='The generic eight-visible-frame observer captured the intentionally hidden unfinished portrait. This run waits for the real job128 readiness and captures settled loading pixels independently.')
    q['display_comparison_passed']=all(all(c['display_exact'].values())for c in comparisons.values())
    checks=('native_controller_passed','no_script_RAM_writes','three_images','early_text','early_timer_held','early_hardware_OAM_hidden','no_visible_PPU_source_reads','final_card_exact','loading_lives_no_missed_inputs','visible_lives_no_missed_inputs','loading_text_pixels_exact','loading_crop_stable')
    q['passed']=q['display_comparison_passed']and all(all(c['checks'][k]for k in checks)for c in controls.values())and all(c['unchanged_stage_misses']for c in comparisons.values())
    blob=(json.dumps(q,indent=2)+'\n').encode();(out/'receipt.json').write_bytes(blob)
    (ROOT/'docs/qa/jay-quota92-current-native-1221.json').write_bytes(blob)
    assert q['passed'],comparisons
    print('PRIVATE_QUOTA92_COMPARISON',comparisons,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
