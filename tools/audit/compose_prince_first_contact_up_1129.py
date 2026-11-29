"""Project a genuine standing reach before native fourth-pipe Up admission.

Private candidate over delivered cd16 only.  It retains cd16's collision,
rendering and completed-climb cap correction.  The existing tall-cap native
geometry gate owns the new control wrapper; actual BD06 refreshes its pose
projection before the original AAB8/A413 reach.  No hang action is forced.
"""
from functools import lru_cache

import compose_prince_fourth_landing_1129 as Landing
import compose_prince_flush_up_climb_1129 as Up

Loader, H = Landing.Loader, Landing.H
PARENT = Landing.CANDIDATE
CANDIDATE = 'ff5585b1c4d4daa925df04d0cbba31c3d4e56b1bbdc57be1730bc60cba8d030d'
PREFIX = Up.PREFIX
PROJECTION = ''' lda #6
 sta $016c
 lda #$bd
 sta $016d
 lda #3
 jsr $015a
'''
SOURCE = Up.SOURCE.replace(' lda #$b8\n sta $016c', PROJECTION + ' lda #$b8\n sta $016c')
assert SOURCE != Up.SOURCE


@lru_cache(maxsize=8)
def worker(reference83, origin, ordinary_resume):
    _, labels, _, bundle, controls, _ = Up.Grab.worker(reference83)
    fields = {n: Up.Pipe.Cold.W.address(bundle, n) for n in Up.Grab.Play.CONTROL_SYMBOLS}
    fields.update({n: labels[n] for n in ('ColumnAddress', 'ReadTile', 'CapColumn')})
    fields.update(CapPage=labels['CapColumn'] + 1, OriginalResume=ordinary_resume)
    lines = []
    for i, line in enumerate(SOURCE.splitlines()):
        words = line.strip().split()
        if words and words[0] in ('jcc', 'jcs'):
            lines += [f' {"bcs" if words[0] == "jcc" else "bcc"} Continue{i}',
                      f' jmp {words[1]}', f'Continue{i}:']
        else:
            lines.append(line)
    code, emitted = Up.Pipe.Cold.Lift.assemble('\n'.join(lines), fields, origin)
    return code + bytes(1), emitted, bundle, controls


def components(cd16):
    assert H(cd16) == PARENT
    reference = Landing.inverse(cd16)
    parts, _, _, _ = Loader.extract(cd16)
    controls = Up.Grab.worker(reference)[4]
    at = controls - 0xA000
    old = parts[3][at:at + len(PREFIX)]
    assert old[0] == 0x4C and old[3:] == bytes(2)
    cap_entry = int.from_bytes(old[1:3], 'little')
    origin = 0xA000 + len(parts[3])
    code, labels, _, _ = worker(reference, origin, cap_entry + len(PREFIX))
    gate = bytes((0x4C, origin & 255, origin >> 8, 0xEA, 0xEA))
    private = parts[3][:at] + gate + parts[3][at + len(PREFIX):] + code
    return (*parts[:3], private), dict(control_entry=controls, worker_origin=origin,
        worker_bytes=len(code), worker_SHA256=H(code), source_SHA256=H(SOURCE.encode()),
        actual_projection=0xBD06, authentic_initializer=0xAAB8,
        original_reach=0xA413, cap_ordinary_resume=cap_entry + len(PREFIX),
        core_metadata_state_unchanged=True, decoded_private_bytes=len(private))


def compose(cd16):
    parts, _ = components(cd16)
    _, rows, _, _ = Loader.extract(cd16)
    image = Loader.repack(cd16, parts, rows)
    if CANDIDATE is not None:
        assert H(image) == CANDIDATE
    assert inverse(image) == cd16
    return image


def inverse(image):
    parts, rows, _, _ = Loader.extract(image)
    # The delivered cd16 private prefix is the authentic 83 private plus its
    # existing completed-climb wrapper.  That wrapper is unchanged here.
    controls = 0xA535
    at = controls - 0xA000
    gate = parts[3][at:at + len(PREFIX)]
    assert gate[0] == 0x4C and gate[3:] == bytes((0xEA, 0xEA))
    origin = int.from_bytes(gate[1:3], 'little')
    private = parts[3][:origin - 0xA000]
    cap_entry = 0xA74A
    old = bytes((0x4C, cap_entry & 255, cap_entry >> 8, 0, 0))
    private = private[:at] + old + private[at + len(PREFIX):]
    cd16 = Loader.repack(image, (*parts[:3], private), rows)
    assert H(cd16) == PARENT
    expected, _ = components(cd16)
    assert expected == parts
    return cd16


def static_extents(image):
    parts = Loader.extract(image)[0]
    return ((1, 0x535, parts[3][0x535:0x53A]),)
