"""Run the proven native pipe sweep before Prince's draw/camera publication.

Portable private worker only.  Reuses the existing full-width native sweep
BD3E->DFDB, including its crossed-column order and two body-row probes.  Keep
only real pipe10..15 contacts; other native endpoint changes are restored.
The original first-pipe phase hold and completed-climb helper are untouched.
Root owns packet integration and emulator validation.
"""

from functools import lru_cache

from py65.devices.mpu6502 import MPU

import compose_prince_used_ledge_grab_1126 as Grab


Pipe, H = Grab.Pipe, Grab.H
HOOK, RESUME = 0xC3CF, 0xC3DF
OLD = bytes.fromhex('a57538ed1f078d5a07ad0fc638ed1f07')
SHIM = bytes.fromhex('a9008d6db320dbdfad6db360')

SOURCE = r'''
ExportPipeSweep:
 php
 pha
 txa
 pha
 tya
 pha
 lda SavedJoypad1Bits
 cmp #1
 beq Horizontal
 cmp #2
 bne Done
Horizontal:
 lda Player_State
 bne Done
 lda Player_Y_HighPos
 cmp #1
 bne Done
 lda GameEngineSubroutine
 cmp #8
 bne Done
 lda $c616
 cmp #2
 bcs Done
 lda Player_X_Position
 pha
 lda Player_PageLoc
 pha
 lda #SweepLow
 sta $016c
 lda #SweepHigh
 sta $016d
 lda #3
 jsr $015a
 ; The RAM3 shim returns its actual query byte in A across the bank restore.
 sec
 sbc #$10
 cmp #6
 bcs RestoreEndpoint
 ; The first crossed pipe face is even when moving right, odd when moving
 ; left.  A newly reversed pad must not canonicalize residual opposite motion
 ; or latch a hold in that opposite direction.
 eor SavedJoypad1Bits
 and #1
 beq RestoreEndpoint
 lda SavedJoypad1Bits
 cmp #1
 beq CanonicalRight
 lda Player_X_Position
 clc
 adc #16
 sta Player_X_Position
 lda Player_PageLoc
 adc #0
 sta Player_PageLoc
 jmp CanonicalReady
CanonicalRight:
 lda Player_X_Position
 bne RightLow
 dec Player_PageLoc
RightLow:
 dec Player_X_Position
CanonicalReady:
 lda SavedJoypad1Bits
 sta $c08d
 pla
 pla
 lda Player_X_Position
 clc
 adc #8
 sta $c60f
 lda Player_PageLoc
 adc #0
 sta $c610
 lda Player_X_Position
 sec
 sbc $c0a7
 sta Player_X_Scroll
 asl
 asl
 asl
 asl
 sta Player_X_Speed
 jmp Done
RestoreEndpoint:
 pla
 sta Player_PageLoc
 pla
 sta Player_X_Position
Done:
 pla
 tay
 pla
 tax
 pla
 plp
 ; Exact displaced camera/render-X publication prefix.
 lda Player_X_Position
 sec
 sbc ScreenLeft_X_Pos
 sta Player_Pos_ForScroll
 lda $c60f
 sec
 sbc ScreenLeft_X_Pos
 jmp Resume
'''


def _relax_done(text):
    lines = []
    inverse = {'bne': 'beq', 'beq': 'bne', 'bcc': 'bcs', 'bcs': 'bcc'}
    for i, line in enumerate(text.splitlines()):
        words = line.strip().split()
        if len(words) == 2 and words[0] in inverse and words[1] == 'Done':
            lines += [f' {inverse[words[0]]} SkipDone{i}', ' jmp Done', f'SkipDone{i}:']
        else:
            lines.append(line)
    return '\n'.join(lines)


@lru_cache(maxsize=8)
def _parts(raw):
    return Pipe.extract(raw)[0]


