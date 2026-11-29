"""Portable first Up reach at a real native pipe face; no resident/native claim.

Prove a native floor and the exposed face's cap four tile rows above it, then
enter the original standing-Up initializer with its required standing frame.
The original AAB8/A413 path owns reach, clearance, hang and climb admission.
No action10/hang result, terrain or Y ascent is forced.  Root owns packaging.
"""

from collections import Counter
from functools import lru_cache
import json
from pathlib import Path

from py65.devices.mpu6502 import MPU

import compose_prince_used_ledge_grab_1126 as Grab
import compose_prince_pipe_face_stop_1126 as Stop


Pipe, H = Grab.Pipe, Grab.H
PREFIX = bytes.fromhex('088a489848')
SOURCE = r'''
FlushUpControls:
 php
 txa
 pha
 tya
 pha
 lda SavedJoypad1Bits
 and #8
 bne HeldUp
 lda #0
 sta FlushUpLatch
 jmp Ordinary
HeldUp:
 lda FlushUpLatch
 jne Ordinary
 lda SavedJoypad1Bits
 cmp #8
 beq Facing
 cmp #9
 beq Right
 cmp #10
 jne Ordinary
 lda $c615
 jne Ordinary
 jmp Left
Facing:
 lda $c615
 beq Left
Right:
 lda $c615
 jpl Ordinary
 lda #15
 bne Probe
Left:
 lda #0
Probe:
 clc
 adc Player_X_Position
 sta CapColumn
 lda Player_PageLoc
 adc #0
 sta CapPage
 lda Player_Y_HighPos
 cmp #1
 jne Ordinary
 lda $c085
 jne Ordinary
 lda Player_Y_Position
 cmp #48
 jcc Ordinary
 cmp #208
 jcs Ordinary
 and #15
 cmp #4
 jcs Ordinary
 lda $c616
 cmp #28
 jeq Ordinary
 lda $c618
 cmp #2
 jeq Ordinary
 cmp #6
 jeq Ordinary
 ; Verify real floor under the body, independent of the transient native
 ; Player_State export seen during original source controls.
 lda CapColumn
 pha
 lda CapPage
 pha
 lda Player_X_Position
 clc
 adc #8
 sta CapColumn
 lda Player_PageLoc
 adc #0
 sta CapPage
 jsr ColumnAddress
 lda Player_Y_Position
 and #$f0
 tay
 jsr ReadTile
 tax
 lda MTileAttribute,x
 lsr
 pla
 sta CapPage
 pla
 sta CapColumn
 jcc Ordinary
 lda CapColumn
 and #15
 ldx $c615
 bne RightNear
 cmp #12
 jcc Ordinary
 bcs Near
RightNear:
 cmp #4
 jcs Ordinary
Near:
 lda CapColumn
 and #$f0
 sta CapColumn
 jsr ColumnAddress
 lda Player_Y_Position
 sec
 sbc #16
 and #$f0
 tay
 ldx #4
FindCap:
 jsr ReadTile
 and #$fd
 cmp #$10
 beq LeftHalf
 cmp #$11
 bne Higher
 lda $c615
 beq Initialize
 bne Higher
LeftHalf:
 lda $c615
 bne Initialize
Higher:
 tya
 sec
 sbc #16
 jcc Ordinary
 tay
 dex
 bne FindCap
 beq Ordinary
Initialize:
 ; Preserve stock controls at two/three-high pipes. Only four-high reaches
 ; need the standing initializer, once per uninterrupted Up hold.
 cpx #2
 jcs Ordinary
 lda #1
 sta FlushUpLatch
 lda Player_X_Position
 clc
 adc #8
 sta $c60f
 lda Player_PageLoc
 adc #0
 sta $c610
 lda Player_Y_Position
 sec
 sbc #48
 sta $c611
 sta $c08b
 lda #15
 sta $c617
 lda #8
 sta $c40a
 pla
 tay
 pla
 tax
 plp
 lda #$b8
 sta $016c
 lda #$aa
 sta $016d
 lda #3
 jsr $015a
 jmp $c383
Ordinary:
 jmp OriginalResume
FlushUpLatch:
'''


