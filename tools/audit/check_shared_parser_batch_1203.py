"""UNQUALIFIED strong distant-parser batch; source-only funding study.

No ROM/output writer or installable composer. The worker fits the separately
unqualified 96-byte inventory-table lease. A native gateway/emitter still needs
funding and ingress proof. Counterfactual entry executes the genuine first
distant branch, then stages exactly the proposed 3+15-byte gateway/emitter ABI;
it is a cost/state experiment, not evidence that those native bytes are free.
"""
from hashlib import sha256
from pathlib import Path
from collections import Counter
from unittest.mock import patch

import check_shared_inv_ammo_stack_funding_1203 as Funding
import check_shared_header_pair_1130 as Shared

T = Funding.Previous.T
H = lambda data: sha256(data).hexdigest()
ORIGIN, END = 0xAEAE, 0xAF0E
REJECTED_X0_SOURCE = '''
 cpx #0
 bne Fail
 lda ${LoopCommand:04x}
 ora ${EnemyFrenzyBuffer:04x}
 bne Fail
 lda ${Vine_FlagOffset:04x}
 cmp #1
 beq Fail
 ldx #4
Guard:
 lda ${Enemy_Flag:04x},x
 ora ${FloateyNum_Control_minus1:04x},x
 bne GuardFail
 dex
 bne Guard
Replay:
 inx
 stx ${ObjectOffset:04x}
 lda ${R7:04x}
 sta ${R7:04x}
 lda ${R6:04x}
 sta ${R6:04x}
 lda ${Enemy_PageLoc:04x}
 sta ${Enemy_PageLoc:04x},x
 lda ${Enemy_X_Position:04x}
 sta ${Enemy_X_Position:04x},x
 cpx #4
 bne Replay
 beq RestoreTransport
GuardFail:
 ldx #0
Fail:
 clc
RestoreTransport:
 lda #$82
 sta $0162
 lda #$e6
 sta $016c
 lda #$a5
 sta $016d
 bcs Success
 lda #{ReturnHi}
 pha
 lda #{ReturnLo}
 pha
 lda #$82
 jmp $0172
Success:
 lda ${Vine_FlagOffset:04x}
 cmp #1
 rts
'''
REJECTED_X0 = dict(worker_SHA256='7acbce18e35860fb60ca51e0e45e8bc1d028d0c8c468d47e2f48b5e6e06bb45e',
    joint_SHA256='258c525450835d3b5477bbf51b464366445ed4bcf27049d809a0989ca3a80b3a',
    empty_Main_saved=790, natural_single_Goomba_Main_saved=-432,
    source_equal_natural_updates=157, acceptance='Rejected occupied cost; not an accepted optimization.')
SOURCE = '''
 cpx #4
 bcs Fail
 lda ${LoopCommand:04x}
 ora ${EnemyFrenzyBuffer:04x}
 bne Fail
 lda ${Vine_FlagOffset:04x}
 cmp #1
 beq Fail
 lda ${Enemy_X_Position:04x},x
 tay
Next:
 lda ${FloateyNum_Control:04x},x
 bne Complete
 inx
 lda ${Enemy_Flag:04x},x
 bne Active
Replay:
 stx ${ObjectOffset:04x}
 lda ${EnemyObjectPageLoc:04x}
 sta ${Enemy_PageLoc:04x},x
 tya
 sta ${Enemy_X_Position:04x},x
 cpx #4
 bcc Next
 bcs Complete
Active:
 dex
Complete:
 sec
 bcs RestoreTransport
Fail:
 clc
RestoreTransport:
 lda #$82
 sta $0162
 lda #$e6
 sta $016c
 lda #$a5
 sta $016d
 bcs Success
 lda #{ReturnHi}
 pha
 lda #{ReturnLo}
 pha
 lda #$82
 jmp $0172
Success:
 ldy ${EnemyDataOffset:04x}
 lda ${Vine_FlagOffset:04x}
 cmp #1
 rts
'''