@lru_cache(maxsize=8)
def worker(raw, origin=None, grounded_entry=None, sweep_entry=0xA699):
    parts = _parts(raw)
    if origin is None:
        origin = 0xA000 + len(parts[3])
    bundle = dict(Pipe.Cold.W.Symbols.bundle(), raw=raw)
    fields = {n: Pipe.Cold.W.address(bundle, n) for n in
              ('SavedJoypad1Bits', 'Player_State', 'Player_Y_HighPos', 'GameEngineSubroutine',
               'Player_X_Position', 'Player_PageLoc', 'Player_X_Scroll', 'Player_X_Speed',
               'ScreenLeft_X_Pos', 'Player_Pos_ForScroll')}
    fields['Resume'] = RESUME
    fields['SweepLow'], fields['SweepHigh'] = sweep_entry & 255, sweep_entry >> 8
    text = SOURCE
    if grounded_entry is not None:
        fields['GroundedFloor'] = grounded_entry
        old = ''' lda Player_State
 bne Done
 lda Player_Y_HighPos
 cmp #1
 bne Done
 lda GameEngineSubroutine
 cmp #8
 bne Done
 lda $c616
 cmp #2
 bcs Done'''
        new = ''' lda $c616
 beq TryGrounded
 cmp #1
 beq TryGrounded
 cmp #30
 beq TryGrounded
 cmp #32
 bne Done
TryGrounded:
 jsr GroundedFloor
 bcc Done
 lda GameEngineSubroutine
 cmp #8
 bne Done'''
        assert text.count(old) == 1
        text = text.replace(old, new, 1)
    # Reuse only exact retained sweep entries and body.  All currently
    # delivered Prince changes are disjoint from these canonical bytes.
    assert parts[0][0x1D3E:0x1D42] == bytes.fromhex('4cdbdfea')
    assert parts[1][0x17DB:0x17E0] == bytes.fromhex('08484ca3d5')
    assert parts[2][HOOK - 0xC0B0:RESUME - 0xC0B0] == OLD
    code, labels = Pipe.Cold.Lift.assemble(_relax_done(text), fields, origin)
    return code, labels, bundle, fields


def components(raw):
    """Return preimage-local components and metadata for root's transport."""
    parts = _parts(raw)
    core, metadata, state, private = parts
    code, labels, bundle, _ = worker(raw)
    gate = Pipe.Cold.Lift.gateway(labels['ExportPipeSweep'], bundle).ljust(len(OLD), bytes((0xEA,)))
    at = HOOK - 0xC0B0
    assert state[at:at + len(OLD)] == OLD
    state = state[:at] + gate + state[at + len(OLD):]
    out = core, metadata, state, private + code
    proof = dict(worker_start=0xA000 + len(private), worker_bytes=len(code), worker_SHA256=H(code),
                 export_hook=HOOK, export_resume=RESUME, export_preimage=OLD.hex(),
                 state_stream_offset=at, unchanged_components=(0, 1),
                 private_prefix_exact=out[3][:len(private)] == private,
                 gate='native ground/state0, high1, action0/1 and exact horizontal pad1/2',
                 existing_sweep='RAM3:BD3E -> RAM2:DFDB; previous native C0A7/A8; bodyY+8/+24',
                 source_sync='current native X+8; full page carry; XScroll/speed recomputed on pipe contact',
                 required_runtime_shim=dict(PC=0xA699, bytes=SHIM.hex(),
                                            owner='root retired private-query prefix allocation; install separately'),
                 private_packed_bytes=len(Pipe.Packet.encode(out[3])),
                 Mesen=False, outputs=0, route_executed=False)
    return out, proof


