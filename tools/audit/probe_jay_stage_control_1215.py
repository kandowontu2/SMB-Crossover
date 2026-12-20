"""Bounded extended stage comparison on installed or private lives loaders."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import argparse,importlib
import probe_jay_pending_native_1215 as probe
import capture_lives_native_1214 as lives

ORIGINAL=lives.controller


def controller(*args,**kwargs):
    text=ORIGINAL(*args,**kwargs)
    old='if qm.lives_captured and qm.stage_Main_costs and #qm.stage_Main_costs>=4 then'
    assert text.count(old)==1
    text=text.replace(old,'if qm.lives_captured and qm.stage_Main_costs and #qm.stage_Main_costs>=16 and frame>=qm.first_stage_frame+24 then',1)
    text=text.replace('Actual lives screen through first four ordinary stage Main completions; intentional timer hold reported separately',
                      'Control through24 physical stage frames and16 Main completions; intentional timer hold separate')
    bundle=lives.Menu.E.W.Symbols.bundle()
    begin=lives.Menu.E.W.address(bundle,'NonMaskableInterrupt')
    end=lives.Menu.E.W.address(bundle,'ExitNMI')
    from py65.devices.mpu6502 import MPU
    from py65.disassembler import Disassembler
    memory=[0]*65536
    memory[0xe000:]=args[0][16+127*8192:16+128*8192]
    dis=Disassembler(MPU(memory=memory))
    for _ in range(24):
        if memory[end]==0x40:break
        length,_=dis.instruction_at(end)
        end+=length
    assert memory[end]==0x40
    marker='local hardwareNmiStart=nil'
    assert text.count(marker)==1
    hook=f'''
local stageNmiBegin=nil
emu.addMemoryCallback(guarded(function(a)
 if qm.first_stage_frame then stageNmiBegin=emu.getState()['cpu.cycleCount']end
end),emu.callbackType.exec,{begin})
emu.addMemoryCallback(guarded(function(a)
 if stageNmiBegin then
  qm.stage_NMI_costs=qm.stage_NMI_costs or {{}}
  if #qm.stage_NMI_costs<64 then qm.stage_NMI_costs[#qm.stage_NMI_costs+1]=emu.getState()['cpu.cycleCount']-stageNmiBegin end
  stageNmiBegin=nil
 end
end),emu.callbackType.exec,{end})
'''
    return text.replace(marker,hook+'\n'+marker,1)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output',required=True,type=Path)
    p.add_argument('--component')
    p.add_argument('--name',default='JAY MCCRAY')
    a=p.parse_args()
    component=(importlib.import_module(a.component) if a.component else
               SimpleNamespace(__file__=__file__,compose=lambda raw:raw))
    with patch.object(lives,'controller',controller):
        probe.run(a.output,component=component,save_images=False,name=a.name)
