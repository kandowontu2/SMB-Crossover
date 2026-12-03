"""UNQUALIFIED current WWF side-route Main cost/continuation study.

Candidates and captures remain in memory.  This stage does not qualify the
lease, arbitrary public inputs, dead stack history, or changed-cut interrupts.
Every hardware write is retained or matched against the exact side A-map
sequence; there is no whole-mapper filter.
"""
import argparse
from collections import Counter
import ctypes
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import compose_shared_wwf_side_forward_1203 as C
import check_shared_empty_sfx_mix_1202 as T

ROOT = Path(__file__).resolve().parents[2]
H = lambda data: sha256(data).hexdigest()
WWF = ('HULK HOGAN', 'TED DIBIASE', 'BAM BAM BIGELOW', 'HONKY TONK MAN',
       'RANDY SAVAGE', 'ANDRE THE GIANT')
CONTROLS = ('MARIO', 'MINI MARIO', 'BASS', 'SONIC', 'FF FIGHTER', 'PRINCE PERSIA',
            'LEONARDO', 'MICHELANGELO', 'DONATELLO', 'RAPHAEL')


class MainTrace:
    def __init__(self):
        self.end = None
        self.windows = []
        self.counts = Counter()
        self.minimum = 255

    def run(self, c, stop):
        m = c.memory
        active = None
        for _ in range(2500000):
            self.minimum = min(self.minimum, c.sp)
            if active is not None and (c.pc, c.sp) == active['stop']:
                active['end'] = len(m.joint_io_writes)
                active['return'] = T.regs(c)
                self.windows.append(active)
                active = None
            if (c.pc, c.sp) == stop:
                assert active is None
                self.end = T.regs(c)
                m.joint_last_Main = self.end
                if not hasattr(m, 'wwf_side_Main_traces'):
                    m.wwf_side_Main_traces = []
                m.wwf_side_Main_traces.append(self)
                return
            point = T.point(c)
            if point[0] in (0xF7, 0xF8, 0xFD, 0xFF) and c.pc == 0xE497:
                assert active is None
                active = dict(begin=len(m.joint_io_writes),
                    stop=(int.from_bytes(T.peek(m, 0x101+c.sp, 0x103+c.sp), 'little')+1, c.sp+2),
                    owner=list.__getitem__(m, 0x6002),
                    roster=list.__getitem__(m, 0x5FE8)&7,
                    marker=list.__getitem__(m, 0x1FA),
                    saved_A=m.rawtags[1], input=T.regs(c))
            if point == (0xD9, 0xA504):
                self.counts['WWF_roster_gate'] += 1
            if point == (0xD9, 0xA510):
                self.counts['WWF_native_forward'] += 1
            if point == (0xD9, 0xA976):
                self.counts['portrait_funder'] += 1
            if point == (0xD9, 0xAAE7):
                self.counts['Box_funder'] += 1
            if m[c.pc] == 0xCE:
                self.counts['DECabs'] += 1
            c.step()
        raise AssertionError(('WWF Main bound', T.point(c), c.sp, stop))


def hardware(a, z, traces, label):
    old, new = tuple(a.joint_io_writes), tuple(z.joint_io_writes)
    assert len(traces[0].windows) == len(traces[1].windows), (label, 'Native side-call count')
    before = [0, 0]
    fast = 0
    for wa, wz in zip(traces[0].windows, traces[1].windows):
        assert {k: v for k, v in wa.items() if k not in ('begin', 'end')} == {
               k: v for k, v in wz.items() if k not in ('begin', 'end')}, (label, 'Complete side boundary')
        assert old[before[0]:wa['begin']] == new[before[1]:wz['begin']], (label, 'Literal pre-side hardware')
        left, right = old[wa['begin']:wa['end']], new[wz['begin']:wz['end']]
        if wa['owner'] == 29 and wa['roster'] < 6 and wa['marker'] != 0x84:
            expected_old = (0xA1, 0xD9, 0xCF, 0xD7, 0xE0, 0xD7, 0xFE, 0xCF, wa['saved_A'])
            expected_new = (0xA1, 0xD9, 0xFE, wa['saved_A'])
            assert left == tuple((0x5115, value) for value in expected_old), (label, 'Exact old side A transport', left)
            assert right == tuple((0x5115, value) for value in expected_new), (label, 'Exact new side A transport', right)
            fast += 1
        else:
            assert left == right, (label, 'Literal slow side hardware')
        before = wa['end'], wz['end']
    assert old[before[0]:] == new[before[1]:], (label, 'Literal post-side hardware')
    assert traces[1].counts['WWF_native_forward'] == fast
    return fast


