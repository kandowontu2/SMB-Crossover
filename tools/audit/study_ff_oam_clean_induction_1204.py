"""Observe the current FF palette-clean invariant at genuine Main boundaries.

This is a bounded source execution census, not a complete producer theorem.
It neither changes the ROM nor treats arbitrary stale callback input as clean.
The proposed fast path and its static admission proof remain separate gates.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json

import check_shared_empty_sfx_mix_1202 as T

ROOT = Path(__file__).resolve().parents[2]
ROM = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PIN = 'c6dd7b4d91c5eb5b928efbcbfa92ec5c504931880c5490a8bed6c3e44194e4ba'
OUT = ROOT / 'build/ff-oam-clean-observation-1204/receipt.json'
H = lambda value: sha256(value).hexdigest()
NAMES = ('FF FIGHTER', 'FF WHITE MAGE', 'FF BLACK MAGE', 'FF THIEF')


class Bus(T.AuditBus):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.clean_observe = False
        self.clean_writers = Counter()
        self.clean_rows = []
        self.clean_pending = Counter()

    def __setitem__(self, key, value):
        if isinstance(key, int) and getattr(self, 'clean_observe', False):
            address = key & 0x7ff if 0 <= key < 0x2000 else key
            if 0x202 <= address < 0x300 and address % 4 == 2 and value & 0x10:
                where = getattr(self, 'audit_fetch', None)
                self.clean_writers[str(where)] += 1
                self.clean_pending[(str(where), address)] += 1
        return super().__setitem__(key, value)


class Cpu(T.AuditCPU):
    def step(self):
        memory = self.memory
        if getattr(memory, 'clean_observe', False) and T.point(self) == (3, 0xbecf):
            turn = list.__getitem__(memory, 0x7ff8)
            last = T.N.get(memory, 'SmFreezeLastBlue')
            first, used = memory[0x6c08], memory[0x6c0a]
            outside = [offset for offset in range(0, 256, 4)
                       if ((offset - first) & 255) >= used
                       and memory[0x202 + offset] & 0x10]
            witness = 1 <= turn <= 5 and 0x80 <= last <= 0x85
            assert not (witness and outside), ('Clean witness has stale unused tags',
                                              turn, last, first, used, outside)
            memory.clean_rows.append(dict(turn=turn, last=last, first=first,
                used=used, witness=witness, outside_tags=outside,
                pending_bit4_writes=sum(memory.clean_pending.values()),
                outside_writer_sites=sorted({where for (where, at) in memory.clean_pending
                    if ((at - 0x202 - first) & 255) >= used})))
            memory.clean_pending.clear()
        if getattr(memory, 'clean_observe', False) and T.point(self) == (3, 0xbfd5):
            assert not any(memory[0x202 + i] & 0x10 for i in range(0, 256, 4)), \
                'The existing completed Paint must clear every bit4'
            memory.clean_pending.clear()
        return super().step()


def characterize(raw, name, mode):
    with T.context(), patch.object(T.W, 'ControllerBus', Bus), \
            patch.object(T.N, 'NesMPU', Cpu), \
            patch.object(T.Q.P.O.UI.F, 'NesMPU', Cpu):
        memory = T.Q.P.start(raw, name)
        T.N.put(memory, CrossoverBehaviorVersion=mode)
        memory.clean_observe = True
        flags = set()
        phases = [('idle', 0)] * 4 + [('Right', 1)] * 24
        phases += [('attack', 0x41 if i % 10 == 0 else 1) for i in range(24)]
        phases += [('powered_API', p) for p in (0, 0x40, 0, 0x48, 0, 0x44)]
        phases += [('powered_follow', 0)] * 12
        for phase, pad in phases:
            if phase == 'powered_API':
                T.N.put(memory, FfPower=2, FfEarned=2, PlayerStatus=2)
            T.B.main_step(memory, pad, T.Trace())
            flags.add(tuple(T.N.get(memory, 'Enemy_Flag', i) for i in range(6)))
        rows = memory.clean_rows
        return dict(name=name, mode=mode, Main_updates=len(phases),
            Late_calls=len(rows), clean_witness_calls=sum(r['witness'] for r in rows),
            rows=rows, bit4_writer_sites=dict(memory.clean_writers),
            enemy_flag_states=sorted(flags),
            scope='Genuine cold/menu/Start then controller Main updates; explicit powered-state API inputs are labeled. No native cadence or arbitrary-callback proof.')


def main():
    raw = ROM.read_bytes()
    assert H(raw) == PIN
    if OUT.exists():
        previous = json.loads(OUT.read_bytes())
        assert not previous['passed'] and not previous['rows'], 'Only retry a failed, empty observation'
    result = dict(passed=False, source_CPU_only=True, Mesen=False,
        installed_SHA256=PIN, ROM_files=0, output_files=1, rows=[],
        complete_producer_theorem=False, proposed_fast_path_installed=False)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    def save():
        OUT.write_text(json.dumps(result, separators=(',', ':')) + '\n')
    save()
    for name in NAMES:
        for mode in (0, 1):
            row = characterize(raw, name, mode)
            result['rows'].append(row)
            save()
            print('FF_CLEAN_OBSERVATION ' + json.dumps({k: row[k] for k in
                ('name', 'mode', 'Main_updates', 'Late_calls', 'clean_witness_calls')},
                separators=(',', ':')), flush=True)
    assert ROM.read_bytes() == raw
    result['passed'] = True
    result['bindings'] = {str(Path(p).relative_to(ROOT)): H(Path(p).read_bytes())
                          for p in (__file__, T.__file__)}
    save()
    print('FF_CLEAN_OBSERVATION_RECEIPT ' + H(OUT.read_bytes()), flush=True)


if __name__ == '__main__':
    main()
