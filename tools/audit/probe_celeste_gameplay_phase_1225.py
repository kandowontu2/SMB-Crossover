"""Root native Celeste lives-to-gameplay audio/NMI phase measurement."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import capture_lives_native_1214 as C
import plan_celeste_dmc_entry_1225 as Component

H=lambda b:sha256(b).hexdigest()


def controller(image,row):
    text=C.controller(image,row,transition=True,settled=True)
    old='#qm.stage_Main_costs>=4';assert text.count(old)==1
    text=text.replace(old,'#qm.stage_Main_costs>=260',1)
    text=text.replace('first four ordinary stage Main completions','260 ordinary stage Main completions')
    marker='local task=coroutine.create(function()'
    assert text.count(marker)==1
    watcher='''
local audioDepth=0;local audioStarts={};local audioLastReturn=nil
qm.audio_phase={stage_NMI_entries=0,stage_NMI_returns=0,max_stage_NMI_depth=0,
 max_stage_NMI_cycles=0,min_stage_return_to_next_NMI_cycles=1000000000,
 stage_host_calls=0,host_I0=0,host_I1=0}
emu.addMemoryCallback(guarded(function()
 audioDepth=audioDepth+1;audioStarts[audioDepth]=emu.getState()['cpu.cycleCount']
 if qm.first_stage_frame then
  local d=qm.audio_phase;d.stage_NMI_entries=d.stage_NMI_entries+1
  d.max_stage_NMI_depth=math.max(d.max_stage_NMI_depth,audioDepth)
  if audioLastReturn then d.min_stage_return_to_next_NMI_cycles=math.min(
   d.min_stage_return_to_next_NMI_cycles,audioStarts[audioDepth]-audioLastReturn)end
 end
end),emu.callbackType.exec,NMI_ENTRY)
emu.addMemoryCallback(guarded(function()
 assert(audioDepth>0,'Actual NMI return')
 local cycle=emu.getState()['cpu.cycleCount']
 if qm.first_stage_frame then
  local d=qm.audio_phase;d.stage_NMI_returns=d.stage_NMI_returns+1
  d.max_stage_NMI_cycles=math.max(d.max_stage_NMI_cycles,cycle-audioStarts[audioDepth])
 end
 audioStarts[audioDepth]=nil;audioDepth=audioDepth-1;audioLastReturn=cycle
end),emu.callbackType.exec,0xe40f)
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if qm.first_stage_frame and p and p.memType==emu.memType.nesWorkRam and p.address==6*8192+0x1b00 then
  local d=qm.audio_phase;d.stage_host_calls=d.stage_host_calls+1
  if emu.getState()['cpu.ps']&4==0 then d.host_I0=d.host_I0+1 else d.host_I1=d.host_I1+1 end
 end
end),emu.callbackType.exec,0xdb00)
'''
    bundle=C.Menu.E.W.Symbols.bundle()
    watcher=watcher.replace('NMI_ENTRY',str(C.Menu.E.W.address(bundle,'NonMaskableInterrupt')))
    return text.replace(marker,watcher+'\n'+marker,1)


def main(a):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert H(raw)==Component.PIN
    records,_=Component.local_records(raw);image=Component.apply(raw,records)
    assert Component.apply(image,records,True)==raw
    row=C.T.Q.R.PREV.roster(raw)['CELESTE MARIO']
    target=C.T.B.SHARED/'candidate.nes';script=C.T.B.SHARED/'controller.lua';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        target.write_bytes(image);script.write_text(controller(image,row),encoding='utf-8')
        r=C.T.B.Native.run(script,target,a.output/'capture',H(image),180)
    finally:script.write_bytes(idle);target.write_bytes(raw)
    q=dict(passed=False,source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),
        receipt=r['receipt'],script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],
        image_SHA256=[H(__import__('base64').b64decode(x['base64']))for x in r['images']],
        scope='Actual Celeste selection/lives and260 idle gameplay Main completions. Phase bounds describe this normal initialized run only; no global zero-lag or arbitrary nested-NMI guarantee.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    assert 'gameplay_phase'not in outer
    def save():
        outer['gameplay_phase']=q;t=path.with_suffix('.tmp')
        t.write_text(json.dumps(outer,separators=(',',':'))+'\n');t.replace(path)
    save();assert r['passed']and len(r['images'])==2,r['receipt'].get('reason')
    d=r['receipt']['qm']['audio_phase']
    assert d['stage_NMI_entries']>=260 and d['stage_NMI_entries']==d['stage_NMI_returns']
    assert d['stage_host_calls']>=260 and d['max_stage_NMI_depth']==1
    assert d['max_stage_NMI_cycles']<29780 and d['min_stage_return_to_next_NMI_cycles']>0
    q['passed']=True;save();print('CELESTE_GAMEPLAY_PHASE',H(image),d,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