def equal(a, z, label, endpoints=None, traces=None):
    assert T.J.state(a) == T.J.state(z), (label, 'Full state/private RAM/mapper endpoints')
    assert T.peek(a, 0x100, 0x17B) == T.peek(z, 0x100, 0x17B), (label, 'All native0100..017A')
    if endpoints is not None:
        assert endpoints[0] == endpoints[1], (label, 'Full AXYP/PC/SP')
        sp = endpoints[0][4]
        assert T.peek(a, 0x101+sp, 0x200) == T.peek(z, 0x101+sp, 0x200), (label, 'True live frame')
    else:
        # This frozen cold factory returns a memory object, without retaining
        # the constructor CPU registers/SP.  Do not manufacture an endpoint;
        # every measured/warm Main below supplies its actual captured CPU.
        assert traces is None, (label, 'Only cold setup lacks a CPU endpoint')
    assert a.joint_reads == z.joint_reads and a.ppu_log == z.ppu_log, (label, 'Ordered input/PPU')
    assert a.joint_oam_dma == z.joint_oam_dma and a.ram_writes == z.ram_writes, (label, 'OAM/private writes')
    assert not a.blocked and not z.blocked
    if traces is None:
        assert a.joint_io_writes == z.joint_io_writes, (label, 'Literal cold hardware')
        return 0
    return hardware(a, z, traces, label)


def mains(raw, names=WWF, warm_updates=16, updates=2):
    image = C.compose(raw)
    rows = []
    with T.context():
        for name in names:
            # The frozen start factory includes real setup Main updates.
            # Capture those too; their removed side transports are subject to
            # the same exact witness, not an artificial cold-I/O exception.
            with patch.object(T.Q.P.E, 'Cold', MainTrace):
                models = [T.Q.P.start(data, name) for data in (raw, image)]
            cold_traces = []
            for m in models:
                combined = MainTrace()
                for trace in m.wwf_side_Main_traces:
                    combined.windows.extend(trace.windows)
                    combined.counts.update(trace.counts)
                combined.end = m.joint_last_Main
                cold_traces.append(combined)
            equal(*models, (name, 'Independent genuine cold/menu/Start'),
                  endpoints=tuple(q.end for q in cold_traces), traces=cold_traces)
            samples = []
            for phase, pad, count in (('warm', 0, warm_updates), ('idle', 0, updates), ('Right', 1, updates)):
                for age in range(count):
                    traces = [MainTrace(), MainTrace()]
                    costs = []
                    for m, trace in zip(models, traces):
                        T.clear(m)
                        costs.append(T.B.main_step(m, pad, trace))
                    label = name, phase, age
                    fast = equal(*models, label, endpoints=tuple(t.end for t in traces), traces=traces)
                    assert costs[0][1] == costs[1][1], (label, 'Unchanged actual NMI cost')
                    assert traces[0].counts['DECabs'] == traces[1].counts['DECabs'], (label, 'Inherited py65 DEC timing cancels')
                    if phase != 'warm':
                        samples.append(dict(phase=phase, age=age, Main=[q[0] for q in costs],
                            NMI=costs[0][1], saved=costs[0][0]-costs[1][0], fast_side_calls=fast,
                            old_counts=dict(traces[0].counts), new_counts=dict(traces[1].counts),
                            minimum_SP=[t.minimum for t in traces]))
            row = dict(name=name, warm_updates=warm_updates, paired_Main=warm_updates+2*updates,
                measured_Main=len(samples), samples=samples,
                saved_histogram=dict(Counter(q['saved'] for q in samples)))
            rows.append(row)
            print('WWF_SIDE_MAIN '+json.dumps(row, separators=(',', ':')), flush=True)
    return dict(passed=True, stage='source_Main_cost_and_endpoints_only', source_CPU_only=True,
        parent_SHA256=H(raw), candidate_SHA256=H(image), rows=rows,
        paired_Main=sum(row['paired_Main'] for row in rows),
        measured_Main=sum(row['measured_Main'] for row in rows),
        exact_all_native0100_017A_all33SMC_live_frame_private_RAM_and_retained_IO=True,
        exact_each_old_and_new_side_A_transaction_sequence=True,
        no_dead_history_or_ISR_qualification_claim=True,
        candidate_qualified=False, Mesen=False, output_files=0, ROM_copies=0,
        sources={Path(p).resolve().relative_to(ROOT).as_posix(): H(Path(p).read_bytes())
                 for p in (__file__, C.__file__, T.__file__)})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--names', nargs='+', default=list(WWF))
    parser.add_argument('--warm', type=int, default=16)
    parser.add_argument('--updates', type=int, default=2)
    args = parser.parse_args()
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    raw = T.ROM.read_bytes()
    print('WWF_SIDE_MAINS '+json.dumps(mains(raw, args.names, args.warm, args.updates), separators=(',', ':')), flush=True)
