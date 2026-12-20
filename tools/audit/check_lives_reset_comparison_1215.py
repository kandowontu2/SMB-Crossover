"""Compare three builds on matching inputs and report roster-wide residuals."""
import json
from pathlib import Path
import check_lives_phase_cost_1215 as phase
import compose_lives_reset_only_1215 as isolated
import study_lives_mirror_palette_1215 as combined
import capture_lives_native_1214 as native

def read(entry,sha):
    r=entry['receipt']
    assert r['native_execution']['ROM_SHA256']==sha
    assert r['passed'] and r['controller_only'] and not r['script_RAM_writes']
    q=r['qm']
    assert q['name_matches_canonical_menu'] and q['stage_display_contract']['passed']
    assert r['menu_foot_pixels']['bounds'][3]==199 and r['menu_foot_pixels']['floor_matches_blue']
    assert len(q['stage_Main_costs'])>=4 and len(entry['images'])==2
    phases=q['controller_frame_phases']
    assert all(phases[p]['frames']>0 for p in phase.PHASES)
    return dict(frames=[phases[p]['input_free_frames'] for p in phase.PHASES],
                images=[i['SHA256'] for i in entry['images']])

def check():
    raw=native.T.B.ROM.read_bytes()
    builds=[raw]
    for module in (isolated,combined):
        image=module.compose(raw)
        assert module.inverse(image)==raw
        builds.append(image)
    hashes=list(map(native.T.H,builds))
    g=json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())['lives_native_foot']
    base,solo,trial=[g[h] for h in hashes]
    assert set(trial)==set(native.T.Q.R.PREV.roster(raw)) and len(trial)==101
    pairs={}
    changed=[]
    residuals={p:{} for p in phase.PHASES}
    for name,item in trial.items():
        obs=read(item,hashes[2])
        ref=base.get(name,g[phase.COMBINED][name])
        if obs['images']!=[i['SHA256'] for i in ref['images']]:
            changed.append(name)
        if name in solo:
            rows=[read(group[name],sha) for group,sha in zip((base,solo,trial),hashes)]
            assert all(row['images']==obs['images'] for row in rows)
            pairs[name]=[row['frames'] for row in rows]
        for p,count in zip(phase.PHASES,obs['frames']):
            if count:
                residuals[p][name]=count
    print('Hashes',hashes,'paired',pairs,'changed',changed,'installed controls',len(base))
    print('Clean',101-len(set().union(*residuals.values())))
    for p,rows in residuals.items():
        print(p,len(rows),sum(rows.values()),sorted(rows.items(),key=lambda row:-row[1])[:10])
    assert len(pairs)>=9 and not changed

if __name__=='__main__':
    check()
