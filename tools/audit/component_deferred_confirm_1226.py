"""Scoped Menu2 failure gate after the real foreground Game loader.

The new Game contract is A0 on success (the old cheat tail already returns0)
and A1 on failed owner loading. This component must not be installed without
that producer and complete native confirmation/interrupt qualification.
"""
from hashlib import sha256
from component_compact_music_menu_1213 import assemble

BANK, START, STOP = 66, 0xa806, 0xa832
H = lambda data: sha256(data).hexdigest()
BEFORE = bytes.fromhex(
    '8d6a01a9e48d6c01a9bf8d6d01a9cc205a01'
    '8d6a01a94b8d6c01a9a38d6d01a98e205a01'
    '202bb1d0032080b6')
SOURCE = '''
.segment "CONFIRM"
 ; The preceding literal CC:BFF3 admission has no nested foreground FarCall.
 ; Its shared high operand is still BF; interrupts must retain this invariant.
 sta $016a
 lda #$e4
 sta $016c
 lda #$cc
 jsr $015a
 sta $016a
 lda #$4b
 sta $016c
 lda #$a3
 sta $016d
 lda #$8e
 jsr $015a
 ; FarCall preserves the Game return's N/Z. Only the new failed ensure is A1.
 bne $a7fe
 jsr $b12b
 bne $a832
 jsr $b680
'''


def plan(raw):
    at = 16 + BANK * 8192 + (START & 8191)
    assert len(BEFORE) == STOP - START == 44
    assert raw[at:at + len(BEFORE)] == BEFORE
    obj = assemble(SOURCE, {'CONFIRM': (START, STOP - START)})
    code = obj['images']['CONFIRM']
    assert len(code) == 41
    return [dict(offset=at, before=BEFORE, after=code.ljust(44, b'\xea'),
                 role='Menu2 suppresses Start publication after failed foreground Game ensure')], dict(
        source_only=True, installed=False, qualified=False, bytes=len(code),
        envelope=[BANK, START, STOP], source_SHA256=H(SOURCE.encode()),
        required_contract='A14 Game success0/failure1, FarCall retains returned N/Z; CC:BFF3 and all interrupts retain shared target highBF until the second call.',
        no_new_allocation=True,
        failure='Existing A7FE error2 then A75D MenuIdle0; no Mode1 or Start publication.',
        unchanged='Both actual ready/Game FarCalls and old mapper check/reset call remain. A832 publication and A85C no-confirm entry are literal.')
