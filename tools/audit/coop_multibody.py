"""Portable source-only P2 pose worker. No installer or WRAM allocation.

The future caller maps this immutable worker in the A window and JSRs entry.
P2 ID $23 selects this family externally; $076B indexes registry(). The
worker reads existing P2 pad/clock/position/facing fields and appends to the
existing combined OAM buffer. It publishes only sprite window7's CHR shadow.
"""
from hashlib import sha256

from coop_mario_kernel import assemble
from coop_multibody_sources import NAMES, STATES, catalog, mirror, blocked, signed, repack_seven


def registry(all_partners=False):
    """Stable selector ordering, independent of later menu PARTNERS changes."""
    return tuple(sorted((*NAMES, *blocked()))) if all_partners else NAMES


SOURCE = """
lda $013c
beq @start
rts
start:
ldx $076b
cpx #${count:02x}
bcc @valid
rts
valid:
lda ${lo:04x},x
sta $09
lda ${hi:04x},x
sta $0a
ldy #$00
lda ($09),y
sta $0b
ldx #$00
and #$01
beq @chosen
bit $dd
bvs @attack
lda $5d9f
beq @ground
bmi @rise
ldx #$05
bne @chosen
rise:
ldx #$04
bne @chosen
attack:
ldx #$06
bne @chosen
ground:
lda $dd
and #$03
bne @walking
lda $0b
and #$02
beq @chosen
walking:
lda $5da3
lsr a
lsr a
and #$03
cmp #$03
bne @phase
lda #$01
phase:
tax
inx
chosen:
txa
asl a
sta $04
lda #$00
sta $08
lda $0b
and #$04
beq @mirrorFacing
asl $04
bit $5da2
bvc @pointer
inc $04
inc $04
bne @pointer
mirrorFacing:
lda $5da2
and #$40
sta $08
pointer:
ldy $04
iny
lda ($09),y
pha
iny
lda ($09),y
sta $0a
pla
sta $09
ldy #$00
lda ($09),y
sta $014e
iny
lda ($09),y
pha
lsr a
lsr a
lsr a
lsr a
lsr a
lsr a
ora #$80
sta $73e7
lda #$01
sta $73ee
inc $0146
pla
and #$3f
sta $05
asl a
clc
adc $05
adc #$02
sta $05
iny
ldx #$10
scan:
lda $0200,x
cmp #$f0
bcc @next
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
iny
lda ($09),y
pha
lsr a
lsr a
lsr a
lsr a
lsr a
lsr a
sty $07
tay
lda ${palette:04x},y
ora $06
sta $0202,x
ldy $07
pla
and #$3f
sta $04
lda $5d9e
sec
sbc $04
sta $0200,x
iny
lda $08
beq @nativeX
lda #$08
sec
sbc ($09),y
jmp @positionX
nativeX:
lda ($09),y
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
iny
cpy $05
beq @done
next:
inx
inx
inx
inx
bne @scan
done:
rts
"""


