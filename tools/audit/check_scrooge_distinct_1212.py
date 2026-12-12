"""Phase-independent original DuckTales loop identity, numeric aggregate only."""
from pathlib import Path
import json

import study_scrooge_native_1212 as N

ROOT, OUT, H = N.ROOT, N.OUT, N.H
PARENT = 'dbdccd7a139c79fd5dffd4ae41c22ecdcac72fa277442463fbe232381b89ecc8'


def canonical(values):
    # Booth's least cyclic rotation; hashes contain every ordered APU intent.
    n = len(values)
    doubled = values + values
    i, j, k = 0, 1, 0
    while i < n and j < n and k < n:
        a, b = doubled[i + k], doubled[j + k]
        if a == b:
            k += 1
            continue
        if a > b:
            i = i + k + 1
            if i == j:
                i += 1
        else:
            j = j + k + 1
            if i == j:
                j += 1
        k = 0
    start = min(i, j)
    return H(b''.join(doubled[start:start + n]))


def run():
    previous = OUT.read_bytes()
    assert H(previous) == PARENT
    q = json.loads(previous)
    for path, digest in q['bindings'].items():
        assert H((ROOT / path).read_bytes()) == digest
    raw = N.SOURCE.read_bytes()
    assert H(raw) == N.EXPECTED
    rows = []
    calls = 0
    for track in q['tracks']:
        if not track['sustained']:
            continue
        m = N.Bus(raw)
        c = N.NesMPU(memory=m)
        shared = dict(code={}, minimum_sp=255, calls=0)
        N.invoke(c, 0x8003, track['request'], shared)
        frames = []
        count = track['first'] + 2 * track['APU_period']
        for frame in range(count):
            writes, _ = N.invoke(c, 0x8000, profile=shared)
            if frame >= track['first']:
                frames.append(N.frame_hash(writes))
        period = track['APU_period']
        assert frames[:period] == frames[period:]
        assert N.fundamental(frames[:period]) == period
        digest = canonical(frames[:period])
        # Rotation invariance checks also catch accidental phase-sensitive IDs.
        for shift in (1, period // 3, period - 1):
            rotated = frames[shift:period] + frames[:shift]
            assert canonical(rotated) == digest
        rows.append(dict(request=track['request'], APU_period=period,
                         canonical_cycle_SHA256=digest,
                         repeated_source_period_exact=True))
        calls += count
    assert len(rows) == 9 and len({r['canonical_cycle_SHA256'] for r in rows}) == 9
    q['phase_independent_identity'] = dict(passed=True, sustained_requests=9,
        distinct_cycles=9, source_play_calls=calls, rows=rows,
        first_five_distinct=True, rotation_invariance_cases=3 * len(rows))
    q['bindings'][str(Path(__file__).relative_to(ROOT))] = H(Path(__file__).read_bytes())
    OUT.write_text(json.dumps(q, indent=2) + '\n', encoding='utf-8')
    print('SCROOGE_DISTINCT ' + json.dumps(dict(distinct_cycles=9,
        calls=calls, receipt_SHA256=H(OUT.read_bytes())), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    run()
