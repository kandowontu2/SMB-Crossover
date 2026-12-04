"""Append genuine first-enemy FF clean-tag observations to one small receipt.

Keeps the frozen opening observation intact. Both proposed witnesses are
reported; neither sampled trace is described as a producer-closure theorem.
"""
import json
from pathlib import Path
from unittest.mock import patch

import study_ff_oam_clean_induction_1204 as S


def characterize(raw, name, mode):
    T = S.T
    with T.context(), patch.object(T.W, 'ControllerBus', S.Bus), \
            patch.object(T.N, 'NesMPU', S.Cpu), \
            patch.object(T.Q.P.O.UI.F, 'NesMPU', S.Cpu):
        memory = T.Q.P.start(raw, name)
        T.N.put(memory, CrossoverBehaviorVersion=mode)
        memory.clean_observe = True
        first = None
        for update in range(280):
            T.B.main_step(memory, 1 if first is None else 0, T.Trace())
            flags = [T.N.get(memory, 'Enemy_Flag', i) for i in range(6)]
            if first is None and any(flags):
                first = dict(update=update, flags=flags,
                    world_X=T.N.get(memory, 'Player_PageLoc') * 256
                            + T.N.get(memory, 'Player_X_Position'))
            if first is not None and update >= first['update'] + 8:
                break
        assert first is not None, ('Natural first enemy was not reached', name, mode)
        for pad in (0x40, 0, 0, 0x48, 0, 0, 0x44, 0, 0, 0):
            T.B.main_step(memory, pad, T.Trace())
        rows = memory.clean_rows
        stronger = lambda row: ((row['last'] ^ 0x80) < 6
            and bool((row['last'] ^ 0x80)
                     or (row['turn'] if row['turn'] < 6 else 0)))
        assert all(not stronger(row) or not row['outside_tags'] for row in rows)
        return dict(name=name, mode=mode, first_genuine_enemy=first,
            Main_updates=update + 11, Late_calls=len(rows),
            old_witness_calls=sum(row['witness'] for row in rows),
            stronger_publisher_history_witness_calls=sum(stronger(row) for row in rows),
            rows=rows, bit4_writer_sites=dict(memory.clean_writers),
            no_enemy_owner_or_power_state_injection=True)


def main():
    raw = S.ROM.read_bytes()
    assert S.H(raw) == S.PIN
    result = json.loads(S.OUT.read_bytes())
    assert result['passed'] and not result.get('occupied_rows')
    assert result['bindings'][str(Path(S.__file__).relative_to(S.ROOT))] == S.H(Path(S.__file__).read_bytes())
    result['passed'] = False
    result['occupied_rows'] = []
    def save():
        S.OUT.write_text(json.dumps(result, separators=(',', ':')) + '\n')
    save()
    for name in S.NAMES:
        for mode in (0, 1):
            row = characterize(raw, name, mode)
            result['occupied_rows'].append(row)
            save()
            print('FF_CLEAN_OCCUPIED ' + json.dumps({key: row[key] for key in
                ('name', 'mode', 'Main_updates', 'Late_calls', 'first_genuine_enemy',
                 'old_witness_calls', 'stronger_publisher_history_witness_calls')},
                separators=(',', ':')), flush=True)
    result['passed'] = True
    result['occupied_source_SHA256'] = S.H(Path(__file__).read_bytes())
    result['complete_producer_theorem'] = False
    assert S.ROM.read_bytes() == raw
    save()
    print('FF_CLEAN_OCCUPIED_RECEIPT ' + S.H(S.OUT.read_bytes()), flush=True)


if __name__ == '__main__':
    main()
