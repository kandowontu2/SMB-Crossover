"""Memory-only SMB3 source codec and sample-capacity comparison.

No ROM composer, writer, RAM grant, native run or installation.  Every proposed
token transform is inverted and compared with the frozen ordered command bytes.
Run through the shared bounded runner; stdout is the only default output.
"""
from collections import Counter
from hashlib import sha256
import argparse
import json
from pathlib import Path

import study_music_storage_long_match_v2_1204 as Long

ROOT = Path(__file__).resolve().parents[2]
COMPONENT = ROOT / 'docs/qa/character-music-audit-components-1203.json'
COMPONENT_SHA = 'd730f44f0ff67a543cd5afbe886f2d27d4f4f7695b41b8102724e81cd15e4866'
H = lambda data: sha256(data).hexdigest()


def old_decode(data, count):
    out = bytearray(); at = 0
    while len(out) < count:
        flags = data[at]; at += 1
        for bit in range(8):
            if len(out) == count: break
            if flags >> bit & 1:
                lo, hi = data[at:at + 2]; at += 2
                distance = 1 + lo + ((hi & 7) << 8)
                for _ in range(3 + (hi >> 3)): out.append(out[-distance])
            else: out.append(data[at]); at += 1
    assert len(out) == count and at == len(data)
    return bytes(out)


def commands(data):
    out = []; at = 0
    while at < len(data):
        tag = data[at]; at += 1
        if tag < 0x18 or tag == 0x1b:
            out.append(bytes((tag, data[at]))); at += 1
        else:
            assert tag in (0x18, 0x19) or tag >= 0x80
            out.append(bytes((tag,)))
    assert b''.join(out) == data
    return out


def pair_encode(units, dictionary):
    index = {row: i for i, row in enumerate(dictionary)}; out = bytearray()
    for row in units:
        if len(row) == 2:
            if row in index: out.append(index[row])
            else: out.extend((0xf0, *row))
        elif row[0] == 0x18: out.append(0xf1)
        elif row[0] == 0x19: out.append(0xf2)
        else: out.extend((0xf3, row[0] & 127))
    return bytes(out)


def pair_decode(data, dictionary):
    out = bytearray(); at = 0
    while at < len(data):
        tag = data[at]; at += 1
        if tag < 0xf0: out.extend(dictionary[tag])
        elif tag == 0xf0: out.extend(data[at:at + 2]); at += 2
        elif tag == 0xf1: out.append(0x18)
        elif tag == 0xf2: out.append(0x19)
        else:
            assert tag == 0xf3 and data[at] < 128
            out.append(0x80 | data[at]); at += 1
    return bytes(out)


