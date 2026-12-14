"""Extend the Darkwing repack by rebinding its last three-pattern pose.

Use build(raw) instead of darkwing_graphics_music_repack_1214.build(raw).
Page300 is retired by its complete linked pose, never by a tail-read guess.
"""
from pathlib import Path
import json
import darkwing_graphics_music_repack_1214 as D
from parodius_music_repack_1214 import canonical

OUT = D.ROOT / 'build/darkwing-last-page-music-repack-1214/proof.json'
RECEIPT = D.ROOT / 'docs/qa/darkwing-last-page-music-repack-1214.json'


def build(raw, *, parent_sha=None):
    image, report = D.build(raw, parent_sha=parent_sha)
    plan = D.analyze(raw)
    from parodius_music_repack_1214 import reserved
    assert 300 not in reserved()[0]
    rows = [r for r in plan['rows'] if r['page'] == 300]
    assert len(rows) == 1 and rows[0]['index'] == 70
    row = rows[0]
    pool = next(g for g in report['groups'] if g['page'] == 293)
    start = D.CHR + 293 * 1024
    patterns = [image[start + i * 32:start + (i + 1) * 32] for i in range(pool['patterns'])]
    assert not any(image[start + pool['patterns'] * 32:start + 1024])
    out = bytearray(image)
    out[row['table_cell']] = 293 - 256
    cells = []
    for side, name, at, data in row['records']:
        for offset in range(1, len(data), 4):
            old = D.CHR + 300 * 1024 + data[offset] * 16
            pattern, flags = canonical(raw[old:old + 32])
            if pattern not in patterns:
                patterns.append(pattern)
            out[at + offset] = patterns.index(pattern) * 2
            out[at + offset + 1] = data[offset + 1] ^ flags
            cells.extend((at + offset, at + offset + 1))
    assert len(patterns) <= 32
    out[start:start + 1024] = b''.join(patterns).ljust(1024, b'\0')
    at = D.CHR + 300 * 1024
    out[at:at + 1024] = bytes(1024)
    parts = 0
    for row in plan['rows']:
        page = 256 + out[row['table_cell']]
        for side, name, at, data in row['records']:
            assert out[at] == data[0]
            for offset in range(1, len(data), 4):
                before, after = data[offset], out[at + offset]
                old_attr, new_attr = data[offset + 1], out[at + offset + 1]
                assert old_attr & 63 == new_attr & 63
                assert out[at + offset + 2:at + offset + 4] == data[offset + 2:offset + 4]
                a = D.CHR + row['page'] * 1024 + before * 16
                z = D.CHR + page * 1024 + after * 16
                assert D.displayed(raw[a:a + 32], old_attr) == D.displayed(out[z:z + 32], new_attr)
                parts += 1
    allowed = set(cells) | {rows[0]['table_cell']}
    assert all(i in allowed or start <= i < start + 1024 or
               D.CHR + 300 * 1024 <= i < D.CHR + 301 * 1024
               for i, (a, b) in enumerate(zip(image, out)) if a != b)
    result = bytes(out)
    report = report | dict(candidate=D.H(result), freed_pages=report['freed_pages'] + [300],
                           freed_bytes=report['freed_bytes'] + 1024, sprite_parts=parts,
                           groups=[g | dict(patterns=len(patterns), poses=g['poses'] + [70]) if g['page'] == 293 else g for g in report['groups']],
                           modified_parts=report['modified_parts'] + len(cells) // 2,
                           reserved_literal=[p for p in report['reserved_literal'] if p != 300],
                           extra_pose=70, extra_source_page=300, extra_destination=293,
                           destination_patterns=len(patterns),
                           source_recipe_SHA256=D.H(Path(__file__).read_bytes()),
                           dependency_SHA256=D.H(Path(D.__file__).read_bytes()),
                           scope='Complete Darkwing repack plus actual final pose70 rebinding. All142 linked records/1317 complete displayed parts compare exactly. Page300 is retired through its sole linked body selector; all listed Silius reservations and weapon pages remain literal. No Mesen/runtime qualification.')
    return result, report


if __name__ == '__main__':
    _, report = build(D.ROM.read_bytes())
    OUT.parent.mkdir(exist_ok=True, parents=True)
    OUT.write_text(json.dumps(report, indent=2) + '\n')
    RECEIPT.write_bytes(OUT.read_bytes())
    print(report['freed_pages'], report['destination_patterns'], report['sprite_parts'], flush=True)