def worker(bundle=None):
    bundle = T.W.Symbols.bundle() if bundle is None else bundle
    names = ('Enemy_Flag', 'FloateyNum_Control', 'LoopCommand',
             'EnemyFrenzyBuffer', 'Vine_FlagOffset', 'R6', 'R7',
             'Enemy_PageLoc', 'Enemy_X_Position', 'ObjectOffset',
             'CheckFrenzyBuffer', 'ProcLoopCommand', 'CheckRightExtBounds',
             'EnemyDataOffset', 'EnemyObjectPageLoc')
    fields = {name: T.W.address(bundle, name) for name in names}
    assert fields['ProcLoopCommand'] == 0xA5E6
    assert fields['CheckFrenzyBuffer'] == 0xA73F
    source = SOURCE.format(**fields,
        FloateyNum_Control_minus1=fields['FloateyNum_Control']-1,
        ReturnHi=(fields['CheckFrenzyBuffer']-1)>>8,
        ReturnLo=(fields['CheckFrenzyBuffer']-1)&255)
    code, labels = T.C.assemble(source, ORIGIN)
    assert ORIGIN+len(code) <= END
    return code, labels, fields


def unit_image(raw):
    image, proof = Funding.prototype(raw)
    code, labels, fields = worker()
    # Enter the existing SFC return epilogue at its STA CurrentBank head.
    # Both shadow and hardware stores execute in native RAM, so an interrupt
    # cannot return into an unmapped A-window instruction after either store.
    bundle = T.W.Symbols.bundle()
    smc = T.W.location(bundle, 'FarCallCommon')
    assert raw[smc+0x18:smc+0x21] == bytes.fromhex('8d45018d1551a94260')
    image = bytearray(image)
    at = Funding.Previous.off(ORIGIN)
    image[at:at+len(code)] = code
    return bytes(image), dict(proof, worker_bytes=len(code), worker_SHA256=H(code),
                             combined_unit_SHA256=H(image),
                             remaining_table_lease_bytes=END-ORIGIN-len(code),
                             native_emitter_and_gateway_not_funded=True)


def joint_prototype(raw):
    """Mount the BB delta on Root's exact current unqualified native recipe."""
    import compose_shared_wwf_oam_tag_current_1203 as WWF
    import compose_shared_parser_native_funding_1203 as Native
    raw = bytes(raw)
    assert H(raw) == Native.PARENT == WWF.CANDIDATE
    base = WWF.inverse(raw, expected_parent=Funding.PARENT)
    bb, proof = unit_image(base)
    image, native = Native.prototype(raw, parser=True)
    image = bytearray(image)
    rows = []
    for pc, size in ((0xAE4E, 189), (0xA2DD, 3), (0xA855, 3)):
        at = Funding.Previous.off(pc)
        old, new = base[at:at+size], bb[at:at+size]
        assert raw[at:at+size] == image[at:at+size] == old
        image[at:at+size] = new
        rows.append((at, old, new))
    image = bytes(image)
    assert image[1048592:] == raw[1048592:]
    assert all(a+len(old) <= b or b+len(other) <= a
               for a, old, new in rows for b, other, z in Native.extents(raw, parser=True))
    return image, dict(proof, parent_SHA256=H(raw), candidate_SHA256=H(image),
                       strict_recovered_a400_SHA256=H(base), native_funder=native,
                       native_source_SHA256=H(Path(Native.__file__).read_bytes()),
                       native_emitter_and_gateway_present=True,
                       qualified=False, source_only_no_native_claim=True)


class Capture:
    def __init__(self, branch):
        self.branch = branch
        self.seed = None
    def run(self, c, stop):
        for _ in range(2500000):
            if (c.pc, c.sp) == stop:
                c.memory.joint_last_Main = T.regs(c)
                if self.seed is not None:
                    self.seed.memory.batch_main_stop = stop
                return
            if T.point(c) == (0x82, self.branch) and c.x == 0 and not(c.p&1) and self.seed is None:
                self.seed = Shared.clone(c)
            c.step()
        raise AssertionError(('First parser capture bound', T.point(c), c.sp))


