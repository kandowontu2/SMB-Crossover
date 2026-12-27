"""Paired native gameplay pictures for the Mode8-only IRQ gate."""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import qualify_deferred_music_native_1226 as N
import component_bgm_irq_gate_1226 as G
H=lambda b:sha256(b).hexdigest()

def verify(names=('MARIO','CELESTE MARIO','SMB3 MARIO')):
    raw=N.Lives.T.B.ROM.read_bytes();records,info=G.plan(raw);image=G.apply(raw,records)
    original=N.Lives.controller
    def controller(*args,**kwargs):
        text=original(*args,**kwargs)
        marker="finish(true,'Actual lives screen through first four ordinary stage Main completions; intentional timer hold reported separately')"
        assert text.count(marker)==1
        code="local h=2166136261;for _,v in ipairs(emu.getScreenBuffer())do h=((h~v)*16777619)&0xffffffff end;qm.stage_pixel_hash=h;"
        return text.replace(marker,code+marker)
    with patch.object(N.Lives,'controller',controller):
        before=N.verify_game(raw,names=names,receipt_name='bgm-irq-gameplay-baseline-1226.json')
        after=N.verify_game(image,names=names,receipt_name='bgm-irq-gameplay-trial-1226.json')
    rows=[]
    for name in names:
        a,b=before['rows'][name],after['rows'][name]
        aq,bq=a['receipt']['qm'],b['receipt']['qm']
        assert aq['stage_pixel_hash']==bq['stage_pixel_hash'],(name,'Stage picture differs',aq['stage_pixel_hash'],bq['stage_pixel_hash'])
        assert [r['SHA256']for r in a['images']]==[r['SHA256']for r in b['images']],(name,'Menu/lives picture differs')
        assert aq['stage_top_name_row']==bq['stage_top_name_row']
        rows.append(dict(name=name,stage_pixel_hash=aq['stage_pixel_hash'],
            menu_lives_picture_hashes=[r['SHA256']for r in a['images']],passed=True))
    report=dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),rows=rows,
        source_SHA256=H(Path(__file__).read_bytes()),component=info,
        scope='Paired real controller starts, exact menu/lives PNG hashes and entire settled initial stage pixel hashes. No full-stage or hardware raster claim.')
    Path('docs/qa/bgm-irq-gameplay-1226.json').write_text(json.dumps(report,separators=(',',':'))+'\n')
    print('IRQ_NATIVE_HUD',report['candidate_SHA256'],rows,flush=True)
    return report

if __name__=='__main__':verify()
