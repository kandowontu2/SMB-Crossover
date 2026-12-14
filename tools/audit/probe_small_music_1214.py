"""Test smaller FF suffixes in actual powered mage routes."""
import json
from unittest.mock import patch
from music_extended_screen_1214 import screen
from probe_extended_music_1214 import powered,P

OUT=P.S.ROOT/'build/music-small-probe-1214'


def main():
    raw=P.T.B.ROM.read_bytes()
    assert P.T.H(raw)=='6074f145eb60d3b1b4de25dc04e5da471e9607044dc4a77ad5710a28d1d6476f'
    assert not P.T.B.check(P.T.B.ROM)['matching_patch_files']
    bounds={k:v for k,v in screen(raw,960).items() if 64<=v['size']<128}
    pages={k:v['offset'] for k,v in bounds.items()}
    print(pages,flush=True)
    roster=P.T.Q.R.PREV.roster(raw)
    script=P.T.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    rows={}
    try:
        with patch.object(P,'PAGES',pages):
            for name in ('FF WHITE MAGE','FF BLACK MAGE','FF THIEF'):
                data=P.T.native(script,P.T.B.ROM,raw,powered(raw,roster[name]))['probe']
                assert data['power']==2 and data['elapsed']==620
                rows[name]=data
                print(name,data['reads'],flush=True)
    finally:
        script.write_bytes(idle)
    accepted=[]
    for p,start in pages.items():
        hits=[d['reads']['p'+str(p)] for d in rows.values() if 'p'+str(p) in d['reads']]
        if hits and all(h['hits'] and not h['tail'] and h['last']<start for h in hits):
            accepted.append((p,start))
    print(accepted)
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(dict(parent=P.T.H(raw),bounds=bounds,rows=rows,
        accepted=accepted,scope='Full Power 1-1 opening and pose probes, 620 frames each.'),indent=2)+'\n')


if __name__=='__main__':
    main()