def run(c, stop):
    counts = Counter()
    for _ in range(2500000):
        if (c.pc, c.sp) == stop:
            c.memory.joint_last_Main = T.regs(c)
            return counts
        if c.memory[c.pc] == 0xCE:
            counts['DECabs'] += 1
        c.step()
    raise AssertionError(('Batch continuation bound', T.point(c), c.sp, stop))


def counterfactual(raw, names=('MARIO', 'HULK HOGAN', 'FF FIGHTER')):
    image, proof = unit_image(raw)
    code, labels, fields = worker()
    branch = fields['CheckRightExtBounds']+8
    at = 16+2*8192+(branch&8191)
    assert raw[at] == 0x90
    assert (branch+2+int.from_bytes(raw[at+1:at+2], 'little', signed=True))&65535 == fields['CheckFrenzyBuffer']
    rows = []
    with T.context():
        for name in names:
            m = T.Q.P.start(raw, name)
            trace = Capture(branch)
            T.B.main_step(m, 0, trace)
            assert trace.seed is not None, (name, 'Actual first distant parser branch')
            a, z = Shared.clone(trace.seed), Shared.clone(trace.seed, image)
            stop = a.memory.batch_main_stop
            before = a.processorCycles
            T.J.clear(a.memory); T.J.clear(z.memory)
            # Execute the real BCC in both images. Only the not-yet-funded
            # gateway/emitter phase is substituted, with its exact20 cycles.
            for c in (a, z):
                c.step()
                assert T.point(c) == (0x82, fields['CheckFrenzyBuffer'])
            z.memory[0x16C:0x16E] = ORIGIN.to_bytes(2, 'little')
            z.a, z.pc = 0xBB, 0xFE2C
            z.processorCycles += 20
            counts = [run(c, stop) for c in (a, z)]
            T.J.equal(a.memory, z.memory, (name, 'Counterfactual first distant to complete Main'), registers=(T.regs(a), T.regs(z)))
            assert T.peek(a.memory, 0x100, 0x17B) == T.peek(z.memory, 0x100, 0x17B)
            row = dict(name=name, actual_branch=f'{branch:04X}',
                       remaining_Main_cycles=[c.processorCycles-before for c in (a, z)],
                       saved=a.processorCycles-z.processorCycles,
                       DECabs_counts=[q['DECabs'] for q in counts],
                       DECabs_hardware_corrected_saved=(a.processorCycles+3*counts[0]['DECabs'])-(z.processorCycles+3*counts[1]['DECabs']),
                       inherited_model_DECabs_cycles=3, NES_DECabs_cycles=6,
                       native_gateway_emitter_substituted_cycles=20,
                       final_X=z.x, first_genuine_parser=True, sixth_original=True)
            rows.append(row)
            print('PARSER_BATCH_COUNTERFACTUAL '+__import__('json').dumps(row, separators=(',', ':')), flush=True)
    return dict(passed=True, stage='counterfactual_not_installable', **proof, rows=rows,
                source_CPU_only=True, Mesen=False, output_files=0,
                native0100_013F_transport_live_stack_all_WRAM_retained_IO_exact=True,
                source_valid_entry_and_native_lease_still_unqualified=True)


