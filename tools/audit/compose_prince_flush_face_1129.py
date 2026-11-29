"""Extend the verified ff5585 contact gate with real timer-zero pipe geometry.

No source action, pose, coordinates, health, native collision or render code
is replaced.  A private pipe latch is distinct from the original generic
timer latch, whose non-pipe behavior remains the fallback.
"""

import argparse
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path

from py65.devices.mpu6502 import MPU
import compose_prince_first_contact_up_1129 as Parent
import compose_prince_pipe_face_1126 as Frozen
import compose_prince_used_ledge_grab_1126 as Grab
import prince_stable_contact_1129 as Stable

Loader, H, Pipe = Parent.Loader, Parent.H, Parent.Loader.Pipe
PARENT = Parent.CANDIDATE
CANDIDATE = '0c4a00a1be1be143c988b6fe88e3dae8a747a9446b42fc5c247e11452d56312a'
SOURCE = r'''
FlushPhase:
 php
 txa
 pha
 tya
 pha
 lda PipeHold
 beq OldPhaseSaved
 jsr HeldIntent
 jcc ClearPipePhase
 cmp PipeHold
 jne ClearPipePhase
 jsr PipeGeometry
 jcc ClearPipePhase
 pla
 tay
 pla
 tax
 plp
 lda #1
 rts
ClearPipePhase:
 lda #0
 sta PipeHold
 sta $c08d
 pla
 tay
 pla
 tax
 plp
 lda $c0a6
 rts
OldPhaseSaved:
 pla
 tay
 pla
 tax
 plp
 ; Exact original963 generic latch semantics.
 php
 lda $c08d
 beq OldNormal
 cmp SavedJoypad1Bits
 bne OldClear
 lda $c616
 cmp #1
 bne OldClear
 plp
 lda #1
 rts
OldClear:
 lda #0
 sta $c08d
OldNormal:
 plp
 lda $c0a6
 rts

FlushPredicate:
 php
 txa
 pha
 tya
 pha
 jsr ControlIntent
 jcc Reject
 jsr PipeGeometry
 jcc Reject
 jsr HeldIntent
 bcc NoMotorHold
 sta PipeHold
 sta $c08d
 jmp Accepted
NoMotorHold:
 lda #0
 sta PipeHold
 sta $c08d
Accepted:
 pla
 tay
 pla
 tax
 plp
 lda #1
 rts
Reject:
 pla
 tay
 pla
 tax
 plp
 lda #0
 rts

ControlIntent:
 lda $c6cf
 jeq NoIntent
 lda $c6ee
 jne NoIntent
 lda $c616
 cmp #45
 jcs NoIntent
 cmp #7
 jeq NoIntent
 cmp #10
 jeq NoIntent
 cmp #20
 jeq NoIntent
 lda $c618
 cmp #2
 jeq NoIntent
 cmp #6
 jeq NoIntent
 lda $c615
 beq IntentLeft
 cmp #255
 jne NoIntent
 lda #1
 sta Direction
 lda SavedJoypad1Bits
 and #$36
 bne NoIntent
 sec
 rts
IntentLeft:
 lda #2
 sta Direction
 lda SavedJoypad1Bits
 and #$35
 bne NoIntent
 sec
 rts
NoIntent:
 clc
 rts

HeldIntent:
 jsr ControlIntent
 bcc NoIntent
 lda $c616
 cmp #1
 beq HeldAction
 cmp #29
 bcc NoIntent
 cmp #45
 bcs NoIntent
HeldAction:
 lda SavedJoypad1Bits
 and #$bf
 cmp Direction
 bne NoIntent
 lda Direction
 sec
 rts

PipeGeometry:
 lda Player_Y_HighPos
 cmp #1
 jne NotPipe
 lda $c085
 jne NotPipe
 lda Player_Y_Position
 cmp #48
 jcc NotPipe
 cmp #208
 jcs NotPipe
 and #15
 cmp #4
 jcs NotPipe
 lda Player_Y_Position
 and #$f0
 sta FloorRow
 clc
 adc #32
 sec
 sbc $c084
 clc
 adc #3
 cmp #7
 jcs NotPipe
 ; Real exposed floor under the body, independent of native ground enum.
 lda Player_X_Position
 clc
 adc #8
 sta CapColumn
 lda Player_PageLoc
 adc #0
 sta CapPage
 jsr ColumnAddress
 ldy FloorRow
 jsr ReadTile
 tax
 lda MTileAttribute,x
 lsr
 jcc NotPipe
 lda FloorRow
 sec
 sbc #16
 tay
 jsr ReadTile
 tax
 lda MTileAttribute,x
 lsr
 jcs NotPipe
 ; Native X433 probes448 exactly; native X479 probes479 exactly.
 lda Direction
 cmp #1
 beq ProbeRight
 lda #0
 beq ProbeFront
ProbeRight:
 lda #15
ProbeFront:
 clc
 adc Player_X_Position
 sta CapColumn
 lda Player_PageLoc
 adc #0
 sta CapPage
 lda CapColumn
 and #15
 ldx Direction
 cpx #1
 beq RightEdge
 cmp #15
 jne NotPipe
 beq EdgeReady
RightEdge:
 cmp #0
 jne NotPipe
EdgeReady:
 lda CapColumn
 and #$f0
 sta CapColumn
 jsr ColumnAddress
 lda Player_Y_Position
 sec
 sbc #24
 and #$f0
 tay
 jsr PipeHalf
 jcc NotPipe
 lda Player_Y_Position
 sec
 sbc #8
 and #$f0
 tay
 jsr PipeHalf
 rts
NotPipe:
 clc
 rts
PipeHalf:
 jsr ReadTile
 and #$fd
 ldx Direction
 cpx #1
 beq LeftHalf
 cmp #$11
 beq IsPipe
 cmp #$15
 beq IsPipe
 clc
 rts
LeftHalf:
 cmp #$10
 beq IsPipe
 cmp #$14
 beq IsPipe
 clc
 rts
IsPipe:
 sec
 rts
Data:
'''


