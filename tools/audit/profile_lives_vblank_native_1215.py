"""Measure current stable-lives NMI budgets through ordinary controls.

Aggregate cycle histograms only. No state writes, screenshots or ROM changes.
"""
import argparse
import json
from pathlib import Path
import capture_lives_native_1214 as Lives
import nightly_patch_guard_v1 as Guard

T,Menu=Lives.T,Lives.Menu
ROOT=Path(__file__).resolve().parents[2]


def controller(image,row):
    text=Lives.controller(image,row,transition=True,settled=True)
    assert text.count("print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))")==2
    text=text.replace("print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))",'-- no captures')
    bundle=Menu.E.W.Symbols.bundle()
    labels={n:Menu.E.W.address(bundle,n)for n in('NonMaskableInterrupt','OperMode','OperMode_Task',
        'ScreenRoutineTask','ScreenTimer','DisableScreenFlag','NmiDisable','ReloadCHRBank')}
    observed='''
local stableBudget=nil
local function hist(t,key,value)t[key]=t[key]or{};local k=tostring(value);t[key][k]=(t[key][k]or 0)+1 end
local function stableLife()
 return r(MODE)==1 and r(TASK)==1 and r(SCREEN)==7 and r(DISABLED)==0 and r(TIMER)>0
end
emu.addMemoryCallback(guarded(function(a)
 stableBudget=nil
 if not stableLife()then return end
 local s=emu.getState();local p=emu.convertAddress(a)
 stableBudget={start=s['cpu.cycleCount'],E=p and p.address//8192 or-1,
  busy=r(DISABLE)&128~=0,DMA=0,PPUreads=0,PPUwrites=0,mask=false}
 qm.stable_lives_NMI=qm.stable_lives_NMI or{entries=0,busy=0,normal=0,mask_samples=0}
 local q=qm.stable_lives_NMI;q.entries=q.entries+1
 q[stableBudget.busy and'busy'or'normal']=q[stableBudget.busy and'busy'or'normal']+1
 hist(q,'E_banks',stableBudget.E)
end),emu.callbackType.exec,ENTRY)
emu.addMemoryCallback(guarded(function(a,v)
 if not stableBudget then return end
 if a==0x4014 then stableBudget.DMA=stableBudget.DMA+1;return end
 if a==0x2007 then stableBudget.PPUwrites=stableBudget.PPUwrites+1 end
 if a~=0x2001 or v&24==0 or stableBudget.mask then return end
 stableBudget.mask=true
 local s=emu.getState();local q=qm.stable_lives_NMI;q.mask_samples=q.mask_samples+1
 local cycles=s['cpu.cycleCount']-stableBudget.start
 hist(q,'mask_cycles',cycles);hist(q,'mask_lines',s['ppu.scanline'])
 hist(q,'DMA_per_mask',stableBudget.DMA);hist(q,'PPU_reads_before_mask',stableBudget.PPUreads)
 hist(q,'PPU_writes_before_mask',stableBudget.PPUwrites)
end),emu.callbackType.write,0x2001,0x4014)
emu.addMemoryCallback(guarded(function()
 if stableBudget and not stableBudget.mask then stableBudget.PPUreads=stableBudget.PPUreads+1 end
end),emu.callbackType.read,0x2007)
'''
    for token,name in(('MODE','OperMode'),('TASK','OperMode_Task'),('SCREEN','ScreenRoutineTask'),
        ('DISABLED','DisableScreenFlag'),('TIMER','ScreenTimer'),('DISABLE','NmiDisable'),('ENTRY','NonMaskableInterrupt')):
        observed=observed.replace(token,str(labels[name]))
    marker='local task=coroutine.create(function()'
    assert text.count(marker)==1
    return text.replace(marker,observed+'\n'+marker,1)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('names',nargs='+');args=ap.parse_args()
    image=T.B.ROM.read_bytes();sha=T.H(image)
    assert Guard.check(T.B.ROM)['ROM_sha256']==sha
    T.B.Native.require_free_workspace(ROOT,T.B.ROM,allow_interactive=True)
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes();assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==image
    roster=T.Q.R.PREV.roster(image)
    path=ROOT/'build/global-lag-1214/dispatch.json';outer=json.loads(path.read_bytes())
    rows=outer.setdefault('stable_lives_vblank_native_1215',{}).setdefault(sha,{})
    try:
        for name in args.names:
            script.write_text(controller(image,roster[name]),encoding='utf8')
            response=T.B.Native.run(script,T.B.ROM,T.B.SHARED/'capture',sha,180)
            receipt=response['receipt'];assert response['passed']and not response['images'],receipt.get('reason')
            budget=receipt['qm']['stable_lives_NMI'];assert budget['mask_samples']>=100,budget
            rows[name]=dict(passed=True,budget=budget,confirm_to_lives_frames=receipt['qm']['confirm_to_lives_frames'],
                lives_to_stage_frames=receipt['qm']['lives_to_stage_frames'],source_SHA256=T.H(Path(__file__).read_bytes()),
                native_execution={k:response[k]for k in('ROM_SHA256','script_SHA256','emulator_SHA256','seconds','returncode')},
                scope='Actual installed Downloads start, original visible lives hold, and first4 stage Main. No script RAM writes or captures. NMI prefix budgets include DMA but exclude audio after the rendering-enable write.')
            path.write_text(json.dumps(outer));print(name,json.dumps(budget),flush=True)
    finally:script.write_bytes(idle)


if __name__=='__main__':main()
