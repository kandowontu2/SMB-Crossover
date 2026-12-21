"""One bounded native receipt; fresh menu inputs and no retained PNG files."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import argparse, importlib, json
import capture_lives_native_1214 as Lives
import probe_jay_stage_control_1215 as Extended

NAMES=('MARIO','MINI MARIO','PRINCE PERSIA','BURNS','MR GIMMICK','ZELDA II LINK','OCTOPUS')


def run(out, component, baseline=None):
    T=Lives.T
    raw=T.B.ROM.read_bytes(); image=component.compose(raw)
    rows=T.Q.R.PREV.roster(image)
    missing=[name for name in NAMES if name not in rows]
    assert not missing, (missing, list(rows))
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    result=dict(parent_SHA256=T.H(raw),candidate_SHA256=T.H(image),
        source_SHA256=T.H(Path(__file__).read_bytes()),PNG_files_retained=0,
        script_RAM_writes=False,controls={},passed=False)
    try:
        target.write_bytes(image)
        for name in NAMES:
            lua=Extended.controller(image,rows[name],transition=True,settled=True,foot=True)
            script.write_text(lua,encoding='utf8')
            response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),180)
            receipt=response.get('receipt') or {}; qm=receipt.get('qm',{})
            images=response.get('images',[])
            display=Lives.stage_display_contract(name,rows[name],qm.get('menu_name_tiles',[]),
                qm.get('stage_top_name_row',[]),qm.get('stage_hud_values',{}))
            control=dict(passed=bool(receipt.get('passed')),display=display,
                script_RAM_writes=receipt.get('script_RAM_writes'),
                image_hashes=[q.get('SHA256') for q in images],
                phase_input=qm.get('controller_frame_phases'),
                lives_to_stage_frames=qm.get('lives_to_stage_frames'),
                first_stage_frame=qm.get('first_stage_frame'),
                menu_name_tiles=qm.get('menu_name_tiles'),
                lives_name=qm.get('lives'),stage_top_name_row=qm.get('stage_top_name_row'),
                stage_Main_costs=qm.get('stage_Main_costs'),
                stage_NMI_costs=qm.get('stage_NMI_costs'),
                qm=qm)
            assert control['passed'] and len(images)==2,(name,receipt.get('reason'))
            assert receipt.get('script_RAM_writes')==0 and display['passed'],(name,display)
            assert len(qm.get('stage_Main_costs',[]))>=16 and qm.get('lives_to_stage_frames') is not None,name
            result['controls'][name]=control
            print('SHARED_LIVES_CONTROL',name,'display passed',flush=True)
    finally:
        script.write_bytes(idle); target.write_bytes(raw)
    assert T.B.ROM.read_bytes()==raw
    if baseline:
        prior=json.loads(baseline.read_bytes())
        result['baseline_SHA256']=prior['candidate_SHA256']
        for name,q in result['controls'].items():
            old=prior['controls'][name]
            q['baseline_display_exact']=all(q[k]==old[k] for k in
                ('image_hashes','menu_name_tiles','stage_top_name_row','lives_to_stage_frames'))
            assert q['baseline_display_exact'],(name,'Changed native display or lives-to-stage interval')
    result['passed']=True
    out.mkdir(parents=True,exist_ok=True)
    (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print('SHARED_LIVES_CONTROLS_PASSED',len(result['controls']),T.H(image),flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--component');p.add_argument('--baseline',type=Path)
    a=p.parse_args()
    component=importlib.import_module(a.component) if a.component else SimpleNamespace(compose=lambda raw:raw)
    run(a.output,component,a.baseline)
