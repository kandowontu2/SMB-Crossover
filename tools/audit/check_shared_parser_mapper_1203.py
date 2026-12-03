"""Strict hardware-write supplement to the preserved 594 worker ISR stage.

No PRG mapper is generally filtered. Only exact interrupted-own-A restore
sites are symbolic inside the vector. Outside it the distant-parser window
has an explicit A-map sequence; all other writes remain ordered/literal.
"""
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import check_shared_parser_batch_isr_1203 as Base
import check_shared_ff_side_transport_isr_1202 as Delivered

T, J, Batch, H = Base.T, Base.J, Base.Batch, Base.H
BASE_SHA = '5948842aa0f877bb49aa0b0bc13949b94f926eaf3f7c26862f7ac1fbdfb4a56d'
ORIGINAL_CPU = Base.TrackCPU
RESTORES = dict(Delivered.RESTORES)
RESTORES[-1, 0x175] = '688d45018d1551'
RESTORES[0xFF, 0xF0EA] = '2023aa688d1551'


class LedgerBus(T.AuditBus):
    def __init__(self, *a, **kw):
        self.parser_hardware = []
        super().__init__(*a, **kw)
    def __setitem__(self, address, value):
        if isinstance(address, int) and J.io(address):
            here = getattr(self, 'batch_running_pc', None)
            event = (here, address, value&255)
            if getattr(self, 'parser_vector_active', False) and address == 0x5115:
                if here in RESTORES and value&255 == self.parser_vector_logical_A:
                    pc = here[1]
                    encoded = T.peek(self, pc-4, pc+3).hex()
                    assert encoded == RESTORES[here], ('Exact interrupted-own-A restore bytes', here, encoded)
                    self.parser_own_restores.append((len(self.parser_hardware), here, encoded))
                    self.parser_own_A_view = True
                else:
                    self.parser_own_A_view = False
            self.parser_hardware.append(event)
        return super().__setitem__(address, value)
    def __getitem__(self, address):
        if getattr(self, 'parser_vector_active', False) and getattr(self, 'parser_own_A_view', False):
            assert not isinstance(address, int) or not 0xA000 <= address < 0xC000, ('Vector consumed interrupted A view', hex(address), getattr(self, 'batch_running_pc', None))
        return super().__getitem__(address)


class LedgerCPU(ORIGINAL_CPU):
    def step(self):
        m = self.memory
        if isinstance(m, LedgerBus):
            idle = T.W.address(m.bundle, 'IdleLoop')
            if self.pc == idle:
                m.parser_leading_NMI = tuple(m.parser_hardware)
                m.parser_hardware = []; m.parser_window_begin = None
                m.parser_window_returns = {}; m.parser_first_return = None
                m.parser_vector_interval = None; m.parser_vector_normalized = None
            point = T.point(self)
            if point == (0x82, 0xA6FC) and not(self.p&1) and getattr(m, 'parser_window_begin', None) is None:
                m.parser_window_begin = len(m.parser_hardware)
                m.parser_window_first = self.x
                m.parser_window_saved = list.__getitem__(m, 0x103+self.sp)
            if point == (0xFE, 0x83CE) and getattr(m, 'parser_window_begin', None) is not None:
                m.parser_window_returns[self.x] = len(m.parser_hardware)
                if m.parser_first_return is None:
                    m.parser_first_return = self.x
        return super().step()


def hardware_protocol(a, z, label):
    """Compare whole CPU Main ledgers, not a filtered mapper projection."""
    end_slot = z.parser_first_return
    assert end_slot is not None
    first = a.parser_window_first
    assert first == z.parser_window_first and first <= end_slot <= 4
    saved = a.parser_window_saved
    assert saved == z.parser_window_saved == 0x80
    before = [m.parser_window_begin for m in (a, z)]
    end = [m.parser_window_returns[end_slot] for m in (a, z)]
    old_pre, new_pre = a.parser_hardware[:before[0]], z.parser_hardware[:before[1]]
    assert old_pre == new_pre, (label, 'All pre-window hardware writes', len(old_pre), len(new_pre), [(i, x, y) for i, (x, y) in enumerate(zip(old_pre, new_pre)) if x != y][:6], old_pre[-3:], new_pre[-3:])
    assert a.parser_hardware[end[0]:] == z.parser_hardware[end[1]:], (label, 'All post-window hardware writes')
    windows = []
    for m, lo, hi in zip((a, z), before, end):
        events = list(m.parser_hardware[lo:hi])
        interval = m.parser_vector_interval
        if interval is not None:
            i, j = interval
            assert lo <= i <= j <= hi
            events = list(m.parser_hardware[lo:i])+list(m.parser_hardware[j:hi])
        windows.append(events)
    for events in windows:
        assert all(address == 0x5115 for pc, address, value in events), (label, 'Parser window may alter A transport only', events)
    old_values = [v for pc, at, v in windows[0]]
    new_values = [v for pc, at, v in windows[1]]
    assert old_values == [saved]+[v for _ in range(end_slot-first) for v in (0x82, saved)], (label, 'Exact old empty-slot A sequence', old_values)
    assert new_values == [0xBB, saved], (label, 'Exact retained worker/return A sequence', new_values)
    assert all(pc == (-1, 0x175) if value == saved else pc == (-1, 0x166)
               for events in windows for pc, address, value in events), (label, 'Canonical SFC mapper instruction heads', windows)
    if a.parser_vector_interval is not None:
        assert a.parser_vector_normalized == z.parser_vector_normalized, (label, 'All ordered vector hardware events', a.parser_vector_normalized, z.parser_vector_normalized)
    return len(old_values)-len(new_values)


