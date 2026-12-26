"""Read-only BGM cold entry observations on the installed nightly."""
from pathlib import Path
import json
from unittest.mock import patch
import probe_bgm_avatar_lifecycle_1225 as observe
from check_bgm_bank_fit_1226 import PIN,H

def run():
    rom=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    raw=rom.read_bytes()
    assert H(raw)==PIN
    labels=dict(LoadIfNeeded=0xa3e5,Cold=0xa40f,Restore=0xa473)
    for name,prefix in zip(labels,('0878488a48','ad7907297b','6820c28068')):
        at=16+14*8192+(labels[name]&8191)
        assert raw[at:at+5].hex()==prefix
    script=observe.Capture.T.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    heroes=(12,67,42,61,65,10,11,66,68,69,70,71,72,73,74,41)
    with patch.object(observe,'music_labels',return_value=(labels,{})):
        text,_=observe.controller(raw,raw,heroes)
    text=text.replace('s.mask=hmask;', 's.shadowX=rb(0x742);s.shadowY=rb(0x743);s.shadowCTRL=rb(0x779);s.mask=hmask;')
    try:
        script.write_text(text,encoding='utf-8')
        result=observe.Capture.T.B.Native.run(script,rom,Path('build/bgm-dpad-current-1225/capture'),PIN,360,long_no_capture=True)
    finally:
        script.write_bytes(idle)
    rows=[]
    for r in result['receipt']['results']:
        if 'Cold' not in r['loader_entries']:
            assert r['blackout_frames']==0
            continue
        event=next(x for x in r['loader_points'] if x['name']=='Cold')
        s=r['states'][event['state']-1]
        row={k:s[k] for k in ('hero','mask','ctrl','shadowCTRL','shadowX','shadowY','chr_upper','last_CHR_set','hardware_CHR','logical_CHR','playing','command','reload','disable')}
        row.update(blackout=r['blackout_frames'],entry=event['point'])
        print(row['hero'],row['blackout'],row['hardware_CHR'][7::4],row['last_CHR_set'],flush=True)
        rows.append(row)
    assert len(rows)==16
    Path('docs/qa/bgm-cold-native-1226.json').write_text(json.dumps(dict(
        nightly=PIN,emulator=result['emulator_SHA256'],controller=result['script_SHA256'],
        scope='Baseline cold entries on installed nightly. No candidate.',rows=rows),indent=2)+'\n')

if __name__=='__main__':
    run()

