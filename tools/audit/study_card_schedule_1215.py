"""Private fresh-start schedule on top of the delivered stage music changes."""
import study_lives_late_fill_1215 as fill
import study_lives_early_roster_1215 as roster
import study_lives_phase_cost_1215 as phase
import study_lives_half_reset_1215 as split
import study_lives_palette_yield_1215 as palette


def guards(raw, reverse):
    old, new = palette.OLD, palette.NEW
    if reverse:
        old, new = new, old
    data = bytearray(raw)
    for bank in (43, 109, 110, 125, 127):
        at = 16 + bank * 8192 + 0xdc4
        assert data.startswith(old, at)
        data[at:at+len(old)] = new
    return bytes(data)


def change(raw, reverse):
    steps = (fill.transform, roster.transform, phase.swap, split.change, guards)
    for step in reversed(steps) if reverse else steps:
        raw = step(raw, reverse)
    return raw


def compose(raw):
    return change(raw, False)


def inverse(image):
    return change(image, True)
