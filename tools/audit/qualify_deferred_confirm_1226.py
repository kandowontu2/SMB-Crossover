"""Static actual admission closure for the scoped confirm constant elision.

Interrupt and complete confirmation tests remain separately required. This
does not substitute an admission helper, music loader or ready-state result.
"""
from hashlib import sha256
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler


def admission_closure(raw):
    bank = 76
    memory = bytearray(65536)
    memory[0xa000:0xc000] = raw[16 + bank * 8192:16 + (bank + 1) * 8192]
    dis = Disassembler(MPU(memory=memory))
    pending, seen, calls, stores = [0xbff3], set(), set(), []
    branch = {0x10, 0x30, 0x50, 0x70, 0x90, 0xb0, 0xd0, 0xf0}
    writes = {0x8d, 0x8e, 0x8c, 0x9d, 0x99, 0x0e, 0x1e, 0x2e,
              0x3e, 0x4e, 0x5e, 0x6e, 0x7e, 0xce, 0xde, 0xee, 0xfe}
    while pending:
        pc = pending.pop()
        if pc in seen:
            continue
        assert 0xa000 <= pc < 0xc000, ('Admission left its actual bank', hex(pc))
        seen.add(pc)
        op = memory[pc]
        length, name = dis.instruction_at(pc)
        assert op not in (0, 0x6c) and '???' not in name, (hex(pc), name)
        after = pc + length
        if op in writes:
            at = memory[pc + 1] | memory[pc + 2] << 8
            stores.append((pc, op, at))
            assert at != 0x016d, ('Admission changed shared high operand', hex(pc))
        if op in (0x60, 0x40):
            continue
        if op in (0x20, 0x4c):
            target = memory[pc + 1] | memory[pc + 2] << 8
            assert target != 0x015a, ('Nested foreground FarCall', hex(pc))
            pending.append(target)
            if op == 0x20:
                calls.add((pc, target))
                pending.append(after)
        elif op in branch:
            delta = memory[pc + 1]
            pending.extend((after, after + (delta if delta < 128 else delta - 256)))
        else:
            pending.append(after)
    assert not stores, ('Unexpected admission writes need explicit effective-address proof', stores)
    assert calls == {(0xbff3, 0xb979)}
    digest = sha256(b''.join(pc.to_bytes(2, 'little') + bytes(memory[pc:pc + dis.instruction_at(pc)[0]]) for pc in sorted(seen))).hexdigest()
    return dict(passed=True, source_only=True, physical_bank=bank, entry=0xbff3,
        reachable_instruction_heads=len(seen), direct_calls=sorted(calls), writes=stores,
        reachable_code_SHA256=digest, shared_target_high_stays_BF_without_interrupt=True,
        scope='Actual complete direct control-flow closure, both branch outcomes. Root native/IRQ/NMI tests must additionally prove interrupt retention and actual shared transport.')