def primitive(raw, *, left=912, top=144, before=894, after=910, side=1,
              y=176, pad=None, action=1, native_state=0, layout='pipe'):
    """Actual existing sweep CPU, with just its bank transport emulated."""
    parts, proof = components(raw)
    code, labels, _, fields = worker(raw)
    original = _parts(raw)
    memory = bytearray(65536)
    low_fixed = 16 + 126 * 8192
    memory[0x8000:0xA000] = raw[low_fixed:low_fixed + 8192]
    memory[0xA000:0xA000 + len(parts[3])] = parts[3]
    memory[0xC0B0:0xC0B0 + len(original[2])] = original[2]
    memory[0xC800:0xC800 + len(parts[1])] = parts[1]
    fixed = 16 + 127 * 8192
    memory[0xE000:] = raw[fixed:fixed + 8192]
    memory[0x95D8:0x95DA] = bytes((0, 208))
    for page in range(2):
        for row in range(13):
            for column in range(16):
                x_cell, y_cell = page * 256 + column * 16, row * 16 + 32
                tile = 0x54 if y_cell >= 208 else 0
                if (x_cell - left) % 512 < 32 and top <= y_cell < 208:
                    tile = (0x12 if x_cell == left % 512 else 0x13) if y_cell == top else (0x14 if x_cell == left % 512 else 0x15)
                    if layout == 'brick': tile = 0x51
                    if layout == 'empty': tile = 0
                memory[0x300 + page * 208 + row * 16 + column] = tile
    for name, value in dict(SavedJoypad1Bits=side if pad is None else pad,
                            Player_State=native_state, Player_Y_HighPos=1,
                            GameEngineSubroutine=8, ScreenLeft_X_Pos=max(0, before - 120) & 255).items():
        memory[fields[name]] = value
    memory[0x071D] = max(0, before - 120) >> 8
    memory[0x75], memory[0x5C], memory[0xBD] = after & 255, after >> 8, y
    memory[0xC0A7:0xC0A9] = before.to_bytes(2, 'little')
    memory[0xC60F:0xC611] = (after + 8).to_bytes(2, 'little')
    memory[0xC616] = action
    memory[0xC084:0xC086] = (y + 32).to_bytes(2, 'little')
    memory[0xC0AA] = 1
    memory[0xC0A9] = memory[Pipe.Cold.W.address(dict(Pipe.Cold.W.Symbols.bundle(), raw=raw), 'FrameCounter')] = 16
    cpu = MPU(memory=memory, pc=labels['ExportPipeSweep'])
    cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = 81, 71, 109, 0x61, 224
    cpu.stPushWord(0x5AFF)
    banks = {1: bytearray(memory[0xA000:0xC000]), 3: bytearray(original[0].ljust(8192, bytes((0,))))}
    banks[3][0x699:0x699 + len(SHIM)] = SHIM
    active_bank = 1
    returning = []
    calls = 0
    queries = []
    actual_tile = 0
    for _ in range(5000):
        if returning and (cpu.pc, cpu.sp) == returning[-1][:2]:
            _, _, restored_bank = returning.pop()
            if not returning and restored_bank == 1:
                actual_tile = cpu.a
            banks[active_bank][:] = memory[0xA000:0xC000]
            memory[0xA000:0xC000] = banks[restored_bank]
            active_bank = restored_bank
        if cpu.pc == RESUME:
            break
        if cpu.pc == 0xB310 and active_bank == 3 and len(queries) < 12:
            qx = int.from_bytes(memory[0xB369:0xB36B], 'little')
            qy = memory[0xB36B]
            slot = 0x300 + (qx >> 8 & 1) * 208 + (qy - 32 & 240) + (qx & 255) // 16
            queries.append(dict(x=qx, y=qy, high=memory[0xB36C], tile=memory[slot]))
        if cpu.pc == 0x015A:
            selected = cpu.a
            assert selected in (1, 3), (selected, memory[0x16C:0x16E].hex(), cpu.sp)
            ret = ((memory[0x101 + cpu.sp] | memory[0x102 + cpu.sp] << 8) + 1) & 65535
            returning.append((ret, cpu.sp + 2, active_bank))
            banks[active_bank][:] = memory[0xA000:0xC000]
            memory[0xA000:0xC000] = banks[selected]
            active_bank = selected
            cpu.pc = int.from_bytes(memory[0x16C:0x16E], 'little')
            calls += 1
        assert memory[cpu.pc], ('CPU sweep BRK', hex(cpu.pc))
        cpu.step()
    else:
        raise AssertionError(('CPU sweep bound', hex(cpu.pc)))
    assert not returning and active_bank == 1 and cpu.sp == 222 and cpu.x == 71 and cpu.y == 109
    return dict(before=before, exported=after,
                native_after=memory[0x75] + 256 * memory[0x5C],
                source_after=int.from_bytes(memory[0xC60F:0xC611], 'little'),
                native_scroll=memory[fields['Player_X_Scroll']], native_speed=memory[fields['Player_X_Speed']],
                original_sweep_calls=calls, actual_tile=actual_tile,
                hold_latch=memory[0xC08D], queries=queries, cycles=cpu.processorCycles, transport_emulated=True)
