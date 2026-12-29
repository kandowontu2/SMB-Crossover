"""Read-only P1 spectator seams in the private 8e658d co-op image.

Run through run_bounded_build_v1.py. No ROM, receipt, directory or emulator
output is written. Proposed workers are size studies, not an allocation or
an installed implementation.
"""
from hashlib import sha256
import json

from py65.devices.mpu6502 import MPU
from coop_mario_kernel import assemble
from coop_rejoin import worker, continue_partner

EXPECTED = '8e658df4703798e7e8da65054909fa94998c96b2aa96d43c855f7a2c7e42f720'

# A standalone typed gate is deliberately measured without assuming carry,
# identity, absent-body or timer invariants that the public table lacks.
LOSS_GATE = """
lda $0767
cmp #$c2
bne @native
lda $075f
bpl @native
lda $075e
bne @native
lda $5d9c
cmp #$c2
bne @native
lda $5d9e
cmp #$e0
bcs @native
rts
native:
jmp $a26d
"""

# At the P1 phase, the previous completed P2 position is available. Reuse
# native ScrollScreen, before world relative-coordinate computation. P2's
# A8BE compensation then subtracts this scroll from its position normally.
# AA08's native P1 clamp remains a separate spectator exclusion obligation.
CAMERA = """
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
jmp $aa08
done:
rts
"""


def offset(bank, pc):
    return 16 + bank * 8192 + (pc & 8191)


def inspect(image):
    assert sha256(image).hexdigest() == EXPECTED
    def expect(bank, pc, data):
        start = offset(bank, pc)
        assert image[start:start + len(data)] == data, (bank, hex(pc))
    expect(1, 0xa032, bytes.fromhex('6da2'))
    expect(1, 0xa036, bytes.fromhex('c3a0'))
    expect(1, 0xb923, bytes.fromhex('60eaea'))
    expect(1, 0xb93e, bytes.fromhex('60eaea'))
    expect(1, 0xb957, bytes.fromhex('ad0260d007ad0a73f005a9004cdaa54cc1a6'))
    expect(1, 0xb969, bytes.fromhex('a9a78d6c01a9af8d6d01a9dd4c5a01'))
    expect(1, 0xb978, bytes.fromhex('c902f0054cd68feaea'))
    expect(1, 0xa326, bytes.fromhex('a9008de10660'))
    expect(26, 0xb10b, bytes.fromhex('a5dc2910'))
    expect(66, 0xb892, bytes.fromhex('ad7107f063a50fc908905dc90bf059a5a4c902b053'))
    expect(66, 0xb6a1, bytes.fromhex('ee7507a9008d2507a9808d0201ce5f07'))
    expect(78, 0xca29, bytes(worker()))
    expect(78, 0xc9e6, bytes(continue_partner()))
    result = []
    for lo, hi in ((0xb924, 0xb93e), (0xb93f, 0xb957)):
        data = image[offset(1, lo):offset(1, hi)]
        result.append(dict(physical_PRG=1, start=f'{lo:04X}', end=f'{hi:04X}',
                           bytes=len(data), preimage_SHA256=sha256(data).hexdigest()))
    return result


def existing_failure(image):
    """Execute current lifecycle and actual native loss, trapping FarCall only.

    This is not a native frame proof. It establishes the exact current double
    decrement and compares the two existing successful borrow/reserve cases.
    """
    rows = []
    for own, other in ((0, 0), (0, 1), (1, 0)):
        cpu = MPU(memory=bytearray(65536))
        m = cpu.memory
        for bank, base in ((1, 0xa000), (78, 0xc000)):
            m[base:base+8192] = image[offset(bank, base):offset(bank, base)+8192]
        m[15], m[0x767], m[0x5d9c] = 6, 194, 194
        m[0x75f], m[0x766] = own, other
        m[0x5d9d], m[0x5d9e] = 96, 192
        cpu.pc, cpu.sp = 0xca29, 255
        cpu.stPushWord(0x7fff)
        for _ in range(400):
            if cpu.pc == 0xc4b9:
                break
            cpu.step()
        assert cpu.pc == 0xc4b9
        stage = dict(engine=m[15], p1=m[0x75f], p2=m[0x766])
        if own or other:
            assert stage == dict(engine=8, p1=max(0, own-1), p2=other-int(not own))
        else:
            assert stage == dict(engine=6, p1=255, p2=0)
            # Execute the actual published native loss prefix. Its FarCall
            # has no relevance to the issue beyond this exact mounted body.
            m[0xa000:0xc000] = image[offset(66, 0xa000):offset(66, 0xa000)+8192]
            # Retain the actual foreign-owner query and simulate its RTS;
            # native life/mode/PPU writes still execute as compiled.
            m[0xe0e4] = 0x60
            cpu.pc, cpu.sp = 0xb6a1, 255
            cpu.stPushWord(0x7fff)
            for _ in range(80):
                if cpu.pc == 0x8000:
                    break
                cpu.step()
            assert cpu.pc == 0x8000 and m[0x75f] == 254
            # Resume beyond the genuine FarCall at A27F, with its native
            # negative return from LDA NumberofLives.
            m[0xa000:0xc000] = image[offset(1, 0xa000):offset(1, 0xa000)+8192]
            cpu.pc, cpu.sp = 0xa27f, 255
            cpu.stPushWord(0x7fff)
            for _ in range(20):
                if cpu.pc == 0x8000:
                    break
                cpu.step()
            assert cpu.pc == 0x8000 and m[0x771] == 3
            stage['next_native'] = dict(p1=m[0x75f], mode=m[0x771], task=m[0x773])
        rows.append(dict(initial=[own, other], after_partner_lifecycle=stage))
    return rows


def main():
    import coop_alias_checks as a
    image = a.M.compose(a.K.probe(a.N.Lives.T.B.ROM.read_bytes()), expanded=False)
    funding = inspect(image)
    print(json.dumps(dict(candidate_SHA256=EXPECTED,
        retired_interiors=funding, retained_public_RTS=['1:B923', '1:B93E'],
        protected_live=['1:B957..<B969 movement selector',
                        '1:B969..<B978 BG collision gateway',
                        '1:B978..<B990 Mini box gateway', '1:B991 RTS'],
        source_size_only=dict(loss_gate=len(assemble(LOSS_GATE, 0xb924)),
                              camera=len(assemble(CAMERA, 0xb93f)),
                              total_funding=sum(v['bytes'] for v in funding)),
        current_lifecycle=existing_failure(image),
        scope='Read-only CPU seam study; no installation or native qualification.'),
        indent=2))


if __name__ == '__main__':
    main()
