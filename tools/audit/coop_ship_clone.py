"""Source experiment only. No reservation for code or WRAM and no ROM changes."""
import json
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler
from coop_ship_fraction import CHILD as PARENT, H, QA, at, assemble

SIZE = 26 * 256
HOST = 0xb907  # proposed cold entry between the two retained callbacks
# Enter with A75 and writable C destination. Carry set rejects a failed copy.
# X remembers the previous raw byte, including across page transitions.
LOADER = """
lda #$00
sta $03
sta $05
sta $07
tay
again:
lda #$a0
sta $04
lda #$c0
sta $06
ldx #$00
next:
lda ($03),y
cmp #$5c
bcc @keep
cmp #$60
bcs @keep
cpx #$4c
beq @keep
cpx #$f0
beq @keep
cpx #$20
bne @patch
ldx $04
cpx #$a2
bcs @keep
patch:
eor #$e0
keep:
ldx $07
bne @verify
sta ($05),y
jmp @advance
verify:
cmp ($05),y
bne @bad
advance:
lda ($03),y
tax
iny
bne @next
inc $06
inc $04
lda $04
cmp #$ba
bne @next
dec $07
lsr $07
bcs @again
rts
bad:
sec
rts
"""


def run(mem, entry, limit, heads=None):
    cpu = MPU(memory=mem)
    cpu.pc, cpu.sp = entry, 0xef
    cpu.stPushWord(0x7ffe)
    for _ in range(limit):
        if heads is not None:
            assert cpu.pc in heads, hex(cpu.pc)
        cpu.step()
        if cpu.pc == 0x7fff:
            assert cpu.sp == 0xef
            return cpu
    raise AssertionError(hex(cpu.pc))


def fold(src):
    first, second = src[0x1903:0x195e], src[0x195e:0x19b9]
    assert first[31:36] == bytes.fromhex('a9858d6c01')
    assert first[:32]+bytes([194])+first[33:] == second
    # Set the gateway low byte before saving registers. Both entries
    # overwrite A with TXA and overwrite N/Z before any flag consumer.
    common = bytes.fromhex('a9c28d6c01') + first[:31] + first[36:]
    code = assemble(LOADER, HOST)
    assert len(common) == 91 and len(code) <= 87
    merged = bytes.fromhex('a985d059') + code.ljust(87, bytes([234])) + common
    return src[:0x1903] + merged + src[0x19b9:]