@lru_cache(maxsize=4)
def worker(raw, origin=None, ordinary_resume=None):
    core, _, _, private = Pipe.extract(raw)[0]
    _, labels, _, bundle, controls, _ = Grab.worker(raw)
    assert core[0xAB8:0xAC0] == bytes.fromhex('a91c8df4c42051aa')
    fields = {name: Pipe.Cold.W.address(bundle, name) for name in Grab.Play.CONTROL_SYMBOLS}
    fields.update({name: labels[name] for name in ('ColumnAddress', 'ReadTile', 'CapColumn')})
    fields.update(CapPage=labels['CapColumn'] + 1,
                  OriginalResume=ordinary_resume if ordinary_resume is not None else controls + len(PREFIX))
    origin = origin or 0xA000 + len(private)
    lines = []
    for i, line in enumerate(SOURCE.splitlines()):
        words = line.strip().split()
        if words and words[0] in ('jcc', 'jcs'):
            branch = 'bcs' if words[0] == 'jcc' else 'bcc'
            lines += [f' {branch} Continue{i}', f' jmp {words[1]}', f'Continue{i}:']
        else:
            lines.append(line)
    code, emitted = Pipe.Cold.Lift.assemble('\n'.join(lines), fields, origin)
    return code + bytes(1), emitted, bundle, controls


def components(raw):
    core, metadata, state, private = Pipe.extract(raw)[0]
    code, labels, _, controls = worker(raw)
    at = controls - 0xA000
    assert private[at:at + len(PREFIX)] == PREFIX
    gate = b'\x4c' + labels['FlushUpControls'].to_bytes(2, 'little') + b'\xea\xea'
    changed = private[:at] + gate + private[at + len(PREFIX):] + code
    parts = core, metadata, state, changed
    return parts, dict(private_old=len(private), private_new=len(changed),
        packed_old=len(Pipe.Packet.encode(private)), packed_new=len(Pipe.Packet.encode(changed)),
        source_SHA256=H(SOURCE.encode()), control_entry=controls,
        first_try_entry=labels['FlushUpControls'], authentic_initializer=0xAAB8,
        original_initializer_preimage='a91c8df4c42051aa', native_Mesen=False,
        geometry='Real native floor, within three pixels of pipe face, correct cap half four rows above floor; once per Up hold',
        packaging_qualified=False)


def combined_cap_components(raw, base_parts=None, reverse=False):
    """Chain Up -> cap -> original controls with one saved-register frame.

    Up's ordinary path enters cap+5, skipping the cap wrapper's already
    executed identical prologue.  Both original hooks and arbitrary preceding
    grounded/sweep workers are retained byte-for-byte on inverse.
    """
    import compose_prince_climb_cap_1129 as Cap
    original = Pipe.extract(raw)[0] if base_parts is None else base_parts
    assert base_parts is None or not reverse
    core, metadata, state, private = original
    controls = Grab.worker(raw)[4]
    at = controls - 0xA000
    if reverse:
        assert private[at] == 0x4C and private[at + 3:at + 5] == bytes((0xEA, 0xEA))
        up_origin = int.from_bytes(private[at + 1:at + 3], 'little')
        assert private[-4] == 0x4C and private[-1] == 0
        cap_origin = int.from_bytes(private[-3:-1], 'little') - len(PREFIX)
        up, up_labels, _, _ = worker(raw, up_origin, cap_origin + len(PREFIX))
        cap, cap_labels, _, cap_controls, _ = Cap.worker(raw, cap_origin)
        assert cap_controls == controls and cap[:len(PREFIX)] == PREFIX
        assert private[up_origin - 0xA000:] == up
        assert private[cap_origin - 0xA000:up_origin - 0xA000] == cap
        parent_private = private[:cap_origin - 0xA000]
        parent_private = parent_private[:at] + PREFIX + parent_private[at + len(PREFIX):]
        changed = core, metadata, state, parent_private
    else:
        assert private[at:at + len(PREFIX)] == PREFIX
        cap_origin = 0xA000 + len(private)
        cap, cap_labels, _, cap_controls, _ = Cap.worker(raw, cap_origin)
        assert cap_controls == controls and cap[:len(PREFIX)] == PREFIX
        up_origin = cap_origin + len(cap)
        up, up_labels, _, _ = worker(raw, up_origin, cap_origin + len(PREFIX))
        assert up[:len(PREFIX)] == PREFIX
        hook = bytes((0x4C, up_origin & 255, up_origin >> 8, 0xEA, 0xEA))
        new_private = private[:at] + hook + private[at + len(PREFIX):] + cap + up
        changed = core, metadata, state, new_private
        restored = new_private[:len(private)]
        restored = restored[:at] + PREFIX + restored[at + len(PREFIX):]
        assert restored == private
    assert changed[:3] == original[:3]
    return changed, dict(cap_origin=cap_origin, cap_bytes=len(cap), up_origin=up_origin,
        up_bytes=len(up), original_controls=controls,
        Up_ordinary_continuation=cap_origin + len(PREFIX), cap_ordinary_continuation=controls + len(PREFIX),
        one_shared_register_prologue=True, both_appended_workers_exact=True,
        earlier_private_bytes_restored_exactly=True, unchanged_components=(0, 1, 2),
        private_raw_bytes=len(changed[3]), private_packed_bytes=len(Pipe.Packet.encode(changed[3])),
        source_SHA256=H(SOURCE.encode()), Mesen=False)


