"""Source-only RAM12 resident P2 / P1-interrupt-view experiment.

Nothing is installed and no address in this fixture is an allocation claim.
The single unbanked LowIntent symbol needs real funding. Its fixture address
$07F0 and the fixed-ROM fixture gateways are deliberately not production edits.
RAM8/9/10/11 are alternate RAM0/1/2/3; RAM12 contains the resident A kernel.
This assumes independently addressable 128 KiB WRAM, a separate native gate.
"""
from copy import deepcopy
from hashlib import sha256

from py65.devices.mpu6502 import MPU

from coop_mario_kernel import assemble
from coop_pose_checks import SMC


LOW = 0x7f0                         # FIXTURE ONLY, NOT A LEASE
STOP = 0x5b00                      # Never executed.
NMI_GATE = 0x9000                   # FIXTURE fixed126 ROM, NOT A LEASE
LEGACY_NMI = 0xe200                 # Synthetic P1 audio-view witness.


def phase_source(bank, low_symbol):
    """17 bytes / 27 cycles: converge the complete intended low/C view.

    Publish intent before the physical write. Every instruction in between
    runs outside the switched windows and reads no banked state. An NMI may
    therefore complete that write early and resume the pending identical STA.
    Restoring C *after* LowIntent is essential for nested-NMI convergence.
    """
    return f'''
php
sei
lda #${bank:02x}
sta ${low_symbol:04x}
sta $5113
lda $7da1
sta $5116
plp
'''


def gateway_source(low_symbol, legacy_nmi):
    """Reentrant fixed-ROM wrapper; the genuine legacy RTI returns locally.

    The wrapper owns a synthetic interrupt frame on the genuine CPU stack.
    No global save buffer, shared ZP, FarCall SMC or mapper-register readback.
    Per-view CurrentBankC is the intended physical tag, maintained before
    every C-register write. The wrapper makes that existing invariant explicit.
    """
    return f'''
pha
txa
pha
tya
pha
lda ${low_symbol:04x}
pha
lda #$00
sta ${low_symbol:04x}
sta $5113
lda $7da1
sta $5116
lda #>RETURN
pha
lda #<RETURN
pha
php
jmp ${legacy_nmi:04x}
RETURN:
pla
sta ${low_symbol:04x}
sta $5113
lda $7da1
sta $5116
pla
tay
pla
tax
pla
rti
'''


def assemble_gateway(low_symbol, base, legacy_nmi):
    # Resolve the two immediate bytes of the synthetic RTI frame. Assembler
    # only handles absolute labels, so determine the fixed return offset first.
    source = gateway_source(low_symbol, legacy_nmi)
    prefix = source.split('RETURN:', 1)[0]
    temporary = prefix.replace('#>RETURN', '#$00').replace('#<RETURN', '#$00')
    target = base + len(assemble(temporary, base))
    source = source.replace('#>RETURN', f'#${target >> 8:02x}')
    source = source.replace('#<RETURN', f'#${target & 255:02x}')
    return assemble(source, base), target


def kernel_source(body_entry, low_symbol):
    """Reusable body call: enter RAM8, complete one P2 pass, restore RAM0."""
    return (phase_source(8, low_symbol) + f'jsr ${body_entry:04x}\n' +
            phase_source(0, low_symbol) + 'rts\n')


TRANSLATE = '''
php
cmp #$04
bcs @done
ora #$08
done:
plp
rts
'''


BODY = '''
inc $6000
lda #$01
jsr $a100
sta $7da1
sta $5116
inc $c010
lda #$02
jsr $a100
sta $7da1
sta $5116
inc $c010
lda #$03
jsr $a100
sta $7da1
sta $5116
inc $c010
rts
'''


# This is a counter/mapper witness, not generated or reconstructed music.
# It models the native NMI's saved C, P1 RAM0 audio state, music RAM4 access,
# temporary A mapping, and genuine RTI. Actual driver/NMI coverage is separate.
P1_NMI_WITNESS = '''
pha
txa
pha
tya
pha
lda $7da1
pha
inc $6001
lda #$04
sta $7da1
sta $5116
inc $c020
lda #$be
sta $5115
lda $0145
sta $5115
pla
sta $7da1
sta $5116
pla
tay
pla
tax
pla
rti
'''


