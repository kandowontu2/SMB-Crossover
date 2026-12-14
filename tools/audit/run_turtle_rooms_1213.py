"""Temporary underground and castle entrance redirects, never installed."""
from unittest.mock import patch
import json
import compose_turtle_variants_1213 as Build
import run_turtle_variants_1213 as Test

B,H,M=Test.B,Test.H,Test.Music

def run():
    raw=B.ROM.read_bytes()
    image=Build.compose(raw)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    roster=M.PREV.roster(image)
    s=Test.Test.C.Fast.program()['symbols']
    rows=[]
    try:
        for role in (2,3):
            scene,room=M.Rooms.scene(image,role)
            target.write_bytes(scene)
            for i,name in enumerate(M.NAMES):
                with patch.object(M.C,'program',return_value=dict(symbols=s,player=dict(fields=s))),patch.object(M.Rooms,'observer',M.observer):
                    with patch.object(M.Rooms.Open,'NAMES',(name,)):
                        text=M.Rooms.controller(scene,roster[name],room)
                script.write_text(text,encoding='utf8')
                result=B.Native.run(script,target,B.SHARED/'capture',H(scene),120,long_no_capture=True)
                obs=result.pop('receipt')
                assert result['passed'] and not result['images'] and not result['outputs_written'],(name,room,obs.get('reason'))
                source=M.replay(obs['pa']['calls'])
                assert source['requests'][-1]+1==Test.TRACKS[i][role],(name,role,source)
                rows.append(dict(name=name,room=room,song=Test.TRACKS[i][role],source=source,
                                 lag=obs['native_lag_NMI'],main=obs['measured_Main']))
                print(name,room,source['requests'],flush=True)
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)
        assert B.ROM.read_bytes()==raw and B.check(B.ROM)==guard
    out=Build.ROOT/'build/turtle-rooms-1213/receipt.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(dict(passed=True,candidate=H(image),rows=rows))+'\n')

if __name__=='__main__':run()