def qualify():
    assert H(COMPONENT.read_bytes()) == COMPONENT_SHA
    component = json.loads(COMPONENT.read_bytes())['components']['SMB3']
    assert component['passed'] and len(component['roles']) == 12
    streams = []; frequencies = Counter()
    for role, row in component['roles'].items():
        for source in row['compiled_streams']:
            encoded = bytes.fromhex(source['data'])
            assert H(encoded) == source['SHA256']
            plain = old_decode(encoded, source['raw_bytes']); units = commands(plain)
            frequencies.update(x for x in units if len(x) == 2)
            streams.append(dict(role=role, kind=source['kind'], original=encoded,
                                plain=plain, units=units))
    dictionary = [row for row, _ in frequencies.most_common(240)]
    assert len(dictionary) == 240
    variants = []
    for name, transform, inverse, table in (
        ('literal_commands_field0', lambda row: row['plain'], lambda data: data, b''),
        ('pair_dictionary240_field0', lambda row: pair_encode(row['units'], dictionary),
         lambda data: pair_decode(data, dictionary), b''.join(dictionary)),
    ):
        unique = {}; rows = []
        for row in streams:
            plain = transform(row); packed, extended, escaped3 = Long.repack(plain)
            assert inverse(Long.decode(packed, len(plain))) == row['plain']
            unique[packed] = len(packed)
            rows.append(dict(role=row['role'], kind=row['kind'], original_bytes=len(row['original']),
                raw_bytes=len(row['plain']), transformed_bytes=len(plain), packed_bytes=len(packed),
                SHA256=H(packed), exact_inverse=True, extended=extended, escaped_length3=escaped3))
        variants.append(dict(name=name, records=rows, table_bytes=len(table), table_SHA256=H(table),
            nominal_stream_bytes=sum(r['packed_bytes'] for r in rows), unique_streams=len(unique),
            unique_stream_bytes=sum(unique.values()), total_unique_data_bytes=len(table)+sum(unique.values()),
            existing_2KiB_history_and_field0_match_format=True, runtime_decoder_qualified=False))
        print('SMB3_CODEC ' + json.dumps({k: v for k, v in variants[-1].items() if k != 'records'}, separators=(',', ':')), flush=True)
    unique_samples = {}; requests = active_requests = 0
    for sample in component['samples']:
        data = bytes.fromhex(sample['data']); assert len(data) == sample['bytes'] and H(data) == sample['SHA256']
        unique_samples[data] = dict(bytes=len(data), SHA256=H(data), index=sample['index'])
    clips = []
    for a in unique_samples:
        for b in unique_samples:
            if a == b: continue
            for at in range(0, max(0, len(b)-len(a))+1, 64):
                if b[at:at+len(a)] == a: clips.append([H(a), H(b), at])
    samples = list(unique_samples)
    # Exhaustive two-bin assignment with genuine64-byte DMC alignment.  Each
    # sample's final endpoint need not be padded; following starts do.
    bins = None
    for mask in range(1, (1 << len(samples))-1):
        groups = [[s for i, s in enumerate(samples) if bool(mask >> i & 1) == take] for take in (False, True)]
        sizes = [sum((len(s)+63)//64*64 for s in group)-max((64-len(s)%64)%64 for s in group) for group in groups]
        score = (max(sizes), sum(sizes))
        if bins is None or score < bins[0]: bins = (score, groups, sizes)
    for role in component['roles']:
        enable = 0
        intro = next(row['units'] for row in streams if row['role'] == role and row['kind'] == 'intro')
        loop = next(row['units'] for row in streams if row['role'] == role and row['kind'] == 'loop')
        for unit in intro + loop * 2:
            if len(unit) != 2: continue
            if unit[0] == 0x1b:
                requests += 1; active_requests += bool(enable & 16)
            elif unit[0] == 0x15: enable = unit[1]
    assert active_requests == 0 and not clips
    sample_result = dict(source_tokens=len(component['samples']), unique_payloads=len(samples),
        unique_payload_bytes=sum(map(len, samples)), aligned_containment_clips=clips,
        two_bin_peak_span=bins[0][0], two_bin_total_span=bins[0][1], two_bin_spans=bins[2],
        two_bin_samples=[[unique_samples[s] for s in group] for group in bins[1]],
        all_source_requests_observed_DMC_disabled=True, source_requests=requests,
        fixed_E_lease_granted=False, physical_DMC_and_cross_owner_behaviour_qualified=False)
    best = min(variants, key=lambda r: r['total_unique_data_bytes'])
    return dict(passed=True, capacity_study_only=True, source_only=True, ROM_files=0, Mesen=False,
        source_component_SHA256=COMPONENT_SHA, variants=variants, samples=sample_result,
        best_codec=best['name'], best_music_bytes=best['total_unique_data_bytes'],
        current_PRG_lease_granted=False, host_RAM_or_CHR_lease_granted=False,
        needed_before_mount=['Source-owned stream placement plus player/table/callback bytes.',
            'Persistent exact DMC sample map; no borrowed old E mirror overwritten.',
            'Real host mixer/cue/lifecycle/IRQ/NMI/native integration qualification.'],
        bindings={str(p.relative_to(ROOT)).replace('\\','/'): H(p.read_bytes()) for p in
            (COMPONENT, Path(__file__), Path(Long.__file__))})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path)
    args = ap.parse_args(); result = qualify()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, separators=(',', ':'))+'\n')
    print('SMB3_CAPACITY ' + json.dumps({k: result[k] for k in
        ('passed','capacity_study_only','best_codec','best_music_bytes','samples','ROM_files','Mesen')}, separators=(',', ':')), flush=True)


if __name__ == '__main__': main()