def static_extents(raw):
    parts = Pipe.extract(raw)[0]
    controls = Grab.worker(raw)[4]
    at = controls - 0xA000
    return ((1, at, parts[3][at:at + len(PREFIX)]),)


def reach_primitive(raw, *, top=144, side=1, action=1, pose=8, mode=1):
    """Run the real source initializer; model only the farcall bank transport."""
    parts, _ = components(raw)
    _, labels, _, _ = worker(raw)
    memory, x = Stop.fixture(raw, left=912, top=top, side=side, native_state=2)
    fixed = 16 + 126 * 8192
    memory[0x8000:0xA000] = raw[fixed:fixed + 8192]
    memory[0xA000:0xA000 + len(parts[3])] = parts[3]
    memory[0xC800:0xC800 + len(parts[1])] = parts[1]
    memory[0xC0B0:0xC0B0 + len(parts[2])] = parts[2]
    memory[0xC615] = 255 if side == 1 else 0
    memory[0xC616:0xC619] = bytes((action, pose, mode))
    memory[0xC60F:0xC611] = (x + 8).to_bytes(2, 'little')
    memory[0xDC] = 8
    banks = {1: bytearray(memory[0xA000:0xC000]),
             3: bytearray(parts[0].ljust(8192, bytes((0,))))}
    cpu = MPU(memory=memory, pc=labels['FlushUpControls'])
    cpu.sp = 224
    cpu.stPushWord(0x5AFF)
    active, returning, calls = 1, [], []
    for steps in range(30_000):
        if returning and (cpu.pc, cpu.sp) == returning[-1][:2]:
            _, _, restored = returning.pop()
            banks[active][:] = memory[0xA000:0xC000]
            memory[0xA000:0xC000] = banks[restored]
            active = restored
        if cpu.pc == 0xC383:
            break
        if cpu.pc == 0x015A:
            selected = cpu.a
            target = int.from_bytes(memory[0x16C:0x16E], 'little')
            assert selected in banks, (selected, hex(target))
            ret = (int.from_bytes(memory[0x101 + cpu.sp:0x103 + cpu.sp], 'little') + 1) & 65535
            returning.append((ret, cpu.sp + 2, active))
            banks[active][:] = memory[0xA000:0xC000]
            memory[0xA000:0xC000] = banks[selected]
            active, cpu.pc = selected, target
            calls.append((selected, target))
        assert memory[cpu.pc], ('Original reach BRK', hex(cpu.pc), active)
        cpu.step()
    else:
        raise AssertionError(('Original reach instruction bound', hex(cpu.pc)))
    assert calls == [(3, 0xAAB8)] and not returning and active == 1
    assert cpu.sp == 222
    assert memory[0xC616:0xC619] == bytes((28, 15, 255))
    assert memory[0xC613:0xC615] == bytes.fromhex('8599')
    assert int.from_bytes(memory[0xC60F:0xC611], 'little') == x + 8
    assert memory[0xC611] == 128
    return dict(pipe_left=912, top=top, direction=side, native_x=x,
                source_x=x + 8, action=28, pose=15, mode=255,
                script=0x9985, initializer=0xAAB8, instructions=steps,
                actual_original_source_executed=True, bank_transport_emulated=True)


