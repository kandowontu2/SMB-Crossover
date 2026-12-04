"""Strict source-only bridge of the frozen music component onto Sonic6fd1.

This composes disjoint source extents; it does not qualify ISR/native timing,
write ROM files, install a nightly, or mount the dormant Chip driver.
"""
from functools import lru_cache
from pathlib import Path

import compose_shared_music_long_match_1204 as Music
import compose_shared_sonic_point_read_1204 as Sonic

ROOT, H = Music.ROOT, Music.H
PARENT = Sonic.CANDIDATE
CANDIDATE = '6fd6e514e5c80e798c3cb1ecb634a57d95b84b2b5ed3f8d68d00391d04fb18bd'
QUALIFIED = False


@lru_cache(None)
def authority():
    assert Music.PARENT == Sonic.PARENT
    path = ROOT / 'docs/qa/music-long-match-component-source-1204.json'
    assert H(path.read_bytes()) == '92f41623fca280aed1eabdae096b46b2650713caa1067ec31cf0538b3c5e82f0'
    import json
    receipt = json.loads(path.read_bytes())
    assert receipt['passed'] and receipt['atomic_codec_and_data_component_qualified']
    for name, digest in receipt['bindings'].items():
        bound = Path(name)
        if not bound.is_absolute():
            bound = ROOT / bound
        assert H(bound.read_bytes()) == digest, ('Frozen music binding changed', name)
    return receipt


def construction(raw):
    authority()
    raw = bytes(raw)
    assert H(raw) == PARENT
    base = Sonic.inverse(raw)
    music = Music.compose(base)
    sonic, layout = Sonic.construction(base)
    assert sonic == raw
    spans = layout['spans']
    records = Music.plan()
    for at, count in spans:
        for record in records:
            start = record['offset']
            assert at + count <= start or start + len(record['after']) <= at, (
                'Music/Sonic source overlap', at, record['role'])
    forward = bytearray(raw)
    reverse = bytearray(music)
    for record in records:
        at = record['offset']
        assert forward[at:at + len(record['before'])] == record['before']
        forward[at:at + len(record['after'])] = record['after']
    for at, count in spans:
        assert reverse[at:at + count] == base[at:at + count]
        reverse[at:at + count] = sonic[at:at + count]
    image = bytes(forward)
    assert image == bytes(reverse), 'Exact composition in both byte orders'
    assert len(image) == len(raw)
    if CANDIDATE is not None:
        assert H(image) == CANDIDATE
    return image, dict(
        parent_SHA256=PARENT, component_parent_SHA256=Music.PARENT,
        music_component_SHA256=Music.CANDIDATE, candidate_SHA256=H(image),
        music_extents=len(records), retained_Sonic_spans=spans,
        exact_disjoint_composition_both_orders=True,
        header_literal=image[:16] == raw[:16], source_only=True,
        runtime_mount_qualified=False, Mesen=False, ROM_files=0)


def compose(raw):
    return construction(raw)[0]


def inverse(image):
    authority()
    image = bytes(image)
    raw = bytearray(image)
    for record in Music.plan():
        at = record['offset']
        assert image[at:at + len(record['after'])] == record['after']
        raw[at:at + len(record['before'])] = record['before']
    raw = bytes(raw)
    assert H(raw) == PARENT
    assert compose(raw) == image
    return raw


if __name__ == '__main__':
    import json
    raw = Sonic.ROM.read_bytes()
    image, result = construction(raw)
    assert inverse(image) == raw
    result['inverse_exact'] = True
    result['composer_SHA256'] = H(Path(__file__).read_bytes())
    print('MUSIC_CURRENT_BRIDGE ' + json.dumps(result, separators=(',', ':')), flush=True)
