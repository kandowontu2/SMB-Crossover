"""Source-only lag-NMI menu IRQ gate; seven exact existing212B replicas.

No IRQ8000 edit or new allocation. The four-byte growth is funded by the
duplicate regular-NMI A-bank restore, replaced by PHA/PLA. Its RTI is one
cycle earlier; actual AudioUpdate return and native HUD checks remain gates.
"""
from hashlib import sha256
from pathlib import Path
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler
from component_compact_music_menu_1213 import assemble

H = lambda value: sha256(value).hexdigest()
BANKS = (43, 109, 110, 119, 120, 125, 127)
START, STOP = 0xe33c, 0xe410
OLD_IMPORT = 'f4803e471420028e14ff2f12af367d5c80c765b4523b25afba01de02b751669e'
OLD_127 = 'e490b5e59c389c809677892a6c2f42e5b6700d01ea4520bf019a708083d6a8c5'
SEMANTICS = 'https://raw.githubusercontent.com/SourMesen/Mesen2/master/Core/NES/Mappers/Nintendo/MMC5.h#L543-L549'
AUTHENTICATORS = (
    (63, 0xb600, '088a48babd0501c9e3d007bd0401c9fcf00ebd0501c9e3d00dbd0401c977d006205bb62036b6',
     ((0xb608, 0xe3, 0xe4), (0xb60f, 0xfc, 0), (0xb61d, 0x77, 0x7b))),
    (82, 0xddbe, 'babd0401c9e3d007bd0301c9fcf014bd0401c9e3f0034cbadebd0301c977f0034cbade',
     ((0xddc3, 0xe3, 0xe4), (0xddca, 0xfc, 0), (0xdddb, 0x77, 0x7b))),
)


def off(bank, pc):
    return 16 + bank * 8192 + (pc & 8191)


def program(code, changed=False):
    cpu = MPU()
    cpu.memory[START:STOP] = code
    dis = Disassembler(cpu)
    text, pc = ['.segment "NMI"'], START
    while pc < STOP:
        size, instruction = dis.instruction_at(pc)
        op, mode = cpu.disassemble[code[pc - START]]
        if mode == 'rel':
            disp = code[pc - START + 1]
            target = pc + 2 + (disp if disp < 128 else disp - 256)
            assert START <= target < STOP
            instruction = '%s L_%04x' % (op, target)
        elif op in ('JMP', 'JSR') and mode == 'abs':
            target = int.from_bytes(code[pc - START + 1:pc - START + 3], 'little')
            if START <= target < STOP:
                assert target not in (0xe3fd, 0xe400)
                instruction = '%s L_%04x' % (op, target)
        text.append('L_%04x:' % pc)
        if changed and pc == 0xe34a:
            assert instruction == 'INC $013a'
        elif changed and pc == 0xe357:
            assert instruction == 'LDA #$80'
            text.extend(('lda #7', 'cmp $7307', 'ror a'))
        elif changed and pc == 0xe36d:
            text.extend(('inc $013a', instruction))
        elif changed and pc == 0xe3fd:
            assert instruction == 'LDA $0145'
            text.extend(('pha', 'pla'))
        elif changed and pc == 0xe400:
            assert instruction == 'STA $5115'
        else:
            text.append(instruction)
        pc += size
    assert pc == STOP
    return '\n'.join(text) + '\n'


def apply(raw, records, inverse=False):
    out = bytearray(raw)
    for row in reversed(records) if inverse else records:
        before, after = (row['after'], row['before']) if inverse else (row['before'], row['after'])
        at = row['offset']
        assert out[at:at + len(before)] == before
        out[at:at + len(after)] = after
    return bytes(out)