def qualify(raw, names=('MARIO',), limit=None):
    assert H(Path(Base.__file__).read_bytes()) == BASE_SHA
    original_interrupt, original_equal, original_j_equal = Base.interrupt, Base.equal, J.equal
    original_main = T.B.main_step
    counts = Counter(); restores = Counter()

    def vector(c, kind):
        m = c.memory
        # Base captures the old seed before executing its BCC, hence before
        # LedgerCPU can stamp that instruction's window boundary.
        if getattr(m, 'parser_window_begin', None) is None:
            assert T.point(c) == (0x82, 0xA6FC) and not(c.p&1)
            m.parser_window_begin = len(m.parser_hardware)
            m.parser_window_first = c.x
            m.parser_window_saved = list.__getitem__(m, 0x103+c.sp)
        m.parser_vector_active = True
        m.parser_vector_logical_A = list.__getitem__(m, 0x145)
        m.parser_own_A_view = True; m.parser_own_restores = []
        begin = len(m.parser_hardware)
        try:
            original_interrupt(c, kind)
        finally:
            m.parser_vector_active = False
        end = len(m.parser_hardware)
        events = list(m.parser_hardware[begin:end])
        amap = [i for i, (pc, address, value) in enumerate(events) if address == 0x5115]
        if kind == 'irq':
            assert not amap, ('Original native IRQ must not switch A', events)
        elif amap:
            assert m.parser_own_restores and m.parser_own_restores[-1][0] == begin+amap[-1], ('Last vector A map must be a source-bound own restore', events, m.parser_own_restores)
        for index, pc, encoded in m.parser_own_restores:
            assert events[index-begin] == (pc, 0x5115, m.parser_vector_logical_A)
            events[index-begin] = (pc, 0x5115, 'interrupted logical A')
            restores[str(pc)] += 1
        m.parser_vector_interval = begin, end
        m.parser_vector_normalized = tuple(events)

    def complete(a, z, label, named=None):
        residues = original_equal(a, z, label, named)
        removed = hardware_protocol(a.memory, z.memory, label)
        counts['complete_Main_ledgers'] += 1; counts['net_A_transaction_reduction'] += removed
        return residues

    def next_equal(a, z, label, **kw):
        original_j_equal(a, z, label, **kw)
        if isinstance(a, LedgerBus) and isinstance(z, LedgerBus) and 'Next normal NMI/Main' in str(label):
            assert a.parser_leading_NMI == z.parser_leading_NMI, (label, 'All leading normal-NMI hardware writes')
            hardware_protocol(a, z, label)
            counts['next_normal_NMI_Main_ledgers'] += 1

    def main(m, pad, trace=None):
        if isinstance(m, LedgerBus):
            m.parser_hardware = []
        return original_main(m, pad, trace)

    # Base installs its own class references inside its contexts. Replace
    # those references while retaining the immutable original 594 module.
    with patch.object(Base, 'TrackCPU', LedgerCPU), patch.object(Base, 'interrupt', vector), \
         patch.object(Base, 'equal', complete), patch.object(J, 'equal', next_equal), \
         patch.object(T.B, 'main_step', main), patch.object(T, 'AuditBus', LedgerBus):
        result = Base.qualify(raw, names=names, limit=limit)
    result.update(stage='strict_parser_mapper_and_ISR', mapper_ledgers=dict(counts),
                  interrupted_own_A_restore_sites=dict(restores),
                  source_SHA256=H(Path(__file__).read_bytes()), base_checker_SHA256=BASE_SHA,
                  literal_5114_5116_5117_and_all_retained_hardware_order=True,
                  A_difference='Only exact82/saved old empty-call sequence replaced byBB/saved; only source-bound vector own-A restores are symbolic.',
                  no_interrupted_A_view_vector_reads=True)
    return result
