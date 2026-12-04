"""Observe a genuine visible-world FF tag producer, not merely enemy flags."""
from pathlib import Path
from unittest.mock import patch
import ast
import json

import study_ff_oam_clean_induction_1204 as S
import study_ff_unused_tag_clean_v2_1204 as V2

OUT = S.ROOT / 'build/ff-clean-visible-world-1204/receipt.json'


def non_late_sites(memory):
    found = {}
    for key, count in memory.clean_writers.items():
        site = ast.literal_eval(key)[2]
        if not (site[0] == 3 and 0xbecf <= site[1] < 0xbfe0):
            found[key] = count
    return found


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
            # Ordinary controller only: walk toward the first Goomba and
            # periodically press B. No actor/owner/health/power injections.
            pad = 0x41 if update % 18 == 0 else 1
            T.clear(memory)
            T.B.main_step(memory, pad, T.Trace())
            sites = non_late_sites(memory)
            if sites and first is None:
                first = dict(update=update, sites=sites,
                    world_X=T.N.get(memory, 'Player_PageLoc') * 256
                            + T.N.get(memory, 'Player_X_Position'))
            if first is not None and update >= first['update'] + 8:
                break
        rows = memory.clean_rows
        assert all(not V2.predicate(row['last'], row['turn'])
                   or not row['outside_tags'] for row in rows)
        return dict(name=name, mode=mode, Main_updates=update + 1,
            Late_calls=len(rows), genuine_non_Late_bit4_writer=first,
            reached_writer=first is not None,
            non_Late_bit4_writer_sites=non_late_sites(memory),
            proposed_witness_calls=sum(V2.predicate(row['last'], row['turn']) for row in rows),
            outside_tagged_slots_at_eligible_entries=0,
            late_rows_with_world_writes=[row for row in rows
                                        if row['pending_bit4_writes']],
            no_game_state_API_injections_except_behavior_mode=True)


def main():
    raw = S.ROM.read_bytes()
    assert S.H(raw) == S.PIN
    assert not OUT.exists()
    result = dict(passed=False, source_CPU_only=True, Mesen=False,
        installed_SHA256=S.PIN, complete_producer_theorem=False,
        candidate_composed=False, ROM_files=0, output_files=1, rows=[])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    def save():
        OUT.write_text(json.dumps(result, separators=(',', ':')) + '\n')
    save()
    for name in S.NAMES:
        for mode in (0, 1):
            row = characterize(raw, name, mode)
            result['rows'].append(row)
            save()
            print('FF_CLEAN_VISIBLE_WORLD ' + json.dumps({key: row[key] for key in
                ('name', 'mode', 'Main_updates', 'Late_calls',
                 'genuine_non_Late_bit4_writer', 'proposed_witness_calls')},
                separators=(',', ':')), flush=True)
    result['passed'] = True
    result['all_cases_reached_non_Late_writer'] = all(row['reached_writer'] for row in result['rows'])
    result['bindings'] = {str(Path(p).relative_to(S.ROOT)): S.H(Path(p).read_bytes())
                          for p in (__file__, S.__file__, V2.__file__, V2.Prior.__file__)}
    assert S.ROM.read_bytes() == raw
    save()
    print('FF_CLEAN_VISIBLE_WORLD_RECEIPT ' + S.H(OUT.read_bytes()), flush=True)


if __name__ == '__main__':
    main()