def fallback_units(raw):
    """Directed suffix inputs; stop before the unchanged caller acts on them.

    These are source-unit input vectors over a genuine distant-call frame,
    not fabricated occupied gameplay or an occupied-route qualification.
    """
    image, proof = unit_image(raw)
    code, labels, fields = worker()
    branch = fields['CheckRightExtBounds']+8
    with T.context():
        m = T.Q.P.start(raw, 'MARIO')
        trace = Capture(branch)
        T.B.main_step(m, 0, trace)
        assert trace.seed is not None
        seed = trace.seed; s = seed.sp
        assert T.peek(seed.memory, 0x101+s, 0x103+s) == bytes.fromhex('6d01')
        caller = list.__getitem__(seed.memory, 0x104+s) | list.__getitem__(seed.memory, 0x105+s)<<8
        stop = caller+1, s+5
        assert stop[0] == 0x83CE
        cases = []
        for i in range(1, 5):
            cases.append((f'active_flag{i}', {fields['Enemy_Flag']+i: 1}, None))
        for i in range(4):
            cases.append((f'nonzero_Floaty{i}', {fields['FloateyNum_Control']+i: 1}, None))
        cases.append(('LoopCommand1', {fields['LoopCommand']: 1}, None))
        cases.append(('frenzy_spiny', {fields['EnemyFrenzyBuffer']: 0x12}, None))
        cases.append(('vine1', {fields['Vine_FlagOffset']: 1}, None))
        for i in range(1, 6):
            changes = {fields['ObjectOffset']: i,
                       fields['Enemy_PageLoc']+i: seed.memory[fields['Enemy_PageLoc']],
                       fields['Enemy_X_Position']+i: seed.memory[fields['Enemy_X_Position']]}
            cases.append((f'nonfirst_slot{i}', changes, i))
        rows = []
        for label, changes, slot in cases:
            a, z = Shared.clone(seed), Shared.clone(seed, image)
            for c in (a, z):
                for at, value in changes.items():
                    c.memory[at] = value
                if slot is not None:
                    c.x = slot
                T.J.clear(c.memory)
                c.step()
                assert T.point(c) == (0x82, fields['CheckFrenzyBuffer'])
            z.memory[0x16C:0x16E] = ORIGIN.to_bytes(2, 'little')
            z.a, z.pc = 0xBB, 0xFE2C
            z.processorCycles += 20
            for c in (a, z):
                run(c, stop)
            T.J.equal(a.memory, z.memory, ('Batch directed fallback', label), registers=(T.regs(a), T.regs(z)))
            assert T.peek(a.memory, 0x100, 0x17B) == T.peek(z.memory, 0x100, 0x17B)
            rows.append(dict(name=label, final_X=z.x, source_callback_equal=True,
                             old_check_frenzy_continuation=True))
        return dict(passed=True, stage='counterfactual_fallback_units_not_installable',
                    **proof, cases=len(rows), rows=rows, source_CPU_only=True,
                    Mesen=False, output_files=0, genuine_frame_directed_suffix_inputs=True,
                    native0100_013F_transport_live_stack_all_WRAM_retained_IO_exact=True)


class JointTrace:
    def __init__(self, capture=False):
        self.counts = Counter(); self.minimum = 255
        self.seed = None; self.cuts = []; self.capture = capture
        self.parser_stores = []
    def run(self, c, stop):
        self.write_start = len(c.memory.writes)
        code, labels, fields = worker(c.memory.bundle)
        for _ in range(2500000):
            if (c.pc, c.sp) == stop:
                c.memory.joint_last_Main = T.regs(c)
                if self.seed is not None:
                    self.seed.memory.batch_main_stop = stop
                for cut in self.cuts:
                    cut.memory.batch_main_stop = stop
                return
            p = T.point(c)
            if c.memory[c.pc] == 0xCE:
                self.counts['DECabs'] += 1
            if p == (0x82, 0xA5E6):
                self.counts['parser'] += 1
            if p == (0x82, 0xA68C) and c.x == 5:
                self.counts['sixth_original_early_RTS'] += 1
            if p == (0xBB, ORIGIN):
                self.counts['batch_worker'] += 1
            if p == (0xBB, labels['Success']):
                self.counts['batch_success'] += 1
            if p == (0xBB, labels['Fail']):
                self.counts['batch_failure'] += 1
            if p == (0xBB, labels['Replay']):
                self.counts['copied_empty_slots'] += 1
            if p[0] == 0x82 and 0xA679 <= p[1] < 0xA6D4 and c.memory[c.pc] == 0x85 and c.memory[c.pc+1] in (9, 10):
                at = c.memory[c.pc+1]
                self.parser_stores.append((len(c.memory.writes), at, c.a, c.memory[at]))
            if self.capture:
                if p == (0x82, 0xA6FC) and c.x == 0 and not(c.p&1) and self.seed is None:
                    self.seed = Shared.clone(c)
                if p[0] == 0xBB and ORIGIN <= p[1] < ORIGIN+len(code):
                    self.cuts.append(Shared.clone(c))
            self.minimum = min(self.minimum, c.sp)
            c.memory.batch_running_pc = p
            c.step()
        raise AssertionError(('Hooked parser Main bound', T.point(c), c.sp))


