"""Compact private UI checkpoint; no ROM copies and no delivery claim."""
import argparse,json
from hashlib import sha256
from pathlib import Path
import compose_delta_menu_checkpoint_1214 as C

H=lambda b:sha256(b).hexdigest()
EXPECTED='373fa1322093cdc2f5c3715d0b5670c8f79ce530c2c0ba6a6ec383db6eeca66f'


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert H(raw)==C.BASE,'Checkpoint source parent must still be installed'
    image=C.compose(raw);assert H(image)==EXPECTED and C.inverse(image)==raw
    native=json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())
    batches=native['BGM_navigation_batches_native'][EXPECTED];checked=[]
    fields=('chrome_changed_frames','render_disabled_endframes','visible_render_disable_writes',
        'visible_render_enable_writes','visible_PPU_writes','visible_PPU_reads')
    for first in range(0,72,12):
        key=f'{first}:{first+11}';q=batches[key]
        assert q['passed']and len(q['results'])==96
        assert all(not row.get(field,0)for row in q['results']for field in fields)
        checked.append(dict(range=key,samples=96,receipt_SHA256=H(json.dumps(q,sort_keys=True).encode()),
            counters={field:sum(row.get(field,0)for row in q['results'])for field in fields}))
    zelda=native['ZeldaII_workspace_native_1214']
    assert zelda['candidate']==EXPECTED and zelda['original_NSF_comparison']['passed']
    splash=native['native_visible_splash'][EXPECTED]
    assert splash['passed']and len(splash['images'])==4
    assert len({q['SHA256']for q in splash['images'][:3]})==1
    assert splash['receipt']['boot']['first_visible']==6
    feet=native['lives_native_foot'][EXPECTED];portraits={}
    for name in('MARIO','SMB1 BOWSER','RAPHAEL','VIC VIPER','QUICK MAN'):
        q=feet[name];r=q['receipt'];v=r['menu_foot_pixels'];state=r['qm']
        assert r['passed']and v['floor_matches_blue']and v['bounds'][3]==199
        assert state['name_matches_canonical_menu']and state['stage_display_contract']['passed']
        assert len(state['stage_Main_costs'])>=4
        portraits[name]=dict(passed=True,bounds=v['bounds'],floor_RGB=v['blue_frame_RGB'],
            native_images_SHA256=[im['SHA256']for im in q['images']],stage_Main_costs=state['stage_Main_costs'])
    source=json.loads(Path('build/shared-attribute-render-1214/receipt.json').read_bytes())
    delta=source['BGM_UI_delta_1214'];fence=source['BGM_UI_queue_fence_1214']
    assert delta['source_qualified']and fence['source_qualified']
    paths=[Path('tools/audit')/name for name in(
        'compose_delta_menu_checkpoint_1214.py','component_bgm_delta_queue_1214.py',
        'component_bgm_queue_fence_1214.py','component_bgm_remote_names_1214.py',
        'compose_menu_palette_budget_1214.py','compose_menu_preview_alignment_1214.py',
        'compose_menu_preview_floor_1214.py','audit_bgm_navigation_native_1214.py',
        'capture_lives_native_1214.py','qualify_zelda2_workspace_native_1214.py',
        'qualify_visible_splash_native_1214.py')]
    result=dict(image=EXPECTED,parent=C.BASE,installed=False,public_tester_updated=False,
        browser_journal=C.browser_journal(),source_files={str(p):H(p.read_bytes())for p in paths},
        BGM_navigation=dict(groups=72,samples=576,directions=['up','down','left','right'],
            playing_states=['stopped','playing'],batches=checked),
        ZeldaII=dict(candidate=EXPECTED,original_NSF_comparison=zelda['original_NSF_comparison']),
        splash=dict(boot=splash['receipt']['boot'],images_SHA256=[q['SHA256']for q in splash['images']]),
        alignment_native=portraits,
        source_proof_namespaces={key:H(json.dumps(source[key],sort_keys=True).encode())for key in('BGM_UI_delta_1214','BGM_UI_queue_fence_1214')},
        pending=['Remaining lives palettes/Thomas placement/ready gate','Character-select all-input flicker closure',
            'Full cold-loader optimization qualification','Final Downloads launch context and same-file Drive update'],
        scope='Exact private combined image only. Canonical all101 lives names and six portrait source/native proofs are retained separately. No completed overall goal, full character-select no-flicker or delivered-nightly claim.')
    out=a.output/'ui-menu-checkpoint-1215.json';out.write_text(json.dumps(result,indent=2)+'\n')
    print('PRIVATE_UI_CHECKPOINT',EXPECTED,'BGM576/Zelda1440/boot4/portraits5; not installed',flush=True)


if __name__=='__main__':main()
