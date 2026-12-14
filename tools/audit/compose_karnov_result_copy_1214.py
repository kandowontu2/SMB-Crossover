"""Direct Karnov result copy using the existing SFC result-A operand.

This is the same typed return contract already used by C1: FarCallCommon
has returned A from $0179.  Save P before touching flags, copy X/Y/A/P into
the original four saved caller slots, then use the unchanged restore leaf.
No header check, private worker, mapper transaction, RAM or cache changes.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json

from verify_native_relocation import NesMPU

PARENT = '1e1c3adf6e456d305eb2ca9a4c79b2af2d1e9e3ea1264579eae9441f30ce494a'
START, END, BANK = 0xB8CE, 0xB8F6, 29
OLD = bytes.fromhex('08488a489848babd01019d0b01bd02019d0c01bd03019d0d01bd04019d0e018a186904aa9a4cffb8')
NEW = bytes.fromhex('088aba9d0901989d0801ad79019d0a01689d0b014cffb8').ljust(len(OLD), b'\xea')
RESTORE = bytes.fromhex('688d7901688d6d01688d6c01688d6a01688d6201688da17d8d165168a868aa682860')
TEMPLATE = bytes.fromhex('8d6201ad450148a9428d45018d1551a94220defa8d7901688d45018d1551a94260')
H = lambda value: sha256(value).hexdigest()
off = lambda pc: 16 + BANK * 8192 + (pc & 8191)


def nmi_contract(raw):
    """Bind the existing operand loan and Karnov music writer contract.

    This is a static current-byte check plus an inherited, exact-byte music
    component proof.  It does not pretend to replay a whole initialized NMI.
    """
    def get(bank, pc, size):
        at = 16 + bank * 8192 + (pc & 8191)
        return raw[at:at + size]

    prologue = bytes.fromhex('488a489848ada17d48ad39011031')
    epilogue = bytes.fromhex('688da17d8d165168a868aa6840')
    assert get(127, 0xE33C, len(prologue)) == prologue
    assert get(127, 0xE403, len(epilogue)) == epilogue
    save = b''.join(bytes((0xAD, a, 1, 0x8D, 0x78 + i, 0x72))
                    for i, a in enumerate((0x62, 0x6A, 0x6C, 0x6D, 0x79)))
    restore = b''.join(bytes((0xAD, 0x78 + i, 0x72, 0x8D, a, 1))
                       for i, a in enumerate((0x62, 0x6A, 0x6C, 0x6D, 0x79)))
    assert get(63, 0xB45E, len(save)) == save
    assert get(63, 0xB4FE, len(restore)) == restore
    root = Path(__file__).resolve().parents[2]
    proof_path = root / 'docs/qa/karnov-component-1213.json'
    proof = json.loads(proof_path.read_bytes())
    assert proof['passed'] and proof['qualification']['paired_ticks'] == 52032
    recipe = root / 'tools/audit/component_karnov_music_1213.py'
    assert H(recipe.read_bytes()) == proof['source_recipe_SHA256']
    bindings = {}
    for name, item in proof['layout'].items():
        bank = 114 if name == 'KA_SPILL' else 17
        blob = get(bank, item['start'], item['bytes'])
        assert H(blob) == item['SHA256'], name
        bindings[name] = dict(item, physical_PRG=bank)

    # Close the exact fixed native callbacks used by the projected component.
    # Both direct branches are explored; there is no external/indirect edge.
    m = bytearray(65536)
    m[0x8000:0xA000] = get(126, 0x8000, 8192)
    m[0xE000:] = get(127, 0xE000, 8192)
    sizes = dict(imp=1, acc=1, imm=2, zpg=2, zpx=2, zpy=2,
                 inx=2, iny=2, rel=2, abs=3, abx=3, aby=3, ind=3)
    allowed = {('abs', a) for a in (0x72E5, 0x72E6, 0x4015, 0x7C0B,
                                  0x5117, 0x715D, 0x4011)}
    allowed |= {('aby', 0x7282), ('aby', 0x72AA)}
    todo, seen, writers = [0xEC14, 0xECEB], {}, set()
    while todo:
        pc = todo.pop()
        if pc in seen: continue
        assert 0x8000 <= pc < 0xA000 or 0xE000 <= pc <= 0xFFFD
        name, mode = NesMPU.disassemble[m[pc]]
        assert name not in ('BRK', '???')
        n = sizes[mode]; v = int.from_bytes(m[pc + 1:pc + n], 'little')
        seen[pc] = bytes(m[pc:pc + n])
        if name in ('STA', 'STX', 'STY', 'INC', 'DEC', 'ASL', 'LSR', 'ROL', 'ROR') and mode not in ('imp', 'acc'):
            assert (mode, v) in allowed, (pc, name, mode, v)
            writers.add((pc, name, mode, v))
        if mode == 'rel': todo.extend((pc + n, pc + n + (v if v < 128 else v - 256)))
        elif name in ('JSR', 'JMP'):
            assert mode != 'ind'; todo.append(v)
            if name == 'JSR': todo.append(pc + n)
        elif name not in ('RTS', 'RTI'): todo.append(pc + n)
    assert len(seen) == 68 and len(writers) == 11
    return dict(current_NMI_frame_byte_exact=True,
                common_SFC_save=[0xB45E, 0xB47C], common_SFC_restore=[0xB4FE, 0xB51C],
                operand_0179_backup=0x727C, component=bindings,
                inherited_component_receipt=str(proof_path.relative_to(root)),
                inherited_receipt_SHA256=H(proof_path.read_bytes()),
                inherited_component_ticks=52032,
                native_callback_CFG_heads=len(seen), native_callback_writers=sorted(writers),
                callback_CFG_SHA256=H(b''.join(pc.to_bytes(2, 'little') + seen[pc] for pc in sorted(seen))),
                scope='Current frame/operand-loan bytes and exact installed Karnov music component binding; current callback CFG has no SMC writer. Component proof allows typed stack pushes, projected music RAM, ZP03/04 and APU shadow only. Native NMI stack reserve and cadence remain root integration coverage.')


def transform(raw, reverse=False):
    before, after = (NEW, OLD) if reverse else (OLD, NEW)
    assert len(OLD) == len(NEW) == END - START
    assert raw[off(START):off(END)] == before
    assert raw[off(0xB8FF):off(0xB8FF) + len(RESTORE)] == RESTORE
    assert raw[off(0xB8CB):off(START)] == bytes.fromhex('205a01')
    assert raw[8208:8208 + len(TEMPLATE)] == TEMPLATE
    image = bytearray(raw)
    image[off(START):off(END)] = after
    return bytes(image)


def compose(raw):
    if raw[off(START):off(END)] == NEW:
        parent = transform(raw, True)
        assert transform(parent) == raw
        return bytes(raw)
    return transform(raw)


def inverse(image, expected_parent=None):
    raw = transform(image, True)
    assert transform(raw) == image
    if expected_parent is not None:
        assert H(raw) == (expected_parent if isinstance(expected_parent, str) else H(expected_parent))
    return raw


def qualify(raw, image):
    memories = [bytearray(65536), bytearray(65536)]
    cpus = [NesMPU(memory=m) for m in memories]
    for m, code in zip(memories, (raw, image)):
        m[0xA000:0xC000] = code[16 + BANK * 8192:16 + (BANK + 1) * 8192]
        m[0x8000:0xA000] = code[16 + 126 * 8192:16 + 127 * 8192]
        m[0xE000:0x10000] = code[16 + 127 * 8192:16 + 128 * 8192]
    low = raw[16 + 126 * 8192:16 + 126 * 8192 + 68]
    assert H(low) == '8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    cases, costs, irq_counts, heads = Counter(), Counter(), Counter(), set()

    def pair(a, x, y, p, sp, irq=False):
        results = []
        for i, (m, c) in enumerate(zip(memories, cpus)):
            m[:0x100] = bytes(range(256))
            m[0x100:0x200] = bytes((j * 37 + a + p) & 255 for j in range(256))
            m[0x179] = a
            # Same ten source-owned saved slots and real caller word. The
            # last four slots are exactly the result slots being replaced.
            payload = bytes((17, 29, 37, 53, 71, 3, 91, 73, 39, 0x61, 0xFF, 0x5A))
            m[0x101 + sp:0x10D + sp] = payload
            c.pc, c.sp, c.a, c.x, c.y, c.p = START, sp, a, x, y, p
            c.processorCycles = 0
            stop = 0x5B00, sp + 12
            for _ in range(100):
                if (c.pc, c.sp) == stop: break
                if irq:
                    assert not c.p & 4
                    heads.add((i, c.pc)); resume = c.pc, c.sp
                    view = lambda: ((c.a, c.x, c.y, c.p & 0xEF, c.sp, c.pc),
                                    bytes(m[0x101 + c.sp:0x200]), bytes(m[0x15A:0x17B]))
                    before = view(); c.irq()
                    for __ in range(100):
                        if (c.pc, c.sp) == resume: break
                        assert m[c.pc], ('Karnov actual IRQ BRK', hex(c.pc)); c.step()
                    else: raise AssertionError('Karnov IRQ bound')
                    assert view() == before, ('Karnov IRQ restore', i, resume)
                    irq_counts[i] += 1
                assert m[c.pc], ('Karnov copy BRK', i, hex(c.pc)); c.step()
            else: raise AssertionError(('Karnov copy bound', i, hex(c.pc)))
            results.append(((c.a, c.x, c.y, c.p, c.sp, c.pc),
                            bytes(m[:0x100]), bytes(m[0x100:0x17B]),
                            bytes(m[0x101 + c.sp:0x200]), bytes(m[0x200:0x8000]), c.processorCycles))
        assert results[0][:-1] == results[1][:-1], (a, x, y, p, sp, irq, results[0][0], results[1][0])
        cases['actual_IRQ_scenarios' if irq else 'typed_result_copy'] += 1
        if not irq: costs[results[0][-1] - results[1][-1]] += 1

    for a in range(256):
        for status in range(256):
            for sp in (0x80, 0xA0, 0xC0, 0xE0):
                pair(a, a ^ status, status ^ 85, status, sp)
    for a in (0, 1, 127, 128, 255):
        for x, y in ((0, 255), (255, 0), (71, 109)):
            for status in (0x20, 0x21, 0xE0, 0xE1):
                for sp in (0xA0, 0xC0, 0xE0): pair(a, x, y, status, sp, irq=True)
    assert costs == {27: 262144}
    return dict(passed=True, cases=dict(cases), saved_cycles=dict(costs),
                actual_IRQ_injections=dict(irq_counts), reached_instruction_heads=len(heads),
                exact='Complete AXYP/SP/PC, ZP, native0100..017A/all33SMC, true live caller stack and0200..7FFF',
                typed_precondition='FarCallCommon has returned A from its actual0179 operand; no intervening call or instruction before B8CE.',
                IRQ_SHA256=H(low), full_NMI=False,
                scope='Source return-copy ABI arenas and actual IRQ at reached heads; no invented native or music state. Busy/normal NMI remains unchanged and requires root native coverage.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input', type=Path, default=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'))
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    input_image = args.input.read_bytes()
    raw = inverse(input_image, PARENT) if input_image[off(START):off(END)] == NEW else input_image
    assert H(raw) == PARENT
    image = compose(raw)
    assert compose(image) == image and inverse(image, raw) == raw
    result = qualify(raw, image)
    result['NMI_operand_contract'] = nmi_contract(raw)
    receipt = dict(passed=True, input_SHA256=H(input_image), parent_SHA256=H(raw), candidate_SHA256=H(image),
                   source_SHA256=H(Path(__file__).read_bytes()), extent=dict(physical_PRG=BANK, CPU=[START, END],
                   old=OLD.hex(), new=NEW.hex(), freed_unreachable_bytes=17), source=result,
                   new_RAM=0, auth_unchanged=True, CHR_all_private_packets_unchanged=True,
                   Mesen=False, installed_by_this_script=False)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'candidate.nes').write_bytes(image)
    (args.output / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt))


if __name__ == '__main__': main()
