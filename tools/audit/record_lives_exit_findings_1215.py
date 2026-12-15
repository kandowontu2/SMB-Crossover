"""Retain compact actual exit timings and the source-only C108 reader proof."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = '9e7b32ae8ad8594a15bb86fd3f0ee286144f39e84356c56bb2c9b4a4871cb068'
H = lambda b: sha256(b).hexdigest()
D = lambda q: H(json.dumps(q, sort_keys=True, separators=(',', ':')).encode())


def run(output):
    assert output.resolve() == (ROOT / 'build/global-lag-1214').resolve()
    ledger = json.loads((output / 'dispatch.json').read_bytes())
    row = ledger['Lives_exit_CPU_profile_1215'][BASE]['MR GIMMICK']
    assert row['passed'] and row['native_execution']['ROM_SHA256'] == BASE
    profiler = ROOT / 'tools/audit/profile_lives_exit_native_1215.py'
    assert H(profiler.read_bytes()) == row['source_SHA256']
    p = row['profile']
    assert not p['open'] and p['armed']
    calls = p['music_host_calls']
    longest = max(calls, key=lambda q: q['cycles_before_return'])
    suppression = max(p['NMI_suppression'], key=lambda q: q['cycles'])
    pages = p['decode_pages']
    assert [q['page'] for q in pages] == [22, 24, 25, 23, 29, 40]
    assert [q['slot'] for q in pages] == list(range(6))
    assert longest['cycles_before_return'] == 78272 and suppression['cycles'] == 78269
    functions = [q for q in p['functions'] if q['name'].startswith('GimmickDecodePage:')]
    assert len(functions) == 6
    source_path = 'build/ff-main-hot-lag-1214/receipt.json'
    source_ledger = json.loads((ROOT / source_path).read_bytes())
    namespace = 'JointC108_tail_reader_exclusion_1215'
    reader = source_ledger[namespace]
    grant = json.loads((ROOT / 'docs/qa/allocations/jay-lives-c108-tail-1215.json').read_bytes())
    assert reader['passed'] and reader['source_only']
    # The grant's original digest retains the producer's insertion order.
    reader_digest = H(json.dumps(reader, separators=(',', ':')).encode())
    assert reader_digest == grant['reader_exclusion']['canonical_receipt_SHA256']
    for path, digest in reader['bindings'].items():
        assert H((ROOT / path).read_bytes()) == digest, path
    result = dict(schema='lives-exit-and-loader-source-study-1215/v1',
        source_SHA256=H(Path(__file__).read_bytes()), Mesen_invoked_here=False,
        native_exit=dict(observed_ROM_SHA256=BASE, actor='MR GIMMICK',
            profiler_source=profiler.relative_to(ROOT).as_posix(), profiler_SHA256=row['source_SHA256'],
            native_execution=row['native_execution'], aggregate_receipt_SHA256=D(row),
            first_stage_music_host=longest, longest_NMI_suppression=suppression,
            cold_cache_pages=pages, decode_page_spans=functions,
            decoder_cycles_including_native_interrupt_environment=sum(q['cycles'] for q in functions),
            stage_Main_costs=row['stage_Main_costs'], controller_frame_phases=row['controller_frame_phases'],
            conclusion='Actual initial stage music host suppresses NMI for 78,269 cycles while six score pages are decoded. This is separate from actor cold loading and intentional lives timing. No fix installed by this study.'),
        C108_source_only_reader_proof=dict(aggregate=source_path, namespace=namespace,
            canonical_receipt_SHA256=reader_digest, sorted_receipt_SHA256=D(reader), receipt=reader,
            production_qualified=False, installed=False),
        scope='Retains actual observed9e7 native findings and independently source-bound grant evidence. No fresh101 roster run, visible cooperative loader, music-prewarm, zero-lag or full-stage claim.')
    (output / 'lives-exit-and-loader-source-study-1215.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(native_exit=True, NMI_off_cycles=78269, pages=6, source_only_grant_proof=True)), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--output', required=True, type=Path)
    run(p.parse_args().output)
