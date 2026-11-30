"""Reproduce the naked-tail CPU checks in memory; create no fixtures or ROMs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch
import ast

import compose_shared_naked_tail_1130 as C
import profile_current_cpu_pages_1130 as P
import check_shared_header_pair_1130 as Shared
import check_shared_tail_overlay_ingress_1130 as Overlay

N, W, B, E = P.N, P.W, P.B, P.E


def source_ingress(parent):
    """Bind actual instruction bytes, reconstructed late owners and near edges."""
    bundle = W.Symbols.bundle()
    procedures, missing, near = {}, [], []
    for tag, pc, target in C.SITES:
        owners = []
        for name, symbol in bundle['syms'].items():
            if '::' in name or not all(k in symbol for k in ('seg', 'val', 'size')):
                continue
            segment = bundle['segs'][symbol['seg']]
            if 'ooffs' not in segment:
                continue
            start, size = int(symbol['val'], 0), int(symbol['size'], 0)
            at = int(segment['ooffs'], 0)+start-int(segment['start'], 0)
            if (((at-16)//8192) | 128) == tag and start <= pc < start+size:
                owners.append((size, name, start))
        if not owners:
            missing.append((tag, pc))
            continue
        _, name, start = min(owners)
        key = tag, start
        if key not in procedures:
            procedures[key] = dict(name=name, tag=tag, entry=start, tail=pc)
        else:
            procedures[key]['tail'] = max(procedures[key]['tail'], pc)
    assert set(missing) == {(0xDD, 0xAFFD), (0xD9, 0xBFE5), (0xC2, 0xB9A3),
                            (0xA1, 0xBEE6), (0xC1, 0xADD5),
                            (0xD1, 0xBC4B), (0xD7, 0xB0F3)}
    for (tag, start), row in procedures.items():
        page = parent[C.off(tag, 0xA000):C.off(tag, 0xA000)+8192]
        end = row['tail']+3
        row['source_bytes_SHA256'] = C.H(page[start & 8191:end & 8191])
        row['near_entry_JSR'] = []
        for i in range(8190):
            target = page[i+1] | page[i+2] << 8
            if page[i] == 0x20 and start <= target < end:
                edge = (tag, 0xA000+i, target)
                row['near_entry_JSR'].append(edge)
                near.append(edge)
    # These four opcode-looking triples are immutable imported music data.
    # The linked ROGUE_RELOC_PAGE_7 owns the whole BF00..C000 data page.
    aliases = {(0xC2, pc, 0xB320) for pc in (0xBF89, 0xBF97, 0xBFA5, 0xBFB3)}
    assert set(near) == aliases, near
    data = bytes.fromhex('c2b52222b302ffc2b52020b302ff')*4
    assert parent[C.off(0xC2, 0xBF80):C.off(0xC2, 0xBF80)+56] == data
    assert any(s['name'] == '"ROGUE_RELOC_PAGE_7"' and
               int(s['ooffs'], 0) == C.off(0xC2, 0xBF00) and int(s['size'], 0) == 256
               for s in bundle['segs'].values() if 'ooffs' in s)

    # Rebuild the 34-byte native shot port from the actual owning source text.
    import prince_private_first_1129 as Asm
    source_path = Path('tools/audit/prepare_bubble_bobble_native_proxy_1102_v5.py')
    tree = ast.parse(source_path.read_text())
    ports = next(node.value.value for node in ast.walk(tree)
                 if isinstance(node, ast.Assign) and
                 any(isinstance(target, ast.Name) and target.id == 'ports' for target in node.targets) and
                 isinstance(node.value, ast.Constant))
    body = ports.split('BbShotPort:', 1)[1].split('.segment "BB_BBOX_PORT"')[0]
    body = body.replace('FarcallJmpTarget_SMC+1', '$016c').replace('FarcallJmpTarget_SMC+2', '$016d')
    shot, _ = Asm.Pipe.Cold.Lift.assemble(body,
        dict(SelectedCharacter=0x6002, FarcallJmpTarget_SMC=0x16B, FarCallCommon=0x15A), 0xADB6)
    assert len(shot) == 34 and parent[C.off(0xC1, 0xADB6):C.off(0xC1, 0xADD8)] == shot

    # Rebuild the current 224-byte public router. The later checked-resolver
    # fit moved B799 to B797; all 36 public JMP entries retain B020+3*slot.
    import plan_battletoads_dense_carry_1115 as OldRouter
    import check_contra_force_fast_ingress_1122 as FastRouter
    tree = ast.parse(Path(FastRouter.__file__).read_text())
    source = next(node.args[1].value for node in ast.walk(tree)
                  if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and
                  node.func.id == 'assemble' and len(node.args) > 1 and
                  isinstance(node.args[0], ast.Name) and node.args[0].id == 'ROUTER')
    assert source.count('LDA #$99') == 1
    source = source.replace('LDA #$99', 'LDA #$97')
    old, _ = OldRouter.router(new=True)
    router = old[:FastRouter.ROUTER-FastRouter.START]+FastRouter.assemble(FastRouter.ROUTER, source)
    assert len(router) == 224 and parent[C.off(0xD7, 0xB020):C.off(0xD7, 0xB100)] == router
    assert router[0xB0E5-0xB020:0xB0F6-0xB020] == bytes.fromhex('8d620168a868aa688d6a019004284c5d01')

    # The Celeste/Mario host tail uses the source-declared far-only movement
    # entry. Its swimming/native alternatives are outside this changed tail.
    mario = bytes.fromhex('8d6a01a9938d6c01a9bd8d6d01a9814c5a01')
    assert parent[C.off(0xD1, 0xBC3C):C.off(0xD1, 0xBC4E)] == mario
    assert '  farcall MarioSourceMovement,jmp' in Path('src/celeste_mario_host.s').read_text()
    late_near = []
    for tag, start, end in ((0xC1, 0xADB6, 0xADD8), (0xD1, 0xBBF1, 0xBC4E),
                            (0xD7, 0xB020, 0xB0F6)):
        page = parent[C.off(tag, 0xA000):C.off(tag, 0xA000)+8192]
        late_near.extend((tag, 0xA000+i, int.from_bytes(page[i+1:i+3], 'little'))
                         for i in range(8190) if page[i] == 0x20 and
                         start <= int.from_bytes(page[i+1:i+3], 'little') < end)
    # Two further apparent JSRs are in the complete fifteen-page imported
    # ROGUE_AUDIO_PAGES_8 data range, beyond the B020..B100 native router.
    assert late_near == [(0xD7, 0xB966, 0xB091), (0xD7, 0xBEAC, 0xB0AD)]
    assert any(s['name'] == '"ROGUE_AUDIO_PAGES_8"' and
               int(s['ooffs'], 0) == C.off(0xD7, 0xB100) and int(s['size'], 0) == 0xF00
               for s in bundle['segs'].values() if 'ooffs' in s)
    overlay = Overlay.qualify_overlay_ingress(parent)
    image = C.compose(parent)
    assert parent[1048592:] == image[1048592:], 'All direct CHR assets remain exact'
    return dict(passed=True, retained_sites=len(C.SITES),
                linked_procedure_tails=41, linked_procedures=list(procedures.values()),
                executable_same_bank_near_JSR_into_entry_to_tail=0,
                music_data_opcode_aliases=[list(row) for row in sorted(aliases)]+[list(row) for row in late_near],
                C1_shot_port=dict(bytes=34, SHA256=C.H(shot), explicit_outer_farcall_contract=True),
                D1_source_movement=dict(entry='BBF1', tail='BC4B', source_farcall=True),
                D7_router=dict(bytes=224, SHA256=C.H(router), public_JMP_entries=36,
                               own_PAXY_restored_before_tail=True, existing_01FA_scope_reader_unchanged=True),
                late_overlay_proof=overlay, all_direct_CHR_bytes_exact=True,
                limits='Admitted source entry/mapping paths; no claim for corrupted indirect pointers or synthesized code.')


def remap(memory, raw):
    memory.bundle = dict(memory.bundle, raw=raw)
    for window, tag in enumerate(tuple(memory.rawtags)):
        if tag & 128:
            memory.raw_page(window, tag)


def state(memory):
    # OverlayMemory slices deliberately perform real bus reads. Snapshot the
    # backing native list instead, especially across PPU/controller I/O.
    peek = lambda start, stop: bytes(list.__getitem__(memory, slice(start, stop)))
    return (peek(0, 0x100), peek(0x140, 0x17B), peek(0x200, 0x8000), tuple(map(bytes, memory.ram)),
            tuple(memory.rawtags), tuple(memory.chr_latches),
            bytes(memory.vram), memory.ppuctrl, memory.ppu_reads,
            memory.ppu_addr, memory.toggle, memory.buffer, memory.upper,
            memory.lastset, tuple(memory.protection),
            getattr(memory, 'controller_pad', None), getattr(memory, 'serial_index', None))


def registers(cpu):
    return cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp


class Strict(N.NesMPU):
    """Reject any new helper reached without the exact live SFC return word."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.previous = None
        raw = self.memory.bundle['raw']
        at = C.off(C.Funding.ALIASES[0], C.ORIGIN)
        self.tail_enabled = raw[at:at+8] == C.WORKER

    def step(self):
        memory = self.memory
        if self.tail_enabled and self.pc in (C.ORIGIN, C.ORIGIN+3):
            ret = (memory[0x100+((self.sp+1) & 255)] |
                   memory[0x100+((self.sp+2) & 255)] << 8)
            assert ret == 0x16D, ('Non-naked tail', self.previous, self.pc, ret)
            assert memory.rawtags[3] in (247, 248, 253, 255)
        tag = memory.rawtags[(self.pc-0x8000)//8192] if self.pc >= 0x8000 else -1
        self.previous = tag, self.pc
        return super().step()


class Trace:
    def __init__(self, cuts=None):
        self.calls = 0
        self.previous = None
        self.end = None
        self.cuts = cuts

    def run(self, cpu, stop):
        memory = cpu.memory
        at = C.off(C.Funding.ALIASES[0], C.ORIGIN)
        enabled = memory.bundle['raw'][at:at+8] == C.WORKER
        for _ in range(2500000):
            if (cpu.pc, cpu.sp) == stop:
                self.end = registers(cpu)
                return
            if enabled and (cpu.pc == C.ORIGIN or (cpu.pc == C.ORIGIN+3 and
                                      self.previous != C.ORIGIN)):
                ret = (memory[0x100+((cpu.sp+1) & 255)] |
                       memory[0x100+((cpu.sp+2) & 255)] << 8)
                assert ret == 0x16D and memory.rawtags[3] in (247, 248, 253, 255)
                self.calls += 1
            if self.cuts is not None and cpu.pc in (
                    C.ORIGIN, C.ORIGIN+3, C.ORIGIN+4, C.ORIGIN+5,
                    0x161, 0x163, 0x166, 0x169, 0x16B, 0x16E, 0x16F,
                    0x172, 0x175, 0x178, 0x17A):
                key = cpu.pc, cpu.p & 4, memory.rawtags[3]
                if key not in self.cuts:
                    self.cuts[key] = Shared.clone(cpu), stop
            assert memory[cpu.pc], ('Tail CPU BRK', hex(cpu.pc), memory.rawtags)
            self.previous = cpu.pc
            cpu.step()
        raise AssertionError(('Tail Main bound', hex(cpu.pc)))


def cached_rosters(parent, image):
    original = P.Current.Cadence.Previous.roster
    old, new = original(parent), original(image)
    def lookup(raw):
        return old if raw is parent else new if raw is image else original(raw)
    return original, old, lookup


def cohort(parent, names=None, *, image=None, capture=False):
    """Actual cold/menu/Start plus idle/right Main and normal NMI for each name."""
    image = C.compose(parent) if image is None else image
    original, roster, lookup = cached_rosters(parent, image)
    rows, unavailable, cuts = [], [], {}
    with patch.object(P.Current.Cadence.Previous, 'roster', lookup):
        for name in roster if names is None else names:
            try:
                old = P.start(parent, name)
            except Exception as exc:
                unavailable.append(dict(name=name, error=str(exc)))
                print('BASE_START_UNAVAILABLE', name, str(exc), flush=True)
                continue
            with patch.object(N, 'NesMPU', Strict):
                new = P.start(image, name)
            assert state(old) == state(new), ('Actual cold endpoint', name)
            tests = []
            with patch.object(N, 'NesMPU', Strict):
                for pad in (0, 1):
                    a, z = Trace(), Trace(cuts if capture else None)
                    ca, na = B.main_step(old, pad, a)
                    cz, nz = B.main_step(new, pad, z)
                    assert state(old) == state(new), ('Main state', name, pad)
                    assert a.end == z.end, ('Main AXYP/SP', name, pad)
                    assert bytes(old[0x1FD:0x200]) == bytes(new[0x1FD:0x200])
                    assert old.ppu_log == new.ppu_log, ('Ordered PPU', name, pad)
                    assert ca-cz == 20*z.calls, ('Exact cost', name, ca, cz, z.calls)
                    assert na == nz, ('Normal NMI cost', name, na, nz)
                    tests.append(dict(pad=pad, saved_cycles=ca-cz, tail_calls=z.calls))
            rows.append(dict(name=name, rows=tests))
            print('CASE '+json.dumps(rows[-1], separators=(',', ':')), flush=True)
    return dict(passed=True, candidate_SHA256=C.H(image), classes=len(rows),
                rows=rows, base_start_unavailable=unavailable,
                actual_cold_and_normal_NMI=True,
                ZP_SMC_WRAM_maps_CHR_VRAM_AXYP_live_stack_ordered_PPU_exact=True), cuts


def finite(parent, base=None):
    """Exercise the transport algebra independently of any callee semantics."""
    image = C.compose(parent)
    base = P.start(parent, 'BASS') if base is None else base
    count = 0
    for entry in (0x15A, 0x15D):
        for bank in range(128, 256):
            for flags in (0x20, 0x61, 0xA4, 0xEF):
                for stack in (0xA0, 0xE0, 0xFC):
                    pair = []
                    for raw, start in ((parent, entry), (image, C.ORIGIN+(3 if entry == 0x15D else 0))):
                        memory = N.fork(base)
                        remap(memory, raw)
                        memory[0x5B10] = 0x60  # Isolated RTS callee, outside all game code.
                        memory[0x16A] = bank ^ 0x37
                        memory[0x16C], memory[0x16D], memory[0x162] = 0x10, 0x5B, bank
                        cpu = Strict(memory=memory, pc=start)
                        cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = bank, bank ^ 0x55, bank ^ 0xAA, flags, stack
                        cpu.stPushWord(0x5AFF)
                        cpu.stPush(memory[0x145])
                        cpu.stPushWord(0x16D)
                        for _ in range(200):
                            if (cpu.pc, cpu.sp) == (0x5B00, stack):
                                break
                            assert memory[cpu.pc]
                            cpu.step()
                        else:
                            raise AssertionError(('Finite tail bound', entry, bank, flags, stack))
                        pair.append(cpu)
                    old, new = pair
                    assert registers(old) == registers(new)
                    assert state(old.memory) == state(new.memory)
                    assert bytes(old.memory[0x101+stack:0x200]) == bytes(new.memory[0x101+stack:0x200])
                    assert old.processorCycles-new.processorCycles == 20
                    count += 1
    return dict(passed=True, pairs=count, entries=['015A', '015D'],
                requested_banks=128, flags=[0x20, 0x61, 0xA4, 0xEF],
                caller_SP=[0xA0, 0xE0, 0xFC], saved_cycles=20,
                original_A_X_Y_P_SP_SMC_live_stack_maps_RAM_exact=True)


def interrupts(parent, cuts):
    """Run unchanged real vectors at helper/SMC instruction boundaries."""
    counts, reconciled = Counter(), Counter()
    minimum = 255
    def view(cpu):
        memory = cpu.memory
        return ((cpu.a, cpu.x, cpu.y, cpu.p & 0xEF, cpu.sp, cpu.pc),
                bytes(memory[0x101+cpu.sp:0x200]),
                bytes(memory[0x15A:0x17B]), bytes(memory[3:11]),
                tuple(memory.rawtags), tuple(map(bytes, memory.ram)),
                memory[0x7DA1], memory[0x145])
    def finish(cpu, stop):
        nonlocal minimum
        for _ in range(2500000):
            if (cpu.pc, cpu.sp) == stop:
                return
            minimum = min(minimum, cpu.sp)
            assert cpu.memory[cpu.pc], ('Tail ISR BRK', hex(cpu.pc), cpu.memory.rawtags)
            cpu.step()
        raise AssertionError(('Tail ISR bound', hex(cpu.pc), cpu.sp))
    for sample, continuation in cuts.values():
        for alias in C.Funding.ALIASES:
            for kind in ('nmi', 'irq'):
                if kind == 'irq' and sample.p & 4:
                    continue
                cpu, ref = Shared.clone(sample), Shared.clone(sample, parent)
                for value in (cpu, ref):
                    value.memory.raw_page(3, alias | 128)
                    N.put(value.memory, NmiDisable=255)
                    for name in ('writes', 'ram_writes', 'ppu_log', 'blocked'):
                        getattr(value.memory, name).clear()
                before, stop = view(cpu), (cpu.pc, cpu.sp)
                getattr(cpu, kind)()
                getattr(ref, kind)()
                finish(cpu, stop)
                finish(ref, stop)
                assert view(cpu) == view(ref), ('Original vector pair', kind, hex(sample.pc), alias)
                assert state(cpu.memory) == state(ref.memory)
                assert cpu.memory.writes == ref.memory.writes
                assert cpu.memory.ram_writes == ref.memory.ram_writes
                assert cpu.memory.ppu_log == ref.memory.ppu_log
                expected, maps = list(before), list(before[4])
                actual = list(view(cpu)[4])
                if maps[3] != actual[3]:
                    assert maps[3] in (247, 248, 253) and actual[3] == 255
                    assert (0x5117, 255) in cpu.memory.writes
                    maps[3] = actual[3]
                    reconciled[kind, 'unchanged_E_normalization'] += 1
                if maps != actual:
                    assert sample.pc in (0x166, 0x175), ('Unexpected mapper reconciliation', hex(sample.pc), maps, actual)
                    assert bytes(sample.memory[sample.pc:sample.pc+3]) == bytes.fromhex('8d1551')
                    assert sample.a == sample.memory[0x145]
                    maps[1] = sample.memory[0x145]
                    reconciled[kind, 'pending_A_store'] += 1
                expected[4] = tuple(maps)
                assert view(cpu) == tuple(expected), ('Foreground ISR restore', kind, hex(sample.pc), alias,
                    [i for i, (a, b) in enumerate(zip(view(cpu), expected)) if a != b])
                # Continue the exact entered Main after the vector. Keep the
                # same alias and busy-NMI admission in the no-interrupt twin.
                uninterrupted = Shared.clone(sample)
                uninterrupted.memory.raw_page(3, actual[3])
                N.put(uninterrupted.memory, NmiDisable=255)
                # A pending mapper store is completed before either path can
                # use its target window; preserve the observed restoration.
                finish(cpu, continuation)
                finish(uninterrupted, continuation)
                assert view(cpu) == view(uninterrupted), ('Main continuation after ISR', kind, hex(sample.pc), alias)
                counts[kind] += 1
    return dict(passed=True, captured_cuts=len(cuts), vectors=dict(counts),
                fixed_aliases=list(C.Funding.ALIASES), minimum_SP=minimum,
                reconciliations={str(key):value for key,value in reconciled.items()},
                AXYP_SP_live_stack_all33SMC_R0_WRAM_final_AC_maps_exact=True,
                real_unchanged_IRQ_busy_NMI_and_complete_Main_continuations=True)


def bindings():
    paths = [Path(__file__), Path(C.__file__), Path(C.Funding.__file__),
             Path(C.Residency.__file__), Path(P.__file__), Path(Shared.__file__),
             Path(N.__file__), Path(W.__file__),
             Path('tools/audit/check_shared_dmc_funding_1130.py'),
             Path(Overlay.__file__),
             Path('tools/audit/prepare_bubble_bobble_native_proxy_1102_v5.py'),
             Path('tools/audit/plan_battletoads_dense_carry_1115.py'),
             Path('tools/audit/plan_contra_force_checked_resolver_fit_1116.py'),
             Path('tools/audit/check_contra_force_fast_ingress_1122.py'),
             Path('tools/audit/check_contra_force_fast_worker_1122.py'),
             Path('src/celeste_mario_host.s'),
             Path('src/mario_source.s'),
             Path('src/memory.s'), Path('src/mmc5.s'),
             Path('src/music_drivers/audio.s'),
             Path('build/shared-dmc-funding-1130/receipt.json'),
             Path('build/shared-tail-residency-1130/receipt.json')]
    root = Path(__file__).resolve().parents[2]
    result = {str(path.resolve().relative_to(root)).replace('\\', '/'):sha256(path.read_bytes()).hexdigest()
            for path in paths}
    return result


def qualify(parent, names=None):
    assert C.H(parent) == C.PARENT
    # Source-owned SHORTRAM occupies 0140..0159; 015A..017A is the live
    # copied SFC. Dead native stack 0100..013F is outside the snapshot.
    symbols = W.Symbols.bundle()
    reserved = dict(SwitchToMainIRQ=0x140, IrqPointerJmp=0x141,
                    safecall_a=0x144, CurrentBank=0x145, ReloadCHRBank=0x146,
                    CurrentCHRBank=0x147, EventMusicBuffer=0x153,
                    NoiseSoundBuffer=0x159)
    assert all(W.address(symbols, name) == address for name, address in reserved.items())
    image = C.compose(parent)
    assert C.inverse(image) == parent
    proof, cuts = cohort(parent, names, capture=True)
    ingress = source_ingress(parent)
    bound = bindings()
    bound.update({key.replace('\\', '/'):value
                  for key,value in ingress['late_overlay_proof']['source_SHA256'].items()})
    return dict(passed=True, parent_SHA256=C.H(parent), candidate_SHA256=C.H(image),
                source_CPU_only=True, Mesen=False, bindings=bound,
                component=C.describe(), finite=finite(parent, next(iter(cuts.values()))[0].memory), cohort=proof,
                native_snapshot=dict(bus_reads=False, ZP=[0, 0x100],
                    reserved_globals_and_SFC=[0x140, 0x17B],
                    reserved_symbols=reserved, dead_stack=[0x100, 0x140],
                    live_stack_checked_at_actual_SP=True, PPU_and_controller_properties_explicit=True),
                source_entry_closure=ingress,
                interrupts=interrupts(parent, cuts),
                ROM_copies=0, installed=False)


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--names', nargs='+')
    args = parser.parse_args()
    proof = qualify(args.parent.read_bytes(), args.names)
    args.output.mkdir(parents=True, exist_ok=True)
    target = args.output/'receipt.json'
    target.write_text(json.dumps(proof, indent=2)+'\n')
    print(json.dumps(dict(passed=True, parent_SHA256=proof['parent_SHA256'],
        candidate_SHA256=proof['candidate_SHA256'], receipt_SHA256=C.H(target.read_bytes()),
        finite=proof['finite']['pairs'], classes=proof['cohort']['classes'],
        interrupts=proof['interrupts']['vectors'], files_written=1)), flush=True)


if __name__ == '__main__':
    main()
