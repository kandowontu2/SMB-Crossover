"""Reproduce the chase score proof and complete packet inverse in memory."""
from pathlib import Path
import json
import compact_celeste_chase_1226 as Chase
import component_celeste_trill_1226 as C

ROOT=Path(__file__).resolve().parents[2]

def run():
    raw=Path.home().joinpath('Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert C.H(raw)==C.PIN
    banks,_=C.P.decode_candidate(raw)
    compact,details,items,maps=Chase.transform(banks)
    cpu=Chase.verify(banks,compact,items,maps,650,10800)
    image,z=C.build(raw)
    assert compact==Chase.compact_banks(banks)[0]
    assert C.P.apply(image,z['records'],True)==raw
    assert image[:1048592]==raw[:1048592]
    allowed=set()
    for r in z['records']:allowed.update(range(r['offset'],r['offset']+len(r['before'])))
    assert all(a==b or i in allowed for i,(a,b)in enumerate(zip(raw,image)))
    q=dict(parent=C.PIN,candidate=C.H(image),passed=True,CPU=cpu,compaction=details,
        compressed_bytes=z['compressed_bytes'],capacity=z['capacity'],reserved_tail=z['reserved_tail'],
        records=[dict(offset=r['offset'],before=r['before'].hex(),after_SHA256=C.H(r['after']))for r in z['records']],
        banks_SHA256=list(map(C.H,z['revised_banks'])),header_PRG_literal=True,exact_inverse=True,
        component_SHA256=C.H(Path(C.__file__).read_bytes()),compactor_SHA256=C.H(Path(Chase.__file__).read_bytes()),
        scope='All ROM changes in existing twelve Celeste CHR tails. Existing two WRAM banks and 512-byte host. No extra allocation. Source and CPU proof; native checks separate.')
    (ROOT/'docs/qa/celeste-chase-packet-1226.json').write_text(json.dumps(q,indent=2)+'\n')
    print('COMPLETE_PACKET',q['candidate'],z['compressed_bytes'],flush=True)

if __name__=='__main__':run()
