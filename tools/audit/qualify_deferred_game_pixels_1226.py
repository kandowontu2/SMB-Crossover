"""Compare actual gameplay pixels for an isolated NMI change.

The caller supplies both complete images. No ROM is installed and no IRQ
experiment is composed here. Existing menu/lives images remain in memory.
"""
from pathlib import Path
from unittest.mock import patch
import json
import qualify_deferred_music_native_1226 as N


def verify(before,after,*,names=('MARIO','CELESTE MARIO','SMB3 MARIO'),
           receipt_name='deferred-menu-IRQ-game-pixels-1226.json'):
    original=N.Lives.controller
    def controller(*args,**kwargs):
        text=original(*args,**kwargs)
        condition='#qm.stage_Main_costs>=4'
        assert text.count(condition)==1
        text=text.replace(condition,'#qm.stage_Main_costs>=36',1)
        marker="finish(true,'Actual lives screen through first four ordinary stage Main completions; intentional timer hold reported separately')"
        assert text.count(marker)==1
        capture="local h=2166136261;for _,v in ipairs(emu.getScreenBuffer())do h=((h~v)*16777619)&0xffffffff end;qm.stage_pixel_hash=h;"
        return text.replace(marker,capture+marker.replace('first four','first 36'),1)
    stem=receipt_name.removesuffix('.json')
    with patch.object(N.Lives,'controller',controller):
        baseline=N.verify_game(before,names=names,roster_source=before,
            receipt_name=stem+'-baseline.json')
        trial=N.verify_game(after,names=names,roster_source=before,
            receipt_name=stem+'-trial.json')
    rows=[]
    for name in names:
        a,b=baseline['rows'][name],trial['rows'][name]
        aq,bq=a['receipt']['qm'],b['receipt']['qm']
        assert aq['stage_pixel_hash']==bq['stage_pixel_hash'],(name,'Gameplay pixels differ')
        assert [i['SHA256']for i in a['images']]==[i['SHA256']for i in b['images']],(name,'Menu/lives pixels differ')
        assert aq['stage_top_name_row']==bq['stage_top_name_row']
        rows.append(dict(name=name,passed=True,stage_pixel_hash=aq['stage_pixel_hash'],
            menu_lives_SHA256=[i['SHA256']for i in a['images']],
            completed_stage_Main_updates=[len(aq['stage_Main_costs']),len(bq['stage_Main_costs'])]))
    report=dict(passed=True,parent_SHA256=N.H(before),candidate_SHA256=N.H(after),rows=rows,
        source_SHA256=N.H(Path(__file__).read_bytes()),
        scope='Paired controller-only menu/lives starts and full gameplay pixel hashes after 36 ordinary Main updates. No full-stage or hardware-raster claim.')
    Path('docs/qa',receipt_name).write_text(json.dumps(report,separators=(',',':'))+'\n')
    print('DEFERRED_GAME_PIXELS',report['candidate_SHA256'],rows,flush=True)
    return report
