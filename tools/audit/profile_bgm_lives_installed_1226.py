"""Profile actual installed menu -> lives -> stage without retaining captures."""
from qualify_bgm_quick_1226 import Q,SHA,lives
import json
C=lives.C
NAMES=('MARIO','SUNNY','BURNS','MINI MARIO','GRANT','SYPHA','ALUCARD','CELESTE MARIO','ARTHUR',
       'GETSU FUMA','SHINOBI','JAY MCCRAY','STEVE HERMANN','MR GIMMICK','SONIC','SUPER SONIC','GB PIT')
def run():
    raw=Q.ROM.read_bytes()
    assert Q.H(raw)==SHA and Q.TARGET.read_bytes()==raw
    roster=C.T.Q.R.PREV.roster(raw)
    assert set(NAMES)<=set(roster)
    idle=Q.SCRIPT.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    out=Q.QA/'bgm-lives-installed-1226.json'
    rows={}
    try:
        for name in NAMES:
            text=C.controller(raw,roster[name],transition=True,settled=True)
            hook="""
local readingMusic=false
for _,point in ipairs({0xa41a,0xa40f})do
 emu.addMemoryCallback(guarded(function(a)
  local p=emu.convertAddress(a)
  if not lifeArmed or not p or p.memType~=emu.memType.nesPrgRom or p.address//8192~=14 then return end
  if a==0xa41a then
   readingMusic=true;qm.songBegin=emu.getState()['cpu.cycleCount']
  elseif readingMusic then
   readingMusic=false;qm.songCycles=emu.getState()['cpu.cycleCount']-qm.songBegin
  end
 end),emu.callbackType.exec,point)
end
"""
            at=text.rindex('emu.addEventCallback(')
            text=text[:at]+hook+text[at:]
            text=text.replace(' if lifeArmed then\n  local phase=',""" if readingMusic and not controllerRead then qm.songMissing=(qm.songMissing or 0)+1 end
 if lifeArmed then
  local phase=""")
            assert 'qm.songMissing=' in text
            Q.SCRIPT.write_text(text,encoding='utf-8')
            r=C.T.B.Native.run(Q.SCRIPT,Q.ROM,Q.OUT,SHA,180)
            assert r['passed'],(name,r['receipt'].get('reason'))
            m=r['receipt']['qm']
            assert C.stage_display_contract(name,roster[name],m['menu_name_tiles'],m['stage_top_name_row'],m['stage_hud_values'])['passed']
            row=dict(controller=r['script_SHA256'],entry=m['confirm_to_lives_frames'],exit=m['lives_to_stage_frames'],
                phases=m['controller_frame_phases'],music_cycles=m.get('songCycles',0),music_missed_inputs=m.get('songMissing',0),
                images=[v['SHA256'] for v in r['images']])
            rows[name]=row
            print(name,row['entry'],row['music_missed_inputs'],flush=True)
            out.write_text(json.dumps(dict(nightly=SHA,emulator=r['emulator_SHA256'],complete=len(rows)==len(NAMES),rows=rows,
                scope='Actual installed launches. Physical frames include setup and timer. Music input-free frames count end-of-frame cold spans lacking reads.'),indent=2)+'\n')
    finally:
        Q.SCRIPT.write_bytes(idle)
if __name__=='__main__':
    run()
