"""Measure source-exact size compaction on real game openings; no delivery."""
from pathlib import Path
from unittest.mock import patch
import json
import component_chr_compact_local_1212 as C
import run_parodius_openings_1212 as Open

OUT=C.ROOT/'build/chr-compact-native-1212/receipt.json'
NAMES=('MARIO','MINI MARIO','CELESTE MARIO','SUNNY','SAMUS ARAN','BILL RIZER',
       'BASS','RYGAR','SMB3 MARIO','ROGUE DAWN','KIRBY','PIT')


def main():
    raw=Open.B.ROM.read_bytes();assert C.H(raw)==C.PIN
    proof=json.loads(C.OUT.read_bytes());assert proof['passed']
    image=C.compose(raw);assert C.inverse(image)==raw
    with patch.object(Open,'PARENT',C.PIN):
        base=Open.run(raw,'baseline',OUT,NAMES)
        candidate=Open.run(image,'candidate',OUT,NAMES)
    rows=[]
    for name in NAMES:
        a,z=base['cases'][name],candidate['cases'][name]
        rows.append(dict(name=name,before_lag=a['lag'],after_lag=z['lag'],Main=a['measured_Main'],
            full_APU_hash_equal=a['APU_SHA256']==z['APU_SHA256']))
    mini=next(r for r in rows if r['name']=='MINI MARIO');assert mini['before_lag']==mini['after_lag']==0
    q=dict(passed=True,installed=False,parent_SHA256=C.PIN,candidate_SHA256=C.H(image),rows=rows,
        baseline=base,candidate=candidate,source_SHA256=C.H(Path(__file__).read_bytes()),
        source_proof_SHA256=C.H(C.OUT.read_bytes()),
        scope='Twelve paired controller-only cold game openings. Literal physical CHR source proof158976cases. Measures32/64Main lag; not full-stage, global pixel or IRQ allocation qualification.')
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('Compact native',[(r['name'],r['before_lag'],r['after_lag'])for r in rows])


if __name__=='__main__':main()
