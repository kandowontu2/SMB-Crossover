"""Gameplay launch routing with temporary marker streams and natural roster input."""
from unittest.mock import patch
import json
from run_music_select_1214 import C,I,B,H,native,fixture,W
from audit_celeste_tails_1214 import Q
CASES=tuple(C.P.PLAN)+('ROLL','GB PIT')
CONTROL=('MIKE JONES','BASS','QUICK MAN','PIT','SIMON BELMONT','RYU HAYABUSA','THOMAS','BUB','BOB','MARIO')
PRIOR=('SUNNY','BURNS','MINI MARIO','GRANT','SYPHA','ALUCARD','CELESTE MARIO','ARTHUR')
def test(raw):
    assert H(raw)==I.PIN and not B.check(B.ROM)['matching_patch_files']
    roster=Q.R.PREV.roster(raw)
    image,z,_,_=fixture(raw)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    report=dict(parent=H(raw),candidate=H(image),rows={},scope='Launch with marker data. No audio qualification.')
    try:
        target.write_bytes(image)
        with patch.object(Q,'WATCH',W.watch(z).replace('local hits=','qm=').replace('hits.','qm.')):
            for name in CASES+CONTROL+PRIOR:
                t=Q.controller(image,roster[name],0x25)
                hits=native(script,target,image,t)['qm']
                print(name,hits,flush=True)
                report['rows'][name]=hits
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    for name,row in report['rows'].items():
        want=I.EXTRA[CASES.index(name)] if name in CASES else I.BASE[PRIOR.index(name)] if name in PRIOR else None
        assert list(row['tags'])==([] if want is None else [want]),(name,row)
        assert row['cold']==int(want is not None and name!='SUNNY'),(name,row)
    return report
if __name__=='__main__':
    result=test(B.ROM.read_bytes())
    C.OUT.mkdir(exist_ok=True)
    (C.OUT/'game.json').write_text(json.dumps(result,indent=2)+'\n')
