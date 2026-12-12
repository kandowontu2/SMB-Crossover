"""Replay the complete packed-player validation against the faster reader."""
from pathlib import Path
from unittest.mock import patch
import json
import optimize_tmnt_reader_1212 as Fast
import check_tmnt_packed_1212 as Prior

OUT=Fast.Packed.ROOT/'build/tmnt-fast-reader-1212/receipt.json'


def main():
    p=Fast.program()
    print('Remaining padding',p['gap'],Fast.Packed.H(p['packed']),flush=True)
    with patch.object(Prior,'OUT',OUT),patch.object(Prior.C,'program',return_value=p):
        Prior.main()
    q=json.loads(OUT.read_bytes())
    baseline=json.loads((Fast.Packed.ROOT/'docs/qa/tmnt-packed-1212.json').read_bytes())
    assert q['passed']and q['readers']==baseline['readers']
    for row,old in zip(q['playback']['rows'],baseline['playback']['rows']):
        assert row['song']==old['song']
        row['prior_mean']=old['fast_mean']
        row['prior_peak']=old['fast_peak']
    for path in (Fast.__file__,__file__):
        q['bindings'][Path(path).name]=Fast.Packed.H(Path(path).read_bytes())
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
