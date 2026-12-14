"""Lossless CF art relocation recipe; return bytes, never edit a ROM/art file.

The caller owns the final fifteen-page cold archive and writes physical CHR.
This module returns the decoded 24 KiB CF payload, eight body pages, the exact
shot page and a new external cookie. It never touches DK Jr./Mini 959..968.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import argparse
import json

import recover_cf_atlas_1214 as R
import measure_cf_atlas_packing_1214 as P

PARENT_PAYLOAD = 'e74e81184f7b8d9ea2a812e0973ee54d9787af7d5d9b2b0392ade22cc331974a'
BODY_FIRST, BODY_PAGES, SHOT_PAGE = 950, 8, 958
PAYLOAD_AT, PAYLOAD_BYTES = 2006032, 24576
BODY_PAGE_AT = 8192 + 0xB06
BODY_OPERAND = 16384 + 0x1433
SHOT_OPERAND = 16384 + 0x14F3
VERSION = 6
H = lambda data: sha256(data).hexdigest()


def pair_pixels(pair, attr):
    """NES 8x16 object pixels, including both original flip attributes."""
    assert len(pair) == 32
    pixels = []
    for y in range(16):
        sy = 15 - y if attr & 0x80 else y
        row = (sy // 8) * 16 + sy % 8
        for x in range(8):
            sx = 7 - x if attr & 0x40 else x
            bit = 7 - sx
            pixels.append((pair[row] >> bit & 1) | ((pair[row + 8] >> bit & 1) << 1))
    return tuple(pixels)


def paint(parts):
    """Keep source OAM priority order and transparent/palette/priority roles."""
    result = {}
    for x, y, pair, attr in reversed(parts):
        for i, pixel in enumerate(pair_pixels(pair, attr)):
            if pixel:
                result[x + i % 8, y + 1 + i // 8] = (attr & 3, pixel, bool(attr & 0x20))
    return result


@lru_cache(None)
def layout():
    body, shot, bm, sm, smsha = R.assets()
    views = sorted(bm['per_pose_source_metadata'], key=lambda view: view['frame'])
    sets = [{body[v['local_page'] * 1024 + p['local_pair'] * 32:
                  v['local_page'] * 1024 + (p['local_pair'] + 1) * 32]
             for p in v['parts']} for v in views]
    score, pages, assignment = P.pack(sets, attempts=1024)
    assert score == (8, 242), score
    assert list(map(len, pages)) == [31, 30, 32, 32, 32, 31, 32, 22]
    # Sorting the literal bytes makes the output independent of hash seed and
    # set iteration order. No H/V transformation or palette substitution.
    ordered = tuple(tuple(sorted(page)) for page in pages)
    packed = b''.join(b''.join(page).ljust(1024, b'\x00') for page in ordered)
    assert len(packed) == BODY_PAGES * 1024
    return body, shot, views, sm, smsha, ordered, assignment, packed


def program():
    """Exact decoded-payload edits, independent of any installed ROM path."""
    body, _, views, _, _, pages, assignment, _ = layout()
    edits = []
    # All source record locations, lengths and geometry are fixed. The archived
    # rows are serialized consecutively at C2:CD76 by the original compiler.
    at = 8192 + 0xD76
    for i, view in enumerate(views):
        page = assignment[i]
        edits.append((BODY_PAGE_AT + i, bytes((view['local_page'],)), bytes((page,))))
        index = {pair: j for j, pair in enumerate(pages[page])}
        for part in view['parts']:
            pair = body[view['local_page'] * 1024 + part['local_pair'] * 32:
                        view['local_page'] * 1024 + (part['local_pair'] + 1) * 32]
            edits.append((at + 2, bytes((part['local_pair'] * 2,)), bytes((index[pair] * 2,))))
            at += 4
    assert at == 8192 + 0x1D3A
    edits += [(BODY_OPERAND, b'\xBF', bytes((BODY_FIRST & 255,))),
              (SHOT_OPERAND, b'\xC8', bytes((SHOT_PAGE & 255,)))]
    return tuple((at, old, new) for at, old, new in sorted(edits) if old != new)


def transform_payload(payload, reverse=False):
    """Idempotent owned edits with full original-payload recovery validation."""
    payload = bytes(payload)
    assert len(payload) == PAYLOAD_BYTES
    normalized = bytearray(payload)
    states = []
    for at, old, new in program():
        actual = payload[at:at + len(old)]
        assert actual in (old, new), ('Foreign CF art envelope', at, actual.hex())
        states.append(actual == new)
        normalized[at:at + len(old)] = old
    assert len(set(states)) == 1, ('Partly applied CF art metadata', states)
    assert H(normalized) == PARENT_PAYLOAD, ('Foreign CF decoded payload', H(normalized))
    if reverse:
        return bytes(normalized)
    for at, old, new in program():
        normalized[at:at + len(new)] = new
    return bytes(normalized)


def build(payload):
    """Return (decoded24576, body8192, shot1024, cookie16, proof); no writes."""
    parent = transform_payload(payload, reverse=True)
    decoded = transform_payload(parent)
    assert transform_payload(decoded, reverse=True) == parent
    assert transform_payload(decoded) == decoded
    body, shot, views, sm, smsha, pages, assignment, packed = layout()
    before2, after2 = parent[8192:16384], decoded[8192:16384]
    before3, after3 = parent[16384:], decoded[16384:]
    lut = [255] * 192
    rows = []
    part_total = 0
    for i, view in enumerate(views):
        frame = view['frame']
        lut[frame] = i
        length = before2[0xBA2 + i]
        pc = before2[0xC3E + i] | before2[0xCDA + i] << 8
        assert after2[0xBA2 + i] == length == len(view['parts']) * 4
        assert after2[0xC3E + i] | after2[0xCDA + i] << 8 == pc
        old_record = before2[pc & 8191:(pc & 8191) + length]
        new_record = after2[pc & 8191:(pc & 8191) + length]
        old_parts, new_parts = [], []
        for j, part in enumerate(view['parts']):
            expected = bytes(((part['y'] - 128) & 255, (part['x'] - 128) & 255,
                              part['local_pair'] * 2, part['attr']))
            assert old_record[4 * j:4 * j + 4] == expected
            nr = new_record[4 * j:4 * j + 4]
            assert nr[:2] == expected[:2] and nr[3] == expected[3]
            old_at = view['local_page'] * 1024 + part['local_pair'] * 32
            new_at = after2[0xB06 + i] * 1024 + nr[2] * 16
            original, relocated = body[old_at:old_at + 32], packed[new_at:new_at + 32]
            assert original == relocated, (frame, j, 'Literal 32-byte pair')
            old_parts.append((part['x'], part['y'], original, part['attr']))
            new_parts.append((part['x'], part['y'], relocated, nr[3]))
        old_image, new_image = paint(old_parts), paint(new_parts)
        assert old_image == new_image
        assert len(old_image) == view['opaque_pixels'], (frame, len(old_image), view['opaque_pixels'])
        assert after2[0xB06 + i] == assignment[i]
        part_total += len(view['parts'])
        digest = H(json.dumps(sorted((x, y, *v) for (x, y), v in old_image.items()), separators=(',', ':')).encode())
        rows.append(dict(frame=frame, index=i, variant=view['variant'], parts=len(view['parts']),
                         old_physical_page=959 + view['local_page'],
                         physical_page=BODY_FIRST + assignment[i], pixels=len(old_image), pixel_SHA256=digest))
    assert before2[0xA46:0xB06] == after2[0xA46:0xB06] == bytes(lut)
    assert before2[0xBA2:0xD76] == after2[0xBA2:0xD76]
    assert before3[0x1432:0x1434] == bytes.fromhex('69BF')
    assert after3[0x1432:0x1434] == bytes((0x69, BODY_FIRST & 255))
    assert before3[0x1439:0x143B] == after3[0x1439:0x143B] == bytes.fromhex('A203')
    assert before3[0x14F2:0x14F6] == bytes.fromhex('A9C8A203')
    assert after3[0x14F2:0x14F6] == bytes((0xA9, SHOT_PAGE & 255, 0xA2, SHOT_PAGE >> 8))
    # The exact shot page and all shot metadata remain literal; validate every
    # unique frame and every duplicate per-variant view against source records.
    shots, shot_images = {}, {}
    for view in sm['views']:
        frame = view['frame']
        expected = bytes(n for p in view['target_parts'] for n in
                         ((p['y'] - 128) & 255, (p['x'] - 128) & 255, p['target_window6_tile'],
                          (p['attr'] & 252) | (1 if p['attr'] & 3 == 3 else p['attr'] & 3)))
        if frame in shots:
            assert shots[frame] == expected
        shots[frame] = expected
        rendered = []
        for part in view['target_parts']:
            tile = part['target_window6_tile']
            # In 8x16 mode bit0 chooses the pattern half. These source indices
            # retain their established window6 route and original tile parity.
            at = ((tile & 254) * 16) % 1024
            attr = (part['attr'] & 252) | (1 if part['attr'] & 3 == 3 else part['attr'] & 3)
            rendered.append((part['x'], part['y'], shot[at:at + 32], attr))
        image = paint(rendered)
        if frame in shot_images:
            assert shot_images[frame] == image
        shot_images[frame] = image
    frames, shot_base = sorted(shots), 0xBA9
    assert len(frames) == 123
    shot_lut = [255] * 139
    for i, frame in enumerate(frames):
        shot_lut[frame] = i
        n = before3[shot_base + 139 + i]
        pc = before3[shot_base + 139 + 2 * 123 + i] | before3[shot_base + 139 + 3 * 123 + i] << 8
        assert n == len(shots[frame])
        assert before3[pc & 8191:(pc & 8191) + n] == after3[pc & 8191:(pc & 8191) + n] == shots[frame]
        actual_parts = []
        for start in range(0, n, 4):
            y, x, tile, attr = after3[(pc & 8191) + start:(pc & 8191) + start + 4]
            y = (y if y < 128 else y - 256) + 128
            x = (x if x < 128 else x - 256) + 128
            at = ((tile & 254) * 16) % 1024
            actual_parts.append((x, y, shot[at:at + 32], attr))
        assert paint(actual_parts) == shot_images[frame], (frame, 'Shot pixels/attributes/order')
    assert before3[shot_base:shot_base + 139] == after3[shot_base:shot_base + 139] == bytes(shot_lut)
    assert before2[:0x500] == after2[:0x500] == b'\xFF' * 1280
    inner = bytes.fromhex('a203e002f008bde0bfdd86cfd02dca10f1')
    assert before2[0x1E8F:0x1EA0] == after2[0x1E8F:0x1EA0] == inner
    assert bytes.fromhex('a71f0005') not in parent
    # A7/1F/variant/06 forces all four first-four admission paths to construct
    # again. The full digest is external; embedding it would be self-hashing.
    cookie = bytes((0xA7, 0x1F, 0, VERSION)) + sha256(decoded).digest()[:12]
    assert parent[8192 + 0x1FE0:8192 + 0x1FF0] == decoded[8192 + 0x1FE0:8192 + 0x1FF0]
    changed = [i for i, (old, new) in enumerate(zip(parent, decoded)) if old != new]
    assert changed == [at for at, old, new in program()]
    proof = dict(passed=True, source_only=True, Mesen=False, ROM_files=0, new_art_files=0,
                 original_payload_SHA256=PARENT_PAYLOAD, decoded_payload_SHA256=H(decoded),
                 authentic_body_SHA256=R.BODY_SHA, packed_body_SHA256=H(packed),
                 authentic_shot_SHA256=R.SHOT_SHA, packed_shot_SHA256=H(shot),
                 body_metadata_SHA256=R.BODY_META_SHA, shot_metadata_SHA256=smsha,
                 body_pages=[BODY_FIRST, BODY_FIRST + BODY_PAGES], shot_page=SHOT_PAGE,
                 bytes=dict(decoded=len(decoded), body=len(packed), shot=len(shot)),
                 body_pose_count=len(views), body_parts=part_total, shot_frames=len(frames),
                 shot_duplicate_views=len(sm['views']), all_literal_pairs_exact=True,
                 all_body_frame_indices_geometry_attributes_order_exact=True,
                 all_shot_records_geometry_attributes_order_exact=True,
                 body_page_pair_counts=list(map(len, pages)), deterministic_attempts=1024,
                 version=VERSION, expected_cookie=cookie.hex(), cookie_publication='External full digest; runtime variant byte2 is set by existing publisher, raw payload header remains invalid.',
                 cookie_readers=dict(inner_PC='RAM2 BE8F/DE8F', inner_code=inner.hex(),
                                     inner_expected_template='PRG78 CF86, file642966',
                                     outer_expected_template='PRG69 BFAD, file573373',
                                     embedded_old_cookie_count=0, private_immediate_version_checks=0,
                                     identity_version_checked_by_X3=True),
                 changed_payload_bytes=len(changed), owned_payload_offsets=changed,
                 body_rows=rows, unused_pair_padding='Zero only in newly packed pages',
                 allocation='935..949 compressed code;950..957 lossless body;958 exact shot. Caller owns archive and final CHR composition. No writes959..968.',
                 source_SHA256={Path(p).name:H(Path(p).read_bytes()) for p in (__file__, R.__file__, P.__file__)})
    return decoded, packed, shot, cookie, proof


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    raw = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    *_, proof = build(raw[PAYLOAD_AT:PAYLOAD_AT + PAYLOAD_BYTES])
    proof['input_SHA256'] = H(raw)
    path = args.output / 'receipt.json'
    aggregate = json.loads(path.read_bytes())
    aggregate['CF_lossless_art_relocation'] = proof
    path.write_text(json.dumps(aggregate, separators=(',', ':')) + '\n')
    print('CF_LOSSLESS_ART', json.dumps({k:proof[k] for k in
        ('passed', 'decoded_payload_SHA256', 'packed_body_SHA256', 'packed_shot_SHA256',
         'body_pose_count', 'shot_frames', 'body_page_pair_counts', 'changed_payload_bytes', 'expected_cookie')}, separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()
