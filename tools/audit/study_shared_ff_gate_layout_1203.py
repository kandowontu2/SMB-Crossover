"""Memory-only packing of twenty full-check FF public gates.

This is a physical layout fixture, not a qualified cartridge/RAM lease. The
fourteen retained gates stay byte-exact. Only a compact JSON receipt is written;
the trial cartridge exists in memory. Reader, IRQ and real caller proofs remain
separate from the finite fixture and instruction-correspondence checks here.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
import re

from py65.devices.mpu6502 import MPU
import study_shared_ff_gate_dispatch_1203 as D

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'build/ff-gate-layout-source-1203/receipt.json'
PARENT = 'ddfd9faae3921f72f1f1027df7abc594b6fb17bbf05eb5c9d82404000567d4c0'
DISPATCH_SOURCE = '73a6f481e7025b0eab3a61cab1c4f22e69c33db180320dcf042add8dc243272c'
H = lambda value: sha256(value).hexdigest()
off = lambda pc: 16 + 62 * 8192 + (pc & 8191)
SIZES = dict(imp=1, acc=1, imm=2, zpg=2, zpx=2, zpy=2, inx=2,
             iny=2, rel=2, abs=3, abx=3, aby=3, ind=3)
TYPED = {0xB497: 0xAF28, 0xB4B9: 0xAF5C, 0xB4D6: 0xAF90,
         0xB4F3: 0xAF42, 0xB510: 0xB0FC, 0xB52D: 0xAFF8,
         0xB54A: 0xAD80, 0xB567: 0xAFDE, 0xB5EB: 0xAF76,
         0xB625: 0xAFC4}
DIRECT = {0xB056, 0xB0D8, 0xB126, 0xB31C}
COMMON_HOLES = (0xB00D, 0xB027, 0xB041, 0xB075, 0xB08F)
CUTS = (0, 18, 36, 54, 72, 81)


def source_blocks(source, code):
    prefix, body = source.split('.segment "DISPATCH"\n', 1)
    blocks, labels, cursor = [], [], 0
    for line in body.splitlines():
        text = line.split(';', 1)[0].strip()
        if not text:
            continue
        if text.endswith(':'):
            labels.append(text)
            continue
        op, mode = MPU.disassemble[code[cursor]]
        assert op == text.split()[0].upper(), (cursor, text, op)
        size = SIZES[mode]
        blocks.append(dict(offset=cursor, labels=labels, text=text, size=size,
                           op=op, mode=mode, code=code[cursor:cursor + size]))
        labels = []
        cursor += size
    assert not labels and cursor == len(code) == 81
    return prefix, blocks


def program():
    assert H(Path(D.__file__).read_bytes()) == DISPATCH_SOURCE
    original = D.program()
    prefix, blocks = source_blocks(original['source'], original['code'])
    offsets = {row['offset'] for row in blocks} | {81}
    assert set(CUTS) <= offsets
    source, leases, bridges = [prefix], {}, []
    for i, (start, end, address) in enumerate(zip(CUTS, CUTS[1:], COMMON_HOLES)):
        name = 'PACK' + str(i)
        leases[name] = address, 21
        source += ['.segment "' + name + '"', 'Resume' + str(i) + ':']
        for row in blocks:
            if start <= row['offset'] < end:
                source += row['labels'] + ['I' + str(row['offset']) + ':', ' ' + row['text']]
        if i != len(COMMON_HOLES) - 1:
            source += ['Bridge' + str(i) + ':', ' jmp Resume' + str(i + 1)]
            bridges.append((i, i + 1))
    text = '\n'.join(source) + '\n'
    p = D.Fixture.Frozen.assemble(text, leases)
    assert [p['used']['PACK' + str(i)] for i in range(5)] == [21, 21, 21, 21, 9]
    syms = p['symbols']
    assert syms['Enter'] == COMMON_HOLES[0]
    assert syms['SuccessTail'] == syms['SuccessTailMinusOne'] + 1
    assert syms['FailureTail'] == syms['FailureTailMinusOne'] + 1
    assert syms['SuccessTailMinusOne'] >> 8 == syms['FailureTailMinusOne'] >> 8
    assert syms['SuccessTailMinusOne'] & 255
    branches = []
    for row in blocks:
        newpc = syms['I' + str(row['offset'])]
        name = next(name for name, (a, n) in leases.items() if a <= newpc < a + n)
        image = p['images'][name]
        code = image[newpc - leases[name][0]:newpc - leases[name][0] + row['size']]
        assert code[0] == row['code'][0] and len(code) == row['size']
        if row['mode'] == 'rel':
            oldtarget = row['offset'] + 2 + (row['code'][1] - 256 if row['code'][1] & 128 else row['code'][1])
            newtarget = newpc + 2 + (code[1] - 256 if code[1] & 128 else code[1])
            assert newtarget == syms['I' + str(oldtarget)]
            branches.append(dict(PC=newpc, target=newtarget, delta=newtarget - newpc - 2))
        elif re.match(r'lda #(?:<|>)\w+$', row['text'], re.I):
            symbol = row['text'][6:]
            shift = 8 if row['text'][5] == '>' else 0
            assert code[1] == (syms[symbol] >> shift) & 255
        else:
            assert code == row['code'], (row['offset'], code.hex(), row['code'].hex())
    bridge_rows = []
    for old, new in bridges:
        pc, target = syms['Bridge' + str(old)], syms['Resume' + str(new)]
        image = p['images']['PACK' + str(old)]
        assert image[-3:] == bytes((0x4c, target & 255, target >> 8))
        bridge_rows.append(dict(PC=pc, target=target, bytes=image[-3:].hex(), cycles=3))
    return dict(source=text, images=p['images'], used=p['used'], symbols=syms,
                leases=leases, branches=branches, bridges=bridge_rows,
                original_code=original['code'].hex(), original_bytes=81,
                physical_code_bytes=sum(p['used'].values()), instruction_map={
                    row['offset']: syms['I' + str(row['offset'])] for row in blocks})


def construction(raw):
    assert H(raw) == PARENT
    p = program()
    rows = D.gate_rows(raw)
    retained = {target - 10 for target in TYPED.values()} | DIRECT
    assert len(retained) == 14
    cold = [row for row in rows if row['head'] not in retained]
    assert len(cold) == 20
    assert Counter(row['kind'][:3] for row in cold) == Counter({'26B': 18, '23B': 2})
    trial = bytearray(raw)
    holes, stubs = [], []
    entry = p['symbols']['Enter']
    for row in cold:
        head = row['head']; size = 26 if row['kind'].startswith('26B') else 23
        code = bytes((0x20, entry & 255, entry >> 8, row['target'] & 255, row['target'] >> 8))
        trial[off(head):off(head) + 5] = code
        holes.append(dict(head=head, start=head + 5, end=head + size, bytes=size - 5))
        stubs.append(dict(head=head, target=row['target'], old=raw[off(head):off(head) + size].hex(), new_stub=code.hex()))
    for name, code in p['images'].items():
        start, capacity = p['leases'][name]
        assert any(h['start'] == start and h['bytes'] == capacity for h in holes)
        trial[off(start):off(start) + len(code)] = code
    image = bytes(trial)
    for row in rows:
        if row['head'] in retained:
            size = 26 if row['kind'].startswith('26B') else 23
            assert image[off(row['head']):off(row['head']) + size] == raw[off(row['head']):off(row['head']) + size]
    occupied = {p['leases'][name][0]: len(code) for name, code in p['images'].items()}
    free = []
    for hole in holes:
        used = occupied.get(hole['start'], 0)
        if used < hole['bytes']:
            free.append(dict(start=hole['start'] + used, end=hole['end'], bytes=hole['bytes'] - used))
    assert sum(h['bytes'] for h in holes) == 414
    assert sum(h['bytes'] for h in free) == 321
    changed = [i for i, (a, b) in enumerate(zip(raw, image)) if a != b]
    assert all(any(off(row['head']) <= i < off(row['head']) + (26 if row['kind'].startswith('26B') else 23)
                   for row in cold) for i in changed)
    return image, cold, dict(program=p, stubs=stubs, conditional_holes=holes,
        retained_gate_heads=sorted(retained), remaining_owned_chunks=free,
        gross_conditional_hole_bytes=414, shared_original_bytes=81,
        explicit_bridge_bytes=12, physical_common_bytes=93, remaining_bytes=321,
        memory_only_trial_SHA256=H(image), actual_changed_bytes=len(changed))


def reservation_model(free):
    """Concrete slot arithmetic, not qualification of an internal checker."""
    available = {q['start']: q['bytes'] for q in free}
    # Put the potentially expanded checker in a close five-hole group, rather
    # than pretending separated AE/AF/B0 pieces permit short conditional edges.
    plan = [
        ('ScopedCheckerEnvelope', (0xACC5, 0xACDF, 0xACF9, 0xAD13, 0xAD2D), 66, 12),
        ('NewActive', (0xAE4B, 0xAE65), 38, 3),
        ('SixTyped7BStubs', (0xAFA5, 0xB0A9), 42, 0),
        ('Movement21BStub', (0xB111,), 21, 0),
        ('FourDirect15BStubs', (0xAC63, 0xAC7A, 0xAE7F, 0xAE99), 60, 0),
        ('DirectFailure14B', (0xB0C3,), 14, 0),
    ]
    result, claimed = [], set()
    for name, starts, payload, bridges in plan:
        assert not claimed.intersection(starts)
        assert all(start in available for start in starts)
        claimed.update(starts)
        capacity = sum(available[start] for start in starts)
        assert payload + bridges <= capacity
        result.append(dict(component=name, chunks=[dict(start=s, bytes=available[s]) for s in starts],
                           base_payload=payload, maximum_bridge_bytes=bridges,
                           capacity=capacity, residual_bytes=capacity - payload - bridges,
                           executable_internal_source_qualified=False))
    assert sum(q['base_payload'] for q in result) == 241
    assert sum(q['maximum_bridge_bytes'] for q in result) == 15
    unclaimed = [q for q in free if q['start'] not in claimed]
    assert unclaimed == [dict(start=0xB098, end=0xB0A4, bytes=12)]
    return dict(base_payload_bytes=241, conservative_bridge_bytes=15,
        gross_residual_after_base_and_bridges=65, reservations=result, unclaimed=unclaimed,
        near_checker_envelope_capacity=105, near_checker_payload_limit_after_four_bridges=93,
        checker_growth_above_old66_up_to=27,
        outstanding='Actual FF/00/80 checker, ND/Selected/previous25 checks, all revoke hooks, branch placement and internal callsite admission are not assembled or qualified by this arithmetic model. Any code growth must fit these literal chunks; no total-as-contiguous claim.')


def finite(raw, image, cold):
    cookie, _ = D.Fixture.native(raw)
    models = [D.Memory(raw, b''), D.Memory(raw, b'')]
    data = bytearray(models[1].template)
    data[0xA000:0xC000] = image[off(0xA000):off(0xC000 - 1) + 1]
    models[1].template = bytes(data)
    costs, cases, pending = Counter(), Counter(), set()
    minimum = 255
    for row in cold:
        vectors = [(status, kind, 0xD8) for status in range(256) for kind in ('good', 'owner', 'first')]
        vectors += [(status, 'byte' + str(i), sp) for i in range(16)
                    for status, sp in ((0, 0xA0), (255, 0xF8))]
        for status, kind, sp in vectors:
            header = bytearray(cookie)
            if kind == 'first': header[0] ^= 1
            elif kind.startswith('byte'): header[int(kind[4:])] ^= 1
            cpus, times = [], []
            for memory in models:
                memory.reset_case(bytes(header), 9 if kind == 'owner' else 22, D.Fixture.OFF, 0x89, 0x8A)
                bytearray.__setitem__(memory, 0x101 + sp, (D.STOP - 1) & 255)
                bytearray.__setitem__(memory, 0x102 + sp, (D.STOP - 1) >> 8)
                cpu = D.Fixture.J.Strict.Strict(memory=memory, pc=row['head'])
                cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = (status * 41 + 17) & 255, status ^ 0xA5, (status * 7 + 3) & 255, status, sp
                cpus.append(cpu)
                times.append(D.execute(cpu, (0xAC0D, sp) if kind == 'good' else (D.STOP, sp + 2)))
            left, right = cpus; a, z = models
            assert D.Fixture.registers(left) == D.Fixture.registers(right), (row['head'], status, kind)
            assert a.log == z.log and a.reads == z.reads and a.rawtags == z.rawtags
            # The trial bank is immutable code data, so compare RAM/native I/O
            # and C mapping, not the intentionally changed A-window ROM bytes.
            for lo, hi in ((0, 0x17B), (0x200, 0xA000), (0xC000, 65536), (0x101 + left.sp, 0x200)):
                assert bytearray.__getitem__(a, slice(lo, hi)) == bytearray.__getitem__(z, slice(lo, hi)), (row['head'], status, kind, lo, hi)
            pending.update(i for i in range(0x17B, 0x101 + left.sp)
                           if bytearray.__getitem__(a, i) != bytearray.__getitem__(z, i))
            minimum = min(minimum, *(q[1] for q in times))
            costs[kind, times[1][0] - times[0][0]] += 1
            cases[kind] += 1
    assert sum(cases.values()) == 16000
    return dict(passed=True, pairs=sum(cases.values()), cases=dict(cases), minimum_fixture_SP=minimum,
        all256P_each_cold_gate=True, all16_single_byte_header_faults=True,
        exact_AXYP_PC_SP_live_stack_0100_017A_RAM_and_ordered_mapper_IO=True,
        full_cookie_read_order_exact=True, no_original_caller_return_rewrite=True,
        immutable_trial_ROM_excluded_from_RAM_equality=True,
        retired_history=sorted(pending), observed_history_not_claimed_overwritten=True,
        extra_cycles=[dict(case=k, extra_cycles=d, pairs=n) for (k, d), n in sorted(costs.items())],
        genuine_caller_depth_ISR_reader_qualification=False)


def qualify(raw):
    image, cold, layout = construction(raw)
    model = reservation_model(layout['remaining_owned_chunks'])
    comparison = finite(raw, image, cold)
    layout['program']['images'] = {name: code.hex() for name, code in layout['program']['images'].items()}
    paths = (__file__, D.__file__, D.Fixture.__file__, D.Gates.__file__, D.Routes.__file__,
             D.Fixture.Frozen.__file__, D.Fixture.J.__file__)
    return dict(passed=True, fixture_only=True, runtime_funding_qualified=False,
        source_CPU_only=True, Mesen=False, ROM_files=0, RAM_allocations=0,
        input_SHA256=H(raw), BE_SHA256=H(raw[off(0xA000):off(0xBFFF) + 1]),
        compact_public_gates=20, retained_complete_public_gates=14, layout=layout,
        internal_reservation_model=model, relocated_gate_comparison=comparison,
        source_SHA256={str(Path(p).resolve().relative_to(ROOT)).replace('\\', '/'):H(Path(p).read_bytes()) for p in paths},
        unresolved=['Fresh reader/interior/data/parallel-array closure for twenty compacted gates and every changed hole.',
                    'Genuine public caller depth, all changed-cut IRQ/NMI and future stack history.',
                    'Actual internal-only routing, declared RAM, revised checker, all boundary hooks and measured whole-Main net benefit.'])


if __name__ == '__main__':
    result = qualify(D.Fixture.ROM.read_bytes())
    serialized = json.dumps(result, indent=2, sort_keys=True) + '\n'
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open('w', encoding='utf-8', newline='\n') as stream:
        stream.write(serialized); stream.flush(); os.fsync(stream.fileno())
    print(json.dumps(dict(passed=True, receipt=str(OUT.relative_to(ROOT)), SHA256=H(OUT.read_bytes()),
                         source_SHA256=H(Path(__file__).read_bytes()), common_bytes=result['layout']['physical_common_bytes'],
                         remaining_bytes=result['layout']['remaining_bytes'], pairs=result['relocated_gate_comparison']['pairs']), separators=(',', ':')), flush=True)
