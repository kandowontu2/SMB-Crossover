"""Compare gameplay area choices on the latest MMC5 with the prior room checks."""
from pathlib import Path
import json
from types import SimpleNamespace
from unittest.mock import patch
import run_ff_area_rooms_1212 as Areas
import run_rogue_next_music_1212 as Next

OUT=Next.C.ROOT/'build/ff-room-replay-1212/receipt.json'
BASE=Next.C.ROOT/'docs/qa/ff-area-rooms-1212.json'
H=Next.H


def main():
    raw=Next.C.ROM.read_bytes()
    assert H(raw)==Next.PIN and Next.C.compose(Next.C.parent())==raw
    assert H(BASE.read_bytes())=='6ed1b29fea4e2ac0e161bf86e4504ceb448d48e40611387d15a1cfcc2a256d3b'
    prev=json.loads(BASE.read_bytes())
    assert prev['passed'] and len(prev['cases'])==20
    with patch.multiple(Areas,Sky=SimpleNamespace(PARENT=Next.PIN),OUT=OUT):
        Areas.main()
    q=json.loads(OUT.read_bytes())
    assert q['passed'] and q['ROM_SHA256']==Next.PIN
    q['passed']=False
    try:
        assert len(q['cases'])==20
        for old,new in zip(prev['cases'],q['cases']):
            for k in ('name','room','area','requests','expected','title','private_redirect','driver','lag','video_frames','tone_writes','pitch_SHA256'):
                assert old[k]==new[k],(new['name'],new['area'],k)
        assert q['driver_calls']==2333 and q['ordered_intents']==10775
        q.update(passed=True,baseline_SHA256=H(BASE.read_bytes()),adapter_SHA256=H(Path(__file__).read_bytes()),
                 identical_gameplay_music_cases=20)
    except BaseException as err:
        q['failure']=repr(err)[:500]
        raise
    finally:
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('FF_ROOMS_MATCH',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