def check(raw):
    parts, proof = components(raw)
    code, labels, _, _ = worker(raw)
    counts, rows = Counter(), []
    for left in (448, 608, 736, 912, 496):
        for top in (144,):
            for side in (1, 2):
                for action, pose, mode in ((1, 8, 1), (32, 40, 255), (47, 1, 255), (49, 108, 3)):
                    m, x = Stop.fixture(raw, left=left, top=top, side=side)
                    m[0xA000:0xA000 + len(parts[3])] = parts[3]
                    m[0xDC] = 8
                    m[0xC616:0xC619] = bytes((action, pose, mode))
                    cpu = MPU(memory=m, pc=labels['FlushUpControls'])
                    cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = 71, 53, 91, 0x31, 224
                    cpu.stPushWord(0x5AFF)
                    for _ in range(1200):
                        if cpu.pc == 0x15A:
                            assert cpu.a == 3 and m[0x16C:0x16E] == bytes.fromhex('b8aa')
                            assert m[0xC616:0xC618] == bytes((action, 15))
                            assert int.from_bytes(m[0xC60F:0xC611], 'little') == x + 8
                            assert m[0xC611] == 128 and m[0xC40A] == 8
                            assert cpu.sp == 220
                            counts['standing_Up_initializations'] += 1
                            if action == 1 and left == 912:
                                rows.append(dict(pipe_left=left, top=top, direction=side,
                                                 native_x=x, source_x=x + 8,
                                                 source_pose=15, original_entry=0xAAB8))
                            break
                        if cpu.pc == 0xC383 or cpu.pc == labels['OriginalResume']:
                            raise AssertionError(('Missed flush Up initialization', left, top, side, action))
                        assert m[cpu.pc], hex(cpu.pc)
                        cpu.step()
                    else:
                        raise AssertionError('Flush Up instruction bound')
    for side in (1, 2):
        for options in (dict(pad=0), dict(pad=side), dict(pad=136), dict(pad=12),
                        dict(pad=10 if side == 1 else 9), dict(high=2),
                        dict(layout='brick'), dict(layout='empty'), dict(top=160), dict(top=176)):
            fixture_options = dict(left=912, top=144, side=side)
            fixture_options.update(options)
            m, _ = Stop.fixture(raw, **fixture_options)
            m[0xA000:0xA000 + len(parts[3])] = parts[3]
            if 'pad' not in options: m[0xDC] = 8
            cpu = MPU(memory=m, pc=labels['FlushUpControls'])
            cpu.p, cpu.sp = 0x31, 224
            cpu.stPushWord(0x5AFF)
            for _ in range(1200):
                if cpu.pc == labels['OriginalResume']:
                    counts['ordinary_controls_retained'] += 1
                    break
                assert cpu.pc != 0x15A, (side, options)
                assert m[cpu.pc], hex(cpu.pc)
                cpu.step()
            else:
                raise AssertionError(('Ordinary controls did not resume', side, options))
    reached = [reach_primitive(raw, top=top, side=side, **start)
               for top in (144,) for side in (1, 2)
               for start in (dict(), dict(action=49, pose=108, mode=3))]
    counts['actual_original_reach_initializations'] = len(reached)
    for side in (1, 2):
        m, _ = Stop.fixture(raw, left=912, top=144, side=side)
        m[0xA000:0xA000 + len(parts[3])] = parts[3]
        for pad, expected in ((8, 0x15A), (8, labels['OriginalResume']),
                              (0, labels['OriginalResume']), (8, 0x15A)):
            m[0xDC] = pad
            m[0xC616:0xC619] = bytes((49, 108, 3))
            cpu = MPU(memory=m, pc=labels['FlushUpControls'])
            cpu.sp = 224
            cpu.stPushWord(0x5AFF)
            for _ in range(1200):
                if cpu.pc in (0x15A, labels['OriginalResume']):
                    assert cpu.pc == expected, (side, pad, hex(cpu.pc), hex(expected))
                    counts['Up_hold_latch_transitions'] += 1
                    break
                assert m[cpu.pc], hex(cpu.pc)
                cpu.step()
            else:
                raise AssertionError('Held-Up latch instruction bound')
    return dict(proof, counts=dict(counts), fourth_pipe=rows,
                original_reach_examples=reached[:2],
                scope='Source-linked geometry and actual original initializer/query CPU fixtures; subsequent animation/climb continuation and resident cadence remain unqualified.',
                outputs=0)


if __name__ == '__main__':
    raw = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    import compose_prince_fourth_landing_1129 as Landing
    if H(raw) == Landing.CANDIDATE:
        raw = Landing.inverse(raw)
    print('PRINCE_FLUSH_UP ' + json.dumps(check(raw), separators=(',', ':')), flush=True)
