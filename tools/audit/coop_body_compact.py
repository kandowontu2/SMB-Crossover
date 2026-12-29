"""Portable alternative P2 body representation with shared geometry.

No installer, allocation, ROM output or changes to the existing worker.
The public compile_worker/registry/check API matches coop_multibody.
Uniform mode discards palette role bits only when all roles map to one
palette. Other modes preserve every packed pose byte.
Only $04..$0B scratch is used; geometry lives in the immutable worker blob.
"""
from hashlib import sha256
from unittest.mock import patch

import coop_multibody as Original
from coop_mario_kernel import assemble
from coop_multibody_sources import STATES, mirror

REFERENCE_COMPILE = Original.compile_worker
registry = Original.registry


def source():
    marker = 'pla\nand #$3f\nsta $05\n'
    assert Original.SOURCE.count(marker) == 1
    prefix = Original.SOURCE.split(marker, 1)[0]
    return prefix + """
pla
and #$3f
sta $0b
iny
lda ($09),y
tax
lda ${geo_lo:04x},x
sta $04
lda ${geo_hi:04x},x
sta $05
iny
ldx #$10
scan:
lda $0200,x
cmp #$f0
bcs @write
jmp @next
write:
lda ($09),y
ora #$c1
sta $0201,x
lda ($09),y
and #$c0
eor $08
sta $06
lda ($09),y
and #$01
asl a
asl a
asl a
asl a
asl a
ora $06
sta $06
sty $07
tya
sec
sbc #$03
asl a
tay
lda ($04),y
pha
lsr a
lsr a
lsr a
lsr a
lsr a
lsr a
tay
lda ${palette:04x},y
ora $06
sta $0202,x
ldy $07
pla
and #$3f
sta $06
lda $5d9e
sec
sbc $06
sta $0200,x
tya
sec
sbc #$03
asl a
tay
iny
lda $08
beq @nativeX
lda #$08
sec
sbc ($04),y
jmp @positionX
nativeX:
lda ($04),y
positionX:
clc
bmi @negative
adc $5d9d
bcs @hide
bcc @save
negative:
adc $5d9d
bcs @save
hide:
lda #$f8
sta $0200,x
save:
sta $0203,x
ldy $07
iny
dec $0b
beq @done
next:
inx
inx
inx
inx
beq @done
jmp @scan
done:
rts
"""


def geometry(record):
    """Native palette-role/Y and signed X bytes, in unchanged piece order."""
    assert len(record) == 2 + (record[1] & 63) * 3
    return bytes(value for j in range(2, len(record), 3)
                 for value in record[j + 1:j + 3])


