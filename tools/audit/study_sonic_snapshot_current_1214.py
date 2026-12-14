"""Read actual decoded current C1 packets; inspect snapshot-copy opportunities."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import compose_metal_warm_header_1214 as M

H = lambda b: sha256(b).hexdigest()
SAVE = bytes.fromhex('a200bd00c09d00c2e8e0b4d0f5')
RESTORE = bytes.fromhex('a200bd00c29d00c0e8e0b4d0f5')


def inspect(raw):
    import compose_shared_pair_header_1214 as P
    from py65.devices.mpu6502 import MPU
    W, N, Watch = M.source_classes(); bundle = W.Symbols.bundle()
    reports = []; sonic = None; gimmick = None
    for owner in range(36, 44):
        m = Watch(dict(bundle, raw=raw)); P.fields(m, owner)
        for bank in (2, 3): m.ram[bank][:] = b'\x9d' * 8192
        M.clear(m); m.header_watch = True
        c = M.invoke(m, 0xA87F if owner == 36 else 0xAE00, 65)
        assert c.p & 1 and not m.violations
        rows = []
        for bank in (2, 3):
            data = bytes(m.ram[bank]); hits = {}
            for key, pattern in (('save180', SAVE), ('restore180', RESTORE)):
                offsets = [i for i in range(len(data)) if data.startswith(pattern, i)]
                hits[key] = [0xA000 + i if bank == 3 else 0xC000 + i for i in offsets]
            loops = []
            for i in range(0x1FE0 - 11):
                if data[i] == 0xBD and data[i + 3] == 0x9D and data[i + 6:i + 8] == b'\xe8\xe0' and data[i + 9] == 0xD0:
                    loops.append(dict(PC=(0xA000 if bank == 3 else 0xC000) + i,
                                      bytes=data[i:i + 11].hex(), source=int.from_bytes(data[i + 1:i + 3], 'little'),
                                      destination=int.from_bytes(data[i + 4:i + 6], 'little'), count=data[i + 8]))
            rows.append(dict(bank=bank, SHA256=H(data), patterns=hits, indexed_copy_loops=loops))
        reports.append(dict(owner=owner, cold_cycles=c.processorCycles, buffered_reads=m.ppu_reads, rows=rows))
        if owner == 43: sonic = m
        if owner == 40: gimmick = m
    assert sonic is not None
    data = bytes(sonic.ram[3]); save = data.find(SAVE); restore = data.find(RESTORE)
    if save < 0 or restore < 0:
        current = dict(restore_PC=0xA000 + restore if restore >= 0 else None)
        if restore >= 0:
            from py65.disassembler import Disassembler
            memory = bytearray(65536); memory[0xA000:0xC000] = data
            dis = Disassembler(MPU(memory=memory)); pc = 0xA000 + restore - 96; rows = []
            while pc < 0xA000 + restore + 45:
                size, text = dis.instruction_at(pc)
                rows.append(dict(PC=pc, code=bytes(memory[pc:pc + size]).hex(), assembly=text)); pc += size
            current['near_restore'] = rows
        fast = bytes.fromhex('a22cbd00c09d00c2bd2dc09d2dc2bd5ac09d5ac2bd87c09d87c2ca10e5384cd1bc')
        assert bytes(sonic.ram[2][0x1A10:0x1A10 + len(fast)]) == fast, bytes(sonic.ram[2][0x1A10:0x1A10 + 64]).hex()
        assert data[0x1CC4:0x1CC7] == bytes.fromhex('4c10da')
        save_pc, restore_pc = 0xBCC4, 0xBCE3
        caller = bytes.fromhex('08488a48984820c4bc68a868aa6828')
        hits = [i for i in range(len(data)) if data.startswith(caller, i)]
        assert len(hits) == 1, hits
        start = 0xA000 + hits[0] + len(caller)
        sizes = dict(imp=1, acc=1, imm=2, zpg=2, zpx=2, zpy=2,
                     inx=2, iny=2, rel=2, abs=3, abx=3, aby=3, ind=3)
        todo, graph, external, indirect, writers, affected = [start], {}, set(), set(), [], set()
        while todo:
            pc = todo.pop()
            if pc in graph or pc in (save_pc, restore_pc): continue
            if 0xA000 <= pc < 0xBFE0: code, at = data, pc - 0xA000
            elif 0xC000 <= pc < 0xDFE0: code, at = bytes(sonic.ram[2]), pc - 0xC000
            else: external.add(pc); continue
            name, mode = MPU.disassemble[code[at]]
            if name in ('BRK', '???'): external.add(pc); continue
            size = sizes[mode]; value = int.from_bytes(code[at + 1:at + size], 'little')
            graph[pc] = dict(op=name, mode=mode, value=value)
            if name in ('STA', 'STX', 'STY', 'INC', 'DEC', 'ASL', 'LSR', 'ROL', 'ROR') and mode not in ('imp', 'acc'):
                if mode in ('inx', 'iny'): indirect.add((pc, name, mode, value))
                elif mode in ('abs', 'abx', 'aby'):
                    targets = set(range(value, value + (256 if mode != 'abs' else 1))) & set(range(0xC000, 0xC0B4))
                    if targets:
                        affected.update(targets); writers.append((pc, name, mode, value, len(targets)))
            if mode == 'rel': todo.extend((pc + size, pc + size + (value if value < 128 else value - 256)))
            elif name in ('JSR', 'JMP'):
                if mode == 'ind': indirect.add((pc, name, mode, value))
                else: todo.append(value)
                if name == 'JSR': todo.append(pc + size)
            elif name not in ('RTS', 'RTI'): todo.append(pc + size)
        current.update(optimized_snapshot=dict(CPU=0xDA10, physical_WRAM=2, bytes=fast.hex(),
                                              lanes=4, bytes_copied=180, snapshot_scope='Already installed full copy; no unroll proposal.'),
                       actual_ordinary_body_PC=start, conservative_CFG_heads=len(graph),
                       external_targets=sorted(external), unresolved_indirect=sorted(indirect),
                       conservative_source_state_writers=writers,
                       direct_or_indexed_affected_source_bytes=sorted(affected),
                       sparse_snapshot_proven=False)
        assert gimmick is not None
        templates = {}
        native = raw[8208:8241]
        for pc in (0xC468, 0xC492):
            blob = bytes(gimmick.ram[2][pc - 0xC000:pc - 0xC000 + 33])
            templates[hex(pc)] = dict(bytes=blob.hex(), different_from_native=[i for i, (a, b) in enumerate(zip(native, blob)) if a != b])
        return dict(passed=True, packets=reports, current_snapshot_pattern_present=False, Sonic=current,
                    Gimmick=dict(native_SFC=native.hex(), templates=templates,
                                 first_copy_context=bytes(gimmick.ram[3][0x1960:0x19C0]).hex(),
                                 second_copy_context=bytes(gimmick.ram[3][0x1C08:0x1C64]).hex()))
    save_pc, restore_pc = 0xA000 + save, 0xA000 + restore
    begin = bytes.fromhex('08488a48984820') + save_pc.to_bytes(2, 'little') + bytes.fromhex('68a868aa6828')
    starts = [i for i in range(len(data)) if data.startswith(begin, i)]
    assert len(starts) == 1, ('Current exact ordinary frame save caller', starts)
    start = 0xA000 + starts[0] + len(begin)
    sizes = dict(imp=1, acc=1, imm=2, zpg=2, zpx=2, zpy=2,
                 inx=2, iny=2, rel=2, abs=3, abx=3, aby=3, ind=3)
    todo, graph, external, indirect, writers = [start], {}, set(), set(), []
    while todo:
        pc = todo.pop()
        if pc in graph: continue
        if pc in (save_pc, restore_pc): continue
        if not 0xA000 <= pc < 0xBFE0:
            external.add(pc); continue
        at = pc - 0xA000; name, mode = MPU.disassemble[data[at]]
        if name in ('BRK', '???'):
            external.add(pc); continue
        size = sizes[mode]; value = int.from_bytes(data[at + 1:at + size], 'little')
        graph[pc] = dict(op=name, mode=mode, value=value)
        if name in ('STA', 'STX', 'STY', 'INC', 'DEC', 'ASL', 'LSR', 'ROL', 'ROR') and mode not in ('imp', 'acc'):
            if mode in ('inx', 'iny'): indirect.add((pc, name, mode, value))
            elif mode in ('abs', 'abx', 'aby') and value < 0xC0B4 and value + (255 if mode != 'abs' else 0) >= 0xC000:
                writers.append((pc, name, mode, value))
        if mode == 'rel': todo.extend((pc + size, pc + size + (value if value < 128 else value - 256)))
        elif name in ('JSR', 'JMP'):
            if mode == 'ind': indirect.add((pc, name, mode, value))
            else: todo.append(value)
            if name == 'JSR': todo.append(pc + size)
        elif name not in ('RTS', 'RTI'): todo.append(pc + size)
    tail = data[:0x1FE0].rstrip(b'\xff')
    return dict(passed=True, packets=reports, current_snapshot_pattern_present=True,
                Sonic=dict(save_PC=save_pc, restore_PC=restore_pc, ordinary_body_PC=start,
                           save_first64=data[save:save + 64].hex(), restore_first64=data[restore:restore + 64].hex(),
                           trailing_FF_before_header=0x1FE0 - len(tail),
                           ordinary_CFG_heads=len(graph), external_targets=sorted(external),
                           unresolved_indirect=sorted(indirect), conservative_source_state_writers=writers,
                           sparse_snapshot_proven=False,
                           scope='Actual CoCold decoded code and exact SaveFrame caller; conservative direct CFG inspection only. External/indirect writer closure is mandatory before omitting snapshot bytes.'))


def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args(); raw = M.ROM.read_bytes()
    report = dict(image_SHA256=H(raw), source_SHA256=H(Path(__file__).read_bytes()), **inspect(raw))
    path = args.output / 'receipt.json'; aggregate = json.loads(path.read_bytes())
    aggregate['sonic_snapshot_study_1214'] = report
    path.write_text(json.dumps(aggregate, indent=2) + '\n')
    print(json.dumps(dict(passed=True, image_SHA256=H(raw), snapshot=report['current_snapshot_pattern_present'], Sonic=report.get('Sonic'))))


if __name__ == '__main__': main()
