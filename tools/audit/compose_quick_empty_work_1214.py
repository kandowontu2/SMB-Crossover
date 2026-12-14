"""Quick controller lookup and empty actor/projectile work; no auth changes.

All code stays in the existing seven copied Quick code carriers.  Original
busy paths remain at their fixed PCs.  The empty projectile arm still ages
all six enemy hit cooldowns and returns the original native fields/AXYP.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re

from py65.assembler import Assembler
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU

PARENT = '4421241e17dba77564618d8a6f3b239f27c70591d09e04f070a9f27d63660c7f'
STREAM = 1048592 + 884 * 1024
OLD_USED, COPY_CODE, DATA_USED = 6552, 7168, 1921
COOKIE_SITES = (0x8CA7D, 0xA5D94)
H = lambda value: sha256(value).hexdigest()


def assemble(source, origin, fields=None):
    lines = [line.split(';', 1)[0].strip() for line in source.splitlines()]
    labels = {line[:-1]: origin for line in lines if line.endswith(':')}
    labels.update(fields or {})
    asm = Assembler(MPU())
    for _ in range(3):
        code = bytearray()
        for line in lines:
            if not line: continue
            if line.endswith(':'):
                labels[line[:-1]] = origin + len(code)
                continue
            line = re.sub(r'\b[A-Za-z_]\w*\b',
                          lambda m: f'${labels[m[0]]:04x}' if m[0] in labels else m[0], line)
            line = re.sub(r'#(\d+)\b', lambda m: f'#${int(m[1]):02x}', line)
            code.extend(asm.assemble(line, pc=origin + len(code)))
    return bytes(code), labels


def program():
    table_pc = 0xA000 + OLD_USED
    table = bytes(int(f'{value:08b}'[::-1], 2) for value in range(256))
    cache_pc = table_pc + len(table)
    cache, cache_labels = assemble('''Cache:
 lda $10
 ora $11
 ora $12
 ora $13
 ora $14
 ora $15
 beq Empty
 ldx #5
Loop:
 lda #0
 sta $5cf4,x
 lda $10,x
 beq NextActor
 bmi NextActor
 lda $1f,x
 and #$20
 bne NextActor
 lda $a5,x
 cmp #1
 bne NextActor
 lda $76,x
 clc
 adc #8
 sta $5d34,x
 lda $5d,x
 adc #0
 sta $5d14,x
 lda $be,x
 clc
 adc #8
 sta $5d99,x
 lda #$82
 sta $5cf4,x
NextActor:
 dex
 bpl Loop
 rts
Empty:
 lda #0
 sta $5cf9
 sta $5cf8
 sta $5cf7
 sta $5cf6
 sta $5cf5
 sta $5cf4
 ldx #$ff
 rts
''', cache_pc)
    weapons_pc = cache_pc + len(cache)
    weapons, weapons_labels = assemble('''Weapons:
 lda $074a
 bne Done
 lda $0f
 cmp #8
 bne Done
 lda $5ce6
 ora $5ce7
 ora $5ce8
 bpl Empty
 lda #8
 cmp #8
 jmp $b736
Empty:
 ldx #5
Cooldown:
 lda $604b,x
 beq Next
 dec $604b,x
Next:
 dex
 bpl Cooldown
 lda #5
 sta $5dd4
 lda $067b
 ldx #8
 cpx #8
Done:
 rts
''', weapons_pc)
    lookup, _ = assemble('''ldx $dc
 ldy Table,x
 ldx #0
 tya
 and #$f3
 clc
 jmp $b3ab
''', 0xB399, dict(Table=table_pc))
    assert len(lookup) <= 18
    patches = (
        (0xB399, bytes.fromhex('a5dca208a0004a48982aa868cad0f79829f3'), lookup.ljust(18, b'\xea')),
        (0xB33C, bytes.fromhex('a205a9009df45cb510f02a3028b51f2920d022b5a5c901d01cb5761869089d345db55d69009d145db5be1869089d995da9829df45cca10ca60'),
         (b'\x4c' + cache_pc.to_bytes(2, 'little')).ljust(57, b'\xea')),
        (0xB725, bytes.fromhex('ad4a07'), b'\x4c' + weapons_pc.to_bytes(2, 'little')),
    )
    tail = table + cache + weapons
    assert OLD_USED + len(tail) <= COPY_CODE
    return patches, tail, dict(reverse_table=table_pc, cache=cache_labels, weapons=weapons_labels,
                              used=OLD_USED + len(tail), spare=COPY_CODE - OLD_USED - len(tail))


def extract(raw):
    code = raw[STREAM:STREAM + COPY_CODE]
    data = raw[STREAM + COPY_CODE:STREAM + COPY_CODE + DATA_USED]
    cookie = bytes.fromhex('a7092006') + sha256(code[:OLD_USED] + data).digest()[:12]
    assert all(raw[at:at + 16] == cookie for at in COOKIE_SITES)
    assert raw.count(cookie) == 2
    assert code[OLD_USED:] == b'\xff' * (COPY_CODE - OLD_USED)
    return code, data, cookie


def transform(raw):
    code, data, old_cookie = extract(raw)
    patches, tail, labels = program()
    image = bytearray(raw)
    for pc, before, after in patches:
        assert len(before) == len(after)
        at = STREAM + pc - 0xA000
        assert raw[at:at + len(before)] == before, ('Quick local preimage', hex(pc))
        image[at:at + len(after)] = after
    image[STREAM + OLD_USED:STREAM + OLD_USED + len(tail)] = tail
    cookie = bytes.fromhex('a7092007') + sha256(
        image[STREAM:STREAM + labels['used']] + data).digest()[:12]
    for at in COOKIE_SITES: image[at:at + 16] = cookie
    return bytes(image), dict(labels=labels, old_cookie=old_cookie.hex(), cookie=cookie.hex(),
                             patches=[dict(PC=pc, old=a.hex(), new=b.hex()) for pc, a, b in patches])


def inverse(image, expected_parent=None):
    patches,tail,labels=program()
    data=image[STREAM+COPY_CODE:STREAM+COPY_CODE+DATA_USED]
    cookie=bytes.fromhex('a7092007')+sha256(image[STREAM:STREAM+labels['used']]+data).digest()[:12]
    assert image.count(cookie)==2
    assert all(image[at:at+16]==cookie for at in COOKIE_SITES)
    raw=bytearray(image)
    for pc,before,after in patches:
        at=STREAM+pc-0xa000
        assert image[at:at+len(after)]==after
        raw[at:at+len(before)]=before
    at=STREAM+OLD_USED
    assert image[at:at+len(tail)]==tail
    raw[at:at+len(tail)]=b'\xff'*len(tail)
    code=raw[STREAM:STREAM+OLD_USED]
    data=raw[STREAM+COPY_CODE:STREAM+COPY_CODE+DATA_USED]
    old=bytes.fromhex('a7092006')+sha256(code+data).digest()[:12]
    for at in COOKIE_SITES:raw[at:at+16]=old
    raw=bytes(raw)
    assert transform(raw)[0]==image
    if expected_parent is not None:
        assert H(raw)==(expected_parent if isinstance(expected_parent,str)else H(expected_parent))
    return raw


def compose(raw):
    """Idempotent local composition, including disjoint later descendants."""
    if raw[COOKIE_SITES[0]:COOKIE_SITES[0]+4]==bytes.fromhex('a7092007'):
        parent=inverse(raw)
        result,info=transform(parent)
        assert result==bytes(raw)
        return result,dict(info,already_applied=True,recovered_parent_SHA256=H(parent))
    result,info=transform(raw)
    return result,dict(info,already_applied=False,recovered_parent_SHA256=H(raw))


def finite(raw, image):
    memories = [bytearray(65536), bytearray(65536)]
    cpus = [NesMPU(memory=m) for m in memories]
    for m, code in zip(memories, (raw, image)):
        m[0xA000:0xBC00] = code[STREAM:STREAM + COPY_CODE]
        m[0x8000:0xA000] = code[16 + 126 * 8192:16 + 127 * 8192]
        m[0xE000:0x10000] = code[16 + 127 * 8192:16 + 128 * 8192]
    cases, savings, templates = Counter(), Counter(), {}
    irq_counts, irq_heads = Counter(), set()
    low = raw[16 + 126 * 8192:16 + 126 * 8192 + 68]
    assert H(low) == '8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    fixed = raw[16 + 127 * 8192:16 + 128 * 8192]
    assert fixed[0x1FFA:0x2000] == bytes.fromhex('3ce38fe20080')
    assert fixed[0x33C:0x34A] == bytes.fromhex('488a489848ada17d48ad39011031')
    assert fixed[0x403:0x410] == bytes.fromhex('688da17d8d165168a868aa6840')

    def pair(group, pc, stop, setup, flags=0x21, a=83, x=71, y=109, irq=False):
        result = []
        if (flags, a) not in templates:
            templates[flags, a] = bytes((j * 37 + flags * 3 + a) & 255 for j in range(0x8000))
        for i, (m, c) in enumerate(zip(memories, cpus)):
            m[:0x8000] = templates[flags, a]
            m[0x180:0x200] = bytes(range(128))
            setup(m)
            c.pc, c.a, c.x, c.y, c.p, c.sp = pc, a, x, y, flags, 224
            c.processorCycles = 0
            c.stPushWord(0x5AFF)
            for _ in range(1500):
                if (c.pc, c.sp) == stop: break
                if irq:
                    assert not c.p & 4, 'Only actual enabled IRQ cuts'
                    irq_heads.add((i, c.pc)); resume = c.pc, c.sp
                    view = lambda: ((c.a, c.x, c.y, c.p & 0xEF, c.sp, c.pc),
                                    bytes(m[0x101 + c.sp:0x200]), bytes(m[0x15A:0x17B]))
                    before = view()
                    c.irq()
                    for __ in range(100):
                        if (c.pc, c.sp) == resume: break
                        assert m[c.pc], ('Quick IRQ BRK', group, i, hex(c.pc))
                        c.step()
                    else: raise AssertionError('Quick IRQ return bound')
                    assert view() == before, ('Quick IRQ architectural/frame/SMC return', group, i, resume)
                    irq_counts[i] += 1
                assert m[c.pc], ('Quick test BRK', group, i, hex(c.pc))
                c.step()
            else: raise AssertionError(('Quick source bound', group, i, hex(c.pc)))
            state = (c.a, c.x, c.y, c.p, c.sp, c.pc, bytes(m[:0x100]),
                     bytes(m[0x100:0x17B]), bytes(m[0x101 + c.sp:0x200]), bytes(m[0x200:0x8000]))
            result.append((state, c.processorCycles))
        assert result[0][0] == result[1][0], (group, flags, a, x, y,
                result[0][0][:6], result[1][0][:6],
                [(hex(j), memories[0][j], memories[1][j]) for j in range(0x8000)
                 if not 0x17B <= j < 0x101 + result[0][0][4] and memories[0][j] != memories[1][j]][:12])
        cases[group] += 1
        # Artificially injecting one IRQ per reached instruction is an
        # architectural proof, never an elapsed-time performance sample.
        if not irq: savings[group, result[0][1] - result[1][1]] += 1

    for pad in range(256):
        for flags in range(256):
            pair('controller_all_pad_P', 0xB399, (0xB3AB, 222),
                 lambda m, pad=pad: m.__setitem__(0xDC, pad), flags)
    for slot in range(6):
        for flag in range(256):
            for status in (0x20, 0x21, 0x69, 0xE1):
                def setup(m, slot=slot, flag=flag):
                    m[0x10:0x16] = bytes(6); m[0x10 + slot] = flag
                pair('cache_all_slot_flag_edges', 0xB33C, (0x5B00, 224), setup, status)
    for f2 in (0, 1, 127):
        for f3 in (0, 1, 127):
            for f4 in (0, 1, 127):
                for status in range(256):
                    def setup(m, values=(f2, f3, f4), status=status):
                        m[0x074A], m[0x0F] = 0, 8
                        m[0x5CE6:0x5CE9] = bytes(values)
                        m[0x604B:0x6051] = bytes((status + j) & 255 for j in range(6))
                    pair('weapons_inactive_flags_all_P', 0xB725, (0x5B00, 224), setup, status)
    for timer in (0, 1, 127, 255):
        for engine in (0, 1, 7, 8, 11, 255):
            for status in (0x20, 0x21, 0x69, 0xE1):
                def setup(m, timer=timer, engine=engine):
                    m[0x074A], m[0x0F] = timer, engine
                    m[0x5CE6:0x5CE9] = b'\x80\x81\xff'
                stop = (0xB736, 222) if timer == 0 and engine == 8 else (0x5B00, 224)
                pair('weapons_original_busy_or_active_entry', 0xB725, stop, setup, status)
    for f2 in (0, 128, 255):
        for f3 in (0, 128, 255):
            for f4 in (0, 128, 255):
                for status in range(256):
                    def setup(m, values=(f2, f3, f4), status=status):
                        m[0x074A], m[0x0F] = 0, 8
                        m[0x5CE6:0x5CE9] = bytes(values)
                        m[0x604B:0x6051] = bytes((status + j) & 255 for j in range(6))
                        m[0x071F], m[0x071D] = 0, 0
                        for slot in (2, 3, 4):
                            m[0x5D24 + slot], m[0x5D04 + slot] = 64, 1
                    pair('weapons_full_active_offscreen_all_P', 0xB725, (0x5B00, 224), setup, status)
    for pad in (0, 1, 2, 4, 8, 16, 32, 64, 128, 129, 192, 255):
        for status in (0x20, 0xE1):
            pair('IRQ_controller_reached_heads', 0xB399, (0xB3AB, 222),
                 lambda m, pad=pad: m.__setitem__(0xDC, pad), status, irq=True)
    for slot in range(6):
        for flag in (0, 1, 128, 255):
            for status in (0x20, 0xE1):
                def setup(m, slot=slot, flag=flag):
                    m[0x10:0x16] = bytes(6); m[0x10 + slot] = flag
                pair('IRQ_cache_reached_heads', 0xB33C, (0x5B00, 224), setup, status, irq=True)
    for values in ((0, 0, 0), (1, 127, 0), (127, 127, 127)):
        for status in (0x20, 0xE1):
            def setup(m, values=values):
                m[0x074A], m[0x0F] = 0, 8
                m[0x5CE6:0x5CE9] = bytes(values)
                m[0x604B:0x6051] = bytes((0, 1, 127, 255, 2, 0))
            pair('IRQ_weapons_reached_heads', 0xB725, (0x5B00, 224), setup, status, irq=True)
    for values in ((128, 0, 0), (0, 255, 0), (128, 128, 255)):
        for status in (0x20, 0xE1):
            def setup(m, values=values):
                m[0x074A], m[0x0F] = 0, 8
                m[0x5CE6:0x5CE9] = bytes(values)
                m[0x604B:0x6051] = bytes((0, 1, 127, 255, 2, 0))
                m[0x071F], m[0x071D] = 0, 0
                for slot in (2, 3, 4):
                    m[0x5D24 + slot], m[0x5D04 + slot] = 64, 1
            pair('IRQ_full_active_offscreen_reached_heads', 0xB725, (0x5B00, 224), setup, status, irq=True)
    return dict(passed=True, cases=dict(cases), saved_cycles=[dict(group=g, cycles=n, cases=k)
                for (g, n), k in sorted(savings.items())],
                IRQ=dict(actual_injections=dict(irq_counts), reached_instruction_heads=len(irq_heads),
                         fixed_current_IRQ_SHA256=H(low), all_AXYP_B_only_live_frame_all33SMC_preserved=True),
                busy_NMI_frame='Exact fixed127 prologue/epilogue authenticated; unchanged music body not run on invented music state.',
                exact='AXYP/SP/PC, ZP, native0100..017A, true live stack, complete0200..7FFF',
                scope='Explicit source ABI arenas and actual current IRQ at reached heads; unchanged active weapon body stops at originalB736 with exact input. No initialized gameplay/fullNMI/cadence claim.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input', type=Path, default=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'))
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    input_image = args.input.read_bytes()
    already_applied = input_image[COOKIE_SITES[0]:COOKIE_SITES[0]+4] == bytes.fromhex('a7092007')
    raw = inverse(input_image, PARENT) if already_applied else input_image
    assert H(raw) == PARENT
    image, info = transform(raw)
    assert inverse(image, raw) == raw
    assert compose(raw)[0] == compose(image)[0] == image
    result = finite(raw, image)
    receipt = dict(passed=True, parent_SHA256=H(raw), candidate_SHA256=H(image),
                   input_SHA256=H(input_image), input_already_applied=already_applied,
                   source_SHA256=H(Path(__file__).read_bytes()), component=info, finite=result,
                   new_RAM=0, auth_unchanged=True, Mesen=False, installed=False)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'candidate.nes').write_bytes(image)
    (args.output / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt))


if __name__ == '__main__': main()
