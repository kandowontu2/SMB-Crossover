"""Fixture-only full-check public gate factoring; no cartridge/RAM lease.

Five-byte JSR/word stubs preserve every full cookie check. The shared decoder
uses a private stack frame, restores R0/R1 and rewrites only its own JSR return
to a local tail. It does not modify an original caller return or use SRAM.
Source readers, real packing, deeper-stack/ISR lifetime and routing remain
separate obligations. The interpreter arenas below are not NES allocations.
"""
from hashlib import sha256
from pathlib import Path
from collections import Counter
from functools import lru_cache
import json
import os

import study_shared_ff_scoped_check_1203 as Fixture
import study_shared_ff_auth_suffix_1203 as Gates
import compose_shared_routes_current_1203 as Routes

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'build/ff-gate-dispatch-source-1203/receipt.json'
H = lambda b: sha256(b).hexdigest()
ORIGIN, STUB, STOP = 0x3000, 0x3100, 0x4000


@lru_cache(maxsize=1)
def program():
    source = '''R0=$03
R1=$04
Arg=$016a
Target=$016c
FullCheck=$aa2d
CallEnter=$ac0d
.segment "DISPATCH"
Enter:
 php
 pha
 txa
 pha
 tya
 pha
 jsr FullCheck
 bcc Failed
 ; Only selected22 successful calls borrow pointers. Failed calls of other
 ; owners never snapshot or restore pointers across their audio interrupts.
 lda R0
 pha
 lda R1
 pha
 tsx
 lda $0107,x
 sta R0
 lda $0108,x
 sta R1
 ldy #1
 lda (R0),y
 sta Target
 iny
 lda (R0),y
 sta Target+1
 pla
 sta R1
 pla
 sta R0
 lda #<SuccessTailMinusOne
 bne SetReturn
Failed:
 lda #<FailureTailMinusOne
SetReturn:
 tsx
 sta $0105,x
 lda #>SuccessTailMinusOne
 sta $0106,x
 pla
 tay
 pla
 tax
 pla
 plp
SuccessTailMinusOne:
 rts
SuccessTail:
 sta Arg
 lda Target+1
 jmp CallEnter
FailureTailMinusOne:
 nop
FailureTail:
 clc
 rts
'''
    assembled = Fixture.Frozen.assemble(source, {'DISPATCH': (ORIGIN, 192)})
    labels = assembled['symbols']
    assert labels['SuccessTailMinusOne'] >> 8 == labels['FailureTailMinusOne'] >> 8
    assert labels['SuccessTailMinusOne'] & 255
    code = assembled['images']['DISPATCH']
    assert len(code) <= 90
    return dict(code=code, symbols=labels, source=source)


def gate_rows(raw):
    base = Routes.inverse(raw)
    scan_base = Routes.Movement.Scan.inverse(base)
    original = Routes.Movement.Scan.FF.inverse(scan_base)
    assert H(original) == Gates.PARENT
    at = 16 + 62 * 8192
    rows = Gates.ledger(original)['rows']
    for row in rows:
        length = 26 if row['kind'].startswith('26B') else 23
        begin = row['head'] - 0xa000
        assert raw[at + begin:at + begin + length] == original[at + begin:at + begin + length]
        suffix = row['suffix'] - 0xa000
        bank = raw[at:at + 8192]
        row['target'] = bank[suffix - 4] | bank[suffix + 1] << 8
    assert len(rows) == 34
    return rows


class Memory(Fixture.Memory):
    def __setitem__(self, key, value):
        if isinstance(key, int) and key in (3, 4, 0x16a, 0x16c, 0x16d):
            bytearray.__setitem__(self, key, value & 255)
            return
        super().__setitem__(key, value)


def execute(cpu, stop, maximum=3000):
    minimum = cpu.sp
    for _ in range(maximum):
        if (cpu.pc, cpu.sp) == stop:
            return cpu.processorCycles, minimum
        cpu.step(); minimum = min(minimum, cpu.sp)
    raise AssertionError(('Fixture bound', cpu.pc, cpu.sp, stop))


