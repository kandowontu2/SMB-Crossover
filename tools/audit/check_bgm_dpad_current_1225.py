"""Current-nightly full-directory D-pad raster/chrome regression check."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import audit_bgm_navigation_native_1214 as Browse

H=lambda b:sha256(b).hexdigest()
PIN='f14993a8cdfd280dfda586c2a8f894736e85e6bc33a4efd2ce276ac3ad835499'
FIELDS=('render_disabled_endframes','visible_render_disable_writes','visible_render_enable_writes',
    'visible_PPU_writes','visible_PPU_reads','chrome_changed_frames')


def main(a):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    text=Browse.controller(raw);assert 'emu.write'not in text
    script,target=Browse.T.B.SHARED/'controller.lua',Browse.T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    a.output.mkdir(parents=True,exist_ok=True)
    try:
        script.write_text(text,encoding='utf-8')
        r=Browse.T.B.Native.run(script,target,a.output/'capture',PIN,360,long_no_capture=True)
    finally:script.write_bytes(idle)
    q=dict(passed=False,source_SHA256=H(Path(__file__).read_bytes()),observer_source_SHA256=H(Path(Browse.__file__).read_bytes()),
        ROM_SHA256=PIN,receipt=r['receipt'],script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],
        scope='All actual BGM identities; four Dpad directions stopped/playing at cue0. Raster counters and header/footer pixels only. The separate56transition test covers targeted portrait continuity and cold loads; this run does not replace it.')
    path=a.output/'receipt.json'
    def save():
        t=path.with_suffix('.tmp');t.write_text(json.dumps(q,separators=(',',':'))+'\n');t.replace(path)
    save();assert r['passed']and not r['images'],r['receipt'].get('reason')
    rows=r['receipt']['results'];assert len(rows)>=576 and len(rows)%8==0
    bad=[dict(hero=x['hero'],direction=x['direction'],playing=x['playing'],**{k:x[k]for k in FIELDS})for x in rows if any(x[k]for k in FIELDS)]
    q.update(actions=len(rows),identities=len(rows)//8,failed_actions=bad);save();assert not bad,bad[:3]
    q['passed']=True;save();print('BGM_DPAD_CURRENT_PASSED',len(rows),len(rows)//8,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
