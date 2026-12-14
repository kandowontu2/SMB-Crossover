"""CF private-tail optimization over delivered compressed/art-repaired6e72.

Decode the actual stored6502 archive, edit only the private typed tail and
re-encode its fifteen pages. Art950..958 stays literal. Before/after archive
journals fit in the existing aggregate; inverse never reads installed parent.
No ROM, emulator, art-file or install writer.
"""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import base64
import json

import compose_cf_chr_repair_1214 as Repair
import compose_cf_private_tail_lag_1214 as Old

T, N, Profile = Old.T, Old.N, Old.Profile
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'build/ff-main-hot-lag-1214'
PARENT = '6e72d37eaa4140659b842123851a6d41f59d367a19c0b08c7c9b12c3f91cd0db'
PARENT_PAYLOAD = '970a699c34c98499c4aa8e6e96d79fcfced8ba50d3dd9372e783c588d593ea4f'
PARENT_ARCHIVE = '66eb489f08780144efb9ac596322cbe1b762aa43b04164c1039e4628a601ac02'
AT, ARCHIVE_BYTES, PAYLOAD_BYTES = 2006032, 15360, 24576
ENTRY, TAIL = 8192 + 0x1F91, 8192 + 0x1FF0
CODE = bytes.fromhex('a9038d45018d1551ad6a016cecc2')
COOKIE_SITES = (573373, 642966)
H = lambda data: sha256(data).hexdigest()


@lru_cache(None)
def decode(archive):
    return Repair.decode_payload(bytes(archive))


def edits():
    return ((ENTRY, bytes.fromhex('4c0bca'), bytes.fromhex('4cf0df')),
            (TAIL, bytes(14), CODE))


def payload_transform(payload, reverse=False):
    payload = bytes(payload)
    assert len(payload) == PAYLOAD_BYTES and len(CODE) == 14
    normalized = bytearray(payload)
    states = []
    for at, old, new in edits():
        actual = payload[at:at + len(old)]
        assert actual in (old, new), ('Foreign CF packed-tail envelope', at, actual.hex())
        states.append(actual == new)
        normalized[at:at + len(old)] = old
    assert len(set(states)) == 1, ('Partial CF decoded tail', states)
    assert H(normalized) == PARENT_PAYLOAD
    if not reverse:
        for at, old, new in edits():
            normalized[at:at + len(new)] = new
    return bytes(normalized)


def cookie(payload):
    version = 6 if H(payload) == PARENT_PAYLOAD else 7
    return bytes((0xA7, 0x1F, 0, version)) + sha256(payload).digest()[:12]


def frozen_archive(payload):
    for path in (ROOT / 'docs/qa/cf-packed-tail-lag-1214.json', OUT / 'receipt.json'):
        if not path.exists():
            continue
        report = json.loads(path.read_bytes())
        row = report.get('CF_packed_tail_recipe', report.get('recipe', report))
        if row.get('source_SHA256') != H(Path(__file__).read_bytes()):
            continue
        for item in row.get('archives', []):
            if item['payload_SHA256'] == H(payload):
                archive = base64.b64decode(item['base64'], validate=True)
                assert len(archive) == ARCHIVE_BYTES and H(archive) == item['archive_SHA256']
                assert decode(archive) == payload, 'Frozen archive journal actual6502 decode'
                return archive
    return None


@lru_cache(None)
def packed(payload, output=str(OUT)):
    payload = bytes(payload)
    archive = frozen_archive(payload)
    if archive is None:
        row = Repair.Stream.layout(payload, Path(output))
        archive = row['archive']
        assert decode(archive) == payload, 'New archive actual6502 roundtrip'
    if H(payload) == PARENT_PAYLOAD:
        assert H(archive) == PARENT_ARCHIVE, 'Exact deterministic installed parent codec'
    return bytes(archive)


