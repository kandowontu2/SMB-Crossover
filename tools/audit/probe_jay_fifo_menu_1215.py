"""Read-only menu regression for the joined loader; no captures or delivery."""
from pathlib import Path
import argparse,importlib,json
from types import SimpleNamespace
import audit_character_select_flicker_native_1214 as Menu


def run(out,component):
    T=Menu.T;raw=T.B.ROM.read_bytes();image=component.compose(raw)
    assert component.inverse(image,raw)==raw
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    lua=Menu.controller(image,phase=True)
    try:
        target.write_bytes(image);script.write_text(lua,encoding='utf8')
        response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),360,long_no_capture=True)
    finally:script.write_bytes(idle);target.write_bytes(raw)
    assert not response['images'] and T.B.ROM.read_bytes()==raw
    receipt=response.get('receipt')or{}
    rows=receipt.get('results',[])
    fields=('blank_frames','header_changed_frames','visible_CHR_writes','visible_mask_on',
        'visible_mask_off','visible_PPU_writes','busy_CHR_changes')
    indicators={key:sum(r[key]for r in rows)for key in fields}
    checks=dict(native_passed=bool(response['passed']),sixteen_phase_pulses=len(rows)==16,
        no_flicker_indicators=not any(indicators.values()),no_capture_files=not response['images'],
        installed_unchanged=T.B.ROM.read_bytes()==raw)
    q=dict(passed=all(checks.values()),checks=checks,parent_SHA256=T.H(raw),candidate_SHA256=T.H(image),
        source_SHA256=T.H(Path(__file__).read_bytes()),component_SHA256=T.H(Path(component.__file__).read_bytes()),
        script_SHA256=response['script_SHA256'],indicators=indicators,receipt=receipt,
        scope='Sixteen actual short Select pulses around Mini Mario initialization with eight phase delays; unchanged header pixels and physical renderer/CHR indicators. No screenshots, RAM writes or delivery.')
    out.mkdir(parents=True,exist_ok=True);(out/'receipt.json').write_text(json.dumps(q,indent=2)+'\n')
    print('FIFO_MENU_REGRESSION',q['candidate_SHA256'],checks,indicators,flush=True)
    return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--component',default='study_jay_fifo32_current_1215');p.add_argument('--installed',action='store_true');a=p.parse_args()
    component=(SimpleNamespace(__file__=__file__,compose=lambda raw:raw,inverse=lambda image,parent:parent)
        if a.installed else importlib.import_module(a.component))
    q=run(a.output,component)
    if not q['passed']:raise SystemExit(1)