def mount(image):
    assert H(image) == PARENT
    src = image[at(75, 0xa000):at(75, 0xa000)+SIZE]
    src = fold(src)
    mem = bytearray(65536)
    mem[0xa000:0xba00] = src
    expected = bytearray(src)
    heads = set()
    decoder = Disassembler(MPU(memory=mem))
    count = 0
    for pc, end in ((0xa000, 0xa410), (0xa41f, HOST), (0xb95e, 0xb9b9), (0xb9c0, 0xb9ff)):
        while pc < end:
            heads.add(pc)
            length, instruction = decoder.instruction_at(pc)
            assert '?' not in instruction
            if length == 3 and 0x5c <= mem[pc+2] < 0x60:
                expected[pc+2-0xa000] ^= 0xe0
                count += 1
            pc += length
        assert pc == end
    assert count == 805
    # A mounted copy cannot mount itself. Its retired loader is not code.
    for idx in range(HOST-0xa000, 0x195e):
        if 0x5c <= expected[idx] < 0x60:
            expected[idx] ^= 0xe0
    code = assemble(LOADER, HOST)
    assert mem[HOST:HOST+len(code)] == code
    cpu = run(mem, HOST, 350000)
    assert not cpu.p & 1 and mem[0xc000:0xda00] == expected
    assert mem[0xa000:0xba00] == src
    faults = [0, 0x123, SIZE//2, SIZE-1]
    class Corrupt(bytearray):
        def __getitem__(self, key):
            return super().__getitem__(key) ^ int(key == 0xc000+offset)
    for offset in faults:
        assert run(Corrupt(mem), HOST, 350000).p & 1
    return heads, expected, dict(loader_bytes=len(code), cycles=cpu.processorCycles,
                                 operand_count=count, verified_bytes=SIZE, rejected_offsets=faults)


def qualify(image, save=False):
    heads, clone, result = mount(image)
    result.update(source_only=True, parent=PARENT)
    base = bytearray(65536)
    base[0xa000:0xba00] = image[at(75, 0xa000):at(75, 0xa000)+SIZE]
    base[0xc000:0xe000] = image[at(76, 0xc000):at(76, 0xc000)+8192]
    # Model a map query returning empty terrain on both sides.
    base[0x15a:0x15e] = bytes.fromhex('a9001860')
    heads.update((0x15a, 0x15c, 0x15d))
    result['callback_model'] = 'Empty world. No mapper, video, collision or interrupt qualification.'
    original_heads = heads.copy()
    decoder = Disassembler(MPU(memory=base))
    pc = 0xb903
    while pc < 0xb9b9:
        original_heads.add(pc)
        pc += decoder.instruction_at(pc)[0]
    assert pc == 0xb9b9
    class Isolated(bytearray):
        def __getitem__(self, key):
            if isinstance(key, int):
                assert not 0x5c00 <= key < 0x6000, hex(key)
            return super().__getitem__(key)

        def __setitem__(self, key, value):
            if isinstance(key, int):
                assert not (0x5c00 <= key < 0x6000 or 0xa000 <= key < 0xbc00), hex(key)
            super().__setitem__(key, value)
    partner = base.copy()
    partner[0xa000:0xba00] = clone
    sentinel = bytes(range(256))*4
    partner[0x5c00:0x6000] = sentinel
    cases = {}
    def compare(pc, state):
        left, right = base.copy(), Isolated(partner)
        left[0x5c00:0x6000] = right[0xbc00:0xc000] = state
        a = run(left, pc, 20000, original_heads)
        b = run(right, pc, 20000, heads)
        assert right[0x5c00:0x6000] == sentinel
        assert right[0xa000:0xba00] == clone
        assert left[0x5c00:0x6000] == right[0xbc00:0xc000], hex(pc)
        assert (a.a,a.x,a.y,a.p) == (b.a,b.x,b.y,b.p)
        # Retired stack return PCs differ when the terrain helper is shared.
        assert left[:0x180] == right[:0x180] and left[0x1f0:0x5c00] == right[0x1f0:0x5c00]
        assert left[0xc000:] == right[0xc000:]
        cases[hex(pc)] = cases.get(hex(pc), 0)+1
        return left[0x5c00:0x6000]

    for pc, target in ((0xb903, 0x85), (0xb95e, 0xc2)):
        for value in range(256):
            # Verify the folded dispatch and all possible terrain return bytes.
            base[0x15b] = partner[0x15b] = value
            left, right = base.copy(), Isolated(partner)
            left[:16] = right[:16] = bytes(range(16))
            a = run(left, pc, 128, original_heads)
            b = run(right, pc, 128, heads)
            assert left[0x16a:0x16e] == right[0x16a:0x16e] == bytes([10, 0, target, 0xb3])
            assert a.a == b.a == left[0x5dd3] == right[0xbdd3] == value
            assert (a.x, a.y, a.p) == (b.x, b.y, b.p)
            assert left[:16] == right[:16] == bytes(range(16))
    result['dispatch_checks'] = 512
    base[0x15b] = partner[0x15b] = 0
    for variant in range(4):
        for meter in range(8):
            for button in (0, 0x40, 0x80, 0xc0):
                state = bytearray(1024)
                state[0x3ea] = variant
                state[0x1e8] = 1
                state[0x1e3] = state[0x1e4] = button
                if variant:
                    state[0x1da] = (1 << meter) >> 1
                    for mask in (0, 0x7f):
                        state[0x1e6] = mask
                        state[0] = state[0x21c] = 1
                        state[0x2c4] = 128
                        state[0x1ac] = variant
                        state[0x38] = state[0x70] = 80
                        upgraded = compare(0xa790, state)
                        compare(0xa8dc, upgraded)
                else:
                    state[0x1da] = meter
                    for digit in range(10):
                        state[0x1e9] = digit
                        compare(0xa15f, state)
                    for gun in range(3):
                        for options in range(3):
                            state[0x1db] = gun
                            state[0x1dc] = options
                            upgraded = compare(0xa18e, state)
                            compare(0xa1fe, upgraded)
    witnesses = []
    for variant in range(4):
        state = bytearray(1024)
        state[0x3ea] = state[0x1ac] = variant
        state[0x1e8] = state[0] = state[0x21c] = 1
        state[0x2c4] = 128
        state[0x1e2] = 20
        x, y = (0x38, 0x70) if variant else (0x140, 0x100)
        state[x] = state[y] = 80
        shots = slice(0x2c5, 0x2e0) if variant else slice(0x183, 0x18c)
        peak = 0
        for tick in range(96):
            # Feed the same post-adapter commands into both engines.
            held = (1,5,4,6,2,10,8,9)[tick//12]
            if tick % 8 < 4:
                held |= 0x40 if variant else 0x80
            if tick in (0, 24, 48, 72):
                cell = (1,2,4,5)[tick//24]
                state[0x1da] = 1 << (cell-1) if variant else cell
                held |= 0x80 if variant else 0x40
            state[0x1e4] = held & ~state[0x1e3]
            state[0x1e3] = held
            for entry in ((0xa598, 0xa790, 0xa8dc) if variant else (0xa000, 0xa18e, 0xa1fe)):
                state = compare(entry, state)
            peak = max(peak, sum(bool(v) for v in state[shots]))
        assert peak and state[0x1d8], (variant, peak, state[0x1d8])
        witnesses.append(dict(variant=variant, peak_active=peak, speed=state[0x1d8],
                              final_state=H(state)))
    result['sequences_96_updates'] = witnesses
    result['paired_calls'] = cases
    if save:
        (QA/'coop-shipclone-source.json').write_text(json.dumps(result, indent=2)+'\n')
    return result
