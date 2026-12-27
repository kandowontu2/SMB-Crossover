"""Current compiled menu inventory including the independent Madeline flag."""
from functools import lru_cache
from unittest.mock import patch
import run_roster_empty_cadence_1122 as R
from check_tmnt_render_oa import address


@lru_cache(maxsize=1)
def roster(raw):
    bundle = dict(R.Authority.scoped_load(R.Authority.AUTHORITY), raw=raw)
    with patch.object(R.Census.W, 'bundle', lambda image: bundle if image is raw else None):
        census = R.Census.inventory(raw)
    assert census['distinct_named_entries'] == census['confirmable_named_entries'] == 102
    rows = {}
    for row in census['rows']:
        if row['name'] in rows:
            continue
        checks = [dict(address=address(bundle,name),value=value) for name,value in row['variants'].items()]
        checks.append(dict(address=0x7ffc,value=128 if row['name']=='MADELINE' else 0))
        rows[row['name']] = dict(row,checks=checks)
    assert rows['MADELINE']['slot']==0 and rows['MADELINE']['cycle']==7
    return rows
