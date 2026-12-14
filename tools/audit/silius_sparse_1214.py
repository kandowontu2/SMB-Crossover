"""Measure CPU-read coverage against the recorded source register streams."""
import hashlib
import json
from pathlib import Path

from silius_music_1214 import Bus, SOURCE, probe
from pack_ready_music_1214 import S

ROOT = Path(__file__).resolve().parents[2]
START = 16 + 10 * 8192


class Trace(Bus):
    def __init__(self, memory):
        super().__init__(memory)
        self.reads = bytearray(32768)

    def __getitem__(self, addr):
        if isinstance(addr, int) and addr >= 0x8000:
            self.reads[addr - 0x8000] = 1
        return list.__getitem__(self, addr)


def main():
    raw = Path('C:/NES/Journey to Silius (USA).nes').read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE:
        raise ValueError('Unexpected revision')
    catalog = json.loads((ROOT / 'docs/qa/silius-music-1214.json').read_bytes())
    masks = {}
    for key, record in catalog['cues'].items():
        if 'alias' in record:
            continue
        trace = Trace([0] * 65536)
        observed = probe(raw, int(key), bus=lambda _: trace)
        if observed != {k: v for k, v in record.items() if k != 'pointer'}:
            raise ValueError(key)
        masks[int(key)] = trace.reads
        print(key, sum(trace.reads), flush=True)

    result = {}
    for label, ids in [('areas', [7, 8, 9, 10, 5]), ('events_and_areas', list(masks))]:
        mask = bytes(map(max, zip(*(masks[i] for i in ids))))
        sparse = bytes(b if flag else 0 for b, flag in zip(raw[START:START+16384], mask))
        fixed = [hex(0x8000+i) for i in range(16384,32768) if mask[i]]
        if fixed != ['0xc01d','0xc01e','0xc01f','0xc020']:
            raise ValueError(fixed)
        # Indexed loads at $8758/$875F/$8766/$876D feed $4010..$4013.
        # Keep the original fixed bank mapped for this CPU-only comparison.
        test = raw[:START] + sparse + raw[START+16384:]
        for song in ids:
            expected = catalog['cues'][str(song)]
            if probe(test, song) != {k: v for k, v in expected.items() if k != 'pointer'}:
                raise ValueError((label, song))
        sizes = [len(S.encode(sparse[i:i+8192])) for i in (0, 8192)]
        result[label] = dict(ids=ids, cpu_bytes=sum(mask[:16384]),
                             fixed_addresses=fixed, compressed=sizes, replay_verified=True,
                             excess=sum(sizes)-4672, sha256=hashlib.sha256(sparse).hexdigest())
        print(label, result[label], flush=True)
    output = ROOT / 'build/silius-sparse-1214/proof.json'
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(json.dumps(dict(source=SOURCE, measurements=result,
        scope='CPU reads through catalog stopping frames only. Excludes DMA and integration code.'),
        indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