def compile_worker(image, base=0xA000, *, names=None, palette_map=(1, 1, 1, 1), all_partners=False):
    """Return a fully relocated in-memory blob and reviewable input ledger.

    palette_map translates the native four palette roles into the future
    joint policy's four hardware palettes. This does not upload RGB values.
    Static profiles are explicitly labelled and retain one original pose.
    """
    assert 0xA000 <= base < 0xB000
    assert len(palette_map) == 4 and all(0 <= v < 4 for v in palette_map)
    profiles, errors = catalog(image)
    names = tuple(registry(all_partners) if names is None else names)
    extra = None
    if set(names) - profiles.keys():
        extra = repack_seven(image)
        for name, record in extra['records'].items():
            profiles[name] = dict(frames={(state, face): record if not face else mirror(record)
                                         for state in STATES for face in (0, 1)},
                                  animated=False, idle_cycle=False, bindings=[],
                                  scope=extra['bindings'][name]['scope'])
    assert names and len(names) <= 255 and len(set(names)) == len(names)
    assert set(names) <= profiles.keys()
    dummy = assemble(SOURCE.format(count=len(names), lo=0xFE00, hi=0xFE30, palette=0xFE60), base)
    lo = base + len(dummy)
    hi = lo + len(names)
    palette = hi + len(names)
    cursor = palette + 4
    plans, records = [], {}
    for name in names:
        profile = profiles[name]
        native_left = any(profile['frames'][state, 1] != mirror(profile['frames'][state, 0])
                          for state in STATES)
        states = STATES if profile['animated'] else STATES[:1]
        faces = (0, 1) if native_left else (0,)
        frame_records = [profile['frames'][state, face] for state in states for face in faces]
        flags = int(profile['animated']) | (int(profile['idle_cycle']) << 1) | (int(native_left) << 2)
        plans.append((cursor, flags, frame_records))
        cursor += 1 + 2 * len(frame_records)
        for record in frame_records:
            records.setdefault(record, None)
    for record in records:
        records[record] = cursor
        cursor += len(record)
    code = assemble(SOURCE.format(count=len(names), lo=lo, hi=hi, palette=palette), base)
    assert len(code) == len(dummy)
    blob = bytearray(code)
    blob.extend(address & 255 for address, _, _ in plans)
    blob.extend(address >> 8 for address, _, _ in plans)
    blob.extend(palette_map)
    for address, flags, frame_records in plans:
        assert base + len(blob) == address
        blob.append(flags)
        for record in frame_records:
            pointer = records[record]
            blob.extend((pointer & 255, pointer >> 8))
    for record, address in records.items():
        assert base + len(blob) == address
        blob.extend(record)
    assert len(blob) <= (3120 if all_partners else 4096) and base + len(blob) <= 0xC000, len(blob)
    return dict(blob=bytes(blob), entry=base, names=names,
                palette_address=palette, code_bytes=len(code), bytes=len(blob),
                profile_bytes=sum(1 + 2 * len(v) for _, _, v in plans),
                record_bytes=sum(map(len, records)), record_count=len(records),
                profiles={n: profiles[n] for n in names}, errors=errors,
                repack=extra,
                SHA256=sha256(blob).hexdigest(),
                source_only=True, allocated=False, native_qualification=False)


def report(module):
    """Small JSON-ready receipt; no binary or huge per-case output."""
    return dict(bytes=module['bytes'], code_bytes=module['code_bytes'],
                profile_bytes=module['profile_bytes'], record_bytes=module['record_bytes'],
                record_count=module['record_count'], SHA256=module['SHA256'],
                names=list(module['names']),
                animated=[n for n in module['names'] if module['profiles'][n]['animated']],
                static=[n for n in module['names'] if not module['profiles'][n]['animated']],
                nonliteral_native_inputs=sorted({n for n in module['names']
                    if any(not b.get('exact_PRG_record', False) for b in module['profiles'][n]['bindings'])}),
                source_pages={n: sorted({v[0] + 256 * (v[1] >> 6)
                                        for v in module['profiles'][n]['frames'].values()})
                              for n in module['names']},
                missing={} if module['repack'] else blocked(),
                repack=None if not module['repack'] else dict(
                    bytes=module['repack']['bytes'], cells=module['repack']['cells'],
                    chunks=[{key: value for key, value in row.items() if key != 'data'}
                            for row in module['repack']['chunks']],
                    bindings=module['repack']['bindings'],
                    exact_flip_cases=module['repack']['exact_flip_cases'],
                    source_only=True, allocated=False),
                source_only=True, allocated=False,
                integration='Map verified immutable worker; P2=$23, index=$076B, JSR entry. Preserve P1 NMI/audio view and atomically publish joint OAM/CHR.',
                palette_scope='Native palette roles translated by caller-supplied 4-byte map. RGB admission remains external.',
                scratch='R4..R11 ($04..$0B), A/X/Y/P volatile; SP and C/A mapper state preserved.')


def _state(pad, velocity, clock, profile):
    if not profile['animated']:
        return 'idle'
    if pad & 64 and not profile.get('run_button'):
        return 'attack'
    if velocity:
        return 'rise' if velocity & 128 else 'fall'
    if pad & 3 or profile['idle_cycle']:
        phase = (clock >> 2) & 3
        return STATES[(1 if phase == 3 else phase) + 1]
    return 'idle'


