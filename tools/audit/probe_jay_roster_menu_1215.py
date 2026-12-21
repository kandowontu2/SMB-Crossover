"""Whole-roster input/renderer regression; no captures or delivery."""
from pathlib import Path
from types import SimpleNamespace
import argparse,importlib,json
import audit_character_select_flicker_native_1214 as Menu


def run(out,component,slots=(0,31)):
    T=Menu.T;raw=T.B.ROM.read_bytes();image=component.compose(raw)
    assert component.inverse(image,raw)==raw
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    lua=Menu.controller(image,slot_range=slots)
    try:
        target.write_bytes(image);script.write_text(lua,encoding='utf8')
        response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),360,long_no_capture=True)
    finally:script.write_bytes(idle);target.write_bytes(raw)
    assert not response['images']and T.B.ROM.read_bytes()==raw
    receipt=response.get('receipt')or{};rows=receipt.get('results',[])
    roster=T.Q.R.PREV.roster(raw)
    wanted=set(range(slots[0],slots[1]+1))
    expected=5*sum(max(v['cycle']for v in roster.values()if v['slot']==slot)+1 for slot in wanted)
    fields=('blank_frames','header_changed_frames','visible_CHR_writes','visible_mask_on',
        'visible_mask_off','visible_PPU_writes','busy_CHR_changes')
    indicators={key:sum(r[key]for r in rows)for key in fields}
    checks=dict(native_passed=bool(response['passed']),all_authored_inputs=len(rows)==expected,
        all_requested_slots={r['before']['slot']for r in rows}==wanted,
        no_flicker_indicators=not any(indicators.values()),no_images=not response['images'])
    q=dict(passed=all(checks.values()),checks=checks,candidate_SHA256=T.H(image),parent_SHA256=T.H(raw),
        source_SHA256=T.H(Path(__file__).read_bytes()),component_SHA256=T.H(Path(component.__file__).read_bytes()),
        script_SHA256=response['script_SHA256'],installed_unchanged=True,indicators=indicators,
        expected_samples=expected,slots=list(slots),receipt=receipt,installable=False,
        scope='Actual D-pad/Select across32 slots and all alternates. No RAM writes, screenshots or delivery.')
    out.mkdir(parents=True,exist_ok=True);(out/'receipt.json').write_text(json.dumps(q,indent=2)+'\n')
    print('JOINED_FULL_ROSTER_MENU',q['candidate_SHA256'],len(rows),checks,indicators,flush=True)
    return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--component',default='study_jay_mount_marker4_1215');p.add_argument('--slots',default='0:31');p.add_argument('--installed',action='store_true');a=p.parse_args()
    slots=tuple(map(int,a.slots.split(':')));assert len(slots)==2 and 0<=slots[0]<=slots[1]<32
    component=(SimpleNamespace(__file__=__file__,compose=lambda raw:raw,inverse=lambda image,parent:parent)
        if a.installed else importlib.import_module(a.component))
    q=run(a.output,component,slots)
    if not q['passed']:raise SystemExit(1)
