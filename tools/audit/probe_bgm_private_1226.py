"""Private bounded experiment. Never install this image.

Tests temporal reuse of the reset reader's existing 128 byte cache for the
same CHR read function after bootstrap retirement. No persistent reservation.
"""
from pathlib import Path
from unittest.mock import patch
import json
from probe_bgm_cold_entry_1226 import observe,PIN,H
import study_bgm_layout_1226 as layout

def trial(raw):
    assert H(raw)==PIN
    cpu=json.loads(Path('docs/qa/bgm-layout-cpu-1226.json').read_bytes())
    assert cpu['parent']==PIN and len(cpu['rows'])==16
    grant=json.loads(Path('docs/qa/visible-boot-splash-grant-1214.json').read_bytes())
    assert grant['physical_RAM4_C_view']['cache_half_open']==[0xdf68,0xdfe8]
    assert layout.SOURCE.count('$3000,x')==2
    with patch.object(layout,'SOURCE',layout.SOURCE.replace('$3000,x','$df68,x')):
        obj=layout.plan(raw)
    ext=obj['images']
    out=bytearray(raw)
    for k,at in [('LOAD',0xa3e5),('SUN',0xa4f6)]:
        start=16+14*8192+at-0xa000
        out[start:start+len(ext[k])]=ext[k]
    packet=ext['EXT'].ljust(466,b'\0')+ext['AUX'].ljust(25,b'\0')[::-1]+ext['SPLIT'][::-1]
    at=1048592+493*1024+512
    assert len(packet)==510
    out[at:at+510]=packet
    assert out[1048592+743*1024:]==raw[1048592+743*1024:]
    return bytes(out),obj['symbols']

def run(heroes):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    image,z=trial(raw)
    labels={key:z[key] for key in ('LoadIfNeeded','Cold','Restore')}
    with patch.object(observe,'music_labels',return_value=(labels,{})):
        text,_=observe.controller(image,raw,heroes)
    text=text.replace('local portraitRow=nil','local portraitRow=nil;local loading=false')
    text=text.replace('local row=portraitRow;row.loader_entries',"""if name=='Cold' then loading=true elseif name=='Restore' then loading=false end
   local row=portraitRow;row.loader_entries""")
    text=text.replace('if portraitRow and portraitRow.stable>=3','if not loading and portraitRow and portraitRow.stable>=3')
    text=text.replace("if portraitRow then observe('endFrame')end","""if portraitRow then
      observe('endFrame')
      if loading then
       local hash=2166136261
       for _,pixel in ipairs(emu.getScreenBuffer())do hash=hbyte(hash,pixel)end
       local row=portraitRow
       row.active_frames=(row.active_frames or 0)+1
       if hash~=row.reference then row.changed=(row.changed or 0)+1 end
      end
    end""")
    text=text.replace("row.before=observe('before-input')","""row.before=observe('before-input')
    row.reference=2166136261
    for _,pixel in ipairs(emu.getScreenBuffer())do row.reference=hbyte(row.reference,pixel)end""")
    root=observe.Capture.T.B.SHARED
    script=root/'controller.lua'
    rom=root/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and rom.read_bytes()==raw
    try:
        rom.write_bytes(image)
        script.write_text(text,encoding='utf-8')
        r=observe.Capture.T.B.Native.run(script,rom,Path('build/bgm-dpad-current-1225/capture'),H(image),360,long_no_capture=True)
    finally:
        script.write_bytes(idle)
        rom.write_bytes(raw)
    rows=[]
    for item in r['receipt']['results']:
        if 'Cold' in item['loader_entries'] or item['blackout_frames'] or item['incomplete_visible_states']:
            row={k:item.get(k,0) for k in ('label','active_frames','changed','blackout_frames','incomplete_visible_states','visible_PPU_accesses')}
            row['playing']=item['after']['playing']
            rows.append(row)
            print(row,flush=True)
    ok=len(rows)==len(heroes) and all(v['active_frames'] and v['playing'] and
        not any(v[k] for k in ('changed','blackout_frames','incomplete_visible_states','visible_PPU_accesses')) for v in rows)
    q=dict(parent=PIN,private=H(image),emulator=r['emulator_SHA256'],controller=r['script_SHA256'],
        scope='Private cold starts. No installation or production lease. No gameplay speed qualification.',passed=bool(ok),rows=rows)
    Path('docs/qa/bgm-private-native-1226.json').write_text(json.dumps(q,indent=2)+'\n')
    assert ok

if __name__=='__main__':
    import sys
    run(tuple(map(int,sys.argv[1:])))
