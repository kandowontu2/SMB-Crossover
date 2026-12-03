"""UNQUALIFIED memory-only inventory-table funder using a private live frame.

This preserves the exact primitive tested in bounded job12805. It neither
allocates the potential parser lease nor writes a ROM/receipt. The original
93-byte InvIndex-dependent experiment remains unchanged in its own module.
"""
from contextlib import contextmanager
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import check_shared_inv_ammo_funding_1203 as Previous

PARENT = Previous.PARENT
ORIGINAL_SOURCE_SHA256 = 'dee8e4a2a419dee2a04cc6b10e7fdc4d77c32a48519159a5c1282f9fa687507d'
FINITE_CANDIDATE = 'a3d5b8acfe1c1190fbd553b3316c4001de6a4af390ce89479a0ee73a6eb8501f'
H = lambda data: sha256(data).hexdigest()
SOURCE = '''
Lookup:
 bcs CarrySet
 jsr Decode
 clc
 rts
CarrySet:
 jsr Decode
 sec
 rts
Decode:
 cpx #192
 bcs HighIndex
 txa
 pha
 tya
 pha
 txa
 tay
 lsr a
 lsr a
 lsr a
 lsr a
 tax
 tya
 and #15
 cmp Minimum,x
 bcc NoAmmo
 cmp Limit,x
 bcs NoAmmo
 cpx #5
 beq Pooled
 cpx #10
 beq Pooled
 tya
 bne Done
Pooled:
 tya
 and #240
 bne Done
NoAmmo:
 lda #255
Done:
 tsx
 sta $0102,x
 tya
 tax
 pla
 tay
 pla
 rts
HighIndex:
 lda $ae4e,x
 rts
'''


@contextmanager
def context():
    assert H(Path(Previous.__file__).read_bytes()) == ORIGINAL_SOURCE_SHA256
    with patch.object(Previous, 'SOURCE', SOURCE):
        yield


def program():
    with context():
        code, labels = Previous.program()
    assert len(code) == 96 and labels['RetiredTableTail'] == 0xAEAE
    # No new dependence on the persistent InvIndex or any mutable SRAM.
    assert not any(code[i:i+3] == bytes((op, 0x90, 0x7D))
                   for i in range(len(code)-2) for op in (0xAD, 0xAE, 0xAC))
    return code, labels


def prototype(raw):
    with context():
        image, proof = Previous.prototype(raw)
    assert H(image) == FINITE_CANDIDATE
    assert proof['getter_bytes'] == 96
    assert proof['potential_tail'] == [0xAEAE, 0xAF0E]
    proof.update(variant='pure_live_stack_no_InvIndex_dependency',
                 input_index_published_field_not_read=True,
                 extra_live_frame_bytes=2, additional_dead_history_unqualified=True)
    return image, proof


def finite(raw):
    with context():
        result = Previous.finite(raw)
    assert result['candidate_SHA256'] == FINITE_CANDIDATE
    result.update(variant='pure_live_stack_no_InvIndex_dependency',
                  original_source_SHA256=ORIGINAL_SOURCE_SHA256,
                  source_SHA256=H(Path(__file__).read_bytes()),
                  input_index_published_field_not_read=True)
    return result


