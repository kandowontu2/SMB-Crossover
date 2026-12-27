"""Actual E27 foreground/NMI first-consumer census from prefix-only reset.

Read-only controls: no owner guard is invented or installed. A poisoned owner
is observed at its genuine executable ingress and stopped before data executes.
The prepared prefix comes from the coordinated reset CPU/readback adapter.
"""
from pathlib import Path
from unittest.mock import patch
from copy import deepcopy
import component_deferred_music_boot_1226 as C
import qualify_deferred_music_boot_1226 as Reset
import study_cf_main_hot_lag_1214 as Hot
import audit_lives_roster_names_1214 as Packet
import check_celeste_original_api_1212 as CelesteCPU
from check_tmnt_render_oa import address, location
from component_compact_music_menu_1213 import assemble

T, N, UI = Hot.Main.T, Hot.Main.T.N, Hot.Main.T.Q.P.O.UI


class OwnerConsumer(Exception):
    pass


def point(c):
    if c.pc < 0x8000:
        return -1, c.pc
    tag = c.memory.rawtags[(c.pc - 0x8000) // 8192]
    return tag, c.pc


def snapshot(m):
    return dict(menu=N.get(m, 'CrossoverMenuState'), mode=N.get(m, 'OperMode'),
                selected=N.get(m, 'SelectedCharacter'), hero=m[0x73c9],
                kind=m[0x73ca], playing=m[0x73cc], reserved=m[0x73d0],
                ZeldaVariant=m[0x73f8], header=bytes(m.ram[4][0x1ff0:0x1ff4]).hex())


class ConsumerCPU(T.AuditCPU):
    def step(self):
        m = self.memory
        m.consumer_point = point(self)
        if getattr(m, 'watch_consumers', False):
            tag, pc = point(self)
            owner = None
            if tag == 0x8e and pc in (0xa34b, 0xa3e5):
                m.consumer_edges.append(dict(edge='Game wrapper' if pc == 0xa34b else 'LoadIfNeeded',
                    point=[tag, pc], argument=self.a, state=snapshot(m)))
            if (tag, pc) == (0xee, 0xfd52):
                m.consumer_edges.append(dict(edge='Sunny bridge', point=[tag, pc], state=snapshot(m)))
            if (tag, pc) == (4, 0xc43d):
                owner = 'Sunny'
            if (tag, pc) == (0x9a, 0xdc00):
                m.consumer_edges.append(dict(edge='Zelda gate', point=[tag, pc], state=snapshot(m)))
            if (tag, pc) == (4, 0xac8f):
                owner = 'Zelda'
            if owner:
                bit = 1 if owner == 'Sunny' else 2
                event = dict(edge=owner + ' resident host', point=[tag, pc], state=snapshot(m))
                m.consumer_edges.append(event)
                header = m.ram[4][0x1ff0:0x1ff4]
                ready = header[1:3] == bytes((0x59, 0x0b)) and 0x80 <= header[3] <= 0x83 and header[3] & bit
                if not ready:
                    raise OwnerConsumer(event)
        # Current Celeste/Madeline uses documented ANC/ALR/AXS/LAX source
        # instructions; retain the existing strict model everywhere else.
        if point(self)[0] in (5, 6) and m.ram[4][0x1ff0] == 0x5a and m[self.pc] in (0xb3, 0x0b, 0x2b, 0x4b, 0xcb):
            return CelesteCPU.CPU.step(self)
        return super().step()


class ConsumerBus(Hot.Bus64):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.watch_consumers = False
        self.consumer_edges = []
        self.publications = []
        self.consumer_point = None
        self.owner_fault_remaining = None
        self.owner_fault_injected = False
        self.reset_tail = validated_reset_tail(self)
    def __getitem__(self, at):
        result = super().__getitem__(at)
        if at == 0x2007 and getattr(self, 'owner_fault_remaining', None) is not None:
            self.owner_fault_remaining -= 1
            if self.owner_fault_remaining == 0:
                self.owner_fault_injected = True
                self.owner_fault_remaining = None
                return result ^ 1
        return result
    def __setitem__(self, at, value):
        if isinstance(at, int) and getattr(self, 'watch_consumers', False) and at in (0x6002, 0x771, 0x73cc, 0x73d0, 0x73f8):
            self.publications.append(dict(point=self.consumer_point, address=at, value=value))
        return super().__setitem__(at, value)


def validated_reset_tail(m):
    """Actual post-CrossoverInit reset instructions, before title setup.

    The isolated A62 reset adapter returns before this mandatory Start tail.
    Execute its four real instructions; never synthesize an owner-ready flag.
    """
    name = 'Start::FinializeMarioInit'
    at, pc = location(m.bundle, name), address(m.bundle, name)
    code = bytes.fromhex('58a9a58dc4078da007')
    assert m.bundle['raw'][at:at + len(code)] == code
    assert m.rawtags[(pc - 0x8000) // 8192] == ((at - 16) // 8192) | 128
    before = bytes(m.ram[4][0x1ff0:0x1ff4])
    c = ConsumerCPU(memory=m, pc=pc)
    c.sp, c.p = 224, 0x31
    for _ in range(4):
        c.step()
    assert c.pc == pc + len(code)
    assert m[0x07c4] == m[0x07a0] == 0xa5
    assert bytes(m.ram[4][0x1ff0:0x1ff4]) == before
    return dict(actual_Start_tail=True, physical_PRG=127, PC=pc,
                instruction_bytes=code.hex(), instructions=4,
                owner_header_unchanged=True)


def nmi(m):
    N.put(m, NmiDisable=0)
    c = ConsumerCPU(memory=m, pc=0x5b00)
    c.sp, c.p = 224, 0x31
    c.nmi()
    for _ in range(300000):
        if (c.pc, c.sp) == (0x5b00, 224):
            return dict(cycles=c.processorCycles, returned=True)
        c.step()
    raise AssertionError(('First-consumer NMI bound', point(c), c.sp))


def action(m, label, callback, *, fault_read=None):
    m.consumer_edges.clear()
    m.publications.clear()
    m.watch_consumers = True
    before = snapshot(m)
    m.owner_fault_remaining, m.owner_fault_injected = fault_read, False
    try:
        result = callback()
        returned, consumer = True, None
    except OwnerConsumer as found:
        result, returned, consumer = None, False, found.args[0]
    finally:
        m.watch_consumers = False
        m.owner_fault_remaining = None
    return dict(action=label, returned=returned, consumer=consumer, before=before,
                after=snapshot(m), edges=list(m.consumer_edges),
                publications=list(m.publications), result=result,
                fault_read=fault_read, fault_injected=m.owner_fault_injected)


def native_invoke(m, name, *, a=85, x=7, y=91, p=0x31, watch=None):
    """Existing native FarCall ABI with a bound covering actual cold tag0."""
    target = address(m.bundle, name)
    m[address(m.bundle, 'SafecallA_SMC') + 1] = a
    m[address(m.bundle, 'FarcallJmpTarget_SMC') + 1] = target & 255
    m[address(m.bundle, 'FarcallJmpTarget_SMC') + 2] = target >> 8
    c = ConsumerCPU(memory=m, pc=address(m.bundle, 'FarCallCommon'))
    c.a = ((location(m.bundle, name) - 16) // 8192) | 128
    c.x, c.y, c.p, c.sp = x, y, p, 224
    c.stPushWord(0x5aff)
    minimum = c.sp
    for _ in range(4000000):
        if (c.pc, c.sp) == (0x5b00, 224):
            return dict(A=c.a, X=c.x, Y=c.y, P=c.p, minimum_SP=minimum,
                        cycles=c.processorCycles)
        if watch:
            watch(c)
        c.step()
        minimum = min(minimum, c.sp)
    raise AssertionError(('First-consumer native call bound', name, point(c), c.sp))


def menu_return(m, result):
    """Execute the actual title parent's CMP/BEQ/JMP after its real FarCall.

    ChkContinue is reached only for a nonzero menu return.  Calling that leaf
    directly with A0 would bypass the parent's real refusal branch.
    """
    name = 'NativeRareGameMenuRoutineCore'
    at, pc = location(m.bundle, name), address(m.bundle, name)
    assert m.bundle['raw'][at:at + 25] == bytes.fromhex(
        '8d6a01a9a88d6c01a9a48d6d01a9c2205a01c900f0334c14bc')
    tag = ((at - 16) // 8192) | 128
    m[0x5115] = tag
    N.put(m, CurrentBank=tag)
    c = ConsumerCPU(memory=m, pc=pc + 18)
    c.a, c.x, c.y, c.p = (result[k] for k in ('A', 'X', 'Y', 'P'))
    c.sp = 224
    c.stPushWord(0x5aff)
    continued = False
    for steps in range(300000):
        continued |= c.pc == 0xbc14
        if (c.pc, c.sp) == (0x5b00, 224):
            return dict(A=c.a, X=c.x, Y=c.y, P=c.p, cycles=c.processorCycles,
                        actual_parent=True, ChkContinue_reached=continued)
        c.step()
    raise AssertionError(('Actual title continuation bound', point(c), c.sp))


def reset_only_fixture(raw):
    """Change only the actual reset constructor; all consumers stay E27."""
    source, imports = C.source()
    declarations = ''.join('%s=$%04x\n' % pair for pair in imports.items())
    obj = assemble(declarations + source, {'SY_ROM_BOOT': (C.START, C.STOP - C.START)})
    image = bytearray(raw)
    at = C.off(62, C.START)
    image[at:at + C.STOP - C.START] = obj['images']['SY_ROM_BOOT'].ljust(C.STOP - C.START, b'\xea')
    assert image[C.CHR:] == raw[C.CHR:]
    return bytes(image)


def run(raw, *, only='all', image=None, ready_banks=None, sound_targets=None,
        fault_reads=(), browse_kind=0):
    source_before = C.H(Path(__file__).read_bytes())
    assert C.H(raw) == C.PIN
    image = reset_only_fixture(raw) if image is None else bytes(image)
    reset, boot = Reset.execute(image)
    assert bytes(reset.ram[4][0x1ff0:0x1ff4]) == bytes.fromhex('00590b80')
    assert all(bytes(reset.ram[i]) == bytes([0x5a]) * 8192 for i in (5, 6, 7))
    banks = tuple(map(bytes, reset.ram[4:8])) if ready_banks is None else ready_banks
    owner = Packet.Current.Cadence.Previous.Authority
    bundle = dict(owner.scoped_load(owner.AUTHORITY), raw=image)
    rows = []
    with T.context(), patch.object(Hot, 'boot_banks', lambda unused: (banks, {})), \
         patch.object(T.W, 'ControllerBus', ConsumerBus), patch.object(N, 'Bus', ConsumerBus), \
         patch.object(N, 'NesMPU', ConsumerCPU), patch.object(UI.F, 'NesMPU', ConsumerCPU), \
         patch.object(UI.F, 'invoke', native_invoke):
        seeds = {}
        if only in ('all', 'select'):
            for slot in range(32):
                m = UI.seed(bundle, slot)
                selected = N.get(m, 'SelectedCharacter')
                if selected in (23, 4) and selected not in seeds:
                    seeds[selected] = (slot, m)
            assert set(seeds) == {23, 4}
        for selected, (slot, seed) in seeds.items():
            m = N.fork(seed)
            assert isinstance(m, ConsumerBus)
            rows.append(action(m, 'select%d idle NMI' % selected, lambda: nmi(m)))
            N.put(m, Square2SoundQueue=1)
            rows.append(action(m, 'select%d cursor coin NMI' % selected, lambda: nmi(m)))
            if selected == 4:
                rows.append(action(m, 'Link Select toggles ZeldaII', lambda: UI.key(m, 32)))
                assert m[0x73f8] == 1
                rows.append(action(m, 'ZeldaII highlight coin NMI', lambda: nmi(m)))
            else:
                rows.append(action(m, 'Sunny left navigation', lambda: UI.key(m, 2)))
                rows.append(action(m, 'Sunny right navigation', lambda: UI.key(m, 1)))
                assert N.get(m, 'SelectedCharacter') == 23
                rows.append(action(m, 'Sunny changed highlight coin NMI', lambda: nmi(m)))
            for button in (16, 128):
                x = N.fork(m)
                result = action(x, 'confirm%d with%d' % (selected, button), lambda: UI.key(x, button))
                rows.append(result)
                if result['returned']:
                    r = result['result']
                    rows.append(action(x, 'actual title return after%d/%d' % (selected, button),
                        lambda: menu_return(x, r)))
                    rows.append(action(x, 'first gameplay NMI%d/%d' % (selected, button), lambda: nmi(x)))
                for fault in fault_reads:
                    y = N.fork(m)
                    failed = action(y, 'confirm%d/%d fault%d' % (selected, button, fault),
                        lambda: UI.key(y, button), fault_read=fault)
                    rows.append(failed)
                    if failed['returned']:
                        r = failed['result']
                        rows.append(action(y, 'fault%d actual title return%d/%d' % (fault, selected, button),
                            lambda: menu_return(y, r)))
                        after_nmi = action(y, 'fault%d first NMI%d/%d' % (fault, selected, button), lambda: nmi(y))
                        rows.append(after_nmi)
                        failed['fail_closed'] = (failed['fault_injected'] and r['A'] == 0 and
                            after_nmi['returned'] and snapshot(y)['menu'] == 2 and snapshot(y)['mode'] == 0)
        if only in ('all', 'sound'):
            # Bind actual current metadata; historical row48 is now Popo.
            from component_bgm_remote_names_1214 import read_rows
            from compact_madeline_names_1226 import bgm_name16
            sound_rows = read_rows(raw)
            targets = [i for i, row in enumerate(sound_rows)
                       if row['raw_id'] == 23 or row['raw_id'] == 4]
            assert targets == [7, 8, 42, 47]
            if sound_targets is not None:
                targets = list(sound_targets)
            for target in targets:
                m = UI.seed(bundle, 0)
                N.invoke(m, 'SoundTestEnter')
                nmi(m)
                UI.key(m, 0)
                assert m[0x7307] == 8
                nmi(m)
                UI.key(m, 0)
                nmi(m)
                if browse_kind:
                    assert browse_kind == 1
                    UI.key(m, 32)
                    nmi(m)
                    UI.key(m, 0)
                    nmi(m)
                assert m[0x73ca] == browse_kind
                visited = []
                for _ in range(75):
                    visited.append(m[0x73c9])
                    if m[0x73c9] == target:
                        break
                    UI.key(m, 4)
                    nmi(m)
                    UI.key(m, 0)
                    nmi(m)
                label = ''.join(str(v) if v < 10 else chr(v + 55) if v < 36 else ' '
                                for v in bgm_name16(image, target)).rstrip()
                if m[0x73c9] != target:
                    assert target in (1, 28, 47), (target, visited)
                    rows.append(dict(action='hidden alias row%d %s' % (target, label),
                        returned=True, consumer=None, before=snapshot(m), after=snapshot(m),
                        edges=[], publications=[], result=dict(visited=visited)))
                    continue
                rows.append(action(m, 'stopped browse NMI row%d' % target, lambda: nmi(m)))
                rows[-1]['actual_label'] = label
                for kind in (0, 1):
                    x = N.fork(m)
                    if x[0x73ca] != kind:
                        rows.append(action(x, 'row%d change Kind to%d' % (target, kind), lambda: UI.key(x, 32)))
                        rows.append(action(x, 'row%d Kind stopped NMI' % target, lambda: nmi(x)))
                        UI.key(x, 0)
                        nmi(x)
                    assert x[0x73ca] == kind
                    play = action(x, 'row%d kind%d Play foreground' % (target, kind), lambda: UI.key(x, 128))
                    rows.append(play)
                    if play['returned']:
                        for button, name in ((16, 'Stop'), (32, 'Kind'), (64, 'B exit')):
                            y = N.fork(x)
                            rows.append(action(y, 'row%d kind%d %s before firstNMI' % (target, kind, name), lambda: UI.key(y, button)))
                            rows.append(action(y, 'row%d kind%d NMI after%s' % (target, kind, name), lambda: nmi(y)))
                        rows.append(action(x, 'row%d kind%d first playing NMI' % (target, kind), lambda: nmi(x)))
                    if target in (8, 47) or target == 42 and kind == 0:
                        for fault in fault_reads:
                            y = N.fork(m)
                            if y[0x73ca] != kind:
                                UI.key(y, 32)
                                nmi(y)
                                UI.key(y, 0)
                                nmi(y)
                            failed = action(y, 'Play row%d kind%d fault%d' % (target, kind, fault),
                                lambda: UI.key(y, 128), fault_read=fault)
                            rows.append(failed)
                            if failed['returned']:
                                after_nmi = action(y, 'fault%d playing NMI row%d kind%d' % (fault, target, kind), lambda: nmi(y))
                                rows.append(after_nmi)
                                failed['fail_closed'] = (failed['fault_injected'] and after_nmi['returned'] and
                                    snapshot(y)['playing'] == 0 and snapshot(y)['menu'] == 8 and snapshot(y)['mode'] == 0)
    assert C.H(Path(__file__).read_bytes()) == source_before
    return dict(source_only=True, Mesen=False, files_written=0, parent_SHA256=C.H(raw),
                source_SHA256=source_before,
                fixture_SHA256=C.H(image), bootstrap=boot,
                native_selection_slots={str(k): v[0] for k, v in seeds.items()}, rows=rows,
                scope='Actual reset copy/readback adapter plus exact four-instruction Start finalization execute before native PrimaryGameSetup/MenuResolve/QueueSelection. Actual title parent return branch, controller input and full NMI execute. No readiness guard is substituted. Unready resident execution is observed at its real ingress and halted. Reset adapter explicitly stubs CHR publisher; no raster/native visibility claim.')
