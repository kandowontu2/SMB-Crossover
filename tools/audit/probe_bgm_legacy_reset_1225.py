"""Root native canonical-pixel comparison of the three-byte legacy fix."""
from pathlib import Path
from hashlib import sha256
import argparse,base64,json
import capture_bgm_legacy_after_expanded_1225 as B
import study_bgm_legacy_wide_reset_1225 as Component

H=lambda b:sha256(b).hexdigest()


def main(a):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==B.B.PIN
    image=Component.compose(raw);assert Component.inverse(image)==raw
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());fresh=outer['legacy_canonical_diagnostic']
    assert 'legacy_reset_candidate'not in outer
    script,target=B.B.B.T.B.SHARED/'controller.lua',B.B.B.T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        target.write_bytes(image);script.write_text(B.controller(image),encoding='utf-8')
        r=B.B.B.T.B.Native.run(script,target,a.output/'capture',H(image),180)
    finally:script.write_bytes(idle);target.write_bytes(raw)
    q=dict(passed=False,source_SHA256=H(Path(__file__).read_bytes()),component_source_SHA256=H(Path(Component.__file__).read_bytes()),
        parent_SHA256=H(raw),candidate_SHA256=H(image),receipt=r['receipt'],images=r['images'],
        script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],
        scope='Actual expanded→legacy history; Mario andMega before/afterA must match all pixels of fresh canonical-looking references. All13 legacy families and all route arguments require separate source/native qualification.')
    def save():
        outer['legacy_reset_candidate']=q;t=path.with_suffix('.tmp');t.write_text(json.dumps(outer,separators=(',',':'))+'\n');t.replace(path)
    save();assert r['passed']and len(r['images'])==4,r['receipt'].get('reason')
    observed=[H(base64.b64decode(x['base64']))for x in r['images']]
    expected=[H(base64.b64decode(x['base64']))for x in fresh['images']]
    assert observed==expected,(observed,expected)
    q.update(passed=True,canonical_full_frame_SHA256=observed);save()
    print('LEGACY_RESET_CANONICAL_PIXELS_PASSED',H(image),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