def callbacks(raw, names=('BASS', 'SAMUS ARAN', 'LINK', 'RYU HAYABUSA', 'SOPHIA III')):
    """Source InventoryGrant/Spend/HUD over real cold worlds, then NMI/Main.

    The grant is an explicit source-API fixture, not an earned natural pickup.
    No game field, pending VRAM command, inventory flag or ammunition is forced.
    """
    T = Previous.T
    J = T.J
    image, info = prototype(raw)
    rows = []

    class TraceCPU(T.AuditCPU):
        def step(self):
            p = T.point(self)
            self.memory.inv_running_pc = p
            if p[0] == Previous.TAG and p[1] in Previous.READERS:
                if not hasattr(self.memory, 'inv_getter_calls'):
                    self.memory.inv_getter_calls = Counter()
                self.memory.inv_getter_calls[f'{p[1]:04X}'] += 1
            return super().step()

    def equal(models, label, ends):
        J.equal(*models, label, registers=ends)
        assert T.peek(models[0], 0x100, 0x17B) == T.peek(models[1], 0x100, 0x17B), (label, 'native0100..013F/transport')

    def invoke(models, name, label, **kw):
        ends = []; costs = []
        for m in models:
            J.clear(m)
            result = T.N.invoke(m, name, **kw)
            ends.append(tuple(result[k] for k in ('A', 'X', 'Y', 'P')) + (224, 0x5B00))
            costs.append(result['CPU'])
        equal(models, label, ends)
        return costs

    with T.context(), patch.object(T.N, 'NesMPU', TraceCPU):
        for name in names:
            models = [T.Q.P.start(code, name) for code in (raw, image)]
            for m in models:
                m.inv_getter_calls = Counter()
            calls = []
            for action, kw in (('InventoryGrant', dict(a=2)),
                               ('InventorySpend', dict(a=2, y=1))):
                costs = invoke(models, action, (name, action), **kw)
                calls.append(dict(action=action, cycles=costs))
            # Drain the actual pending VRAM through the existing normal NMI.
            for m in models:
                J.clear(m)
                T.normal_nmi(m)
            equal(models, (name, 'real normal NMI'), [m.empty_nmi['end'] for m in models])
            costs = invoke(models, 'InventoryHud', (name, 'InventoryHud'))
            calls.append(dict(action='InventoryHud', cycles=costs))
            tracked = {i for i in range(0x17B, 0x1E1)
                       if list.__getitem__(models[0], i) != list.__getitem__(models[1], i)}
            kind = type(models[0]); get = kind.__getitem__; put = kind.__setitem__
            for m in models:
                m.inv_dead_written = set(); m.inv_dead_events = []

            def physical(m, key):
                if any(m is q for q in models) and isinstance(key, int) and 0 <= key < 0x2000:
                    key &= 0x7FF
                    if key in tracked:
                        return key
                return None

            def read(m, key):
                address = physical(m, key)
                if address is not None:
                    assert address in m.inv_dead_written, (name, 'dead history read before overwrite', hex(key), hex(address), getattr(m, 'inv_running_pc', None))
                    m.inv_dead_events.append(('read', address))
                return get(m, key)

            def write(m, key, value):
                address = physical(m, key)
                if address is not None:
                    m.inv_dead_written.add(address)
                    m.inv_dead_events.append(('write', address))
                return put(m, key, value)

            with patch.object(kind, '__getitem__', read), patch.object(kind, '__setitem__', write):
                for m in models:
                    J.clear(m)
                    T.normal_nmi(m)
                equal(models, (name, 'next normal NMI'), [m.empty_nmi['end'] for m in models])
                for m in models:
                    J.clear(m)
                    T.B.main_step(m, 0, T.Trace())
                equal(models, (name, 'next complete Main'), [m.joint_last_Main for m in models])
            assert models[0].inv_getter_calls == models[1].inv_getter_calls
            overwritten = set.intersection(*(m.inv_dead_written for m in models))
            row = dict(name=name, raw=T.N.get(models[0], 'SelectedCharacter'),
                       calls=calls, getter_calls=dict(models[0].inv_getter_calls),
                       dead_stack=[f'{i:04X}' for i in sorted(tracked)],
                       overwritten_before_read=[f'{i:04X}' for i in sorted(overwritten)],
                       remaining_unread_dead=[f'{i:04X}' for i in sorted(tracked-overwritten)])
            rows.append(row)
            print('INV_STACK_CALLBACK ' + __import__('json').dumps(row, separators=(',', ':')), flush=True)
    return dict(passed=True, stage='source_callbacks_then_normal_NMI_Main', **info,
                rows=rows, source_CPU_only=True, Mesen=False, output_files=0,
                real_cold_menu_Start=True, explicit_source_API_grant_not_natural_pickup=True,
                native0100_013F_transport_live_stack_all_WRAM_ordered_IO_exact=True,
                mirror_normalized_dead_history_read_before_overwrite=0,
                masks=0, remaining_ownership_and_ISR_obligations=True)


