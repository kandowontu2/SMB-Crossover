"""Private visible-loader diagnostic, at most three PNGs and one receipt.

Uses real menu inputs and normal stage entry. No script RAM writes. Never
installs the candidate in Downloads; always restores root's shared queue.
"""
from pathlib import Path
import argparse,base64,importlib,json
import capture_lives_native_1214 as lives
import probe_jay_pending_native_1215 as prior


def controller(image,name):
    row=lives.T.Q.R.PREV.roster(image)[name]
    lua=lives.controller(image,row,transition=True,settled=True,foot=True)
    marker='local hardwareNmiStart=nil'
    assert lua.count(marker)==1
    prefix='''
local function jayJob()return emu.read(8192+0x1fcb,emu.memType.nesWorkRam)end
local jayEarlyShot=false
'''
    lua=lua.replace(marker,prefix+prior.HOOK+'\n'+marker)
    old="local phase=not lifeSeen and 'before_lives' or qm.first_stage_frame and 'stage' or qm.first_hardware_visible_frame and 'visible_lives' or 'loading_lives'"
    new="local phase=not lifeSeen and 'before_lives' or qm.first_stage_frame and 'stage' or jayJob()==1 and 'loading_lives' or qm.first_hardware_visible_frame and 'visible_lives' or 'loading_lives'"
    assert lua.count(old)==1
    lua=lua.replace(old,new)
    old='if visibleLives and hardwareMask&24~=0 then'
    assert lua.count(old)==1
    new='''
if visibleLives and hardwareMask&24~=0 and jayJob()==1 then
 qm.loading_text_frames=(qm.loading_text_frames or 0)+1
 if not jayEarlyShot then
  qm.first_loading_text_frame=frame
  qm.early_loading={frame=frame,job=jayJob(),screen_task=r(0x73f),timer=r(0x79d),disable=r(0x775),queue_head=r(0x4af),reload=r(0x146),hardware_oam={}}
  for i=0,63 do
   local cell={};for j=0,3 do cell[#cell+1]=emu.read(4*i+j,emu.memType.nesSpriteRam)end
   qm.early_loading.hardware_oam[#qm.early_loading.hardware_oam+1]=cell
  end
  print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))
  jayEarlyShot=true
 end
end
if visibleLives and hardwareMask&24~=0 and jayJob()==128 and r(0x775)==0 and r(0x79d)>0 then
 if not qm.ready_hardware_visible_frame then qm.ready_hardware_visible_frame=frame end
'''
    lua=lua.replace(old,new,1)
    old='if qm.lives_captured and qm.stage_Main_costs and #qm.stage_Main_costs>=4 then'
    assert lua.count(old)==1
    lua=lua.replace(old,'if qm.lives_captured and qm.stage_Main_costs and #qm.stage_Main_costs>=16 and frame>=qm.first_stage_frame+24 then',1)
    lua=lua.replace('Actual lives screen through first four ordinary stage Main completions; intentional timer hold reported separately',
                    'Actual early/ready lives through at least24 physical stage frames and16 Main completions; intentional timer hold separate')
    return lua


def run(out,component,name,*,save_images=True,image_observer=None):
    T=lives.T
    raw=T.B.ROM.read_bytes()
    image=component.compose(raw)
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    lua=controller(image,name)
    try:
        target.write_bytes(image)
        script.write_text(lua,encoding='utf8')
        result=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),180)
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)
    assert T.B.ROM.read_bytes()==raw
    images=result.get('images',[])
    assert len(images)<=3
    receipt=result.get('receipt') or {}
    qm=receipt.get('qm',{})
    early=qm.get('early_loading',{})
    expected={'JAY MCCRAY':'f17299c1f01dca8fc1c218ef1003d544e713d4b143ad6e7540955fc3c5a44348',
              'STEVE HERMANN':'9fa78a04ecd01bde08251ddbd55a7a6921d6a924d59141c35c49802b527c6472'}
    checks=dict(native_controller_passed=bool(receipt.get('passed')),
        no_script_RAM_writes=receipt.get('script_RAM_writes')==0,
        three_images=len(images)==3,early_text=bool(qm.get('loading_text_frames')),
        early_timer_held=early.get('timer')==0 and early.get('screen_task')==7,
        early_hardware_OAM_hidden=len(early.get('hardware_oam',[]))==64 and
            all(cell[0]>=240 for cell in early.get('hardware_oam',[])),
        no_visible_PPU_source_reads=qm.get('jay_transport',{}).get('visible_reads')==0,
        final_card_exact=bool(images) and images[-1].get('SHA256')==expected.get(name))
    for phase in ('loading_lives','visible_lives','stage'):
        checks[phase+'_no_missed_inputs']=qm.get('controller_frame_phases',{}).get(phase,{}).get('input_free_frames')==0
    out.mkdir(parents=True,exist_ok=True)
    if image_observer is not None:image_observer(images)
    if save_images:
        for i,item in enumerate(images):
            (out/f'image-{i}.png').write_bytes(base64.b64decode(item['base64']))
    proof=dict(passed=all(checks.values()),checks=checks,native_qualified=False,installable=False,installed_unchanged=True,
        parent_SHA256=T.H(raw),candidate_SHA256=T.H(image),name=name,
        component_SHA256=T.H(Path(component.__file__).read_bytes()),
        script_SHA256=result.get('script_SHA256'),receipt=result.get('receipt'),
        image_hashes=[i.get('SHA256') for i in images],
        scope='Actual menu to early text, ready portrait and at least24 physical stage frames/16 Main completions. Diagnostic only; no delivery.')
    (out/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(proof['receipt']),flush=True)
    return proof


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output',required=True,type=Path)
    p.add_argument('--component',required=True)
    p.add_argument('--name',default='JAY MCCRAY')
    a=p.parse_args()
    proof=run(a.output,importlib.import_module(a.component),a.name)
    if not proof['passed']:raise SystemExit(1)
