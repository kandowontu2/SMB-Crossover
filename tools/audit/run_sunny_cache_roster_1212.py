"""Complete the same private cache opening census without repeating six cases."""
from pathlib import Path
from unittest.mock import patch
import json
import run_sunny_cache_native_1212 as Base

OUT=Base.C.ROOT/'build/sunny-cache-roster-1212/receipt.json'


def main():
    old_path=Base.OUT;old_data=old_path.read_bytes();old=json.loads(old_data)
    assert old['passed']and old['source_SHA256']==Base.H(Path(Base.__file__).read_bytes())
    raw=Base.B.ROM.read_bytes();image=Base.C.compose(raw)
    assert old['candidate_SHA256']==Base.H(image)
    roster=Base.B.O.G.Current.Cadence.Previous.roster(image)
    done={r['name']for r in old['rows']};names=tuple(name for name in roster if name not in done)
    assert len(roster)==101 and len(names)==95
    with patch.multiple(Base,OUT=OUT,NAMES=names):Base.main()
    q=json.loads(OUT.read_bytes());assert q['passed']and len(q['rows'])==95
    rows=old['rows']+q['rows'];assert len({r['name']for r in rows})==101
    for r in rows:
        for call in r['cache']['calls']:
            assert call['input']==call['output'],(r['name'],'Bootstrap AXYP/SP')
    q.update(rows=rows,all101_completed=True,observed_boot_and_warm_AXYP_SP_exact=True,
        retained_six_case_receipt_SHA256=Base.H(old_data),adapter_SHA256=Base.H(Path(__file__).read_bytes()))
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('All101 cache openings complete')


if __name__=='__main__':main()
