"""Limit the new stable motor phase to genuine native pipe contact.

The complete contact experiment captured ordinary staircase walls too early.
This synchronous wrapper lets the original phase advance at every non-pipe
face.  Its pipe path retains the already tested stable/floor predicates.
"""
from functools import lru_cache

import compose_prince_near_floor_up_1129 as Near
import prince_stable_contact_1129 as Stable

Loader, H = Near.Loader, Near.H
PARENT = Near.CANDIDATE
CANDIDATE = '7c6fa454405ca121713b8608ad77cad5c7ff9044b31fb93694b3e5b3f27d417d'
PHASE_GATE = 0xA657
ORIGINAL_STABLE = 0xA74A
SOURCE = '''PipeOnlyPhase:
 php
 txa
 pha
 tya
 pha
 lda SavedJoypad1Bits
 cmp #1
 beq Right
 cmp #2
 bne Normal
 lda #0
 beq Probe
Right:
 lda #15
Probe:
 clc
 adc Player_X_Position
 sta CapColumn
 lda Player_PageLoc
 adc #0
 sta CapPage
 jsr ColumnAddress
 lda Player_Y_Position
 clc
 adc #3
 and #$f0
 sec
 sbc #16
 bcc Normal
 cmp #208
 bcs Normal
 tay
 jsr ReadTile
 sec
 sbc #$10
 cmp #6
 bcs Normal
 pla
 tay
 pla
 tax
 plp
 jmp OriginalStable
Normal:
 lda #0
 sta $c08d
 pla
 tay
 pla
 tax
 plp
 lda $c0a6
 rts
'''


@lru_cache(maxsize=8)
def worker(raw, origin):
    Grab = Stable.Grab
    _, labels, _, bundle, _, _ = Grab.worker(raw)
    fields = {n: Grab.Pipe.Cold.W.address(bundle, n) for n in Grab.Play.CONTROL_SYMBOLS}
    fields.update({n: labels[n] for n in ('CapColumn', 'ColumnAddress', 'ReadTile')})
    fields.update(CapPage=labels['CapColumn'] + 1, OriginalStable=ORIGINAL_STABLE)
    code, emitted = Grab.Pipe.Cold.Lift.assemble(SOURCE, fields, origin)
    return code, emitted, fields, bundle


def components(raw, base_parts=None, reverse=False):
    parts = Loader.extract(raw)[0] if base_parts is None else base_parts
    core, metadata, state, private = parts
    code_size = len(worker(raw, 0xA000)[0])
    origin = 0xA000 + len(private) - (code_size if reverse else 0)
    code, labels, fields, bundle = worker(raw, origin)
    original = Loader.Pipe.Cold.Lift.gateway(ORIGINAL_STABLE, bundle)
    updated = Loader.Pipe.Cold.Lift.gateway(labels['PipeOnlyPhase'], bundle)
    at = PHASE_GATE - 0xA000
    old, new = (updated, original) if reverse else (original, updated)
    assert core[at:at + len(old)] == old
    core = core[:at] + new + core[at + len(old):]
    # The original stable code/floor helper must remain exact: sweep and
    # previous-floor wrappers hold authenticated pointers into this worker.
    stable = Stable.worker(raw, ORIGINAL_STABLE)[0]
    assert private[ORIGINAL_STABLE - 0xA000:ORIGINAL_STABLE - 0xA000 + len(stable)] == stable
    if reverse:
        assert private[-len(code):] == code
        private = private[:-len(code)]
    else:
        private += code
    return (core, metadata, state, private), dict(phase_gateway=PHASE_GATE,
        helper_origin=origin, helper_bytes=len(code), helper_SHA256=H(code),
        source_SHA256=H(SOURCE.encode()), raw_pipe_materials=(0x10, 0x15),
        original_stable_entry=ORIGINAL_STABLE, original_stable_bytes_unchanged=True,
        nonpipe_phase='clear C08D and return original C0A6 motor phase',
        no_action_pose_health_or_coordinate_writes=True)


def compose(parent):
    assert H(parent) == PARENT
    parts, _ = components(parent)
    image = Loader.repack(parent, parts, Loader.extract(parent)[1])
    if CANDIDATE:
        assert H(image) == CANDIDATE
    assert inverse(image) == parent
    return image


def inverse(image):
    parts, _ = components(image, reverse=True)
    parent = Loader.repack(image, parts, Loader.extract(image)[1])
    assert H(parent) == PARENT
    return parent


def static_extents(image):
    parts = Loader.extract(image)[0]
    at = PHASE_GATE - 0xA000
    return (*Near.static_extents(image), (3, at, parts[0][at:at + 15]))