@lru_cache(maxsize=8)
def worker(raw, origin):
    _, labels, _, bundle, _, _ = Grab.worker(raw)
    fields = {n: Pipe.Cold.W.address(bundle, n) for n in Grab.Play.CONTROL_SYMBOLS}
    fields.update({n: labels[n] for n in ('ColumnAddress', 'ReadTile', 'CapColumn')})
    fields['CapPage'] = labels['CapColumn'] + 1
    fields.update(PipeHold=origin, Direction=origin, FloorRow=origin)
    text = Stable.relaxed(SOURCE)
    _, emitted = Pipe.Cold.Lift.assemble(text, fields, origin)
    end = emitted['Data']
    fields.update(PipeHold=end, Direction=end + 1, FloorRow=end + 2)
    code, emitted = Pipe.Cold.Lift.assemble(text, fields, origin)
    emitted.update(PipeHold=end, Direction=end + 1, FloorRow=end + 2)
    return code + bytes(3), emitted, bundle


def core_edits(raw, origin):
    _, labels, bundle = worker(raw, origin)
    phase = Frozen.PREFIX_START + 3
    # The two trampolines restore source bank3 through the existing farcall ABI.
    phase_gate = Pipe.Cold.Lift.gateway(labels['FlushPhase'], bundle)
    contact = phase + len(phase_gate)
    predicate = contact + 36
    code = bytearray(bytes.fromhex('4ca6a6') + phase_gate)
    code += bytes((0x20, predicate & 255, predicate >> 8, 0xF0, 3, 0x68, 0x68, 0x60))
    code += bytes((0xAD, 0x82, 0x07, 0xF0, 20, 0xAD, 0x16, 0xC6, 0xC9, 1,
                   0xD0, 13, 0xA5, 0xDC, 0xCD, 0xBA, 0x6E, 0xD0, 6,
                   0x8D, 0x8D, 0xC0, 0x68, 0x68, 0x60, 0x4C, 0x72, 0xD6))
    # Contact consists of8B new gate,28B original gate, then the15B thunk.
    predicate = contact + 36
    code[contact - Frozen.PREFIX_START + 1:contact - Frozen.PREFIX_START + 3] = predicate.to_bytes(2, 'little')
    code += Pipe.Cold.Lift.gateway(labels['FlushPredicate'], bundle)
    assert len(code) <= len(Frozen.OLD_PREFIX)
    code = bytes(code).ljust(len(Frozen.OLD_PREFIX), bytes((0xEA,)))
    original_edits = Frozen.edits()
    return ((Frozen.PREFIX_START, original_edits[0][2], code),
            (0xB379, original_edits[1][2], bytes((0x20, phase & 255, phase >> 8))),
            (Frozen.HOOK, original_edits[2][2], bytes((0x20, contact & 255, contact >> 8))))


