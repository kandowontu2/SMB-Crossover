"""Genuine Main distant-batch IRQ/busy-NMI source continuations; no outputs.

No NmiDisable/Main marker is manufactured. The only admitted mapper gaps are
the existing RAM SFC STA5115 heads0166/0175. Exactly three named source-dead WWF
transport publications require their own writer/reader and overwrite proof;
all other private bytes and every native-prefix byte remain strict.
"""
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import check_shared_parser_batch_1203 as Batch
import check_shared_header_pair_1130 as Shared

T = Batch.T
J = T.J
H = Batch.H
REGS = T.regs


class TrackCPU(T.AuditCPU):
    def step(self):
        self.memory.batch_running_pc = T.point(self)
        return super().step()


def run(c, stop, bound=2500000):
    for _ in range(bound):
        if (c.pc, c.sp) == stop:
            c.memory.joint_last_Main = REGS(c)
            return
        c.memory.batch_running_pc = T.point(c)
        c.step()
    raise AssertionError(('Parser ISR continuation bound', T.point(c), c.sp, stop))


class Capture:
    def __init__(self):
        self.seed = None; self.cuts = []
    def run(self, c, stop):
        active = False
        code = Batch.worker(c.memory.bundle)[0]
        for _ in range(2500000):
            if (c.pc, c.sp) == stop:
                c.memory.joint_last_Main = REGS(c)
                if self.seed is not None:
                    self.seed.memory.batch_main_stop = stop
                for cut in self.cuts:
                    cut.memory.batch_main_stop = stop
                return
            p = T.point(c)
            if p == (0x82, 0xA6FC) and c.x == 0 and not(c.p&1) and self.seed is None:
                self.seed = Shared.clone(c); active = True
            if active:
                changed = (p == (0x82, 0xA68D) or p[0] == 0x82 and 0xBFDD <= p[1] < 0xBFEC
                           or p[0] == 0xBB and Batch.ORIGIN <= p[1] < Batch.ORIGIN+len(code)
                           or p[1] in (0x0161, 0x0163, 0x0166, 0x0169, 0x016B)
                           or p[0] in (0xF7, 0xF8, 0xFD, 0xFF) and 0xFE2C <= p[1] < 0xFE34)
                if changed:
                    self.cuts.append(Shared.clone(c))
                if p == (0xFE, 0x83CE):
                    active = False
            c.memory.batch_running_pc = p
            c.step()
        raise AssertionError(('Parser ISR capture bound', T.point(c), c.sp))


def interrupt(c, kind):
    m = c.memory
    assert list.__getitem__(m, 0x139) == 255, ('Real busy Main only', T.point(c))
    before = REGS(c); resume = c.pc, c.sp
    live = T.peek(m, 0x101+c.sp, 0x200); smc = T.peek(m, 0x140, 0x17B)
    maps = tuple(m.rawtags); shadow = list.__getitem__(m, 0x145)
    key_names = ('R6', 'R7', 'EnemyDataOffset', 'EnemyObjectPageLoc', 'LoopCommand',
                 'EnemyFrenzyBuffer', 'EnemyFrenzyQueue', 'Vine_FlagOffset', 'ObjectOffset',
                 'ScreenRight_PageLoc', 'ScreenRight_X_Pos', 'EnemyObjectPageSel',
                 'AreaParserTaskNum', 'EnemyData')
    fields = {name: T.W.address(m.bundle, name) for name in key_names}
    fields['EnemyDataHigh'] = fields['EnemyData']+1
    for name in ('Enemy_Flag', 'FloateyNum_Control'):
        base = T.W.address(m.bundle, name)
        fields.update((f'{name}{i}', base+i) for i in range(6))
    key = {name: list.__getitem__(m, at) for name, at in fields.items()}
    # The inherited model does not generally fold CPU RAM mirrors. Reject an
    # actual mirrored access to any protected key rather than silently claim
    # its canonical byte was preserved by a different model address.
    typ = type(m); get = typ.__getitem__; put = typ.__setitem__
    physical = set(fields.values())
    def check(address):
        if isinstance(address, int) and 0 <= address < 0x2000 and address&0x7FF in physical:
            assert address == address&0x7FF, ('Unmodelled parser-key RAM alias', kind, hex(address), T.point(c))
    def read(bus, address):
        if bus is m: check(address)
        return get(bus, address)
    def write(bus, address, value):
        if bus is m: check(address)
        return put(bus, address, value)
    with patch.object(typ, '__getitem__', read), patch.object(typ, '__setitem__', write):
        getattr(c, kind)(); run(c, resume, 1000000)
    arch = lambda r: r[:3]+(r[3]&0xEF,)+r[4:]
    assert arch(before) == arch(REGS(c)), (kind, 'Foreground ABI', before, REGS(c))
    assert live == T.peek(m, 0x101+c.sp, 0x200), (kind, 'Live source frame')
    assert smc == T.peek(m, 0x140, 0x17B), (kind, 'All software transport')
    assert key == {name: list.__getitem__(m, at) for name, at in fields.items()}, (kind, 'Actual Main parser/R6/R7 lifetime')
    after = tuple(m.rawtags)
    assert maps[0] == after[0] and maps[2:] == after[2:]
    assert list.__getitem__(m, 0x145) == shadow
    if maps[1] == shadow:
        assert after[1] == maps[1], (kind, 'Coherent mapper restoration', maps, after)
    else:
        assert c.pc in (0x166, 0x175) and T.peek(m, c.pc, c.pc+3) == bytes.fromhex('8d1551'), ('Only original RAM mapper gap', T.point(c), maps, shadow)
        assert after[1] in (maps[1], shadow), ('Mapper gap must remain pending or complete coherently', maps, after, shadow)