def joint_mains(raw, names=('MARIO', 'BASS', 'HULK HOGAN', 'FF FIGHTER', 'SONIC'), frames=2):
    """Actual cold and complete hooked Main, retaining all native assertions."""
    image, proof = joint_prototype(raw)
    rows = []
    with T.context(), patch.object(T.Q.P.E, 'Cold', JointTrace):
        for name in names:
            models = [T.Q.P.start(data, name) for data in (raw, image)]
            T.J.equal(*models, (name, 'Separate current cold/menu/Start'))
            assert T.peek(models[0], 0x100, 0x17B) == T.peek(models[1], 0x100, 0x17B)
            totals = Counter(); counts = [Counter(), Counter()]; minimum = 255
            samples = []
            _, _, fields = worker(models[0].bundle)
            mandatory = {fields['ObjectOffset'], fields['R6'], fields['R7']}
            mandatory.update(fields['Enemy_PageLoc']+i for i in range(1, 5))
            mandatory.update(fields['Enemy_X_Position']+i for i in range(1, 5))
            for phase, pad in (('idle', 0), ('Right', 1), ('A', 128)):
                for age in range(frames):
                    traces = [JointTrace(), JointTrace()]; costs = []
                    for m, trace in zip(models, traces):
                        T.J.clear(m)
                        costs.append(T.B.main_step(m, pad, trace))
                    T.J.equal(*models, (name, phase, age, 'Actual complete hooked Main'))
                    assert T.peek(models[0], 0x100, 0x17B) == T.peek(models[1], 0x100, 0x17B)
                    assert costs[0][1] == costs[1][1], (name, phase, age, 'Unchanged NMI cycles')
                    events = [[(i, at, v) for i, (at, v) in enumerate(m.writes) if i >= t.write_start and at in mandatory]
                              for m, t in zip(models, traces)]
                    removable = {i: (at, value, before) for i, at, value, before in traces[0].parser_stores}
                    i = j = 0; omitted = []
                    while i < len(events[0]):
                        old_index, at, value = events[0][i]
                        if j < len(events[1]) and (at, value) == events[1][j][1:]:
                            i += 1; j += 1; continue
                        assert old_index in removable and at in (9, 10), (name, phase, age, 'Only parser R6/R7 writes may be removed', events[0][i], events[1][j:j+1])
                        target, published, previous = removable[old_index]
                        assert target == at and value == published == previous, (name, phase, age, 'Removed store must be same-value ordinary RAM', removable[old_index])
                        omitted.append((at, value)); i += 1
                    assert j == len(events[1]), (name, phase, age, 'No new mandatory writes')
                    corrected = [cost[0]+3*trace.counts['DECabs'] for cost, trace in zip(costs, traces)]
                    saved = corrected[0]-corrected[1]
                    totals[saved] += 1
                    for aggregate, trace in zip(counts, traces):
                        aggregate.update(trace.counts)
                    minimum = min(minimum, *(t.minimum for t in traces))
                    samples.append(dict(phase=phase, age=age, Main=[q[0] for q in costs],
                                        DECabs=[t.counts['DECabs'] for t in traces],
                                        corrected_saved=saved, elided_same_value_R6_R7_writes=len(omitted)))
            row = dict(name=name, updates=len(samples), corrected_saved_histogram=dict(totals),
                       counts=[dict(q) for q in counts], minimum_SP=minimum,
                       samples=samples, page_X_ObjectOffset_store_order_exact=True,
                       removed_R6_R7_writes_only_verified_same_value_parser_STAzp=True)
            rows.append(row)
            print('PARSER_JOINT_MAIN '+__import__('json').dumps(row, separators=(',', ':')), flush=True)
    return dict(passed=True, stage='actual_hooked_Main_unqualified_component', **proof,
                rows=rows, paired_Main=sum(r['updates'] for r in rows),
                native0100_013F_transport_live_stack_all_WRAM_retained_IO_exact=True,
                source_CPU_only=True, Mesen=False, output_files=0,
                inherited_DECabs_model3_hardware6_correction=True)