def transform(raw, reverse=False, output=str(OUT)):
    raw = bytes(raw)
    assert len(raw) == 2097168
    archive = raw[AT:AT + ARCHIVE_BYTES]
    payload = decode(archive)
    parent_payload = payload_transform(payload, True)
    candidate_payload = payload_transform(parent_payload)
    actual_version = 6 if payload == parent_payload else 7
    assert payload in (parent_payload, candidate_payload)
    expected = cookie(payload)
    for site in COOKIE_SITES:
        assert raw[site:site + 16] == expected
    target = parent_payload if reverse else candidate_payload
    if target == payload:
        result = raw
    else:
        image = bytearray(raw)
        image[AT:AT + ARCHIVE_BYTES] = packed(target, output)
        for site in COOKIE_SITES:
            image[site:site + 16] = cookie(target)
        result = bytes(image)
    assert result[AT + ARCHIVE_BYTES:] == raw[AT + ARCHIVE_BYTES:], 'Repaired art950..958 and later owners'
    assert result[1048592:AT] == raw[1048592:AT], 'All earlier art/music'
    if reverse:
        assert H(result) == PARENT
    elif actual_version == 6:
        assert H(raw) == PARENT
    return result


def compose(raw, output=str(OUT)):
    return transform(raw, False, output)


def inverse(image, output=str(OUT)):
    return transform(image, True, output)


