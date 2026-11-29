"""Move a completed native-pipe climb off its single-foot outer edge.

Portable decoded-component transform.  The existing private control entry
calls this only after original action10 has reached pose15/mode0.  Paired,
exposed native cap tiles and a <=16px movement toward the cap are required.
Native/source X move together; Y, action, pose, mode and later walk-off remain
owned by the original engine.  Root owns cold-packet staging integration.
"""

from functools import lru_cache
import struct

from py65.devices.mpu6502 import MPU

import compose_prince_used_ledge_grab_1126 as Grab


Pipe, H = Grab.Pipe, Grab.H
PREFIX = bytes.fromhex('088a489848')

SOURCE = r'''
CompletedClimbControls:
 php
 txa
 pha
 tya
 pha
 jsr SnapCompletedClimb
 jmp OriginalResume

SnapCompletedClimb:
 lda $c616
 cmp #10
 bne EarlyDone
 lda $c617
 cmp #15
 bne EarlyDone
 lda Player_Y_HighPos
 eor #1
 ora $c618
 ora $c085
 bne EarlyDone
 lda Player_Y_Position
 and #15
 cmp #2
 bcs EarlyDone
 lda Player_Y_Position
 and #$f0
 sta CapRow
 lda $c615
 beq Left
 cmp #255
 bne EarlyDone
 lda #13
 bne Foot
EarlyDone:
 rts
Left:
 lda #2
Foot:
 clc
 adc Player_X_Position
 and #$f0
 sta CapColumn
 lda Player_PageLoc
 adc #0
 sta CapPage
 jsr ColumnAddress
 ldy CapRow
 jsr ReadTile
 sta ProbeX
 lda $c615
 and #1
 eor ProbeX
 and #$fd
 cmp #$11
 jne Done
 jsr ClearAbove
 jcs Done
 lda #16
 ldx #0
 ldy $c615
 bne SecondOffsetReady
 lda #$f0
 dex
SecondOffsetReady:
 ; ClearAbove returned C0; the offset selection preserves it.
 adc CapColumn
 sta CapColumn
 txa
 adc CapPage
 sta CapPage
 jsr ColumnAddress
 ldy CapRow
 jsr ReadTile
 eor #1
 cmp ProbeX
 jne Done
 jsr ClearAbove
 jcs Done
 lda #18
 ldx #0
 ldy $c615
 beq OffsetReady
 lda #$ee
 dex
OffsetReady:
 ; ClearAbove returned C0; the offset selection preserves it.
 adc CapColumn
 sta CapColumn
 txa
 adc CapPage
 sta CapPage
 lda CapColumn
 sec
 sbc Player_X_Position
 ; The selected foot lies in this actual cap half.  Its fractional position
 ; bounds the inward correction to eleven pixels, including page crossings.
 ; Full-page carry was already retained in both column-offset operations.
 ldy $c615
 bmi Magnitude
 eor #255
 clc
 adc #1
Magnitude:
 beq Done
 cmp #12
 bcs Done
Commit:
 lda CapColumn
 sta Player_X_Position
 clc
 adc #8
 sta $c60f
 lda CapPage
 sta Player_PageLoc
 adc #0
 sta $c610
Done:
 rts

ClearAbove:
 tya
 sec
 sbc #16
 bcc Ceiling
 tay
 jsr ReadTile
 tax
 lda MTileAttribute,x
 lsr
 rts
Ceiling:
 sec
 rts
'''


def _relax_source(text):
    # Existing assembler has five-byte long branches for jeq/jne/jcs.  It
    # does not define jcs, so spell those two explicit local skips here.
    lines = []
    for i, line in enumerate(text.splitlines()):
        words = line.strip().split()
        if words and words[0] == 'jcs':
            lines += [f' bcc Continue{i}', f' jmp {words[1]}', f'Continue{i}:']
        else:
            lines.append(line)
    return '\n'.join(lines)


@lru_cache(maxsize=8)
def worker(raw, origin=None):
    parts = Pipe.extract(raw)[0]
    _, labels, _, bundle, controls, _ = Grab.worker(raw)
    if origin is None:
        origin = 0xA000 + len(parts[3])
    fields = {name: Pipe.Cold.W.address(bundle, name) for name in Grab.Play.CONTROL_SYMBOLS}
    fields.update({name: labels[name] for name in ('ColumnAddress', 'ReadTile', 'CapColumn')})
    fields['CapPage'] = labels['CapColumn'] + 1
    fields['CapRow'] = labels['CapColumn'] + 2
    fields['OriginalResume'] = controls + len(PREFIX)
    fields['ProbeX'] = controls + len(Grab.Play.control_worker(controls, fields)) - 1
    code, new_labels = Pipe.Cold.Lift.assemble(_relax_source(SOURCE), fields, origin)
    return code, new_labels, bundle, controls, fields