def components(raw, reverse=False):
    chunks, rows, _, _ = Loader.extract(raw)
    core, metadata, state, private = chunks
    if reverse:
        at = Frozen.PREFIX_START - 0xA000
        origin = core[at + 4] + 256 * core[at + 9]
        code, _, _ = worker(raw, origin)
        assert private[origin - 0xA000:] == code
        private = private[:origin - 0xA000]
    else:
        assert H(raw) == PARENT
        origin = 0xA000 + len(private)
        code, _, _ = worker(raw, origin)
        private += code
    for pc, old, new in core_edits(raw, origin):
        before, after = (new, old) if reverse else (old, new)
        at = pc - 0xA000
        assert core[at:at + len(before)] == before, hex(pc)
        core = core[:at] + after + core[at + len(before):]
    return (core, metadata, state, private), dict(origin=origin, worker_bytes=len(code),
        source_SHA256=H(SOURCE.encode()), worker_SHA256=H(code),
        old_components_unchanged=(1, 2), no_actor_pose_XY_health_stores=True,
        private_raw_bytes=len(private), private_packed_bytes=len(Pipe.Packet.encode(private)))


def compose(raw):
    assert H(raw) == PARENT
    parts, _ = components(raw)
    image = Loader.repack(raw, parts, Loader.extract(raw)[1])
    if CANDIDATE:
        assert H(image) == CANDIDATE
    assert inverse(image) == raw
    return image


def inverse(image):
    parts, _ = components(image, True)
    raw = Loader.repack(image, parts, Loader.extract(image)[1])
    assert H(raw) == PARENT
    return raw


def static_extents(raw):
    core = Loader.extract(raw)[0][0]
    return tuple((3, pc - 0xA000, core[pc - 0xA000:pc - 0xA000 + n])
                 for pc, n in ((Frozen.PREFIX_START, len(Frozen.OLD_PREFIX)), (0xB379, 3), (Frozen.HOOK, 3)))


