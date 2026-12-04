"""Complete the identical CPU stream protocol with an O(1) cursor oracle.

Only the expected cursor calculation changes. Actual CPU execution, each raw
read/map ledger, flags, history, frame grouping and assertions stay literal.
One inherited aggregate; no ROM writer or runtime modification.
"""
import argparse
import ctypes
import inspect
import json
import os
from pathlib import Path
import time

import check_shared_music_long_match_1204 as Q

CORE_SHA = 'cafd0ea654bf749f7e0b28c8cde597aecd57ef1247765bf63cba6e9d46864565'
OLD = 'bank,pc=roots[side];end,_,_=fetch_expected(bank,pc,model.pos)'
NEW = 'bank,pc=roots[side];end=ptr_after(bank,pc,model.pos)'


def protocol():
    assert Q.H(Path(Q.__file__).read_bytes()) == CORE_SHA
    source = inspect.getsource(Q.streams)
    assert source.count(OLD) == 1 and NEW not in source
    replacement = source.replace(OLD, NEW)
    namespace = dict(Q.__dict__)
    exec(compile(replacement, __file__ + ':equivalent_streams', 'exec'), namespace)
    # fetch_expected advances one byte, wrapping C000 to A000 and incrementing
    # the physical bank. Its cursor therefore equals divmod(start+n,8192).
    # Raw reads and mapper events are STILL checked by the original oracle on
    # the at-most-four newly consumed bytes; only the repeated prefix is removed.
    for bank in (0, 38, 63, 100, 126):
        for low in (0, 1, 255, 256, 4095, 8188, 8189, 8190, 8191):
            for n in (0, 1, 2, 3, 4, 255, 8191, 8192, 8193, 16385):
                old, _, _ = Q.fetch_expected(bank, 0xa000 + low, n)
                assert old == Q.ptr_after(bank, 0xa000 + low, n)
    return namespace['streams'], dict(
        passed=True, executed_core_SHA256=CORE_SHA,
        original_function_SHA256=Q.H(source.encode()),
        replacement_function_SHA256=Q.H(replacement.encode()),
        changed_expression=dict(before=OLD, after=NEW),
        cursor_equivalence='Repeated unit-step wrap equals quotient/remainder of initial physical byte offset plus consumed count.',
        oracle_boundary_cases=450, CPU_protocol_assertions_unchanged=True)


def main():
    if os.name == 'nt':
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--ids', type=int, nargs='*')
    args = ap.parse_args()
    fn, proof = protocol()
    raw = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert Q.H(raw) == Q.C.PARENT
    image = Q.C.compose(raw)
    q = json.loads(Q.OUT.read_bytes())
    assert q['parent_SHA256'] == Q.C.PARENT and q['candidate_SHA256'] == Q.C.CANDIDATE
    q.setdefault('stage_provenance', {}).setdefault('original_streams', dict(
        executed_core_SHA256=CORE_SHA, incoming_receipt_SHA256=Q.H(Q.OUT.read_bytes()),
        completed_ids=sorted(int(k) for k in q['stages']['streams'] if k.isdecimal()),
        bindings=dict(q['bindings'])))
    q['cursor_protocol_supplement'] = proof
    q['bindings'].update(Q.bindings())
    q['bindings'][Path(__file__).relative_to(Q.ROOT).as_posix()] = Q.H(Path(__file__).read_bytes())
    def save():
        Q.OUT.write_text(json.dumps(q, separators=(',', ':')) + '\n')
    complete = {int(k) for k in q['stages']['streams'] if k.isdecimal()}
    ids = args.ids if args.ids is not None else sorted(set(range(66)) - complete)
    assert not complete.intersection(ids), ('No completed stream rerun', complete.intersection(ids))
    started = time.monotonic()
    try:
        def flush(identity, result):
            result['executed_protocol'] = 'O1_cursor_equivalent_CPU_streams'
            q['stages']['streams'][identity] = result
            save()
        fn(raw, image, ids, flush)
        q.pop('failure', None)
        q['cursor_protocol_supplement']['completed_ids'] = ids
        q['cursor_protocol_supplement']['elapsed_seconds'] = round(time.monotonic() - started, 2)
        save()
    except Exception as error:
        q['failure'] = dict(stage='O1_streams', type=type(error).__name__, message=str(error))
        save()
        raise
    print('MUSIC_STREAM_SUPPLEMENT ' + json.dumps(dict(passed=True, ids=ids,
        completed_streams=sum(k.isdecimal() for k in q['stages']['streams']),
        receipt_SHA256=Q.H(Q.OUT.read_bytes()))), flush=True)


if __name__ == '__main__':
    main()
