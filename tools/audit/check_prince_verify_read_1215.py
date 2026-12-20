"""Actual transfer counts, moved page selector, busy NMI and native pair."""
import json
from pathlib import Path
from unittest.mock import patch
import study_prince_verify_read_1215 as build
import check_lives_reset_comparison_1215 as native

I = build.I
OUT = Path('build/global-lag-1214/dispatch.json')


def run(build=build, namespace='prince_verify_read_1215', extra_scope=False,
        expected_parent='9412b7048459c4cfaeb09302df98e5158126049bc5c9d8506bf920fb8547e5c4', frames_saved=6):
    raw = I.T.ROM.read_bytes()
    image = build.compose(raw)
    assert build.inverse(image) == raw
    assert build.H(raw) == expected_parent
    old, new = map(build.inspect, (raw, image))
    assert old['chunks'] == new['chunks'] and old['packed'] == new['packed']
    counts, checked = {}, {}

    class CPU(I.Base.CPU):
        def step(self):
            m = self.memory
            mon = I.Cold.monitor
            in_decoder = (extra_scope and mon and len(mon.completed) < 3 and
                          (0xc000 <= self.pc < 0xc0e6 or 0xc26a <= self.pc < 0xc2ba))
            if m.rawtags[2] == 2 and (0xc16b <= self.pc < 0xc215 or in_decoder) and mon and len(mon.completed) < 4:
                row, op = m.ram[2][0x215], m.ram[2][0x17a]
                if self.pc == 0xc177:
                    assert op in (0x91, 0xc9)
                    key = row, op
                    counts[key] = counts.get(key, 0)+1
                    assert self.y == 0
                key = self.pc, op, row == 32
                if key not in checked:
                    a, x = I.probe(self, 0)
                    b, y = I.probe(self, 1)
                    c, z = I.probe(self, 2)
                    assert a == b == c and x == y == z
                    checked[key] = x['minimum_SP']
            return super().step()
    # The old accounting module has fixed old entry labels. Record both its
    # reported delta and the observed native timing, without equating them.
    a, x = build.cold(raw)
    with patch.object(I.Base, 'CPU', CPU), patch.object(I.Base, 'Bus', I.Bus):
        b, y = build.cold(image)
    I.Base.compare(a, b, old, new)
    sizes = [r[2] for r in new['rows']]+[254]
    assert counts == {(8*i, op): n for i, n in enumerate(sizes) for op in (0x91, 0xc9)}, counts
    assert len(checked) > 100
    data = json.loads(OUT.read_bytes())
    pairs = []
    for rom in (raw, image):
        row = data['lives_native_foot'][build.H(rom)]['PRINCE PERSIA']
        state = native.read(row, build.H(rom))
        q = row['receipt']['qm']
        pairs.append(dict(state=state, delay=q['confirm_to_lives_frames'], exit=q['lives_to_stage_frames']))
    assert pairs[0]['state']['images'] == pairs[1]['state']['images']
    assert pairs[0]['delay']-pairs[1]['delay'] == frames_saved and pairs[0]['exit'] == pairs[1]['exit']
    assert pairs[0]['state']['frames'][0]-pairs[1]['state']['frames'][0] == frames_saved
    assert pairs[0]['state']['frames'][1:] == pairs[1]['state']['frames'][1:]
    result = dict(parent=build.H(raw), image=build.H(image), bytes_each_pass=sizes,
        cuts=len(checked), minimum_sp=min(checked.values()), native=pairs,
        legacy_accounting_delta=x['total_source_CPU_cycles']-y['total_source_CPU_cycles'],
        note='Legacy accounting assumes old internal entry labels. Native frames are measured separately.',
        source=build.H(Path(build.__file__).read_bytes()), test=build.H(Path(__file__).read_bytes()))
    latest = json.loads(OUT.read_bytes())
    latest[namespace] = result
    OUT.write_text(json.dumps(latest))
    print(result, flush=True)


if __name__ == '__main__':
    run()