def backup_proof(seed):
    """Exactly three named dead WWF transport publications; never a footer."""
    m = seed.memory
    slots = (0x162, 0x16A, 0x16C, 0x16D, 0x179)
    save = b''.join(bytes((0xAD, at&255, at>>8, 0x8D, 0xF8+i, 0xBF)) for i, at in enumerate(slots))
    restore = b''.join(bytes((0xAD, 0xF8+i, 0xBF, 0x8D, at&255, at>>8)) for i, at in enumerate(slots))
    code = bytes(m.ram[3])
    assert code.count(save) == code.count(restore) == 1
    source = Path('tools/reference/wwf_roster_native_support_v1.s')
    text = source.read_text()
    assert text.count(' SmcImage 0') == text.count(' SmcImage 1') == 1
    assert text.index(' SmcImage 0') < text.index('WfAudioFinishC:') < text.index(' SmcImage 1')
    indices = (0, 2, 3)
    writers = {0x1FF8+i: 0xC000+code.index(save)+6*i+3 for i in indices}
    readers = {0x1FF8+i: 0xC000+code.index(restore)+6*i for i in indices}
    assert writers == {0x1FF8: 0xDE39, 0x1FFA: 0xDE45, 0x1FFB: 0xDE4B}
    absolute = []
    ops = {0xAD, 0xAE, 0xAC, 0x2C, 0x6D, 0x2D, 0x0D, 0x4D, 0xED, 0xCD, 0xEC, 0xCC}
    targets = {base+i for base in (0xA000, 0xC000, 0xE000) for i in writers}
    for bank, part in enumerate(m.ram):
        for i in range(len(part)-2):
            if part[i] in ops and int.from_bytes(part[i+1:i+3], 'little') in targets:
                absolute.append((bank, i, part[i:i+3].hex()))
    expected = [(3, readers[0x1FF8+i]&8191, bytes((0xAD, 0xF8+i, 0xBF)).hex()) for i in indices]
    assert absolute == expected, ('Named WWF backup readers', absolute, expected)
    return dict(passed=True, fields=[[1, at] for at in writers], writers=writers, readers=readers,
                source=str(source), source_SHA256=H(source.read_bytes()),
                save_SHA256=H(save), restore_SHA256=H(restore),
                names=['NextBank162', 'target low16C', 'target high16D'],
                contract='Authenticated SmcImage0 writes all five slots before the only SmcImage1 readers; IRQ/foreground do not consume them. Coherent packet and declared source pointer domains only.')


def equal(a, z, label, named=None):
    residues = set()
    if not named:
        J.equal(a.memory, z.memory, label, registers=(REGS(a), REGS(z)))
    else:
        left, right = J.state(a.memory), J.state(z.memory)
        assert left[:3] == right[:3] and left[4:] == right[4:], (label, 'Every non-private state section')
        residues = {(b, i) for b in range(4) for i, (x, y) in enumerate(zip(a.memory.ram[b], z.memory.ram[b])) if x != y}
        allowed = {tuple(q) for q in named['fields']}
        assert residues <= allowed, (label, 'Unexpected private difference', sorted(residues)[:12])
        assert REGS(a) == REGS(z), (label, 'Complete Main AXYP/PC/SP')
        assert T.peek(a.memory, 0x101+a.sp, 0x200) == T.peek(z.memory, 0x101+z.sp, 0x200)
        assert a.memory.joint_reads == z.memory.joint_reads
        assert a.memory.ppu_log == z.memory.ppu_log and a.memory.joint_oam_dma == z.memory.joint_oam_dma
        first, second = a.memory.ram_writes, z.memory.ram_writes
        assert len(first) == len(second), (label, 'Private write count')
        for old, new in zip(first, second):
            assert old[:2] == new[:2], (label, 'Private write order', old, new)
            if old[2] != new[2]:
                assert old[:2] in allowed, (label, 'Private write value', old, new)
    assert T.peek(a.memory, 0x100, 0x17B) == T.peek(z.memory, 0x100, 0x17B), (label, 'Native0100..013F/transport')
    return residues


