"""Independent, source-only native P2 LAND compactor; no image installation."""


def compact(source=None):
    if source is None:
        from coop_land import LAND
        source = LAND
    old = source[source.index('sta $09\nbmi @back'):source.index('halt:')]
    assert old.startswith('sta $09\nbmi @back\nforward:')
    source = source.replace(old, 'jsr @moveDelta\nlda $09\nbeq @verticalStep\n')
    old = source[source.index('translate:'):source.index('stationary:\nrts')+len('stationary:\nrts')]
    new = '''translate:
beq @stationary
cmp #$05
bcc @moveDelta
cmp #$fc
bcc @stationary
moveDelta:
sta $09
cmp #$80
bcs @moveLeft
carryRight:
lda $5d9d
cmp #$f0
bcs @stationary
lda #$0d
jsr @side
bne @stationary
inc $5d9d
dec $09
bne @carryRight
rts
moveLeft:
lda $5d9d
beq @stationary
lda #$00
jsr @side
bne @stationary
dec $5d9d
inc $09
bne @moveLeft
stationary:
rts'''
    assert source.count(old) == 1
    source = source.replace(old, new)
    def change(old, new):
        nonlocal source
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    change('lda $0768\nlsr a\nbcs @classicGuest\nlda $0706\nbeq @native', 'lda $0768\nand #$01\nora $0706\nbeq @native')
    change('lda $5da4\nasl a\nlda #$00\nror a\nlsr a\neor $5da2', 'lda $5da4\nand #$80\nlsr a\neor $5da2')
    change('ldx #$00\nlda $0a\ncmp #$09\nbcc @launch\ninx\ncmp #$10\nbcc @launch\ninx\ncmp #$19\nbcc @launch\ninx\ncmp #$1c\nbcc @launch\ninx\nlaunch:', 'lda $0a\nldx #$03\nlaunchThreshold:\ncmp @threshold,x\nbcs @launchIndex\ndex\nbpl @launchThreshold\nlaunchIndex:\ninx\nlaunch:')
    change('initial:\n.hex fcfcfcfbfb', 'threshold:\n.hex 0910191c\ninitial:\n.hex fcfcfcfbfb')
    change('lda @initial,x\nsta $5d9f\nlda #$00\nsta $5da6\nsta $5da7\nsta $08', 'lda @initial,x\njsr @resetY\nsta $08')
    change('sta $5db9\nsta $5d9f\nsta $5da6\nsta $5da7\nlda $5da0', 'sta $5db9\njsr @resetY\nlda $5da0')
    change('lda #$00\nsta $5d9f\nsta $5da6\nsta $5da7\nnoLift:', 'lda #$00\nresetY:\nsta $5d9f\nlda #$00\nsta $5da6\nsta $5da7\nnoLift:')
    change('lda $5da0\nand #$78\nora $0b\nsta $5da0\nlda $dd\nand #$80\nora $5da0\nsta $5da0', 'lda $dd\nand #$80\nora $0b\nsta $06\nlda $5da0\nand #$78\nora $06\nsta $5da0')
    change('lda $09\neor #$ff\nclc\nadc #$01\nsta $09', 'lda $09\neor #$ff\nsta $09\ninc $09')
    change('lda $17,x\ncmp #$24\nbcc @nextLift\ncmp #$2d\nbcs @nextLift', 'lda $17,x\nsec\nsbc #$24\ncmp #$09\nbcs @nextLift')
    change('ldy $5d9f\nbne @noLift\nsec\nsbc $5d9e', 'ldy $5d9f\nbne @noLift\nsbc $5d9e')
    # The first SBC already leaves carry set for every accepted row.
    change('sbc #$10\nsta $06\nsec\nsbc $5d9e', 'sbc #$10\nsta $06\nsbc $5d9e')
    return source


def measure():
    from hashlib import sha256
    from coop_land import LAND
    from coop_mario_kernel import assemble
    old = bytes(assemble(LAND, 0xc4b9))
    new = bytes(assemble(compact(), 0xc4b9))
    return dict(original_bytes=len(old), compact_bytes=len(new), saved_bytes=len(old)-len(new), original_sha256=sha256(old).hexdigest(),
                compact_end=hex(0xc4b9+len(new)), compact_sha256=sha256(new).hexdigest())