def qualify(raw):
    cookie, native = Fixture.native(raw)
    p = program(); rows = gate_rows(raw)
    models = [Memory(raw, p['code']), Memory(raw, p['code'])]
    counter, costs, pending = Counter(), Counter(), set()
    cases = 0; minimum = 255
    for row in rows:
        target = row['target']
        stub = bytes((0x20, ORIGIN & 255, ORIGIN >> 8, target & 255, target >> 8))
        for memory in models:
            data = bytearray(memory.template); data[STUB:STUB + 5] = stub
            memory.template = bytes(data)
        # Every P and diagonal A/X/Y spans all byte values; the decoder's
        # branches depend only on auth carry and one nonzero fixed tail byte.
        vectors = [(status, kind, 0xd8) for status in range(256) for kind in ('good', 'owner', 'first')]
        vectors += [(status, 'byte' + str(i), sp) for i in range(16)
                    for status, sp in ((0, 0xa0), (255, 0xf8))]
        for status, kind, sp in vectors:
            owner = 9 if kind == 'owner' else 22
            header = bytearray(cookie)
            if kind == 'first': header[0] ^= 1
            elif kind.startswith('byte'): header[int(kind[4:])] ^= 1
            success = kind == 'good'
            cpus = []
            for index, memory in enumerate(models):
                memory.reset_case(bytes(header), owner, Fixture.OFF, 0x89, 0x8a)
                bytearray.__setitem__(memory, 0x101 + sp, (STOP - 1) & 255)
                bytearray.__setitem__(memory, 0x102 + sp, (STOP - 1) >> 8)
                cpu = Fixture.J.Strict.Strict(memory=memory, pc=row['head'] if index == 0 else STUB)
                cpu.a = (status * 41 + 17) & 255; cpu.x = status ^ 0xa5; cpu.y = (status * 7 + 3) & 255
                cpu.p = status; cpu.sp = sp
                cpus.append(cpu)
            endpoint = (0xac0d, sp) if success else (STOP, sp + 2)
            result = [execute(cpu, endpoint) for cpu in cpus]
            minimum = min(minimum, *(value[1] for value in result))
            left, right = cpus
            assert Fixture.registers(left) == Fixture.registers(right), (row['head'], status, kind, 'AXYP/SP/PC')
            a, z = models
            assert a.log == z.log and a.reads == z.reads and a.rawtags == z.rawtags
            for lo, hi in ((0, 0x17b), (0x200, 65536), (0x101 + left.sp, 0x200)):
                assert bytearray.__getitem__(a, slice(lo, hi)) == bytearray.__getitem__(z, slice(lo, hi)), (row['head'], status, kind, lo, hi)
            differing = {i for i in range(0x17b, 0x101 + left.sp)
                         if bytearray.__getitem__(a, i) != bytearray.__getitem__(z, i)}
            pending.update(differing)
            costs[kind, result[1][0] - result[0][0]] += 1
            counter[kind] += 1; cases += 1
    bindings = {str(Path(module.__file__).resolve()): H(Path(module.__file__).read_bytes())
                for module in (Fixture, Gates, Routes, Fixture.Frozen, Fixture.J)}
    bindings[str(Path(__file__).resolve())] = H(Path(__file__).read_bytes())
    return dict(passed=True, fixture_only=True, source_CPU_only=True, Mesen=False, input_SHA256=H(raw),
        public_gates=len(rows), pairs=cases, cases=dict(counter), common_bytes=len(p['code']),
        common_code=p['code'].hex(), source=p['source'], fixture_origin=ORIGIN, stub_bytes=5,
        exact_full_header_read_order_and_C_mapper_IO=True, exact_AXYP_old_state_R0_R1_SMC_and_live_frame=True,
        no_original_caller_return_rewritten=True, minimum_fixture_SP=minimum,
        retired_history=sorted(pending), observed_history_not_claimed_overwritten=True,
        extra_cycles=[dict(case=kind, extra_cycles=delta, pairs=count) for (kind, delta), count in sorted(costs.items())],
        fixed_native_checker=native, source_SHA256=bindings, RAM_allocations=0, ROM_files=0,
        runtime_funding_qualified=False,
        unresolved=['Exact real gate/data/interior readers and physical packing',
                    'All real public caller stack depths, IRQ/NMI and future retired-history readers',
                    'Integration with internal-only cache aliases and measured net performance'])


if __name__ == '__main__':
    result = qualify(Fixture.ROM.read_bytes())
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
    print(json.dumps(dict(passed=True, SHA256=H(OUT.read_bytes()), pairs=result['pairs'],
                         bytes=result['common_bytes'], minimum_SP=result['minimum_fixture_SP'])), flush=True)
