"""Root BGM transition observer on the delivered 4D9 lineage."""
from pathlib import Path
from hashlib import sha256
import argparse,importlib,json
import compose_menu_audio_repairs_1225 as Previous
import probe_bgm_avatar_lifecycle_1225 as Observe

H=lambda b:sha256(b).hexdigest()
PARENT='4d9a296b983a9c87cd25ead15cad8a97029dd835c6139d1694c125423d4c7967'


def main(a):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PARENT
    old=Previous.inverse(raw);assert H(old)==Observe.PIN
    module=importlib.import_module(a.component);image=module.compose(raw);assert module.inverse(image)==raw
    heroes=tuple(map(int,a.heroes.split(',')))if a.heroes else Observe.HEROES
    text,binding=Observe.controller(image,old,heroes)
    script,target=Observe.Capture.T.B.SHARED/'controller.lua',Observe.Capture.T.B.SHARED/'candidate.nes'
    idle=script.read_bytes();assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    a.output.mkdir(parents=True,exist_ok=True)
    try:
        target.write_bytes(image);script.write_text(text,encoding='utf-8')
        r=Observe.Capture.T.B.Native.run(script,target,a.output/'capture',H(image),360,long_no_capture=True)
    finally:script.write_bytes(idle);target.write_bytes(raw)
    q=dict(source_SHA256=H(Path(__file__).read_bytes()),observer_source_SHA256=H(Path(Observe.__file__).read_bytes()),
        component_source_SHA256=H(Path(module.__file__).read_bytes()),parent_SHA256=H(raw),label_source_parent_SHA256=H(old),
        candidate_SHA256=H(image),passed=False,receipt=r['receipt'],binding=binding,
        script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],
        scope='Full portrait transitions before Dpad/A/Start, eight targeted identities and cold loads. Observed references prove continuity, not canonical art. Cold loading blackouts are counted separately and remain an open blocking-load issue.')
    path=a.output/'receipt.json'
    def save():
        t=path.with_suffix('.tmp');t.write_text(json.dumps(q,separators=(',',':'))+'\n');t.replace(path)
    save();assert r['passed']and not r['images'],r['receipt'].get('reason')
    assert len(r['receipt']['results'])==7*len(heroes)
    d=r['receipt']['portrait_diagnostic']
    assert d['incomplete_visible_states']==d['revisit_failures']==d['continuity_failures']==0,d
    q.update(passed=True,blackout_frames_remaining=d['blackout_frames']);save()
    print('BGM_AVATAR_REPAIR_NATIVE',H(image),d,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--component',required=True);p.add_argument('--heroes');main(p.parse_args())
