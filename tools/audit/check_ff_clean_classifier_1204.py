"""Finite current/V2 FF classifier comparison, without a cartridge candidate.

The leaf reads ordinary RAM, its immutable slot/kind tables and no hardware.
Every aligned OAM translation is covered separately from the value matrix.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

import check_shared_empty_sfx_mix_1202 as T
import study_ff_unused_tag_clean_v2_1204 as Proposal

ROOT = Proposal.ROOT
OUT = ROOT / 'build/ff-clean-classifier-1204/receipt.json'
PIN = '8ed30bccace3dd632ce858a2cb02bfe36e341cb49fd4246a4bb80739e97f5ac3'
H = lambda value: sha256(value).hexdigest()


def qualify(raw):
    assert H(Path(Proposal.__file__).read_bytes()) == PIN
    program = Proposal.program(raw)
    kernel = Proposal.Prior.Old.kernel(raw)
    memories = [[0] * 65536 for _ in range(2)]
    for memory in memories:
        memory[0xa000:0xc000] = kernel
    memories[1][0xa289:0xa2cc] = program['images']['CLASSIFY'] + program['images']['DELTA']
    cpus = [T.N.NesMPU(memory=memory, pc=0xa289) for memory in memories]
    histogram = Counter()
    totals = Counter()

    def pair(label, logical, end, tile, attr, kind, status, x=0):
        results, costs = [], []
        for c, memory in zip(cpus, memories):
            memory[3], memory[5] = logical, end
            memory[0x201 + x], memory[0x202 + x] = tile, attr
            for slot in (0, 12, 24):
                memory[0x5c1c + slot] = kind
            c.a, c.x, c.y, c.p, c.sp, c.pc = 0x93, x, 0x57, status, 0xd0, 0xa289
            c.stPushWord(0x5aff)
            before = c.processorCycles
            for _ in range(70):
                if (c.pc, c.sp) == (0x5b00, 0xd0):
                    break
                opcode = memory[c.pc]
                mnemonic = c.disassemble[opcode][0]
                assert mnemonic in ('LDA', 'CMP', 'BCS', 'BCC', 'BEQ', 'TAY',
                    'AND', 'LSR', 'RTS', 'CLC', 'ADC'), ('Unexpected leaf writer/opcode', c.pc, mnemonic)
                c.step()
            else:
                raise AssertionError(('Classifier bound', label, c.pc, c.sp))
            results.append(T.regs(c))
            costs.append(c.processorCycles - before)
        assert results[0] == results[1], (label, logical, end, tile, attr, kind,
                                         status, x, results)
        histogram[costs[0] - costs[1]] += 1
        totals[label] += 1

    # World path: every attribute and all incoming status bytes.
    for attr in range(256):
        for status in range(256):
            pair('world_all_attributes_all_status', 4, 4, 63, attr, 0, status)
    # Body path: every even tile and every attribute. C/V/D combinations
    # cover all arithmetic inputs; other incoming flag bits pass unchanged.
    for tile in range(0, 256, 2):
        for attr in range(256):
            for status in (0x20, 0x61, 0x2c, 0xe9):
                pair('body_all_even_tiles_all_attributes', 0, 4, tile, attr, 0, status)
    # FX path: every odd tile, including window0 rejection, and every type.
    for tile in range(1, 256, 2):
        for kind in range(256):
            for status in (0x20, 0x61, 0x2c, 0xe9):
                pair('FX_all_odd_tiles_all_kinds', 0, 4, tile, 0x93, kind, status)
    for logical in range(256):
        for end in range(256):
            pair('all_unsigned_body_boundaries', logical, end,
                 65 if logical & 1 else 64, (logical * 13 + end) & 255,
                 (logical + end) & 255, 0xa5)
    for x in range(0, 256, 4):
        for tile, attr, kind in ((0, 0, 0), (64, 2, 0), (128, 3, 0),
                                 (65, 0, 1), (129, 0, 2), (193, 0, 4),
                                 (255, 0, 255)):
            for status in range(256):
                pair('all_aligned_OAM_translations_all_status', 0, 4,
                     tile, attr, kind, status, x)
    # Named ignored inputs cannot alias translated OAM: all aligned reads
    # are0201..02FE, while03/05 and5C1C+slot are disjoint.
    assert memories[0][0xbff6:0xbfff] == memories[1][0xbff6:0xbfff]
    return dict(passed=True, source_CPU_only=True, Mesen=False,
        installed_SHA256=H(raw), proposed_source_SHA256=PIN,
        no_cartridge_composed=True, ROM_files=0, callback_pairs=sum(totals.values()),
        groups=dict(totals), cycles_saved_histogram=dict(sorted(histogram.items())),
        exact_AXYP_PC_SP=True, no_application_writes=True,
        ignored_status_bits='N/Z are overwritten identically; I/B/U are untouched; all256 statuses covered on world and translation matrices.',
        scope='Leaf A289 ABI and immutable table reads only. Does not qualify Late reflow, palette-history admission, ISR, native cadence, or stale outside OAM inputs.',
        bindings={str(Path(p).relative_to(ROOT)): H(Path(p).read_bytes())
                  for p in (__file__, Proposal.__file__, Proposal.Prior.__file__,
                            Proposal.Prior.Old.__file__, T.__file__, T.N.__file__)})


def main():
    raw = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    result = qualify(raw)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    assert not OUT.exists()
    OUT.write_text(json.dumps(result, separators=(',', ':')) + '\n')
    print('FF_CLEAN_CLASSIFIER ' + json.dumps({key: result[key] for key in
        ('callback_pairs', 'groups', 'cycles_saved_histogram')}, separators=(',', ':')), flush=True)
    print('FF_CLEAN_CLASSIFIER_RECEIPT ' + H(OUT.read_bytes()), flush=True)


if __name__ == '__main__':
    main()
