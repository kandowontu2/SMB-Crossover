"""Recheck all four FF classes against five actual gameplay openings each."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import run_ff_area_rooms_1212 as FF
import run_parodius_ff_rooms_1212 as Repeat
import compose_scrooge_area_1212 as C

H,ROOT=C.H,C.ROOT
OUT=ROOT/'build/scrooge-ff-base-1212/receipt.json'


def compare(q,control):
    assert q['passed'] and control['passed'] and len(q['cases'])==len(control['cases'])==20
    reference={(r['name'],r['area']):r for r in control['cases']}
    for r in q['cases']:
        ref=reference[r['name'],r['area']]
        for k in ('title','requests','pitch_SHA256','driver'):
            assert r[k]==ref[k],(r['name'],r['area'],k)
    assert len({r['title']for r in q['cases']})==14
    assert sum(r['driver']['original_calls']for r in q['cases'])==2333
    assert sum(r['driver']['ordered_APU_intents']for r in q['cases'])==10775


def baseline():
    with patch.multiple(FF,Sky=SimpleNamespace(PARENT=C.PARENT),OUT=OUT):
        FF.main()
    q=json.loads(OUT.read_bytes())
    compare(q,json.loads((ROOT/'docs/qa/ff-area-rooms-1212.json').read_bytes()))
    q.update(pitch_sequences_matched=20,source=H(Path(__file__).read_bytes()))
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


def candidate(composer,out):
    base=ROOT/'docs/qa/scrooge-ff-base-1212.json'
    with patch.multiple(Repeat,C=composer,BASE=base,OUT=out):
        Repeat.main()
    q=json.loads(out.read_bytes())
    compare(q,json.loads(base.read_bytes()))
    return q


if __name__=='__main__':baseline()