@lru_cache(maxsize=8)
def components(raw, reverse=False):
    """Return changed decoded components plus portable integration evidence."""
    chunks, rows, _, _ = Pipe.extract(raw)
    core, metadata, state, private = chunks
    _, _, _, controls, _ = worker(raw)
    at = controls - 0xA000
    if reverse:
        assert private[at] == 0x4C and private[at + 3:at + 5] == bytes(2)
        origin = int.from_bytes(private[at + 1:at + 3], 'little')
        code, labels, _, _, _ = worker(raw, origin)
        assert private[origin - 0xA000:] == code
        private = private[:origin - 0xA000]
        private = private[:at] + PREFIX + private[at + len(PREFIX):]
    else:
        origin = 0xA000 + len(private)
        code, labels, _, _, _ = worker(raw, origin)
        assert private[at:at + len(PREFIX)] == PREFIX
        hook = bytes((0x4C, origin & 255, origin >> 8, 0, 0))
        private = private[:at] + hook + private[at + len(PREFIX):] + code
    changed = (core, metadata, state, private)
    proof = dict(control_hook_PC=controls, hook_bytes=5,
                 original_prefix=PREFIX.hex(), worker_start=origin, worker_bytes=len(code),
                 worker_SHA256=H(code), private_SHA256=H(private),
                 private_raw_bytes=len(private), private_packed_bytes=len(Pipe.Packet.encode(private)),
                 current_private_staging_capacity=0xC800 - rows[3][0],
                 exact_unchanged_components=(0, 1, 2),
                 guard='completed action10 / pose15 / mode0; paired exposed native cap; toward-cap delta1..16',
                 measured_fourth=dict(cap_left=912, cap_right_exclusive=944, top=144,
                                      from_left=899, safe_left=910, safe_left_feet=(912, 923),
                                      from_right=941, safe_right=930, safe_right_feet=(932, 943)),
                 outputs=0, Mesen=False, gameplay_route=False)
    return changed, proof


def transform(raw, reverse=False):
    """Repack if root's current carrier grants sufficient compressed staging."""
    chunks, proof = components(raw, reverse)
    _, rows, _, _ = Pipe.extract(raw)
    extra = Pipe.Packet.CHR + Pipe.PAGE * 1024
    data = Pipe.Cold._backing(raw) + raw[extra:extra + 1024]
    packed, _ = Pipe.split_packed(data, Pipe.HEAD + 2, rows)
    packed[3] = Pipe.Packet.encode(chunks[3])
    config = list(rows)
    config[3] = (*rows[3][:2], len(packed[3]), len(chunks[3]))
    assert config[3][0] + config[3][2] <= 0xC800, ('Root staging integration required', proof)
    header = bytearray(data[:Pipe.HEAD + 2])
    struct.pack_into('<16H', header, Pipe.TABLE - 32, *(v for row in config for v in row))
    image, _, _ = Pipe.write_packet(raw, header, chunks, packed, Pipe.PAGES)
    assert Pipe.extract(image)[:2] == (chunks, tuple(config))
    return image