def check(count=12000):
    """Compare genuine 6502 execution, complete RAM and public registers.

    Relocated code and page-one stack memory are excluded. Terrain reads and
    external native calls retain their sequence; SP is compared separately.
    No per-case output, fixture tree, emulator or ROM candidate is produced.
    """
    from pathlib import Path
    from random import Random
    from py65.devices.mpu6502 import MPU
    from coop_land import LAND
    from coop_mario_kernel import assemble
    class Memory(bytearray):
        def __getitem__(self, key):
            value = super().__getitem__(key)
            if isinstance(key, int) and 0x300 <= key < 0x4a0:
                self.reads.append((key, value))
            return value
    rom = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    template = bytearray(65536)
    template[0x8000:0xa000] = rom[16+126*8192:16+127*8192]
    codes = [assemble(text, 0xc4b9) for text in (LAND, compact())]
    cpus = []
    for code in codes:
        memory = Memory(template)
        memory[0xc4b9:0xc4b9+len(code)] = code
        memory.reads = []
        cpus.append(MPU(memory=memory))
    rng = Random(0x4c414e44)
    cycles = [0, 0]
    terrain_cases = calls = 0
    for case in range(count):
        state = bytearray(rng.randbytes(0x800))
        state[0x10:0x16] = bytes(6)
        state[0x768], state[0x706] = (0, 0) if case % 7 else (1, 1)
        state[0x71d], state[0x71f] = rng.randrange(8), rng.randrange(256)
        state[0xdd] = rng.choice((0, 1, 2, 3, 0x40, 0x41, 0x42, 0x80, 0x81, 0x82, 0xc1, 0xc2))
        state[0x300:0x4a0] = bytes(rng.choice((0, 0, 0, 0x51, 0xc2, 0xc3)) for _ in range(416)) if case % 3 else bytes(416)
        p2 = bytearray(rng.randbytes(33))
        p2[1], p2[2] = rng.choice((0, 1, 13, 127, 239, 240)), rng.choice((0, 15, 16, 31, 32, 48, 127, 192, 223, 224, 239, 240, 255))
        p2[3] = rng.choice((0, 0, 0, 0xfc, 0xff, 1, 4, 0x7f, 0x80))
        p2[4], p2[6] = rng.randrange(256), rng.choice((0, 0x40))
        p2[8] = rng.choice((0, 0, 0, 0x40, 0x80, 0xc0))
        p2[10], p2[11], p2[14] = 0, rng.randrange(256), rng.randrange(3)
        if case % 4 == 0:
            slot = rng.randrange(6)
            state[0x10+slot], state[0x17+slot], state[0xa5+slot] = 1, rng.randrange(0x24, 0x2d), 1
            state[0x76+slot], state[0x5d+slot] = p2[1] + 4 & 255, state[0x71d]
            state[0xbe+slot], state[0x646+slot] = p2[2] + 16 & 255, 6
            # Shared/paused drop lifts avoid an unrelated whole actor call.
            state[0x566+slot] = 0
            state[0x74a] = 1 if case % 8 == 0 else 0
        regs = (rng.randrange(256), rng.randrange(256), rng.randrange(256), 0x30 | rng.randrange(8), rng.randrange(0x90, 0xfe))
        results = []
        traces = []
        for i, cpu in enumerate(cpus):
            m = cpu.memory
            m[:0x800] = state
            m[0x5d9c:0x5dbd] = p2
            cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = regs
            cpu.pc = 0xc4b9
            cpu.stPushWord(0x7fff)
            m.reads.clear()
            start = cpu.processorCycles
            native = []
            for _ in range(50000):
                if cpu.pc == 0x8000:
                    break
                opcode = m[cpu.pc]
                assert cpu.disassemble[opcode][0] != '???', (case, hex(cpu.pc), hex(opcode))
                if cpu.pc == 0x8cdb:
                    native.append((cpu.a, cpu.x, cpu.y, bytes(m[:0x100]), bytes(m[0x5d9c:0x5dbd])))
                cpu.step()
            else:
                raise AssertionError((case, i, hex(cpu.pc)))
            cycles[i] += cpu.processorCycles - start
            results.append((cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp, bytes(m[:0x100]), bytes(m[0x200:0x800]), bytes(m[0x800:0x8000])))
            traces.append((tuple(m.reads), native))
        assert results[0] == results[1], (case, regs, [(r[:5], list(r[5][:16]), list(r[-1][0x5d9c-0x800:0x5dbd-0x800])) for r in results])
        assert traces[0] == traces[1], (case, 'terrain/native call sequence')
        terrain_cases += bool(traces[0][0])
        calls += len(traces[0][1])
    return dict(**measure(), cases=count, terrain_cases=terrain_cases, native_drop_calls=calls, cycles=cycles,
                compare='AXYP/SP, all RAM except page1, ordered terrain reads and native-call entries',
                extreme_inputs='X=0/1/13/127/239/240; Y=0/15/16/31/32/48/127/192/223/224/239/240/255; signed VY includes -128/-4/-1/0/1/4/127; native and classic routing; all forms; random entry registers/flags/scratch',
                drop_call_qualification=False, native_emulator_qualification=False, source_only=True)


if __name__ == '__main__':
    import sys
    print(measure(), flush=True)
    if '--check' in sys.argv:
        print(check(), flush=True)