def plan(raw):
    raw = bytes(raw)
    assert len(raw) == 2097168
    aliases = tuple(bank for bank in range(128)
        if raw[off(bank, 0xfffa):off(bank, 0xfffa) + 2] == bytes.fromhex('3ce3'))
    assert aliases == BANKS
    carry_guard = raw[off(126, 0x85a5):off(126, 0x85b2)]
    assert carry_guard == bytes.fromhex('ad0260d006ad0a73c902603860')
    records, bindings = [], []
    for bank in BANKS:
        at = off(bank, START)
        before = raw[at:at + STOP - START]
        assert H(before) == (OLD_127 if bank == 127 else OLD_IMPORT)
        legacy = assemble(program(before), {'NMI': (START, STOP - START)})
        assert legacy['images']['NMI'] == before
        obj = assemble(program(before, True), {'NMI': (START, STOP - START)})
        after = obj['images']['NMI']
        assert len(after) == STOP - START
        assert obj['symbols']['L_e403'] == 0xe403
        assert after[0xe403 - START:] == before[0xe403 - START:]
        vectors = raw[off(bank, 0xfffa):off(bank, 0xfffa) + 6]
        assert vectors == bytes.fromhex('3ce38fe20080')
        records.append(dict(offset=at, before=before, after=after,
            role='Existing NMI212B: lag menu IRQ gate and duplicate regular A restore funding'))
        bindings.append(dict(bank=bank, before_SHA256=H(before), after_SHA256=H(after),
            vectors=vectors.hex(), symbols=obj['symbols'],
            AudioUpdate_header=raw[off(bank, 0xf05d):off(bank, 0xf05d) + 12].hex()))
    # Retarget the two current stack readers without accepting retired pairs.
    readers = []
    for bank, pc, expected, edits in AUTHENTICATORS:
        before = bytes.fromhex(expected)
        assert raw[off(bank, pc):off(bank, pc) + len(before)] == before
        for operand, old, new in edits:
            assert raw[off(bank, operand) - 1:off(bank, operand) + 1] == bytes((0xc9, old))
            records.append(dict(offset=off(bank, operand), before=bytes((old,)), after=bytes((new,)),
                role='Existing AudioUpdate stack-return authenticator operand'))
        readers.append(dict(bank=bank, PC=pc, before=before.hex(), before_SHA256=H(before),
            operand_PCs=[row[0] for row in edits], old_saved_PCs=[0xe3fc, 0xe377],
            new_saved_PCs=[0xe400, 0xe37b], dual_acceptance=False))
    calls = [(bank, 0x8000 + index) for bank in range(128)
             for index in range(8190)
             if raw[16 + bank * 8192 + index:19 + bank * 8192 + index] == b'\x20\x5d\xf0']
    assert calls == [(5, 0x985b)] + [(bank, pc & 0x9fff) for bank in BANKS for pc in (0xe375, 0xe3fa)]
    image = apply(raw, records)
    assert apply(image, records, True) == raw
    irq = raw[off(126, 0x8000):off(126, 0x8000) + 68]
    assert image[off(126, 0x8000):off(126, 0x8000) + 68] == irq
    return records, dict(source_only=True, qualified=False, installed=False, Mesen=False,
        parent_SHA256=H(raw), candidate_SHA256=H(image), source_SHA256=H(Path(__file__).read_bytes()),
        replicas=bindings, bytes_per_replica=STOP - START, exact_inverse=True,
        saved_return_readers=readers, direct_AudioUpdate_JSR_inventory=calls,
        unchanged_other_AudioUpdate_JSR='Physical5 offset185B: non-NMI return985D/D85D never matched either old or revised authenticator.',
        IRQ8000_SHA256=H(irq), IRQ8000_literal=True, ScreenOff_gate_retained=True,
        gate='Initialized menu states0..8: screen-on lag writes83 for0..7 and03 for8. Only5204bit7 has write semantics. Menu identity remains8 while a backend borrows OperMode1.',
        semantics_source=SEMANTICS, new_ROM_RAM_allocation=0,
        funding='Regular final LDA0145/STA5115 becomes PHA/PLA2B; contingent on actual AudioUpdate A==shadow and hardwareA==shadow at every admitted return.',
        timing='Screen-on lag5203 is6cycles earlier;5204/PPUCTRL/scroll/CLI retain old cycles. INC013A moves afterCLI/before85A5 andAudioUpdate. Regular RTI is1cycle earlier after all hardware work.',
        pending=['Actual AudioUpdate return/mapper-transient duplicate proof, pendingIRQ at PHA/PLA, native menu/HUD.'])


def candidate(raw):
    records, info = plan(raw)
    return apply(raw, records), dict(info, records=records)