def layout(low_symbol=LOW):
    kernel = assemble(kernel_source(0xa080, low_symbol), 0xa000)
    gate, continuation = assemble_gateway(low_symbol, NMI_GATE, LEGACY_NMI)
    assert len(assemble(phase_source(8, low_symbol), 0xa000)) == 17
    assert len(kernel) == 38
    return dict(kernel=kernel, body=assemble(BODY, 0xa080),
                gateway=gate, gateway_return=continuation,
                nmi_witness=assemble(P1_NMI_WITNESS, LEGACY_NMI),
                translate=assemble(TRANSLATE, 0xa100))


class Bus(list):
    """16 independent physical WRAM banks; authentic mode-3 window rules."""
    def __init__(self, image, parts):
        super().__init__([0] * 65536)
        self.image = bytes(image)
        self.ram = [bytearray(8192) for _ in range(16)]
        self.low = 0
        self.maps = [254, 190, 2, 255]
        self.fixed = {}
        self.cpu = None
        self.witnesses = []
        self.io = []
        self.minimum = 255
        self[0x15a:0x17b] = SMC
        self[0x145], self[LOW] = 190, 0
        self[0x16a], self[0x16c], self[0x16d] = 0x37, 0, 0xa0
        self[0x137], self[0x138] = 0x39, 0xa8
        for index, bank in enumerate(self.ram):
            bank[2] = (index * 13 + 7) & 255
            bank[0x10], bank[0x20] = index, index
        self.ram[0][0x1da1], self.ram[8][0x1da1] = 2, 10
        self.ram[12][:len(parts['kernel'])] = parts['kernel']
        self.ram[12][0x80:0x80+len(parts['body'])] = parts['body']
        self.ram[12][0x100:0x100+len(parts['translate'])] = parts['translate']
        self.put_fixed(NMI_GATE, parts['gateway'])
        self.put_fixed(LEGACY_NMI, parts['nmi_witness'])
        self.put_fixed(0xfffa, NMI_GATE.to_bytes(2, 'little'))
        self.put_fixed(0xfffe, (0x8000).to_bytes(2, 'little'))

    def put_fixed(self, at, data):
        self.fixed.update((at+i, value) for i, value in enumerate(data))

    def __getitem__(self, at):
        if not isinstance(at, int):
            return list.__getitem__(self, at)
        if at in self.fixed:
            return self.fixed[at]
        if 0x6000 <= at < 0x8000:
            return self.ram[self.low][at & 8191]
        if at >= 0x8000:
            tag = self.maps[(at-0x8000)//8192]
            if tag & 128:
                return self.image[16+(tag & 127)*8192+(at & 8191)]
            return self.ram[tag & 15][at & 8191]
        return list.__getitem__(self, at)

    def __setitem__(self, at, value):
        if not isinstance(at, int):
            return list.__setitem__(self, at, value)
        value &= 255
        if 0x6000 <= at < 0x8000:
            self.ram[self.low][at & 8191] = value
        elif at >= 0x8000:
            tag = self.maps[(at-0x8000)//8192]
            assert not tag & 128, ('ROM write', at, value)
            self.ram[tag & 15][at & 8191] = value
        else:
            list.__setitem__(self, at, value)
        if at == 0x5113:
            self.low = value & 15
        elif 0x5114 <= at <= 0x5117:
            self.maps[at-0x5114] = value
        if 0x2000 <= at < 0x6000 and hasattr(self, 'io'):
            self.io.append((at, value))


def _machine(image, parts):
    m = Bus(image, parts)
    c = MPU(memory=m)
    m.cpu = c
    c.pc, c.sp, c.a, c.x, c.y, c.p = 0x15a, 0xef, 12, 0x57, 0xa3, 0x71
    c.stPushWord(STOP-1)
    return c


def _state(c):
    return c.a, c.x, c.y, c.p & 0xcf, c.sp, c.pc


def _step(c):
    m = c.memory
    if c.pc == LEGACY_NMI:
        assert m.low == m[LOW] == 0
        assert m[0x6002] == m.ram[0][2]
        assert m.maps[2] == m.ram[0][0x1da1]
        m.witnesses.append((m.low, m[0x6002], m.maps[2]))
    if c.pc == 0xa080:
        assert m.maps[1] == 12 and m.low == m[LOW] == 8
        assert m.maps[2] == m.ram[8][0x1da1]
    assert m[c.pc] != 0, ('BRK', hex(c.pc), m.maps, m.low)
    c.step()
    m.minimum = min(m.minimum, c.sp)
    assert c.sp >= 0x7b, ('stack reached live FarCall SMC', c.sp)


def _finish(c):
    for _ in range(3000):
        if c.pc == STOP:
            return
        _step(c)
    raise AssertionError(('bounded foreground', hex(c.pc)))


def _interrupt(c, kind, nested_cut=None):
    before = _state(c)
    if kind == 'IRQ' and c.p & c.INTERRUPT:
        c.irq()
        assert _state(c) == before
        return 0
    c.nmi() if kind == 'NMI' else c.irq()
    count = 0
    for _ in range(1500):
        if c.pc == before[-1] and c.sp == before[-2]:
            assert _state(c) == before
            return count
        if count == nested_cut:
            _interrupt(c, 'NMI')
        _step(c)
        count += 1
    raise AssertionError(('bounded ISR', kind, hex(c.pc)))


def _persistent(c):
    m = c.memory
    # Only witness audio counters and retired stack bytes may differ.
    banks = [bytearray(bank) for bank in m.ram]
    banks[0][1] = banks[4][0x20] = 0
    low = bytes(m[i] for i in range(0x800) if not 0x17b <= i < 0xf0+0x100)
    return low, tuple(map(bytes, banks)), tuple(m.maps), m.low, _state(c)


def check(image, *, nested=True):
    """Bounded stdout-only aggregate; never writes or patches a ROM."""
    assert image[8208:8241] == SMC
    irq = image[16+126*8192:16+126*8192+68]
    assert irq[:12] == bytes.fromhex('488a482c0452ad380129010a')
    parts = layout()
    baseline = _machine(image, parts)
    cuts = []
    while baseline.pc != STOP:
        cuts.append((baseline.pc, baseline.sp))
        _step(baseline)
    assert baseline.sp == 0xef
    assert baseline.memory.low == baseline.memory[LOW] == 0
    assert baseline.memory.maps == [254, 190, 2, 255]
    assert baseline.memory.ram[8][0] == 1
    assert [baseline.memory.ram[i][0x10] for i in (9, 10, 11)] == [10, 11, 12]
    assert baseline.memory.ram[0][0] == 0
    expected = _persistent(baseline)
    counts = {'NMI': 0, 'IRQ': 0, 'masked_IRQ': 0, 'nested_NMI': 0}
    minimum, max_nmi = baseline.memory.minimum, 0
    for index in range(len(cuts)):
        for kind in ('NMI', 'IRQ'):
            c = _machine(image, parts)
            for _ in range(index):
                _step(c)
            masked = bool(kind == 'IRQ' and c.p & c.INTERRUPT)
            steps = _interrupt(c, kind)
            max_nmi = max(max_nmi, steps if kind == 'NMI' else 0)
            _finish(c)
            assert _persistent(c) == expected, (kind, index, cuts[index])
            assert len(c.memory.witnesses) == int(kind == 'NMI')
            counts['masked_IRQ' if masked else kind] += 1
            minimum = min(minimum, c.memory.minimum)
    if nested:
        # Suspend midway through P2 body. A second real NMI at every outer
        # wrapper/body instruction proves both restore seams converge. This
        # specifically catches the unsafe "restore C, then restore Low" order.
        for nested_cut in range(max_nmi):
            c = _machine(image, parts)
            while c.pc != 0xa080:
                _step(c)
            steps = _interrupt(c, 'NMI', nested_cut=nested_cut)
            _finish(c)
            assert _persistent(c) == expected, ('nested', nested_cut, steps)
            assert len(c.memory.witnesses) == 2
            minimum = min(minimum, c.memory.minimum)
            counts['nested_NMI'] += 1
    # Typed P2 translation preserves every ROM/music/resident tag. Only the
    # original native RAM0/1/2/3 tags are translated, before mapping/SMC use.
    for value in range(256):
        for flags in (0x30, 0x31, 0x70, 0x71):
            c = _machine(image, parts)
            c.memory.maps[1] = 12
            c.pc, c.a, c.p = 0xa100, value, flags
            c.stPushWord(STOP-1)
            _finish(c)
            assert c.a == (value | 8 if value < 4 else value)
            assert c.p == flags, ('typed entry flag lost', value, flags, c.p)
    # Cost of only the fixed wrapper around the same interrupt witness.
    gateway_cost = []
    for target in (LEGACY_NMI, NMI_GATE):
        c = _machine(image, parts)
        c.pc = STOP
        c.memory.put_fixed(0xfffa, target.to_bytes(2, 'little'))
        started = c.processorCycles
        _interrupt(c, 'NMI')
        gateway_cost.append(c.processorCycles-started)
    original_vectors = {str(bank): f'{int.from_bytes(image[16+bank*8192+0x1ffa:16+bank*8192+0x1ffc], "little"):04X}'
                        for bank in (43, 109, 110, 119, 120, 125, 127)}
    return dict(passed=True, source_only=True, files_written=0,
                foreground_instruction_cuts=len(cuts), interrupt_cases=counts,
                minimum_SP=minimum, exact_native_IRQ_bytes=len(irq),
                native_IRQ_SHA256=sha256(irq).hexdigest(),
                kernel_bytes=len(parts['kernel']), phase_bytes=17,
                phase_cycles=27, enter_leave_cycles=54,
                gateway_bytes=len(parts['gateway']),
                gateway_extra_NMI_cycles=gateway_cost[1]-gateway_cost[0],
                original_NMI_vectors=original_vectors,
                translated_tag_cases=1024, translation_preserves_P=True,
                required_shared_unbanked_bytes=1,
                RAM12_prototype_bytes=len(parts['kernel'])+len(parts['body'])+len(parts['translate']),
                invariants=['Genuine ROM FarCallCommon enters raw RAM tag0C and restores original A bank.',
                            'Each NMI witness reads P1 identity/state in physical RAM0 and music counter in RAM4.',
                            'P2 RAM8 state and native-cache witnesses RAM9/10/11 remain independent.',
                            'Full real AXYP/SP/PC, mapper tuple, per-view C shadows, FarCall SMC and persistent RAM match after injected interrupts.',
                            'Nested NMI restoration commits LowIntent first, maps that low view, then restores C from its CurrentBankC.'],
                hooks_and_resources=['128KiB NES2 WRAM and independently verified physical banks8..12; no current allocation follows from this prototype.',
                                     'Fund/copy/readback RAM12 executable and canonical P2 RAM8/9/10/11 images before any raw0C FarCall.',
                                     'Fund one unbanked LowIntent byte initialized0 and one52-byte gateway in always-mapped physical126; retarget all seven live E NMI vectors (14bytes). Existing NMI bodies/RTIs stay literal. Alternatively seven E-local gateways cost364bytes.',
                                     'Preserve the literal native68-byte IRQ; it reads unbanked $0137/$0138/R0 and does not access RAM0 or mapper windows.',
                                     'All P2 native RAM bank producers/FarCalls/loaders need typed0..3 to8..11 translation. ROM tags, music4..7, and resident12 remain literal.',
                                     'Per-view CurrentBankC must contain the physical intended tag before every C write. Unshadowed mapper writers need their own closure.'],
                limitations=['Synthetic P1 NMI/audio-view witness; actual normal/lag/nested NMI, driver and raster timing remain unqualified.',
                             'Banking does not switch internal RAM/ZP/OAM/ExRAM, native actor context, globals/world HP/terrain, CHR/palettes or owned projectile state.',
                             'Whole RAM0 duplication would split shared world data. Actor-private state and shared-world commit rules still require classification.',
                             'Native loaders have hard-coded physical owner/header domains and must be rebound, not merely copied.',
                             'P2 native audio/event queues must preserve P1 backend/music ownership; this fixture does not mix source audio.'],
                mapper_reference='https://raw.githubusercontent.com/SourMesen/Mesen2/master/Core/NES/Mappers/Nintendo/MMC5.h (GetCpuBankInfo accepts0F for NES2 WRAM>=64KiB; installed Mesen build still requires independent native verification)',
                native_qualification=False, production_edits=False)
