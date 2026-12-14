"""Current DK Jr./Mr Gimmick source attribution with genuine music cache."""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json

import study_cf_main_hot_lag_1214 as Cache
Main = Cache.Main
H = lambda data: sha256(data).hexdigest()


def run(output):
    raw = Main.T.ROM.read_bytes(); rows = []
    with Main.T.context(), patch.object(Main.T.W, 'ControllerBus', Cache.Bus64), \
            patch.object(Main.T.B.Profile, 'normal_nmi', Cache.normal_nmi):
        for name in ('DONKEY KONG JR', 'MR GIMMICK'):
            m = Main.T.Q.P.start(raw, name)
            for _ in range(4): Main.T.B.main_step(m, 0, Main.Calls())
            for phase, pad, warm in (('idle', 0, 0), ('walk', 1, 4), ('B+A', 192, 4)):
                for _ in range(warm): Main.T.B.main_step(m, pad, Main.Calls())
                trace = Main.Calls(); main, nmi = Main.T.B.main_step(m, pad, trace)
                row = dict(name=name, raw_character=Main.T.N.get(m, 'SelectedCharacter'),
                    phase=phase, Main=main, NMI=nmi, minimum_SP=trace.minimum,
                    top_regions=[dict(tag=tag, PC=hex(pc), cycles=count)
                        for (tag, pc), count in trace.regions.most_common(30)],
                    completed=Main.summary(trace.closed, 40), elided=Main.summary(trace.elided, 30))
                rows.append(row)
                print('C1_TRANSPORT_CURRENT ' + json.dumps({key: row[key] for key in ('name', 'raw_character', 'phase', 'Main', 'NMI', 'top_regions')}), flush=True)
    result = dict(passed=True, current_SHA256=H(raw), rows=rows, Mesen=False, ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),
        scope='Actual current eight-bank cold archive/music, genuine named menu/Start and bounded ordinary Main calls; instruction attribution only, no cadence claim.')
    path = output / 'receipt.json'; aggregate = json.loads(path.read_bytes())
    aggregate['current_C1_transport_1214'] = result
    path.write_text(json.dumps(aggregate, indent=2) + '\n')


def nmi_profile(output):
    raw = Main.T.ROM.read_bytes(); T, N = Main.T, Main.T.N; rows = []
    with T.context(), patch.object(T.W, 'ControllerBus', Cache.Bus64), \
            patch.object(T.B.Profile, 'normal_nmi', Cache.normal_nmi):
        for name in ('MR GIMMICK', 'SONIC'):
            m = T.Q.P.start(raw, name)
            for _ in range(4): T.B.main_step(m, 0, Main.Calls())
            normal = N.fork(m); captured = []
            class Capture(T.Trace):
                def run(self, cpu, stop):
                    def watch(c):
                        if T.point(c) == (129, 0xA14D) and not captured:
                            q = N.NesMPU(memory=N.fork(c.memory), pc=c.pc)
                            q.a, q.x, q.y, q.p, q.sp = c.a, c.x, c.y, c.p, c.sp
                            captured.append(q)
                    T.execute(cpu, stop, watch); self.end = T.regs(cpu)
            T.B.main_step(m, 0, Capture()); assert len(captured) == 1
            N.put(normal, NmiDisable=0)
            q = N.NesMPU(memory=normal, pc=0x5B00); q.sp, q.p = 224, 0x31
            for mode, c in (('normal_before_Main', q), ('busy_inside_actual_Main', captured[0])):
                mem = c.memory; stop = c.pc, c.sp; disable = mem[0x139]; family = mem[0x5FFF]
                c.nmi(); trace = Main.Calls(); trace.run(c, stop)
                row = dict(name=name, mode=mode, actual_NmiDisable=disable, actual_FamilyMainCommit=family,
                    handler_cycles=c.processorCycles, instructions_by_bank=dict(trace.banks),
                    top_regions=[dict(tag=tag, PC=hex(pc), cycles=count) for (tag, pc), count in trace.regions.most_common(25)],
                    completed=Main.summary(trace.closed, 30), elided=Main.summary(trace.elided, 10))
                rows.append(row); print('CURRENT_NMI ' + json.dumps(row), flush=True)
    result = dict(passed=True, current_SHA256=H(raw), rows=rows, Mesen=False, ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),
        scope='Separate actual normal NMI before Main and captured busy NMI inside genuine Main. Counts include interrupt entry; no nested inclusive totals added to Main and no physical frame-occupancy claim.')
    path = output / 'receipt.json'; aggregate = json.loads(path.read_bytes())
    aggregate['current_Gimmick_Sonic_NMI_profile_1214'] = result
    path.write_text(json.dumps(aggregate, indent=2) + '\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--nmi-only', action='store_true'); args = ap.parse_args()
    (nmi_profile if args.nmi_only else run)(args.output)