def check(image, *, base=0xA000, all_partners=False):
    """Actual assembled worker, exact pixel inputs, clipping and OAM pressure."""
    from itertools import product
    from py65.devices.mpu6502 import MPU
    palette_map = (1, 2, 3, 0)
    module = compile_worker(image, base, palette_map=palette_map, all_partners=all_partners)
    cpu = MPU(memory=bytearray(65536))
    m = cpu.memory
    m[base:base + len(module['blob'])] = module['blob']
    cases, cycles = 0, []
    states = ((0, 0, 0), (1, 0, 0), (2, 0, 4), (3, 0, 8),
              (1, 0, 12), (0, 252, 0), (0, 3, 0), (64, 252, 0))
    for index, name in enumerate(module['names']):
        profile = module['profiles'][name]
        tested=states
        if profile.get('run_button'):
            tested+=((65,0,0),(66,0,4),(65,0,8),(66,0,12),(65,3,0))
        for (pad, velocity, clock), face, x, y, free in product(tested, (0, 1), (0, 120, 252), (0, 192, 239), (0, 1, 48)):
            m[:0x8000] = bytes(0x8000)
            m[0x13C], m[0x76B], m[0x768] = 0, index, 35
            m[0xDD], m[0x5D9F], m[0x5DA3], m[0x5DA2] = pad, velocity, clock, face * 64
            m[0x5D9D], m[0x5D9E] = x, y
            m[0x145], m[0x5115] = 0x0C, 0x0C
            m[0x7DA1], m[0x5116] = 147, 147
            m[0x6002], m[0x72DA] = 18, 18
            m[0x200:0x300] = bytes([42]) * 256
            slots = [0x210 + j * 4 for j in range(60) if j % 5][:free]
            for slot in slots:
                m[slot] = 248
            before = bytes(m[0x200:0x300])
            record = profile['frames'][_state(pad, velocity, clock, profile), face]
            expected = bytearray(before)
            for slot, j in zip(slots, range(2, len(record), 3)):
                code, dy, dx = record[j:j + 3]
                sx = x + signed(dx)
                sy = (y - (dy & 63)) & 255
                if not 0 <= sx < 256:
                    sx = sy = 248
                attr = (code & 192) | ((code & 1) << 5) | palette_map[dy >> 6]
                expected[slot - 512:slot - 508] = bytes((sy, code | 193, attr, sx))
            snapshot = bytes(m)
            cpu.pc, cpu.sp, cpu.a, cpu.x, cpu.y, cpu.p = base, 255, 0x83, 0xA1, 0xB2, 0x61
            cpu.processorCycles = 0
            cpu.stPushWord(0x7FFF)
            for _ in range(6000):
                if cpu.pc == 0x8000:
                    break
                cpu.step()
            assert cpu.pc == 0x8000 and cpu.sp == 255
            assert bytes(m[0x200:0x300]) == expected, (name, pad, velocity, clock, face, x, free)
            assert m[0x14E] + 256 * (m[0x73E7] & 3) == record[0] + 256 * (record[1] >> 6)
            assert m[0x73EE] == m[0x146] == 1
            assert bytes(m[base:base + len(module['blob'])]) == module['blob']
            for lo, hi in ((0, 4), (12, 256), (0x300, 0x73E7),
                           (0x73E8, 0x73EE), (0x73EF, 65536)):
                assert bytes(m[lo:hi]) == snapshot[lo:hi], (name, hex(lo), hex(hi))
            for lo, hi in ((0x100, 0x146), (0x147, 0x14E), (0x14F, 0x1FD)):
                assert bytes(m[lo:hi]) == snapshot[lo:hi], (name, hex(lo), hex(hi))
            cycles.append(cpu.processorCycles)
            cases += 1
    # Retained and invalid-index entries do not publish or touch OAM/scratch.
    for retained, index in ((1, 0), (255, len(module['names']) - 1), (0, len(module['names'])), (0, 255)):
        m[:0x8000] = bytes((v * 29 + 7) & 255 for v in range(0x8000))
        m[0x13C], m[0x76B] = retained, index
        before = bytes(m[:0x8000])
        cpu.pc, cpu.sp = base, 255
        cpu.stPushWord(0x7FFF)
        for _ in range(16):
            if cpu.pc == 0x8000:
                break
            cpu.step()
        assert cpu.pc == 0x8000 and cpu.sp == 255
        assert all(m[a] == before[a] for a in range(0x8000) if not 0x100 <= a < 0x200)
    return dict(cases=cases, rejected_or_retained=4, bytes=module['bytes'],
                code_bytes=module['code_bytes'], cycles_min=min(cycles),
                cycles_max=max(cycles), source_only=True, allocated=False,
                scope='Assembled portable worker; exact source CHR pairs, independent pose/facing/page/palette roles, horizontal clipping and occupied OAM preservation. No mounted caller, IRQ/NMI or native gameplay.')
