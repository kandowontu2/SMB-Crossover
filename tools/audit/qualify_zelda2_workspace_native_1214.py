"""Root-owned actual BGM transition regression with original NSF comparison."""
import json
import importlib
import sys
from pathlib import Path
import trace_gb_audio_1214 as T
import zelda2_workspace_native_1214 as Z
import wait_for_native_title_1214 as Title


def main():
    raw=T.B.ROM.read_bytes();layer=Z
    if '--component'in sys.argv:layer=importlib.import_module(sys.argv[sys.argv.index('--component')+1])
    image=layer.compose(raw)
    assert layer.inverse(image)==raw
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    try:
        target.write_bytes(image);script.write_text(Title.apply(Z.controller(image)),encoding='utf8')
        response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),240)
        assert not response['images']
        q=json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())
        old=q.get('ZeldaII_workspace_native_1214')
        if old and not old['native']['passed']:
            q.setdefault('ZeldaII_workspace_invalid_title_fixture',{})[old['candidate']]=old
        if old and old['candidate']!=T.H(image):
            q.setdefault('ZeldaII_workspace_native_prior_summaries',{})[old['candidate']]={k:v for k,v in old.items()if k!='native'}
        record=dict(parent=T.H(raw),candidate=T.H(image),native=response['receipt'])
        q['ZeldaII_workspace_native_1214']=record
        path=Path('build/global-lag-1214/dispatch.json');path.write_text(json.dumps(q))
        assert response['passed'],response['receipt']['reason']
        record['original_NSF_comparison']=Z.check(response['receipt'])
        path.write_text(json.dumps(q))
        assert record['original_NSF_comparison']['passed'],record['original_NSF_comparison']['rows']
        print('Zelda II native: all15 choices,96 original-driver ticks each, original note/APU comparison passed',flush=True)
    finally:
        script.write_bytes(idle);target.write_bytes(raw)


if __name__=='__main__':main()
