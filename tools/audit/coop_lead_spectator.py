"""Source-only exhausted-lead spectator/Start prototype on private c85acb.

Only the already retired A1 B924..<B93E / B93F..<B957 interiors and the
existing C78 CA29..<CB57 lifecycle worker fund the implementation. The
public RTS bytes at B923/B93E and Kirby flight at CA05 remain literal.
No RAM, ROM output, native qualification or installation grant is implied.
"""
from hashlib import sha256

from coop_mario_kernel import assemble
from coop_rejoin import worker, worker_source


PARENT = 'c85acb0435b3a2a8e6752054e2027e319d780dbc575b4646f796c6f420a914c6'


def offset(bank, pc):
    return 16 + bank * 8192 + (pc & 8191)


LOSS_GATE = '''
lda $075f
bpl @native
; Current initialized producers publish only0/1/2/3/C2 to this private
; committed-mode field. Its sign therefore authenticates committed co-op.
bit $0767
bpl @native
lda $5d9e
cmp #$e0
bcc @spectate
; Native loss still owns a team wipe. The lifecycle already charged this
; exhausted P1, so normalize FF to0 before native's original DEC returnsFF.
inc $075f
native:
jmp $a26d
spectate:
jmp $b93f
'''


CAMERA = '''
lda $5d9d
sec
sbc #$70
bcc @done
beq @done
cmp #$06
bcc @step
lda #$05
step:
tay
jsr $aa08
done:
jmp $a326
'''


PAUSE_OLD = '''
lda $0771
cmp #$02
beq @timer
cmp #$01
bne @exit
lda $0773
cmp #$03
bne @exit
timer:
lda $0778
beq @start
dec $0778
rts
start:
lda $dc
and #$10
beq @clear
lda $0777
and #$80
bne @exit
lda #$2b
sta $0778
lda $0777
tay
iny
sty $0100
eor #$01
ora #$80
bne @set
clear:
lda $0777
and #$7f
set:
sta $0777
exit:
rts
'''


PAUSE = '''
; Initialized modes0..3: title0, game1, victory2, game-over3. Game-over
; has only tasks0/1, so the odd-mode task3 test continues to reject it.
lda $0771
lsr a
bcs @game
beq @exit
bne @timer
game:
lda $0773
cmp #$03
bne @exit
timer:
lda $0778
beq @start
dec $0778
rts
start:
; A dead P1 owns Start as continue. Keep the physical input unchanged for
; the later C78 lifecycle; this early return cannot set the pause latch.
lda $075f
bmi @exit
lda $dc
and #$10
beq @clear
lda $0777
bmi @exit
lda #$2b
sta $0778
lda $0777
tay
iny
sty $0100
; Bit7 was clear on this path, so XOR81 equals XOR1 then OR80.
eor #$81
bne @set
clear:
lda $0777
and #$7f
set:
sta $0777
exit:
rts
'''


def source():
    text = worker_source()
    assert assemble(text, 0xca29) == worker()
    def replace(old, new):
        nonlocal text
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    # Same20 cleared bytes; X's final value is dead before every continuation.
    replace('lda #$00\nldx #$1d\nclear:\nsta $5d9f,x\ndex\ncpx #$09\nbne @clear',
            'lda #$00\nldx #$13\nclear:\nsta $5da9,x\ndex\nbpl @clear')
    # The existing continue helper owns an identical ten-byte absent leaf.
    # Its write order is X then Y; no ISR reads either P2 coordinate.
    replace('absent:\nlda #$ff\nsta $5d9e\nsta $5d9d\nsec\nrts',
            'absent:\njmp $c9fb')
    # Hoist the same reserve test across two read-only branches.
    replace('lda $5d9e\ncmp #$e0\nbcc @checkReserve',
            'lda $0766\nbmi @wipe\nlda $5d9e\ncmp #$e0\nbcc @checkReserve')
    replace('lda $5db9\nbne @wipe\nlda $0766\nbmi @wipe\ndec $0766',
            'lda $5db9\nbne @wipe\ndec $0766')
    replace('checkReserve:\nlda $0766\nbmi @wipe\nldx #$00',
            'checkReserve:\nldx #$00')
    # A is exactly1 here. The following public partner CMP overwrites C;
    # every stored byte stays identical and no source carry reader intervenes.
    replace('sta $a4\nsta $0759\nlda #$00\nsta $46',
            'sta $a4\nsta $0759\nlsr a\nsta $46')
    compact = assemble(text, 0xca29)
    assert len(compact) == len(worker()) - 15
    # Only the lead caller uses the new positive A=2 result (BMI admission).
    # P2's debit and Start path retain their exact previous contract. Port1
    # Start replenishes two reserves, and the existing lead reset supplies
    # the active third life, correct beside-P2 placement and12-tick protection.
    replace('out:\nlda #$ff\nrts', '''out:
txa
bne @outReturn
lda $dc
and #$10
beq @outReturn
lda #$02
sta $075f
rts
outReturn:
lda #$ff
rts''')
    # Retain the independently qualified Kirby flight ingress exactly.
    assert text.count('jmp $c4b9') == 2
    text = text.replace('jmp $c4b9', 'jmp $ca05', 1)
    assert len(assemble(text, 0xca29)) == len(worker()) == 302
    return text


