"""Qualification and installed-path checks for the visible cold loader."""
from pathlib import Path
import json
from unittest.mock import patch
import probe_bgm_private_1226 as private
import profile_boot_native_1214 as boot
from probe_bgm_private_1226 import H,PIN,observe
from study_bgm_layout_1226 import plan
import nightly_patch_guard_v1 as guard

QA=Path('docs/qa')
HEROES=(12,67,42,61,65,10,11,66,68,69,70,71,72,73,74,41)
SHA='2f3cbc9d756718ea6e313bd1be995d966661e20164fafaaac1bf639456654dd6'
ROM=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
SHARED=observe.Capture.T.B.SHARED
TARGET=SHARED/'candidate.nes'
SCRIPT=SHARED/'controller.lua'
OUT=Path('build/bgm-dpad-current-1225/capture')

def controller(image,z):
    labels={key:z[key] for key in ('LoadIfNeeded','Cold','Restore')}
    with patch.object(observe,'music_labels',return_value=(labels,{})):
        t,_=observe.controller(image,image,HEROES)
    t=t.replace('local portraitRow=nil','local portraitRow=nil;local loading=false')
    t=t.replace('local row=portraitRow;row.loader_entries',"""if name=='Cold' then loading=true elseif name=='Restore' then loading=false end
   local row=portraitRow;row.loader_entries""")
    t=t.replace('if portraitRow and portraitRow.stable>=3','if not loading and portraitRow and portraitRow.stable>=3')
    start=t.index("  operation('hero'..hero..'-Dpad-away'")
    end=t.index(' end\n portraitDiagnostic.observed_identity_references',start)
    t=t[:start]+"""
  local row=operation('play'..hero,{'a'},true)
  assert(row.after.playing~=0,'playing after cold load')
  row.lookup={};portraitRow=row
  row.listen=true
  wait(hero==10 and 240 or 90)
  row.listen=false;row.lookup=nil
  portraitRow=nil
  row.final_playing=rb(0x73cc)
""" + t[end:]
    t=t.replace("if portraitRow then observe('endFrame')end","""if portraitRow then
      observe('endFrame')
      if loading then
       local hash=2166136261
       for _,pixel in ipairs(emu.getScreenBuffer())do hash=hbyte(hash,pixel)end
       local row=portraitRow
       row.active_frames=row.active_frames+1
       if hash~=row.reference then row.changed=row.changed+1 end
      end
    end""")
    t=t.replace("row.before=observe('before-input')","""row.before=observe('before-input')
    row.reference=2166136261;row.changed=0;row.active_frames=0;row.audio=0;row.off=0
    for _,pixel in ipairs(emu.getScreenBuffer())do row.reference=hbyte(row.reference,pixel)end""")
    t=t.replace("local observedReferences={}", """emu.addMemoryCallback(guarded(function(a,v)
     if portraitRow and portraitRow.listen then portraitRow.audio=portraitRow.audio+1 end
    end),emu.callbackType.write,0x4000,0x400f)
    emu.addMemoryCallback(guarded(function(a,v)
     if portraitRow then local line=emu.getState()['ppu.scanline']; if line>=0 and line<240 then portraitRow.off=portraitRow.off+1 end end
    end),emu.callbackType.write,0x2001)
    local observedReferences={}""")
    return t


def verify(rom,image,z):
    assert H(image)==SHA and rom.read_bytes()==image
    idle=SCRIPT.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    try:
        result={}
        for name,text in [('boot',boot.controller(image)),('BGM',controller(image,z))]:
            SCRIPT.write_text(text,encoding='utf-8')
            run=observe.Capture.T.B.Native.run(SCRIPT,rom,OUT,SHA,180 if name=='boot' else 360,long_no_capture=name=='BGM')
            assert run['passed'],run['receipt'].get('reason')
            r=run['receipt']
            entry=result[name]=dict(controller=run['script_SHA256'],emulator=run['emulator_SHA256'])
            if name=='boot':
                entry.update(first_visible=r['boot']['first_visible'],title_ready=r['boot']['title_ready'])
                assert (entry['first_visible'],entry['title_ready'])==(5,427)
            else:
                assert len(r['results'])==16
                entry['rows']=[]
                print([(v['label'],v['audio'],v['final_playing'],v['changed'],v['off']) for v in r['results']],flush=True)
                for hero,row in zip(HEROES,r['results']):
                    summary={k:row[k] for k in ('label','active_frames','changed','off','blackout_frames','incomplete_visible_states','visible_PPU_accesses','audio')}
                    print(summary,flush=True)
                    assert row['before']['hero']==hero and row['loader_entries']['Cold']==1 and row['after']['playing']
                    assert row['active_frames']>0 and row['audio']>0 and row['final_playing']
                    assert not any(row[k] for k in ('changed','off','blackout_frames','incomplete_visible_states','visible_PPU_accesses'))
                    entry['rows'].append(summary)
        return result
    finally:
        SCRIPT.write_bytes(idle)


if __name__=='__main__':
    raw=ROM.read_bytes()
    assert H(raw)==PIN and TARGET.read_bytes()==raw
    data,z=private.trial(raw)
    try:
        TARGET.write_bytes(data)
        runs=verify(TARGET,data,z)
    finally:
        TARGET.write_bytes(raw)
    rec=dict(parent=PIN,candidate=SHA,runs=runs,scope='Cold title and 16 BGM starts with sustained APU activity. No listening or hardware claim.')
    (QA/'bgm-visible-qualification-1226.json').write_text(json.dumps(rec,indent=2)+'\n')

