"""Root native timing comparison of the bounded cursor-only source child."""
from pathlib import Path
from hashlib import sha256
import argparse,importlib,json
import probe_options_down_1225 as B

H=lambda b:sha256(b).hexdigest()


def main(a):
    a.output.mkdir(parents=True,exist_ok=True)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==B.PIN
    module=importlib.import_module(a.component);image=module.compose(raw);assert module.inverse(image)==raw
    baseline_path=B.C.T.B.ROOT/'build/options-down-native-1225/receipt.json'if hasattr(B.C.T.B,'ROOT')else Path('build/options-down-native-1225/receipt.json')
    baseline=json.loads(baseline_path.read_bytes());assert baseline['passed']and baseline['ROM_SHA256']==B.PIN
    target=B.C.T.B.SHARED/'candidate.nes';script=B.C.T.B.SHARED/'controller.lua';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        target.write_bytes(image);script.write_text(B.controller(image),encoding='utf-8')
        r=B.C.T.B.Native.run(script,target,a.output/'capture',H(image),180)
    finally:script.write_bytes(idle);target.write_bytes(raw)
    q=dict(source_SHA256=H(Path(__file__).read_bytes()),controller_source_SHA256=H(Path(B.__file__).read_bytes()),
        component_source_SHA256=H(Path(module.__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),
        baseline_SHA256=H(baseline_path.read_bytes()),passed=False,receipt=r['receipt'],script_SHA256=r['script_SHA256'],
        emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],scope='Private eight Options Down transitions only; BGM guard and other public paths require their source/native gates.')
    path=a.output/'receipt.json'
    def save():
        t=path.with_suffix('.tmp');t.write_text(json.dumps(q,separators=(',',':'))+'\n');t.replace(path)
    save()
    try:
        assert r['passed'],r['receipt'].get('reason')
        d=r['receipt']['diagnostic'];old=baseline['receipt']['diagnostic']
        assert d['inputs']==old['inputs']
        assert d['visible_mask_enables']==d['visible_mask_disables']==0
        moved=[x for x in d['NMIs']if x['queue_offset']]
        assert len(moved)==8 and all(x['queue_offset']==20 for x in moved)
        latencies=[e['cycle']-x['cycle']for x in moved for e in x['mask_enables']]
        assert latencies and max(latencies)<2273
        q.update(passed=True,source_queue70_to20=True,NMI_to_render_enable_cycles=latencies);save()
        print('OPTIONS_CANDIDATE_NATIVE',H(image),latencies,flush=True)
    except BaseException as error:q['failure']=repr(error);save();raise


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--component',default='study_options_cursor_and_bgm_flags_1225');main(p.parse_args())