def qualify(raw, names=('MARIO',), limit=None):
    image, proof = Batch.joint_prototype(raw)
    rows = []
    with T.context(), patch.object(T.N, 'NesMPU', TrackCPU), patch.object(T.Q.P.E, 'Cold', Batch.JointTrace):
        for name in names:
            models = [T.Q.P.start(code, name) for code in (raw, image)]
            traces = [Capture(), Capture()]
            for m, trace in zip(models, traces):
                T.B.main_step(m, 0, trace)
            assert traces[0].seed is not None and traces[1].cuts, (name, 'Genuine worker path')
            cuts = traces[1].cuts if limit is None else traces[1].cuts[:limit]
            seed = traces[0].seed; stop = seed.memory.batch_main_stop
            named = backup_proof(seed) if T.N.get(seed.memory, 'SelectedCharacter') == 29 else None
            vectors = Counter(); dead = set(); unread = set(); named_seen = Counter()
            for cut in cuts:
                for kind in ('irq', 'nmi'):
                    if kind == 'irq' and cut.p&4:
                        vectors['masked_irq'] += 1; continue
                    pair = [Shared.clone(seed, raw), Shared.clone(cut, image)]
                    for c in pair:
                        J.clear(c.memory); interrupt(c, kind); run(c, stop)
                    residues = equal(*pair, (name, hex(cut.pc), kind, 'Complete Main'), named)
                    named_seen.update(str(field) for field in residues)
                    # A-map restore transactions differ because the genuine
                    # interrupted owner is BB or82. Every retained hardware
                    # effect/order and both final maps are still strict.
                    for c in pair:
                        assert c.memory.joint_reads == pair[0].memory.joint_reads
                    left = [(a, v) for a, v in pair[0].memory.joint_io_writes if not 0x5114 <= a <= 0x5117]
                    right = [(a, v) for a, v in pair[1].memory.joint_io_writes if not 0x5114 <= a <= 0x5117]
                    assert left == right, (name, kind, hex(cut.pc), 'Retained hardware writes')
                    tracked = {i for i in range(0x17B, 0x101+pair[0].sp)
                               if list.__getitem__(pair[0].memory, i) != list.__getitem__(pair[1].memory, i)}
                    memories = [c.memory for c in pair]; typ = type(memories[0])
                    get, put = typ.__getitem__, typ.__setitem__; written = [set(), set()]; named_written = [set(), set()]
                    def locate(m, at):
                        side = next((i for i, q in enumerate(memories) if m is q), None)
                        if side is not None and isinstance(at, int) and 0 <= at < 0x2000 and at&0x7FF in tracked:
                            return side, at&0x7FF
                        if side is not None and isinstance(at, int) and 0x8000 <= at < 0x10000:
                            tag = m.rawtags[(at-0x8000)//8192]
                            field = tag&3, at&8191
                            if not tag&128 and field in residues:
                                return side, field
                        return None
                    def read(m, at):
                        found = locate(m, at)
                        if found is not None:
                            side, physical = found
                            known = named_written if isinstance(physical, tuple) else written
                            assert physical in known[side], (name, kind, hex(cut.pc), 'Named/dead history read before overwrite', hex(at), physical, getattr(m, 'batch_running_pc', None))
                        return get(m, at)
                    def write(m, at, value):
                        found = locate(m, at)
                        if found is not None:
                            side, physical = found
                            if isinstance(physical, tuple):
                                assert getattr(m, 'batch_running_pc', None) == (3, named['writers'][physical[1]]), ('Sole named overwrite writer', physical, getattr(m, 'batch_running_pc', None))
                                named_written[side].add(physical)
                            else:
                                written[side].add(physical)
                        return put(m, at, value)
                    with patch.object(typ, '__getitem__', read), patch.object(typ, '__setitem__', write):
                        for m in memories:
                            J.clear(m); T.B.main_step(m, 0, Batch.JointTrace())
                        J.equal(*memories, (name, kind, hex(cut.pc), 'Next normal NMI/Main'))
                        assert T.peek(memories[0], 0x100, 0x17B) == T.peek(memories[1], 0x100, 0x17B)
                    assert all(residues <= fields for fields in named_written), (name, kind, 'Next accepted NMI overwrites every named residue')
                    vectors[kind] += 1; dead.update(tracked)
                    unread.update(tracked-set.intersection(*written))
            row = dict(name=name, cuts=len(cuts), vectors=dict(vectors),
                       dead_CPU_stack=[f'{i:04X}' for i in sorted(dead)],
                       remaining_unread_dead_CPU_stack=[f'{i:04X}' for i in sorted(unread)],
                       named_WWF_backup_publications=dict(named_seen), named_source_proof=named)
            rows.append(row)
            print('PARSER_WORKER_ISR '+__import__('json').dumps(row, separators=(',', ':')), flush=True)
    return dict(passed=True, stage='genuine_parser_worker_ISR', **proof, rows=rows,
                limited_smoke=limit is not None, source_CPU_only=True, Mesen=False,
                output_files=0, no_NmiDisable_or_Main_marker_mutation=True,
                actual_R6_R7_and_parser_key_ISR_preservation=True,
                mirror_normalized_dead_history_read_before_overwrite=0,
                blanket_footer_or_native_prefix_masks=0,
                every_private_byte_exact_after_next_normal_NMI_Main=True)
