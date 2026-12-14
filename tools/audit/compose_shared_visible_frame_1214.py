"""Keep one protected frame in DD's shared visible gate; same owning leaves.

No new lease, state, mapper helper or native service.  The two original
PHP/PHA frames were consecutive for every raw owner except TMNT.  The only
JSR removed calls A00C's exact raw15 predicate.  Finite checks stop at the
unchanged owning transport entries, or at the Mac leaf's genuine return.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re

from py65.assembler import Assembler
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler

PARENT = '39cd6be48fcddff456a5e4ebf01b5d852f4ba0168012a5b6bb500f133c3d7410'
START, END, BANK = 0xA3EC, 0xA439, 93
OLD = bytes.fromhex(
    '0848ad0260c913d01468288d6a01a96e8d6c01a9ac8d6d01a9d94c5a01'
    '68280848200ca090034c29a468288d6a01a93d8d6c01a9bd8d6d01a9cf4c2cfe'
    '6828ad075cf005a50e4ab00238601860')
PREDICATE = bytes.fromhex('ad0260c90ff00218603860')
SOURCE = '''Entry:
 php
 pha
 lda $6002
 cmp #19
 bne Other
Turtle:
 pla
 plp
 sta $016a
 lda #$6e
 sta $016c
 lda #$ac
 sta $016d
 lda #$d9
 jmp $015a
Other:
 cmp #15
 beq Mac
 pla
 plp
 sta $016a
 lda #$3d
 sta $016c
 lda #$bd
 sta $016d
 lda #$cf
 jmp $fe2c
Mac:
 pla
 plp
 lda $5c07
 beq Show
 lda $0e
 lsr
 bcs Hide
Show:
 sec
 rts
Hide:
 clc
 rts
'''
H = lambda value: sha256(value).hexdigest()
off = lambda pc: 16 + BANK * 8192 + (pc & 8191)


def assemble():
    lines = [line.strip() for line in SOURCE.splitlines() if line.strip()]
    symbols = {line[:-1]: START for line in lines if line.endswith(':')}
    asm = Assembler(MPU())
    for _ in range(3):
        code = bytearray()
        for line in lines:
            if line.endswith(':'):
                symbols[line[:-1]] = START + len(code)
                continue
            line = re.sub(r'\b[A-Za-z_]\w*\b',
                          lambda m: f'${symbols[m[0]]:04x}' if m[0] in symbols else m[0], line)
            line = re.sub(r'#(\d+)\b', lambda m: f'#${int(m[1]):02x}', line)
            code.extend(asm.assemble(line, pc=START + len(code)))
    assert len(OLD) == END - START and len(code) <= len(OLD)
    return bytes(code).ljust(len(OLD), b'\xea'), symbols


def transform(raw, reverse=False):
    new, _ = assemble()
    before, after = (new, OLD) if reverse else (OLD, new)
    assert raw[off(START):off(END)] == before, 'DD visible gate local preimage'
    assert raw[off(0xA00C):off(0xA00C) + len(PREDICATE)] == PREDICATE
    image = bytearray(raw)
    image[off(START):off(END)] = after
    return bytes(image)


def finite(raw, image):
    memories = [bytearray(65536), bytearray(65536)]
    cpus = [MPU(memory=m) for m in memories]
    for m, code in zip(memories, (raw, image)):
        m[0xA000:0xC000] = code[16 + BANK * 8192:16 + (BANK + 1) * 8192]
    counts, savings = Counter(), Counter()

    def run(index, owner, a, x, y, flags, invul, frame):
        m, c = memories[index], cpus[index]
        m[0x6002], m[0x5C07], m[14] = owner, invul, frame
        m[0x15A:0x17B] = bytes(range(33))
        m[0x180:0x200] = bytes(range(128))
        c.pc, c.sp, c.a, c.x, c.y, c.p = START, 224, a, x, y, flags
        c.processorCycles = 0
        c.stPushWord(0x5AFF)
        for _ in range(80):
            if c.pc in (0x15A, 0xFE2C, 0x5B00):
                return (c.pc, c.sp, c.a, c.x, c.y, c.p,
                        bytes(m[0x15A:0x17B]), bytes(m[0x101 + c.sp:0x200])), c.processorCycles
            assert m[c.pc], ('Unexpected BRK', index, hex(c.pc))
            c.step()
        raise AssertionError(('Visible gate bound', index, owner, hex(c.pc)))

    def pair(group, owner, a, x, y, flags, invul, frame):
        results = [run(i, owner, a, x, y, flags, invul, frame) for i in (0, 1)]
        assert results[0][0] == results[1][0], (group, owner, a, x, y, flags, invul, frame, results)
        counts[group] += 1
        savings[group, results[0][1] - results[1][1]] += 1

    for owner in range(256):
        for flags in range(256):
            pair('all_raw_IDs_all_P', owner, owner ^ flags, flags ^ 85,
                 flags ^ 170, flags, owner ^ 255, flags)
    for a in range(256):
        for owner in (0, 9, 15, 19, 22, 38, 41, 255):
            for flags in (0x20, 0xE1):
                for invul, frame in ((0, 0), (0, 255), (1, 0), (1, 1), (255, 128), (255, 255)):
                    pair('all_A_owner_leaf_edges', owner, a, a ^ 255, a ^ 85, flags, invul, frame)
    return dict(passed=True, cases=dict(counts),
                saved_cycles=[dict(group=g, cycles=s, cases=n) for (g, s), n in sorted(savings.items())],
                exact='AXYP/SP/PC, all33 SMC bytes and live caller stack at unchanged transport or Mac return',
                scope='Finite source gate proof; owning backend, IRQ/NMI and Main/native timing remain separate.')


def irq_stack_proof(raw, image):
    """Actual unchanged IRQ at every reached instruction in both gate forms.

    This is an explicit source ABI arena, not an initialized gameplay state.
    Busy NMI's standard save/restore frame is authenticated statically; its
    music body is not replayed on invented private music state.
    """
    low = raw[16 + 126 * 8192:16 + 127 * 8192]
    fixed = raw[16 + 127 * 8192:16 + 128 * 8192]
    assert low[:0x44] == bytes.fromhex(
        '488a482c0452ad380129010a0a8d0620a9008d2851a9208d052029f80a0a'
        'ae37018d3701a9002403eaeaea8a4a4a4a0d37018e05208d06208e3701'
        'eaeaeaeaea68aa6840')
    nmi_head = fixed[0x33C:0x34A]
    nmi_tail = fixed[0x403:0x410]
    assert nmi_head == bytes.fromhex('488a489848ada17d48ad39011031')
    assert nmi_tail == bytes.fromhex('688da17d8d165168a868aa6840')
    assert fixed[0x1FFA:0x2000] == bytes.fromhex('3ce38fe20080')
    assert raw[off(0xA00C):off(0xA00C) + len(PREDICATE)] == PREDICATE
    counts, heads = Counter(), set()
    minimum = 255

    class Memory(bytearray):
        def __setitem__(self, key, value):
            if isinstance(key, int): self.writes.append((key, value))
            super().__setitem__(key, value)

    def arch(c):
        return c.a, c.x, c.y, c.p & 0xEF, c.sp, c.pc

    def view(c):
        m = c.memory
        return arch(c), bytes(m[0x101 + c.sp:0x200]), bytes(m[0x15A:0x17B])

    for version, code in (('parent', raw), ('candidate', image)):
        for owner in (0, 15, 19):
            for invul, frame in ((0, 0), (0, 255), (1, 0), (1, 1), (255, 128), (255, 255)):
                for status in (0x20, 0xE1):
                    for stack in (0xA0, 0xE0):
                        m = Memory(65536); m.writes = []
                        m[0x8000:0xA000] = low
                        m[0xA000:0xC000] = code[16 + BANK * 8192:16 + (BANK + 1) * 8192]
                        m[0xE000:0x10000] = fixed
                        m[0x6002], m[0x5C07], m[14] = owner, invul, frame
                        m[0x15A:0x17B] = bytes(range(33))
                        c = MPU(memory=m, pc=START)
                        c.a, c.x, c.y, c.p, c.sp = 83, 71, 109, status, stack
                        c.stPushWord(0x5AFF)
                        for _ in range(80):
                            if c.pc in (0x15A, 0xFE2C, 0x5B00): break
                            if START <= c.pc < END:
                                heads.add((version, c.pc)); resume = c.pc, c.sp
                                before = view(c); m.writes = []
                                c.irq()
                                for __ in range(100):
                                    minimum = min(minimum, c.sp)
                                    if (c.pc, c.sp) == resume: break
                                    assert m[c.pc], ('IRQ BRK', version, hex(c.pc))
                                    c.step()
                                else: raise AssertionError('Actual IRQ did not RTI')
                                assert view(c) == before, ('IRQ architectural/frame/SMC return', version, resume)
                                # Actual IRQ has no indirect or indexed stack data read.
                                # Its only page1 data slots are its own pushes and RTI.
                                assert not any(0x15A <= a < 0x17B for a, v in m.writes)
                                assert all(a < 0x8000 for a, v in m.writes)
                                counts[version] += 1
                            c.step()
                        else: raise AssertionError('Interrupted gate bound')
    dis = Disassembler(MPU(memory=bytearray(0x8000) + bytearray(low) + bytearray(0x6000)))
    pc, irq_heads = 0x8000, []
    while pc < 0x8044:
        size, mnemonic = dis.instruction_at(pc)
        assert mnemonic != '???'
        irq_heads.append((pc, mnemonic)); pc += size
    assert pc == 0x8044
    return dict(passed=True, actual_IRQ_injections=dict(counts), reached_instruction_heads=len(heads),
                minimum_SP=minimum, all_AXYP_B_only_SP_PC_live_frame_all33SMC_preserved=True,
                IRQ_SHA256=H(low[:0x44]), IRQ_instructions=irq_heads,
                removed_predicate_hex=PREDICATE.hex(), removed_predicate_reads=['SelectedCharacter'],
                removed_predicate_writes=[], removed_predicate_calls=[],
                busy_NMI_frame=dict(prologue=nmi_head.hex(), epilogue=nmi_tail.hex(),
                    saved=['A', 'X', 'Y', 'CurrentBankC', 'hardware PC/P'],
                    direct_foreground_stack_reads=False,
                    body='Unchanged audio/video body; no invented music-state replay.'),
                scope='Source ABI arena with actual current fixed127/low126 IRQ and authenticated NMI frame. No full NMI playback or hardware cadence claim.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input', type=Path, default=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'))
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    raw = args.input.read_bytes()
    assert H(raw) == PARENT
    image = transform(raw)
    assert transform(image, reverse=True) == raw
    result = finite(raw, image)
    interrupts = irq_stack_proof(raw, image)
    new, labels = assemble()
    receipt = dict(passed=True, parent_SHA256=H(raw), candidate_SHA256=H(image),
                   source_SHA256=H(Path(__file__).read_bytes()),
                   extent=dict(physical_PRG=BANK, CPU=[START, END], old=OLD.hex(), new=new.hex(), labels=labels),
                   finite=result, interrupts=interrupts, Mesen=False, Main=False,
                   actual_IRQ=True, full_NMI=False, installed=False)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'candidate.nes').write_bytes(image)
    (args.output / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