def normal(m):
    state = list(T.J.state(m))
    private = [bytearray(v) for v in state[3]]
    for at, old, new in edits():
        private[1 + at // 8192][at % 8192:at % 8192 + len(old)] = old
    private[2][0x1FE3] = 6
    private[2][0x1FE4:0x1FF0] = bytes.fromhex(PARENT_PAYLOAD)[:12]
    private[2][0x2EF:0x2F1] = bytes(2)
    state[3] = tuple(map(bytes, private))
    return tuple(state)


def recipe(raw, image, output):
    archives = []
    for source in (raw, image):
        archive = source[AT:AT + ARCHIVE_BYTES]
        payload = decode(archive)
        archives.append(dict(payload_SHA256=H(payload), archive_SHA256=H(archive),
                             base64=base64.b64encode(archive).decode()))
    assert H(raw) == PARENT and inverse(image, str(output)) == raw
    assert compose(raw, str(output)) == image and compose(image, str(output)) == image and inverse(raw, str(output)) == raw
    a, b = (decode(source[AT:AT + ARCHIVE_BYTES]) for source in (raw, image))
    changed = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    assert all(any(at <= i < at + len(old) for at, old, new in edits()) for i in changed)
    return dict(passed=True, source_only=True, Mesen=False, ROM_files=0,
                parent_SHA256=H(raw), candidate_SHA256=H(image), archives=archives,
                parent_payload_SHA256=H(a), candidate_payload_SHA256=H(b),
                parent_cookie=cookie(a).hex(), candidate_cookie=cookie(b).hex(),
                version=7, decoded_changed_bytes=len(changed), decoded_edits=[dict(offset=at,before=old.hex(),after=new.hex())for at,old,new in edits()],
                repaired_body_and_shot_literal=True, all_non_CF_CHR_literal=True,
                exact_inverse_6e72=True, idempotent_forward_inverse=True,
                output_root=str(output.relative_to(ROOT)), active_output_files=1, transient_files=2,
                source_SHA256=H(Path(__file__).read_bytes()),
                dependency_SHA256={Path(p).name:H(Path(p).read_bytes()) for p in (Repair.__file__, Repair.Stream.__file__, Old.__file__, Profile.__file__)})


def run(output, stage):
    raw = T.ROM.read_bytes()
    assert H(raw) == PARENT
    image = compose(raw, str(output))
    path = output / 'receipt.json'
    aggregate = json.loads(path.read_bytes())
    q = recipe(raw, image, output)
    aggregate['CF_packed_tail_recipe'] = q
    def save():
        path.write_text(json.dumps(aggregate, separators=(',', ':')) + '\n')
    save()
    print('CF_PACKED_TAIL_CANDIDATE', q['candidate_SHA256'], q['candidate_payload_SHA256'], q['candidate_cookie'], flush=True)
    if stage == 'recipe':
        return
    trial = dict(passed=False, source_only=True, Mesen=False, ROM_files=0,
                 parent_SHA256=H(raw), candidate_SHA256=H(image), families=[])
    aggregate['CF_packed_tail_trial'] = trial
    save()
    with T.context(), patch.object(T.W, 'ControllerBus', Old.Guard), patch.object(N, 'NesMPU', Old.CPU), \
         patch.object(T.Q.P.O.UI.F, 'NesMPU', Old.CPU), patch.object(T.B.Profile, 'normal_nmi', Profile.normal_nmi):
        for name in ('BURNS', 'SMITH', 'IRON', 'BEANS'):
            pair = [T.Q.P.start(source, name) for source in (raw, image)]
            cold_reads = [m.ppu_reads for m in pair]
            # The repacked bank2 stream has a different compressed byte count.
            # This simulator-only lifetime statistic is reset at the warm
            # comparison boundary; hardware cursor/buffer/maps stay exact.
            for m in pair:
                m.ppu_reads = 0
            left, right = normal(pair[0]), normal(pair[1])
            assert left == right, (name, 'Current repaired cold state',
                                  [(i,repr(a)[:100],repr(b)[:100])for i,(a,b)in enumerate(zip(left,right))if a!=b])
            for m in pair:
                m.cf_guard = True
                m.ram[2][0x2EF:0x2F1] = bytes.fromhex('9357')
            costs, calls = Counter(), Counter()
            minimum = [255, 255]
            for phase, pad in (('idle',0), ('walk',1), ('attack',64), ('B+A',192), ('release',0)):
                for tick in range(4):
                    for m in pair:
                        T.clear(m)
                    traces = [Old.Trace(False), Old.Trace(True)]
                    clocks = [T.B.main_step(m, pad, trace) for m, trace in zip(pair, traces)]
                    assert normal(pair[0]) == normal(pair[1]), (name, phase, tick, 'Retained state')
                    assert traces[0].end == traces[1].end and clocks[0][1] == clocks[1][1], (name, phase, tick, 'Raw endpoint/NMI')
                    assert T.peek(pair[0],0x100,0x17B) == T.peek(pair[1],0x100,0x17B)
                    sp = traces[0].end[4]
                    assert T.peek(pair[0],0x101+sp,0x200) == T.peek(pair[1],0x101+sp,0x200)
                    for field in ('joint_reads', 'joint_oam_dma', 'ppu_log'):
                        assert getattr(pair[0],field) == getattr(pair[1],field), (name,phase,tick,field)
                    assert [v for i,v in enumerate(pair[0].ram_writes) if i not in traces[0].removed_RAM] == pair[1].ram_writes
                    assert [v for i,v in enumerate(pair[0].joint_io_writes) if i not in traces[0].removed_IO] == pair[1].joint_io_writes
                    assert traces[0].private_calls == traces[1].private_calls
                    costs[clocks[0][0]-clocks[1][0]] += 1
                    calls[traces[0].private_calls] += 1
                    for i, trace in enumerate(traces):
                        minimum[i] = min(minimum[i],trace.minimum)
            trial['families'].append(dict(name=name, Main_pairs=20, savings=dict(costs),
                                         private_calls_per_Main=dict(calls), minimum_SP=minimum,
                                         cold_lifetime_PPUDATA_read_statistic=cold_reads,
                                         raw_entry_SFC_return_A_NZ_invariants=True,
                                         temporary_reads_fresh_CA_only=True, tail_data_readers=0))
            save()
            print('CF_PACKED_TAIL_FAMILY',name,dict(costs),dict(calls),minimum,flush=True)
    trial['passed'] = True
    trial['scope'] = 'Current repaired compressed carrier,80 genuine Main/normalNMI pairs with actual eight-bank music. Raw caller/SMC/live stack/state and ordered retained hardware effects exact; private scratch fresh-read guards. Exact interrupt/callback supplement remains separate.'
    save()
    print('CF_PACKED_TAIL_MAIN_COMPLETE',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--stage',choices=('recipe','main'),default='main')
    args = parser.parse_args()
    run(args.output.resolve(),args.stage)
