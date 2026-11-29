"""Admit held Up during the real floor's small landing-pose bob.

The frozen37ed source already waits for native landing action20 to finish.
Its first usable action30 can project two pixels above the floor.  Prove the
nearest real floor within three pixels of both native body and source feet,
then use that exact floor row for cap height and original standing reach.
"""
from functools import lru_cache

import compose_prince_recovery_up_1129 as Base

Combined, Loader, H = Base.Combined, Base.Loader, Base.H
PARENT = Base.CANDIDATE
CANDIDATE = '996a7b9353304afd583d7cd9d14bcb1f28aaeb2940ca1e98b9fb1cdf82ec5e57'

OLD_FLOOR = ''' lda Player_Y_Position
 cmp #48
 jcc Ordinary
 cmp #208
 jcs Ordinary
 and #15
 cmp #4
 jcs Ordinary'''
NEW_FLOOR = ''' lda Player_Y_Position
 clc
 adc #3
 and #$f0
 cmp #48
 jcc Ordinary
 cmp #208
 jcs Ordinary
 sta StandingRow
 lda Player_Y_Position
 sec
 sbc StandingRow
 clc
 adc #3
 cmp #7
 jcs Ordinary
 lda $c084
 sec
 sbc StandingRow
 sec
 sbc #32
 clc
 adc #3
 cmp #7
 jcs Ordinary'''
assert Base.SOURCE.count(OLD_FLOOR) == 1
SOURCE = Base.SOURCE.replace(OLD_FLOOR, NEW_FLOOR)
for old, new in (
    (' lda Player_Y_Position\n and #$f0\n tay\n jsr ReadTile',
     ' lda StandingRow\n tay\n jsr ReadTile'),
    (' lda Player_Y_Position\n sec\n sbc #16\n and #$f0',
     ' lda StandingRow\n sec\n sbc #16'),
    (' lda Player_Y_Position\n and #$f0\n sec\n sbc #48',
     ' lda StandingRow\n sec\n sbc #48'),
):
    assert SOURCE.count(old) == 1
    SOURCE = SOURCE.replace(old, new)


@lru_cache(maxsize=8)
def worker(reference83, origin, ordinary_resume):
    Reach = Base.Reach
    _, labels, _, bundle, controls, _ = Reach.Up.Grab.worker(reference83)
    fields = {n: Reach.Up.Pipe.Cold.W.address(bundle, n) for n in Reach.Up.Grab.Play.CONTROL_SYMBOLS}
    fields.update({n: labels[n] for n in ('ColumnAddress', 'ReadTile', 'CapColumn')})
    # Existing reverse/cap scratch is synchronous and unused until AAB8.  The
    # standing row is consumed before that original routine can reuse it.
    fields.update(CapPage=labels['CapColumn'] + 1, StandingRow=labels['CapColumn'] + 2,
                  OriginalResume=ordinary_resume)
    lines = []
    for i, line in enumerate(SOURCE.splitlines()):
        words = line.strip().split()
        if words and words[0] in ('jcc', 'jcs'):
            lines += [f' {"bcs" if words[0] == "jcc" else "bcc"} Continue{i}',
                      f' jmp {words[1]}', f'Continue{i}:']
        else:
            lines.append(line)
    code, emitted = Reach.Up.Pipe.Cold.Lift.assemble('\n'.join(lines), fields, origin)
    return code + bytes(1), emitted, bundle, controls


@lru_cache(maxsize=2)
def components(parent):
    assert H(parent) == PARENT
    reference = Combined.inverse(Base.inverse(parent))
    core, metadata, state, private = Loader.extract(parent)[0]
    origin = int.from_bytes(private[0x536:0x538], 'little')
    resume = int.from_bytes(private[-3:-1], 'little')
    old = Base.worker(reference, origin, resume)[0]
    assert private[origin - 0xA000:] == old
    code = worker(reference, origin, resume)[0]
    return (core, metadata, state, private[:origin - 0xA000] + code), dict(
        origin=origin, original_bytes=len(old), worker_bytes=len(code), original_resume=resume,
        worker_SHA256=H(code), source_SHA256=H(SOURCE.encode()),
        nearest_floor_tolerance=3, body_and_foot_must_match_real_floor=True,
        standing_row_used_for=('native_floor_proof', 'four_high_cap_scan', 'standing_source_Y'),
        eligible_actions=(0, 1, 30, 32), unchanged_components=(0, 1, 2),
        unchanged_private_prefix=origin - 0xA000)


def compose(parent):
    parts, _ = components(parent)
    image = Loader.repack(parent, parts, Loader.extract(parent)[1])
    if CANDIDATE:
        assert H(image) == CANDIDATE
    assert inverse(image) == parent
    return image


def inverse(image):
    core, metadata, state, private = Loader.extract(image)[0]
    origin = int.from_bytes(private[0x536:0x538], 'little')
    resume = int.from_bytes(private[-3:-1], 'little')
    prefix = private[:origin - 0xA000]
    cap_entry = resume - len(Base.Reach.PREFIX)
    hook = bytes((0x4C, cap_entry & 255, cap_entry >> 8, 0, 0))
    capped = prefix[:0x535] + hook + prefix[0x53A:]
    capped_image = Loader.repack(image, (core, metadata, state, capped), Loader.extract(image)[1])
    reference = Combined.Cap.inverse(capped_image)
    old = Base.worker(reference, origin, resume)[0]
    parent = Loader.repack(image, (core, metadata, state, prefix + old), Loader.extract(image)[1])
    assert H(parent) == PARENT
    assert components(parent)[0] == (core, metadata, state, private)
    return parent


static_extents = Base.static_extents