def fixture(raw, *, left=448, top=176, side=1, pad=None, action=1, mode=1,
            timer=0, facing=None, layout='pipe', x_delta=0, y=176, high=1, foot_delta=0,
            phase=False, hold=0, sword=0):
    import compose_prince_swept_reach_1129 as Model
    N, mem = Model._model(raw)
    parts = Loader.extract(raw)[0]
    origin = 0
    if H(raw) == PARENT:
        labels = None
    else:
        at = Frozen.PREFIX_START - 0xA000
        origin = parts[0][at + 4] + 256 * parts[0][at + 9]
        _, labels, _ = worker(raw, origin)
    x = (left - 15 if side == 1 else left + 31) + x_delta
    for page in range(2):
        for row in range(13):
            for column in range(16):
                wx, wy = page * 256 + column * 16, row * 16 + 32
                tile = 0x54 if wy >= 208 else 0
                offset = (wx - left) % 512
                if offset < 32 and top <= wy < 208:
                    tile = (0x12 if offset == 0 else 0x13) if wy == top else (0x14 if offset == 0 else 0x15)
                    if layout == 'brick': tile = 0x51
                    if layout == 'empty': tile = 0
                    if layout == 'wrong-half': tile ^= 1
                mem[0x300 + page * 208 + row * 16 + column] = tile
    N.put(mem, Player_X_Position=x & 255, Player_PageLoc=x >> 8,
          Player_Y_Position=y, Player_Y_HighPos=high,
          SavedJoypad1Bits=side if pad is None else pad)
    values = {0x84:208 + foot_delta, 0x85:0, 0x88:3, 0x89:77, 0x8A:0, 0x8B:128,
              0x8D:hold, 0xA6:3, 0x611:128, 0x615:(255 if side == 1 else 0) if facing is None else facing,
              0x616:action, 0x617:15, 0x618:mode, 0x6EE:sword, 0x6CF:5}
    for at, value in values.items(): mem.ram[2][at] = value
    mem.ram[2][0x60F:0x611] = (x + 8).to_bytes(2, 'little')
    mem[0x0782], mem[0x6EBA] = timer, side
    if labels:
        mem.ram[1][labels['PipeHold'] - 0xA000] = hold
    mem.raw_page(1, 3)
    N.put(mem, CurrentBank=3)
    pc = 0xB379 if phase else 0xA9B3
    cpu = N.NesMPU(memory=mem, pc=pc)
    cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = 81, 71, 109, 0x61, 224
    cpu.stPushWord(0x5AFF)
    before = bytes(mem.ram[2][0x60F:0x619]), mem[0x75], mem[0x5C], mem[0xBD], mem.ram[2][0x6CF]
    for steps in range(5000):
        if cpu.pc == 0xD672 or cpu.pc == 0x5B00 or (phase and cpu.pc == 0xB37C and mem.rawtags[1] == 3):
            break
        assert mem[cpu.pc], ('Flush geometry BRK', hex(cpu.pc), mem.rawtags)
        cpu.step()
    else:
        raise AssertionError(('Flush geometry instruction bound', hex(cpu.pc), mem.rawtags))
    after = bytes(mem.ram[2][0x60F:0x619]), mem[0x75], mem[0x5C], mem[0xBD], mem.ram[2][0x6CF]
    assert before == after, (before, after)
    return dict(accepted=cpu.pc == 0x5B00, alignment=cpu.pc == 0xD672,
                phase=cpu.a if phase else None, latch=mem.ram[2][0x8D],
                pipe_hold=mem.ram[1][labels['PipeHold'] - 0xA000] if labels else None,
                registers=(cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp),
                native_x=x, source_x=x + 8, coordinate_actor_health_exact=True,
                final_bank=mem.rawtags[1], instructions=steps)


def check(parent, image):
    counts, examples = Counter(), []
    for left, top in ((448,176), (608,160), (736,144), (912,144), (496,176)):
        for side in (1,2):
            for action, pad in ((1,side), (42,side|64), (35,side|64),
                                (1,0), (0,8), (1,side|8), (3,side|128)):
                q = fixture(image,left=left,top=top,side=side,action=action,pad=pad)
                assert q['accepted'] and not q['alignment'] and q['final_bank']==3, (left,side,action,pad,q)
                wanted = side if pad in (side, side|64) and(action==1 or 29<=action<45)else 0
                assert q['latch']==q['pipe_hold']==wanted, q
                counts['real_pipe_timer_zero_gate_accepts'] += 1
                if left==448 and side==1: examples.append(dict(action=action,pad=pad,**q))
    for side in (1,2):
        for opts in (dict(pad=3-side),dict(layout='empty'),dict(layout='brick'),dict(layout='wrong-half'),
                     dict(x_delta=-side),dict(high=2),dict(y=160),dict(foot_delta=4),
                     dict(action=7),dict(action=10),dict(action=20),dict(action=49),
                     dict(mode=2),dict(mode=6),dict(sword=1)):
            q = fixture(image,side=side,**opts)
            baseline = fixture(parent,side=side,**opts)
            qr, br = q['registers'], baseline['registers']
            # PHP/PLP exposes py65's synthetic B flag; hardware6502 has no
            # persistent B latch. All real arithmetic/interrupt flags match.
            assert q['alignment'] and qr[:3]==br[:3] and qr[4]==br[4] and qr[3]&0xCF==br[3]&0xCF, (side,opts,q,baseline)
            counts['nonpipe_air_turnaway_recovery_fallback_exact'] += 1
        for action,pad,hold,wanted in ((1,side,side,1),(42,side|64,side,1),(35,side|64,side,1),
                                      (1,0,side,3),(1,8,side,3),(1,side|128,side,3),
                                      (1,3-side,side,3)):
            q=fixture(image,side=side,action=action,pad=pad,hold=hold,phase=True)
            assert q['phase']==wanted and q['registers'][1:3]==(71,109),q
            assert q['latch']==q['pipe_hold']==(side if wanted==1 else 0),q
            counts['held_phase_and_release_transitions'] += 1
    assert inverse(image)==parent
    return dict(passed=True,counts=dict(counts),short_pipe_examples=examples,
                actual_farcall_transport=True,source_projection=(77,3),
                nonpipe_real_AXYP_SP_exact=True, synthetic_6502_B_flag_excluded=True,
                scope='CPU geometry/control entry fixtures on actual native tile buffers and farcall code; no natural route, raster, IRQ or Mesen claim')