def compile_worker(image, base=0xA000, *, names=None, palette_map=(1, 1, 1, 1), all_partners=False, shared_counts=False, merge_axes=None, direct_static=False, relative=False, nibble_counts=False, count_runs=False, uniform=False, short_scan=False, tile_runs=False):
    """Return the API-compatible compact alternative, without installing it."""
    reference = REFERENCE_COMPILE(image, base, names=names, palette_map=palette_map,
                                  all_partners=all_partners)
    names = reference['names']
    def layout_for(record):
        data=geometry(record)
        if not uniform:return data
        assert count_runs and len(set(palette_map))==1
        return bytes(v if j%2 else v&63 for j,v in enumerate(data))
    plans, record_dict, geometry_dict, profile_dict, named_profiles = [], {}, {}, {}, []
    for name in names:
        profile = reference['profiles'][name]
        native_left = any(profile['frames'][state, 1] != mirror(profile['frames'][state, 0])
                          for state in STATES)
        states = STATES if profile['animated'] else STATES[:1]
        faces = (0, 1) if native_left else (0,)
        frame_records = tuple(profile['frames'][state, face] for state in states for face in faces)
        flags = int(profile['animated']) | (int(profile['idle_cycle']) << 1) | (int(native_left) << 2)
        if profile.get('run_button'):
            assert relative and profile['animated']
            flags |= 128
        key = flags, frame_records
        if key not in profile_dict:
            profile_dict[key] = len(plans)
            plans.append((flags, frame_records))
        named_profiles.append(profile_dict[key])
        for record in frame_records:
            record_dict.setdefault(record, None)
            g = layout_for(record)
            geometry_dict.setdefault(g, len(geometry_dict))
    assert len(geometry_dict) <= 256
    template = source()
    if direct_static:
        # Static mirrored profiles need just the record pointer. Its high
        # bit is clear in the table only. Restore the A-window address here.
        assert base==0xa000
        template=template.replace('sta $0a\nldy #$00\nlda ($09),y\nsta $0b','''bmi @planned
ora #$80
sta $0a
lda $5da2
and #$40
sta $08
jmp @record
planned:
sta $0a
ldy #$00
lda ($09),y
sta $0b''').replace('sta $09\nldy #$00\nlda ($09),y\nsta $014e','sta $09\nrecord:\nldy #$00\nlda ($09),y\nsta $014e')
    params = dict(count=len(names), lo=0xFE00, hi=0xFE40, palette=0xFE80,
                  geo_lo=0xFE84, geo_hi=0xFEC0)
    if shared_counts:
        # Low six bits identify a geometry whose length determines the count.
        # Keep the original two high CHR bits. Y now starts at 2, not 3.
        assert len(geometry_dict)<=64
        template=template.replace('sta $0b\niny\nlda ($09),y\ntax','tax\nlda ${counts:04x},x\nsta $0b')
        template=template.replace('sbc #$03','sbc #$02')
        params['counts']=0xfe00
    if merge_axes:
        assert shared_counts
        # Pack X and Y independently. Each pool fits in a single indexed read.
        axes=[merge_axes([g[i::2] for g in geometry_dict]) for i in (0,1)]
        assert max(map(len,axes))<=256
        template=template.replace('sbc #$02\nasl a\ntay\nlda ($04),y','sbc #$02\nclc\nadc $04\ntay\nlda ${ys:04x},y')
        template=template.replace('sbc #$02\nasl a\ntay\niny','sbc #$02\nclc\nadc $05\ntay')
        template=template.replace('($04),y','${xs:04x},y')
        params.update(ys=0xfe00,xs=0xfe00)
    if relative:
        # One unsigned byte per pose relative to the plan's lowest address.
        assert direct_static
        template=template.replace('bit $dd\nbvs @attack','bit $0b\nbmi @motion\nbit $dd\nbvs @attack\nmotion:')
        template=template.replace('chosen:\ntxa\nasl a\nsta $04','chosen:\nstx $04')
        template=template.replace('inc $04\ninc $04','inc $04')
        begin=template.index('pointer:\n')
        end=template.index('record:\n',begin)
        template=template[:begin]+"""pointer:
ldy $04
iny
iny
iny
lda ($09),y
ldy #$01
clc
adc ($09),y
pha
iny
lda ($09),y
adc #$00
sta $0a
pla
sta $09
"""+template[end:]
    if count_runs:
        assert nibble_counts and merge_axes and max(map(len,axes))<=254
        # Boundaries indexed by the number of pieces in each layout.
        geometry_dict={g:j for j,g in enumerate(sorted(geometry_dict,key=len))}
        bounds=bytes(sum(len(g)<=2*n for g in geometry_dict)
                     for n in range(1,max(map(len,geometry_dict))//2+1))
        template=template.replace('sec\nsbc #$02\nclc','clc')
    if nibble_counts:
        assert shared_counts and (count_runs or len(geometry_dict)%2==0)
        # Direct static poses have already branched to record.
        assert direct_static and all(not flags or flags&1 for flags,_ in plans)
        template=template.replace('and #$01\nbeq @chosen\n','')
        assert max(map(len,geometry_dict))<=30
        template=template.replace('tax\nlda ${counts:04x},x\nsta $0b','''tax
lsr a
tay
lda ${counts:04x},y
bcc @lowCount
lsr a
lsr a
lsr a
lsr a
lowCount:
and #$0f
sta $0b
ldy #$01''')
    count_bytes=len(geometry_dict)//(2 if nibble_counts else 1) if shared_counts else 0
    if count_runs:
        count_bytes=len(bounds)
        begin=template.index('tax\nlsr a\ntay\nlda ${counts')
        end=template.index('ldy #$01',begin)
        template=template[:begin]+'''tax
ldy #$00
nextCount:
cmp ${counts:04x},y
iny
bcs @nextCount
sty $0b
'''+template[end:]
    if uniform:
        start=template.index('pha\nlsr a\nlsr a\nlsr a\nlsr a\nlsr a\nlsr a\ntay')
        end=template.index('sta $06\nlda $5d9e',start)
        template=template[:start]+f'''pha
lda $06
ora #${palette_map[0]:02x}
sta $0202,x
ldy $07
pla
'''+template[end:]
    if short_scan:
        assert uniform and relative and count_runs
        facing='lda $5da2\nand #$40\nsta $08\n'
        assert template.count(facing)==2
        template=template.replace(facing,'').replace('valid:\n','valid:\n'+facing)
        template=template.replace('lda #$00\nsta $08\nlda $0b\nand #$04\nbeq @mirrorFacing',
                                  'lda $0b\nand #$04\nbeq @pointer\nlda #$00\nsta $08')
        template=template.replace('inc $04\nbne @pointer\nmirrorFacing:', 'inc $04')
        template=template.replace('lda ($09),y\nsta $0b\nldx #$00\nbit $0b','ldx #$00\nlda ($09),y\nsta $0b')
        template=template.replace('bcs @write\njmp @next','bcc @next').replace('beq @done\njmp @scan','bne @scan')
        template=template.replace('and #$01\nasl a\nasl a\nasl a\nasl a\nasl a','and #$01\nbeq @front\nlda #$20\nfront:')
        start=template.index('ora $06\nsta $06\nsty $07')
        end=template.index('adc $05\ntay',start)
        template=template[:start]+f'''ora $06
ora #${palette_map[0]:02x}
sta $0202,x
sty $07
tya
clc
adc $04
tay
lda ${{ys:04x}},y
sta $06
lda $5d9e
sec
sbc $06
sta $0200,x
lda $07
clc
'''+template[end:]
    if tile_runs:
        # Priority bit zero is guaranteed for all inputs to this renderer.
        # Odd first codes hold (tile/2 - 2) modulo 128 and a run tag.
        assert short_scan and all(not any(t&1 for t in r[2::3]) for r in record_dict)
        start=template.index('write:\nlda ($09),y')
        end=template.index('tya\nclc\nadc $04',start)
        template=template[:start]+f'''write:
sty $07
ldy #$02
lda ($09),y
lsr a
bcc @literal
clc
adc $07
asl a
jmp @tile
literal:
ldy $07
lda ($09),y
tile:
pha
ora #$c1
sta $0201,x
pla
and #$c0
eor $08
ora #${palette_map[0]:02x}
sta $0202,x
ldy $07
'''+template[end:]
    dummy = assemble(template.format(**params), base)
    params['lo'] = base + len(dummy)
    params['hi'] = params['lo'] + len(names)
    params['palette'] = params['hi'] + len(names)
    params['geo_lo'] = params['palette'] + (0 if uniform else 4)
    params['geo_hi'] = params['geo_lo'] + len(geometry_dict)
    cursor = params['geo_hi'] + len(geometry_dict)
    if shared_counts:
        params['counts']=cursor
        cursor+=count_bytes
    plan_addresses = []
    for flags, frame_records in plans:
        if direct_static and flags==0:
            assert len(frame_records)==1
            plan_addresses.append(None)
            continue
        plan_addresses.append(cursor)
        cursor += (3 + len(frame_records)) if relative else (1 + 2 * len(frame_records))
    profile_bytes=cursor-params['geo_hi']-len(geometry_dict)-count_bytes
    geometry_addresses = []
    if merge_axes:
        for g in geometry_dict:
            geometry_addresses.append(axes[0].index(g[::2])+256*axes[1].index(g[1::2]))
        params.update(ys=cursor-2*count_runs,xs=cursor+len(axes[0])-2*count_runs)
        cursor+=sum(map(len,axes))
    else:
        for g in geometry_dict:
            geometry_addresses.append(cursor)
            cursor += len(g)
    compact_records = {}
    for record in record_dict:
        g = layout_for(record)
        if shared_counts:
            payload = bytes((record[0], (record[1] & 192) | geometry_dict[g])) + record[2::3]
            layout = tuple(geometry_dict)[payload[1] & 63]
            count = len(layout) // 2
            header = bytes((payload[0], (payload[1] & 192) | count))
            tiles = payload[2:]
        else:
            payload = record[:2] + bytes((geometry_dict[g],)) + record[2::3]
            layout, header, tiles = g, payload[:2], payload[3:]
        assert len(tiles) == (record[1] & 63)
        # Expansion preserves every CHR/count/header, tile, flip, priority,
        # original palette role, signed coordinate and piece ordering byte.
        expanded = bytearray(header)
        for j, tile in enumerate(tiles):
            expanded.extend((tile, *layout[2 * j:2 * j + 2]))
        if uniform:
            expected=bytearray(record)
            expected[3::3]=bytes(v&63 for v in expected[3::3])
            assert expanded==expected
        else:
            assert bytes(expanded) == record
        if tile_runs and all(t==tiles[0]+2*j for j,t in enumerate(tiles)):
            tag=((tiles[0]-4)&255)|1
            assert bytes(((tag&254)+4+2*j)&255 for j in range(len(tiles)))==tiles
            payload=payload[:2]+bytes([tag])
        record_dict[record] = cursor
        compact_records[record] = payload
        cursor += len(payload)
    code = assemble(template.format(**params), base)
    assert len(code) == len(dummy)
    blob = bytearray(code)
    pointers = [plan_addresses[index] if plan_addresses[index] is not None else
                record_dict[plans[index][1][0]] & 0x7fff for index in named_profiles]
    blob.extend(p & 255 for p in pointers)
    blob.extend(p >> 8 for p in pointers)
    if not uniform:blob.extend(palette_map)
    blob.extend(p & 255 for p in geometry_addresses)
    blob.extend(p >> 8 for p in geometry_addresses)
    if count_runs:
        blob.extend(bounds)
    elif nibble_counts:
        counts=[len(g)//2 for g in geometry_dict]
        blob.extend(lo | (hi<<4) for lo,hi in zip(counts[::2],counts[1::2]))
    elif shared_counts:
        blob.extend(len(g)//2 for g in geometry_dict)
    for address, (flags, frame_records) in zip(plan_addresses, plans):
        if address is None:
            continue
        assert base + len(blob) == address
        blob.append(flags)
        if relative:
            addresses=[record_dict[r] for r in frame_records]
            origin=min(addresses)
            assert max(addresses)-origin<=255,addresses
            blob.extend(origin.to_bytes(2,'little'))
            blob.extend(p-origin for p in addresses)
            continue
        for record in frame_records:
            pointer = record_dict[record]
            blob.extend((pointer & 255, pointer >> 8))
    if merge_axes:
        blob.extend(b''.join(axes))
    else:
        for address, g in zip(geometry_addresses, geometry_dict):
            assert base + len(blob) == address
            blob.extend(g)
    for record, address in record_dict.items():
        assert base + len(blob) == address
        blob.extend(compact_records[record])
    assert base + len(blob) == cursor and base + len(blob) <= 0xC000
    geom_bytes = sum(map(len, axes if merge_axes else geometry_dict)) + count_bytes
    compact_bytes = sum(map(len, compact_records.values()))
    result = dict(reference)
    if len(blob) >= reference['bytes']:
        result.update(reference_bytes=reference['bytes'], saved_bytes=0,
                      reference_SHA256=reference['SHA256'], geometry_bytes=0,
                      geometry_count=0, geometry_pointer_bytes=0,
                      compact_record_bytes=reference['record_bytes'], profile_count=len(names),
                      expanded_record_comparisons=len(record_dict),
                      representation='Original packed records are smaller for this selection')
        return result
    result.update(blob=bytes(blob), entry=base, palette_address=params['palette'],
                  bytes=len(blob), code_bytes=len(code), profile_bytes=profile_bytes,
                  record_bytes=compact_bytes + geom_bytes + 2 * len(geometry_dict),
                  geometry_bytes=geom_bytes, geometry_count=len(geometry_dict),
                  geometry_pointer_bytes=2 * len(geometry_dict),
                  compact_record_bytes=compact_bytes,
                  record_count=len(record_dict), profile_count=len(plans),
                  reference_bytes=reference['bytes'], saved_bytes=reference['bytes'] - len(blob),
                  reference_SHA256=reference['SHA256'], SHA256=sha256(blob).hexdigest(),
                  representation='Shared immutable palette-role/Y/X geometry and per-pose native tile bytes',
                  expanded_record_comparisons=len(record_dict), source_only=True,
                  allocated=False, native_qualification=False)
    assert result['profiles'] == reference['profiles']
    assert result['repack'] == reference['repack']
    assert result['names'] == reference['names']
    return result


def report(module):
    result = Original.report(module)
    for key in ('reference_bytes', 'saved_bytes', 'reference_SHA256', 'geometry_count',
                'geometry_bytes', 'geometry_pointer_bytes', 'compact_record_bytes',
                'profile_count', 'expanded_record_comparisons', 'representation'):
        result[key] = module[key]
    return result


def check(image, *, base=0xA000, all_partners=False):
    """Run all unchanged existing cases against the compact assembled worker."""
    module = compile_worker(image, base, all_partners=all_partners)
    with patch.object(Original, 'compile_worker', compile_worker):
        result = Original.check(image, base=base, all_partners=all_partners)
    result.update(reference_bytes=module['reference_bytes'], saved_bytes=module['saved_bytes'],
                  reference_SHA256=module['reference_SHA256'], compact_SHA256=module['SHA256'],
                  geometry_count=module['geometry_count'],
                  expanded_record_comparisons=module['expanded_record_comparisons'],
                  original_test_cases_unmodified=True)
    return result
