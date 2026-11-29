"""Stdout-only actual-sweep CPU checks, including release/turn-away controls."""

import json
from pathlib import Path

import compose_prince_export_pipe_sweep_1129 as Sweep


def check(raw):
    examples = []
    counts = dict(canonical_same_export=0, residual_reversal_restored=0,
                  release_and_turn_away=0, nonpipe_restored=0, nonhorizontal_or_air_skips=0)
    for left, top in ((448, 176), (608, 160), (736, 144), (912, 144)):
        for side in (1, 2):
            before = left - 18 if side == 1 else left + 50
            after = left - 2 if side == 1 else left + 28
            wanted = left - 15 if side == 1 else left + 31
            q = Sweep.primitive(raw, left=left, top=top, before=before, after=after, side=side)
            assert q['native_after'] == wanted and q['source_after'] == wanted + 8 and q['hold_latch'] == side, q
            counts['canonical_same_export'] += 1
            if left == 912:
                examples.append(q)
            opposite = 3 - side
            q = Sweep.primitive(raw, left=left, top=top, before=before, after=after, side=opposite)
            assert q['native_after'] == after and q['source_after'] == after + 8 and q['hold_latch'] == 0, q
            counts['residual_reversal_restored'] += 1
            away = wanted - 3 if side == 1 else wanted + 3
            q = Sweep.primitive(raw, left=left, top=top, before=wanted, after=away, side=opposite)
            assert q['native_after'] == away and q['source_after'] == away + 8 and q['hold_latch'] == 0, q
            counts['release_and_turn_away'] += 1
            for layout in ('brick', 'empty'):
                q = Sweep.primitive(raw, left=left, top=top, before=before, after=after, side=side, layout=layout)
                assert q['native_after'] == after and q['source_after'] == after + 8 and q['hold_latch'] == 0, q
                counts['nonpipe_restored'] += 1
    for options in (dict(pad=0), dict(pad=8), dict(pad=9), dict(pad=10), dict(pad=128),
                    dict(action=4), dict(action=7), dict(action=10), dict(action=17),
                    dict(action=20), dict(action=49), dict(native_state=1), dict(native_state=2)):
        q = Sweep.primitive(raw, **options)
        assert q['native_after'] == q['exported'] and q['original_sweep_calls'] == 0 and q['hold_latch'] == 0, q
        counts['nonhorizontal_or_air_skips'] += 1
    return dict(passed=True, counts=counts, measured_fourth=examples,
                scope='Existing native sweep and new wrapper execute on CPU; only bank transport is emulated. No linked cold, IRQ or Mesen route claim.',
                Mesen=False, outputs=0)


if __name__ == '__main__':
    raw = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    proof = check(raw)
    proof.update(ROM_SHA256=Sweep.H(raw), source_SHA256=Sweep.H(Path(Sweep.__file__).read_bytes()))
    print('PRINCE_EXPORT_PIPE_SWEEP ' + json.dumps(proof, separators=(',', ':')), flush=True)
