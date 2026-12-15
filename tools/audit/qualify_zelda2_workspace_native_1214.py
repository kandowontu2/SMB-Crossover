"""Root-owned actual BGM transition regression with original NSF comparison."""
import json
from pathlib import Path
import trace_gb_audio_1214 as T
import zelda2_workspace_native_1214 as Z


def main():
    raw=T.B.ROM.read_bytes();image=Z.compose(raw)
    assert Z.inverse(image)==raw
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    try:
        target.write_bytes(image);script.write_text(Z.controller(image),encoding='utf8')
        response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),240)
        assert not response['images']
        q=json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())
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