def layout():
    gate, camera, lifecycle = (assemble(LOSS_GATE, 0xb924),
                               assemble(CAMERA, 0xb93f),
                               assemble(source(), 0xca29))
    assert (len(gate), len(camera), len(lifecycle)) == (26, 23, 302)
    return gate, camera, lifecycle


def install(image):
    """Local source candidate only; bind all preimages before any mutation."""
    assert isinstance(image, bytearray)
    assert sha256(image).hexdigest() == PARENT
    gate, camera, lifecycle = layout()
    old_worker = worker().replace(bytes.fromhex('4cb9c4'), bytes.fromhex('4c05ca'), 1)
    changes = []
    def put(bank, pc, before, after):
        assert len(before) == len(after)
        at = offset(bank, pc)
        assert image[at:at+len(before)] == before, (bank, hex(pc))
        changes.append(dict(offset=at, before=before.hex(), after=after.hex()))
    # Sole table6 pointer, preserving actual GameRoutines/JumpEngine dispatch.
    put(1, 0xa032, bytes.fromhex('6da2'), bytes.fromhex('24b9'))
    assert image[offset(1, 0xb923)] == image[offset(1, 0xb93e)] == 0x60
    old_gate = bytes.fromhex('eaea d015 a50f c908 d00f ad0206 38 e933 8d0206 a58e e900 858e 60')
    old_camera = bytes.fromhex('eaea c908 d04c 8d6a01 a90b 8d6c01 a9ab 8d6d01 a9ce 4c5a01')
    assert len(old_gate) == 26 and len(old_camera) == 24
    put(1, 0xb924, old_gate, gate)
    put(1, 0xb93f, old_camera, camera+b'\xea')
    put(78, 0xca29, old_worker, lifecycle)
    pause_before, pause_after = assemble(PAUSE_OLD, 0xb0f0), assemble(PAUSE, 0xb0f0)
    assert len(pause_before) == len(pause_after) == 68
    put(26, 0xb0f0, pause_before, pause_after)
    # Shared absent leaf must be the actual mounted helper and stay literal.
    hide = bytes.fromhex('a9ff8d9d5d8d9e5d3860')
    assert image[offset(78, 0xc9fb):offset(78, 0xc9fb)+10] == hide
    from coop_kirby_flight import motion
    assert image[offset(78, 0xca05):offset(78, 0xca29)] == motion()
    before_hash = sha256(image).hexdigest()
    for change in changes:
        at = change['offset']
        payload = bytes.fromhex(change['after'])
        image[at:at+len(payload)] = payload
    return dict(parent_SHA256=before_hash, candidate_SHA256=sha256(image).hexdigest(),
                journal=changes, new_RAM_bytes=0, reclaimed_lifecycle_bytes=15,
                added_lead_Start_bytes=15, gate_bytes=26, camera_bytes=23,
                pause_helper_same_envelope_bytes=68,
                reserved_padding='1:B956 (1 byte)', source_only=True,
                native_qualification=False,
                limitations=['Engine6 spectator retains the existing native timer pause.',
                             'P2 cannot initiate native flagpole/pipe/area transitions in the current engine.',
                             'P2 loss while P1 is exhausted takes the native team-wipe path; independent survivor checkpoint recovery is not implemented.',
                             'Pause compaction uses initialized modes0..3 (game-over tasks0/1). Its normal persistent effects and X/Y match; A/C return differences require actual GameLoop/UI continuation qualification.',
                             'All-character recovery/graphics/IRQ/NMI qualification remains required.'])
