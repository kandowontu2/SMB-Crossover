"""Revalidate the frozen V3 status overlay on C55, entirely in memory.

The one aggregate retains failures. This is CPU/source execution, not Mesen,
hardware-DMA, performance, full IRQ, or delivery qualification.
"""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace
from unittest.mock import patch

import compose_area_music_1211 as Area
import compose_legacy_area_music_1211 as Legacy
import compose_ryu_class_fast_1211 as Fast
import patch_ryu_status_return_bank_v3_1211 as Overlay
import check_ryu_status_return_bank_v2_1211 as ReturnCheck
import review_ryu_status_lifetime_1211 as Lifetime

ROOT, H = Fast.ROOT, Fast.H
OUT = ROOT / 'build/ryu-status-music-1212/receipt.json'
T, CPU, R = Lifetime.T, Lifetime.CPU, Lifetime.R
CURRENT = 'a5679b5b'
STAGES = ('world', 'status', 'menu', 'retire', 'star')


def bindings():
    result = {}
    for module in tuple(sys.modules.values()):
        value = getattr(module, '__file__', None)
        if not value:
            continue
        path = Path(value).resolve()
        if path.is_relative_to(ROOT) and path.suffix == '.py':
            result[path.relative_to(ROOT).as_posix()] = H(path.read_bytes())
    return result


def images():
    installed = Legacy.Joint.ROM.read_bytes()
    assert H(installed).startswith(CURRENT), ('Current read-only identity', H(installed))
    area = Legacy.inverse(installed)
    parent = Area.inverse(area)
    assert H(parent) == Fast.PARENT
    fast = Fast.compose(parent)
    assert Fast.inverse(fast) == parent
    patched = Overlay.apply(fast)
    assert Overlay.inverse(patched) == fast
    dw = Fast.program()['symbols']['JDwTracks']
    image = Legacy.apply_tables(Area.apply_tables(patched, dw_table=dw))
    restored = Overlay.inverse(Legacy.apply_tables(Area.apply_tables(image, True, dw_table=dw), True))
    assert restored == fast
    assert len(image) == len(installed) and image[:16] == installed[:16]
    assert image[1048592:] == installed[1048592:]
    return installed, image, dict(
        installed_SHA256=H(installed), ff_class_parent_SHA256=H(parent),
        specialized_C55_SHA256=H(fast), patched_pre_area_SHA256=H(patched),
        candidate_SHA256=H(image), relocated_JDwTracks=dw,
        FF_class_playlists_preserved=True, area_and_legacy_tables_reapplied=True,
        inverse_exact=True, header_CHR_and_ROM_size_unchanged=True,
        overlay=[dict(bank=row['bank'], PC=row['PC'], before=row['before'].hex(),
                      after=row['after'].hex()) for row in Overlay.plan()],
        funding=Overlay.funding())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', choices=STAGES, action='append')
    args = ap.parse_args()
    chosen = args.stage or STAGES
    q = json.loads(OUT.read_bytes()) if OUT.exists() else dict(stages={}, attempts=[])
    q.update(passed=False, writer_stopped=False, source_only=True, Mesen=False,
             ROM_files=0, Downloads_writes=0, no_new_downloads=True,
             scope='Frozen V3 return/late-play overlay on specialized C55; actual source status/menu/retire/powered-Star and world-effects fixtures. No native, DMA, IRQ, timing, lag, full-stage, or controller-earned Star claim.')
    before = bindings()
    q['bindings'] = before
    OUT.parent.mkdir(parents=True, exist_ok=True)

    def save():
        OUT.write_text(json.dumps(q, separators=(',', ':')) + '\n')

    save()
    try:
        raw, image, identity = images()
        if q.get('identity'):
            assert q['identity'] == identity, 'Resumed candidate changed'
        q['identity'] = identity
        # The frozen suite resolves these APIs through module globals. Only
        # in-process references change; every historical source stays literal.
        adapter = SimpleNamespace(**{name: getattr(Fast, name) for name in dir(Fast) if not name.startswith('__')})
        adapter.authority, adapter.RETIRED = Fast.V1.authority, Fast.V1.RETIRED
        stages = dict(world=ReturnCheck.world, status=Lifetime.actual_status,
                      menu=R.menu, retire=Lifetime.retire, star=Lifetime.star)
        with ExitStack() as stack:
            for module in (Lifetime, R, ReturnCheck):
                stack.enter_context(patch.object(module, 'C', adapter))
            stack.enter_context(patch.object(adapter, 'parent', lambda: raw, create=True))
            stack.enter_context(T.context())
            stack.enter_context(patch.object(T.N, 'NesMPU', CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F, 'NesMPU', CPU))
            stack.enter_context(patch.object(T.B.Profile, 'normal_nmi', T.normal_nmi))
            for stage in chosen:
                started = time.monotonic()
                try:
                    result = stages[stage](raw, image)
                    result['source_seconds'] = round(time.monotonic() - started, 3)
                    q['stages'][stage] = result
                    q['attempts'].append(dict(stage=stage, passed=True))
                    print('RYU_1212_STAGE ' + stage + ' PASS', flush=True)
                except BaseException as error:
                    failure = dict(stage=stage, passed=False, error=repr(error),
                                   traceback=traceback.format_exc(),
                                   source_seconds=round(time.monotonic() - started, 3))
                    q['stages'][stage] = failure
                    q['attempts'].append(failure)
                    print('RYU_1212_STAGE ' + stage + ' FAIL ' + repr(error), flush=True)
                finally:
                    CPU.watch = CPU.recorder = None
                    save()
        assert all(H((ROOT / name).read_bytes()) == digest for name, digest in before.items())
        q.update(bindings_unchanged_at_end=True, source_review_complete=set(STAGES) <= set(q['stages']))
        q['passed'] = q['source_review_complete'] and all(row['passed'] for row in q['stages'].values())
    except BaseException as error:
        q['failure'] = dict(error=repr(error), traceback=traceback.format_exc())
        raise
    finally:
        CPU.watch = CPU.recorder = None
        q['writer_stopped'] = True
        save()
        print('RYU_1212_RECEIPT ' + H(OUT.read_bytes()), flush=True)
    return 0 if q['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
