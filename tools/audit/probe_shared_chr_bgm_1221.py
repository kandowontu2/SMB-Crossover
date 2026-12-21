"""Bounded BGM navigation regression; no screenshots or dispatch expansion."""
from pathlib import Path
import argparse,importlib,json
import audit_bgm_navigation_native_1214 as BGM


def run(out,component):
    T=BGM.T;raw=T.B.ROM.read_bytes();image=component.compose(raw)
    assert component.inverse(image,raw)==raw
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes();assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        target.write_bytes(image);script.write_text(BGM.controller(image,True,False),encoding='utf8')
        response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),360,long_no_capture=True)
    finally:script.write_bytes(idle);target.write_bytes(raw)
    assert T.B.ROM.read_bytes()==raw and not response['images']
    receipt=response.get('receipt')or{};rows=receipt.get('results',[])
    keys=('chrome_changed_frames','render_disabled_endframes','visible_render_disable_writes',
          'visible_render_enable_writes','visible_PPU_writes','visible_PPU_reads')
    counters={k:sum(q[k]for q in rows)for k in keys}
    assert response['passed'] and rows and not any(counters.values()),(receipt.get('reason'),counters)
    q=dict(passed=True,candidate_SHA256=T.H(image),parent_SHA256=T.H(raw),
        source_SHA256=T.H(Path(__file__).read_bytes()),component_SHA256=T.H(Path(component.__file__).read_bytes()),
        script_SHA256=response['script_SHA256'],samples=len(rows),counters=counters,receipt=receipt,
        installed_unchanged=True,PNG_files_retained=0)
    out.mkdir(parents=True,exist_ok=True);(out/'receipt.json').write_text(json.dumps(q,indent=2)+'\n')
    print('SHARED_CHR_BGM',q['candidate_SHA256'],q['samples'],counters,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--component',default='component_shared_chr_deadline_1221');a=p.parse_args()
    run(a.output,importlib.import_module(a.component))