def natural_goomba(raw):
    """Real controller-only first-Goomba walk/wait; no actor/RAM setup."""
    image, proof = joint_prototype(raw)
    rows = []; all_costs = Counter()
    with T.context(), patch.object(T.Q.P.E, 'Cold', JointTrace):
        models = [T.Q.P.start(code, 'MARIO') for code in (raw, image)]
        T.J.equal(*models, 'Natural Goomba current cold')
        b = models[0].bundle
        addresses = {name: T.W.address(b, name) for name in (
            'Enemy_Flag', 'Enemy_ID', 'Enemy_PageLoc', 'Enemy_X_Position',
            'Enemy_Y_Position', 'ScreenRight_PageLoc', 'ScreenRight_X_Pos',
            'Player_PageLoc', 'Player_X_Position', 'GameEngineSubroutine')}
        def witness(m):
            fields = {name: list.__getitem__(m, at) for name, at in addresses.items()}
            fields['flags'] = list(T.peek(m, addresses['Enemy_Flag'], addresses['Enemy_Flag']+6))
            fields['enemy_world_X'] = 256*fields['Enemy_PageLoc']+fields['Enemy_X_Position']
            fields['right_world_X'] = 256*fields['ScreenRight_PageLoc']+fields['ScreenRight_X_Pos']
            fields['player_world_X'] = 256*fields['Player_PageLoc']+fields['Player_X_Position']
            return fields
        def step(phase, pad, age):
            traces = [JointTrace(), JointTrace()]; costs = []
            for m, trace in zip(models, traces):
                T.J.clear(m); costs.append(T.B.main_step(m, pad, trace))
            T.J.equal(*models, ('Natural Goomba', phase, age))
            assert T.peek(models[0], 0x100, 0x17B) == T.peek(models[1], 0x100, 0x17B)
            corrected = [q[0]+3*t.counts['DECabs'] for q, t in zip(costs, traces)]
            all_costs[corrected[0]-corrected[1]] += 1
            state = witness(models[0])
            assert state['GameEngineSubroutine'] == 8, ('Natural route engine', phase, age, state)
            return dict(phase=phase, age=age, Main=[q[0] for q in costs],
                        DECabs=[t.counts['DECabs'] for t in traces],
                        corrected_saved=corrected[0]-corrected[1],
                        calls=[dict(t.counts) for t in traces], state=state)
        for age in range(180):
            row = step('Right_to_first_spawn', 1, age)
            if row['state']['flags'][0]:
                assert row['state']['Enemy_ID'] == 6, ('Actual first Goomba ID', row)
                assert not any(row['state']['flags'][1:]), ('Only first slot active', row)
                rows.append(row); break
        else:
            raise AssertionError('Natural first Goomba spawn bound')
        for age in range(180):
            row = step('Neutral_to_visible', 0, age)
            assert row['state']['flags'][0] and not any(row['state']['flags'][1:]), ('Retained single source Goomba', row)
            if row['state']['enemy_world_X'] <= row['state']['right_world_X']:
                rows.append(row); break
        else:
            raise AssertionError('Natural visible Goomba bound')
        for phase, pad in (('visible_idle', 0), ('visible_Right', 1)):
            for age in range(3):
                row = step(phase, pad, age)
                assert row['state']['flags'][0] and not any(row['state']['flags'][1:]), ('Only one legal Goomba', row)
                rows.append(row)
        return dict(passed=True, stage='natural_Goomba_occupied_cost', **proof,
                    rows=rows, all_update_corrected_savings=dict(all_costs),
                    only_real_controller_Right_and_neutral=True,
                    RAM_actor_or_inventory_setup_writes=0,
                    source_CPU_only=True, Mesen=False, output_files=0,
                    native0100_013F_transport_live_stack_all_WRAM_retained_IO_exact=True)
