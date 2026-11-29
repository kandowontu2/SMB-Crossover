"""Keep held Up available until real pipe-face landing recovery has ended.

Follow-on to frozen7b8d.  The same real floor/cap/face proof and authentic
BD06/AAB8 reach remain.  Landing, falling and injury actions cannot consume
the once-per-hold request; ordinary controls own those updates.
"""
from functools import lru_cache

import compose_prince_swept_reach_1129 as Combined

Reach, Loader, H = Combined.Reach, Combined.Loader, Combined.H
PARENT = Combined.CANDIDATE
CANDIDATE = '37edfcf20604d080faced54de5e65a13b9be5687ae912277c5e82822cf17a9ae'
GUARD = ''' lda $c616
 beq GroundedReach
 cmp #1
 beq GroundedReach
 cmp #30
 beq GroundedReach
 cmp #32
 jne Ordinary
GroundedReach:
'''
SOURCE = Reach.SOURCE.replace(' lda #1\n sta FlushUpLatch', GUARD + ' lda #1\n sta FlushUpLatch')
SOURCE = SOURCE.replace(' lda Player_Y_Position\n sec\n sbc #48',
                        ' lda Player_Y_Position\n and #$f0\n sec\n sbc #48')
assert SOURCE != Reach.SOURCE


@lru_cache(maxsize=8)
def worker(reference83, origin, ordinary_resume):
    _, labels, _, bundle, controls, _ = Reach.Up.Grab.worker(reference83)
    fields = {n: Reach.Up.Pipe.Cold.W.address(bundle, n) for n in Reach.Up.Grab.Play.CONTROL_SYMBOLS}
    fields.update({n: labels[n] for n in ('ColumnAddress', 'ReadTile', 'CapColumn')})
    fields.update(CapPage=labels['CapColumn'] + 1, OriginalResume=ordinary_resume)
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
def components(combined):
    assert H(combined) == PARENT
    reference = Combined.inverse(combined)
    core, metadata, state, private = Loader.extract(combined)[0]
    at = 0x535
    origin = int.from_bytes(private[at + 1:at + 3], 'little')
    resume = int.from_bytes(private[-3:-1], 'little')
    original = Reach.worker(reference, origin, resume)[0]
    assert private[origin - 0xA000:] == original
    code, labels, _, _ = worker(reference, origin, resume)
    result = core, metadata, state, private[:origin - 0xA000] + code
    return result, dict(origin=origin, original_bytes=len(original), worker_bytes=len(code),
        original_resume=resume, source_SHA256=H(SOURCE.encode()), worker_SHA256=H(code),
        eligible_actions=(0, 1, 30, 32), latch_consumed_only_when_grounded=True,
        standing_source_Y='proven native floor row minus48; transient floor residue discarded',
        unchanged_decoded_components=(0, 1, 2), unchanged_private_prefix=origin - 0xA000)


def compose(combined):
    parts, _ = components(combined)
    image = Loader.repack(combined, parts, Loader.extract(combined)[1])
    if CANDIDATE:
        assert H(image) == CANDIDATE
    assert inverse(image) == combined
    return image


def inverse(image):
    core, metadata, state, private = Loader.extract(image)[0]
    origin = int.from_bytes(private[0x536:0x538], 'little')
    resume = int.from_bytes(private[-3:-1], 'little')
    # Removing the typed guard restores the frozen worker bytes without
    # recovering a historical ROM or changing any broader contact components.
    provisional = private[:origin - 0xA000]
    # A source-independent reference is available by restoring the cap hook,
    # stripping the Up tail, then invoking the frozen cap/grounded inverse.
    cap_entry = resume - len(Reach.PREFIX)
    hook = bytes((0x4C, cap_entry & 255, cap_entry >> 8, 0, 0))
    capped = provisional[:0x535] + hook + provisional[0x53A:]
    capped_image = Loader.repack(image, (core, metadata, state, capped), Loader.extract(image)[1])
    reference = Combined.Cap.inverse(capped_image)
    old = Reach.worker(reference, origin, resume)[0]
    combined = Loader.repack(image, (core, metadata, state, provisional + old), Loader.extract(image)[1])
    assert H(combined) == PARENT
    expected, _ = components(combined)
    assert expected == (core, metadata, state, private)
    return combined


def static_extents(image):
    return Combined.static_extents(image)