def primitive(raw, **changes):
    """Execute the actual assembled helper against a native tile-buffer fixture."""
    chunks, _ = components(raw)
    code, labels, _, controls, _ = worker(raw)
    left, top, side = changes.pop('left', 912), changes.pop('top', 144), changes.pop('side', 1)
    layout = changes.pop('layout', 'pipe')
    memory = bytearray(65536)
    fixed = 16 + 127 * 8192
    memory[0xE000:] = raw[fixed:fixed + 8192]
    memory[0x95D8:0x95DA] = bytes((0, 208))
    memory[0xC615] = 255 if side == 1 else 0
    for page in range(2):
        for row in range(13):
            for column in range(16):
                x_cell, y_cell = page * 256 + column * 16, row * 16 + 32
                tile = 0x54 if y_cell >= 208 else 0
                if (x_cell - left) % 512 < 32 and top <= y_cell < 208:
                    tile = (0x12 if x_cell == left % 512 else 0x13) if y_cell == top else (0x14 if x_cell == left % 512 else 0x15)
                    if layout == 'brick': tile = 0x51
                    if layout == 'empty': tile = 0
                    if layout == 'wrong-half': tile ^= 1
                memory[0x300 + page * 208 + row * 16 + column] = tile
    memory[0xA000:0xA000 + len(chunks[3])] = chunks[3]
    x = changes.pop('x', left - 13 if side == 1 else left + 29)
    memory[0x75], memory[0x5C] = x & 255, x >> 8
    memory[0xBD], memory[0xA4] = changes.pop('y', top - 31), 1
    memory[0xC60F:0xC611] = (x + 8).to_bytes(2, 'little')
    memory[0xC616:0xC619] = bytes((changes.pop('action', 10), changes.pop('pose', 15), changes.pop('mode', 0)))
    memory[0xC084:0xC086] = changes.pop('foot', top + 1).to_bytes(2, 'little')
    for at, value in changes.pop('memory', {}).items():
        memory[at] = value
    assert not changes, changes
    before = bytes(memory)
    cpu = MPU(memory=memory, pc=controls)
    cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = 81, 71, 109, 0x61, 224
    cpu.stPushWord(0x5AFF)
    for _ in range(1200):
        if cpu.pc == controls + len(PREFIX):
            break
        assert memory[cpu.pc], hex(cpu.pc)
        cpu.step()
    else:
        raise AssertionError(('Cap helper bound', hex(cpu.pc)))
    assert cpu.sp == 219 and bytes(memory[0x1DC:0x1E0]) == bytes((109, 71, 0x71, 0xFF))
    assert bytes(memory[0xC611:0xC619]) == before[0xC611:0xC619]
    return dict(before=x, after=memory[0x75] + 256 * memory[0x5C],
                source_after=int.from_bytes(memory[0xC60F:0xC611], 'little'),
                cycles=cpu.processorCycles, changed=memory != bytearray(before))


def check(raw):
    """Geometry, completion and untouched walk-off admission controls only."""
    counts = dict(native_cap_snaps=0, rejected_noncompletion=0, ordinary_walkoff_exact=0,
                  rejected_geometry=0, already_safe_endpoints_exact=0)
    examples = []
    for left in (448, 496, 512, 608, 736, 912):
        for top in (144, 160, 176):
            for side in (1, 2):
                wanted = left - 2 if side == 1 else left + 18
                for delta in range(1, 12):
                    x = wanted - delta if side == 1 else wanted + delta
                    for y in (top - 32, top - 31):
                        q = primitive(raw, left=left, top=top, side=side, x=x, y=y)
                        assert q['after'] == wanted and q['source_after'] == wanted + 8, (left, top, side, delta, y, q)
                        counts['native_cap_snaps'] += 1
                        if left == 912 and top == 144 and delta == 11 and y == 113:
                            examples.append(dict(side=side, **q))
                for x in ((wanted, wanted + 1, wanted + 4) if side == 1 else (wanted, wanted - 1, wanted - 4)):
                    q = primitive(raw, left=left, top=top, side=side, x=x)
                    assert q['after'] == x and q['source_after'] == x + 8
                    counts['already_safe_endpoints_exact'] += 1
    for side in (1, 2):
        for action in range(256):
            if action == 10:
                continue
            q = primitive(raw, side=side, action=action)
            assert q['before'] == q['after'] and q['source_after'] == q['before'] + 8
            counts['rejected_noncompletion'] += 1
            if action in (0, 1, 4, 7, 17, 49):
                counts['ordinary_walkoff_exact'] += 1
        for options in (dict(pose=14), dict(pose=16), dict(mode=1), dict(mode=2),
                        dict(mode=3), dict(mode=6), dict(y=114),
                        dict(layout='brick'), dict(layout='empty'), dict(layout='wrong-half'),
                        dict(memory={0xC085: 1}), dict(memory={0xC615: 1})):
            q = primitive(raw, side=side, **options)
            assert q['before'] == q['after'] and q['source_after'] == q['before'] + 8, (side, options, q)
            counts['rejected_geometry'] += 1
    return dict(passed=True, counts=counts, measured_examples=examples,
                scope='Actual assembled helper against CPU tile-buffer fixtures; no linked route, IRQ, Mesen or delivery claim',
                outputs=0, Mesen=False)