def matched_controls(raw, x, pad):
    """Declared identical idle starts; actual original control/terrain execution."""
    import compose_prince_swept_reach_1129 as Model
    N, mem = Model._model(raw)
    for page in range(2):
        for row in range(13):
            for col in range(16):
                wx, wy = page * 256 + col * 16, row * 16 + 32
                tile = 0x54 if wy >= 208 else 0
                if 448 <= wx < 480 and 176 <= wy < 208:
                    tile = (0x12 if wx == 448 else 0x13) if wy == 176 else (0x14 if wx == 448 else 0x15)
                mem[0x300 + page * 208 + row * 16 + col] = tile
    N.put(mem, Player_X_Position=x&255, Player_PageLoc=x>>8, Player_Y_Position=176,
          Player_Y_HighPos=1, SavedJoypad1Bits=pad,
          ScreenLeft_X_Pos=64, ScreenLeft_PageLoc=1, Player_X_Scroll=x-320)
    mem.ram[2][0x60F:0x613]=(x+8).to_bytes(2,'little')+bytes((128,0))
    mem.ram[2][0x615:0x619]=bytes((255,0,15,0))
    mem.ram[2][0x84:0x8C]=bytes((208,0,208,0,3,77,0,128))
    mem.ram[2][0x6CF],mem.ram[2][0x6EE]=5,0
    mem.ram[2][0x40A]=0
    for at in (0x4F2,0x4F4,0x4F5,0x6DD,0x735,0x6E4,0x6C6,*range(0x03B,0x042)):mem.ram[2][at]=0
    cpu=N.NesMPU(memory=mem,pc=0xA535)
    cpu.sp,cpu.p=224,0x31;cpu.stPushWord(0x5AFF)
    calls=[]
    for steps in range(40_000):
        if cpu.pc==0xC383 and mem.rawtags[2]==2:break
        if mem.rawtags[1]==3 and cpu.pc in (0xAAB8,0xA413,0xA9B3):
            calls.append(hex(cpu.pc))
        assert mem[cpu.pc],('Matched control BRK',hex(cpu.pc),mem.rawtags)
        cpu.step()
    else:raise AssertionError(('Matched controls instruction bound',hex(cpu.pc),mem.rawtags))
    return dict(start_native_x=x,start_source_x=x+8,pad=pad,
        native_x=mem[0x75]+256*mem[0x5C],source_x=int.from_bytes(mem.ram[2][0x60F:0x611],'little'),
        source_y=mem.ram[2][0x611],foot=mem.ram[2][0x84],
        actor=list(mem.ram[2][0x616:0x619]),script=list(mem.ram[2][0x613:0x615]),
        health=mem.ram[2][0x6CF],calls=calls,SP=cpu.sp,
        source_state_SHA256=H(bytes(mem.ram[2][0x60F:0x619])),
        scope='Identically seeded actual control/query CPU entry, not a naturally reached replay')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    raw = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    image = compose(raw)
    _, proof = components(raw)
    proof['CPU'] = check(raw, image)
    proof.update(parent_SHA256=H(raw), candidate_SHA256=H(image), inverse_exact=True,
                 decoded_rows=Loader.extract(image)[1], native_Mesen=False, installed=False)
    print('PRINCE_FLUSH_FACE ' + json.dumps(proof, separators=(',', ':')), flush=True)
    args.output.mkdir(exist_ok=True)
    (args.output / 'candidate.nes').write_bytes(image)
    (args.output / 'receipt.json').write_text(json.dumps(proof, indent=2) + '\n')


if __name__ == '__main__':
    main()