def interrupts(raw, name='BASS'):
    """Actual constructor HUD and post-Main source Spend IRQ/NMI cuts.

    The public source Spend fixture constructs only its normal canonical SFC
    frame. NmiDisable and Main markers are never changed to create a domain.
    """
    import check_shared_header_pair_1130 as Shared
    T = Previous.T; J = T.J
    image, info = prototype(raw)
    seeds = {}; phase = ['constructor']

    class CaptureCPU(T.AuditCPU):
        def step(self):
            self.memory.inv_running_pc = T.point(self)
            if T.point(self)[0] == Previous.TAG and self.pc in Previous.READERS:
                key = phase[0], self.pc
                if key not in seeds:
                    seeds[key] = Shared.clone(self)
            return super().step()

    def run(c, stop, bound=2500000):
        for _ in range(bound):
            if (c.pc, c.sp) == stop:
                return
            c.memory.inv_running_pc = T.point(c)
            c.step()
        raise AssertionError(('Inventory ISR continuation bound', T.point(c), c.sp, stop))

    def equal(a, z, label):
        J.equal(a.memory, z.memory, label, registers=(T.regs(a), T.regs(z)))
        assert T.peek(a.memory, 0x100, 0x17B) == T.peek(z.memory, 0x100, 0x17B), (label, 'native0100..013F/transport')

    rows = []
    with T.context(), patch.object(T.N, 'NesMPU', CaptureCPU):
        warm = T.Q.P.start(raw, name)
        assert warm[0x139] == 0, (name, 'Real normal-ready published world')
        phase[0] = 'source_grant'
        T.N.invoke(warm, 'InventoryGrant', a=2)
        phase[0] = 'source_spend'
        T.N.invoke(warm, 'InventorySpend', a=2, y=1)
        wanted = [(key, seed) for key, seed in seeds.items()
                  if key[0] == 'constructor' and key[1] == 0xA855
                  or key[0] == 'source_spend' and key[1] == 0xA2DD]
        assert {key[0] for key, seed in wanted} == {'constructor', 'source_spend'}, (name, list(seeds))
        phase[0] = 'qualification'
        for key, seed in wanted:
            expected_disable = 255 if key[0] == 'constructor' else 0
            assert seed.memory[0x139] == expected_disable, (key, seed.memory[0x139])
            baseline = Shared.clone(seed, raw)
            trial = Shared.clone(seed, image)
            cuts = []
            getter_stop = seed.pc+3, seed.sp
            for _ in range(200):
                if (trial.pc, trial.sp) == getter_stop:
                    break
                cuts.append(Shared.clone(trial))
                trial.step()
            else:
                raise AssertionError('Getter instruction-cut bound')
            vectors = Counter(); tracked_all = set(); pending_all = set()
            for cut in cuts:
                for kind in ('irq', 'nmi'):
                    if kind == 'irq' and cut.p&4:
                        vectors['masked_irq'] += 1
                        continue
                    pair = [Shared.clone(baseline, raw), Shared.clone(cut, image)]
                    for c in pair:
                        J.clear(c.memory)
                        before = T.regs(c); resume = c.pc, c.sp
                        live = T.peek(c.memory, 0x101+c.sp, 0x200)
                        smc = T.peek(c.memory, 0x140, 0x17B)
                        getattr(c, kind)(); run(c, resume, 1000000)
                        arch = lambda r: r[:3] + (r[3]&0xEF,) + r[4:]
                        assert arch(before) == arch(T.regs(c)), (key, kind, 'ISR foreground ABI', before, T.regs(c))
                        assert live == T.peek(c.memory, 0x101+c.sp, 0x200), (key, kind, 'ISR live frame')
                        assert smc == T.peek(c.memory, 0x140, 0x17B), (key, kind, 'ISR SMC')
                    # Both ISR invocations must have identical actual effects,
                    # including retained mapper order and physical WRAM.
                    assert pair[0].memory.joint_reads == pair[1].memory.joint_reads
                    assert pair[0].memory.joint_io_writes == pair[1].memory.joint_io_writes
                    if key[0] == 'constructor':
                        idle = T.W.address(seed.memory.bundle, 'IdleLoop')
                        stop = idle+12, 252
                    else:
                        stop = 0x5B00, 224
                    for c in pair:
                        run(c, stop)
                    equal(*pair, (name, key, hex(cut.pc), kind, 'complete caller'))
                    sp = pair[0].sp
                    tracked = {i for i in range(0x17B, 0x101+sp)
                               if list.__getitem__(pair[0].memory, i) != list.__getitem__(pair[1].memory, i)}
                    models = [c.memory for c in pair]
                    typ = type(models[0]); get = typ.__getitem__; put = typ.__setitem__
                    written = [set(), set()]
                    def locate(m, address):
                        side = next((i for i, q in enumerate(models) if m is q), None)
                        if side is not None and isinstance(address, int) and 0 <= address < 0x2000 and address&0x7FF in tracked:
                            return side, address&0x7FF
                        return None
                    def read(m, address):
                        found = locate(m, address)
                        if found is not None:
                            side, at = found
                            assert at in written[side], (key, kind, hex(cut.pc), 'dead history read before overwrite', hex(address), getattr(m, 'inv_running_pc', None))
                        return get(m, address)
                    def write(m, address, value):
                        found = locate(m, address)
                        if found is not None:
                            side, at = found; written[side].add(at)
                        return put(m, address, value)
                    with patch.object(typ, '__getitem__', read), patch.object(typ, '__setitem__', write):
                        for m in models:
                            J.clear(m)
                            T.B.main_step(m, 0, T.Trace())
                        J.equal(*models, (name, key, hex(cut.pc), kind, 'next normal NMI/Main'))
                        assert T.peek(models[0], 0x100, 0x17B) == T.peek(models[1], 0x100, 0x17B)
                    tracked_all.update(tracked)
                    pending_all.update(tracked-set.intersection(*written))
                    vectors[kind] += 1
            row = dict(name=name, phase=key[0], reader=f'{key[1]:04X}',
                       NmiDisable_at_real_entry=expected_disable,
                       cuts=len(cuts), vectors=dict(vectors),
                       dead_stack=[f'{i:04X}' for i in sorted(tracked_all)],
                       remaining_unread_dead=[f'{i:04X}' for i in sorted(pending_all)])
            rows.append(row)
            print('INV_STACK_ISR ' + __import__('json').dumps(row, separators=(',', ':')), flush=True)
    return dict(passed=True, stage='actual_getter_IRQ_NMI_continuations', **info,
                rows=rows, source_CPU_only=True, Mesen=False, output_files=0,
                source_primitive_B_flag_architectural_normalization_only=True,
                native0100_013F_transport_live_stack_all_WRAM_ordered_IO_exact=True,
                mirror_normalized_dead_history_read_before_overwrite=0, masks=0,
                no_NmiDisable_or_Main_marker_mutation=True)
