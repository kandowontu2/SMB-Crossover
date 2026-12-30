"""Check both Giant bodies from the matching-controller Mesen probe."""
import coop_guest_marios as guest


def collect(image, tag='giantsrc'):
    guest.runs.collect(image, [guest.GIANT], tag)


def opening(digest, tag='giantsrc'):
    row = guest.read('runs-' + tag + '-mega-giant-mario')
    assert row['candidate_SHA256'] == digest and row['name'] == guest.GIANT
    assert row['checks']['readback'] == 6144 and row['checks']['cookie'] == 165
    # Restrict the P1 proximity filter to the empty, stationary opening.
    # Different OAM phases omit different parts of the giant body.
    samples = [s for s in row['checks']['motion'] if 30 <= s[0] < 40]
    assert len(samples) >= 3
    pages, cells, partner = set(), set(), set()
    largest = 0
    for update, p1, p2, vy, page, key in samples:
        assert p1 == p2 == vy == 0, (update, p1, p2, vy)
        left, right = key.split('|')
        parts = [tuple(map(int, item.split('/'))) for item in left.split(',')]
        largest = max(largest, len(parts))
        for bank, tile, attr, y, x in parts:
            assert attr == 0 and tile & 1 and y % 16 == x % 8 == 0
            pages.add(bank)
            cells.add((bank, tile))
        partner.add((page, tuple(map(int, right.split(',')))))
    assert pages == {168, 170} and largest > 15
    return dict(samples=len(samples), pages=sorted(pages), peak=largest,
                visible_pairs=len(cells), partner=sorted(partner))


def reproduce():
    result = opening(guest.CHILD)
    assert result['partner'] == [(18, (2, 0))]
    return result


# Model the shared OAM budget before replacing the fixed 12-entry guest
# reservation in coop_giant. Slot 0..3 stay protected. Both bodies have
# eight rows. At most eight sprites across both bodies can show per line.
MASKS = (0x00, 0x01, 0x11, 0x25, 0x55)


def split(cursor, phase, row):
    # Zero means the OAM writer has wrapped and there is no space left.
    assert cursor == 0 or (16 <= cursor < 256 and cursor % 4 == 0)
    free = ((256 - cursor) & 255) // 4
    columns = free // 8
    a = (columns + (phase & 1)) // 2
    b = columns - a
    # Advance once per pair of frames so alternate grants visit all columns.
    shift = ((phase >> 1) + row) & 7

    def rotate(mask, n):
        return ((mask << n) | (mask >> (8 - n))) & 255
    return rotate(MASKS[a], shift), rotate(MASKS[b], (shift+1) & 7)


def check_split():
    """Exhaust all legal nonwrapped OAM cursors over a 16-update period."""
    count = 0
    for cursor in range(16, 256, 4):
        free = (256 - cursor) // 4
        totals = [[0] * 8 for _ in range(2)]
        for phase in range(16):
            rows = [split(cursor, phase, row) for row in range(8)]
            used = [sum(pair[p].bit_count() for pair in rows) for p in range(2)]
            assert sum(used) <= free and abs(used[0]-used[1]) <= 8
            assert max(a.bit_count() for a, b in rows) + max(b.bit_count() for a, b in rows) <= 8
            for row, pair in enumerate(rows):
                for p, bits in enumerate(pair):
                    totals[p][row] |= bits
            count += 1
        assert totals == [[255 if free >= 8 else 0] * 8 for _ in range(2)]
    return count


# Standalone 6502 source. No live address or additional scratch lease.
# X is the next byte in OAM, A is the shared draw phase. Return the first
# two masks at 04/05. Rotate each one left once before each subsequent row.
SPLIT = """
sta $06
txa
eor #$ff
clc
adc #$01
lsr a
lsr a
lsr a
lsr a
lsr a
sta $05
lsr $06
adc #$00
lsr a
tay
lda @table,y
sta $04
lda $05
sec
sty $05
sbc $05
tay
lda @table,y
cmp #$80
rol a
sta $05
lda $06
and #$07
tay
beq @last
shift:
lda $04
cmp #$80
rol a
sta $04
lda $05
cmp #$80
rol a
sta $05
dey
bne @shift
last:
rts
table:
.hex 0001112555
"""


def draw_source():
    # At the P1 post-column hook, R6/R7 are the live grid Y and R5 is
    # outside the draw ABI. GridX has completed its last column. Reuse
    # its low byte with R2 and R4, initialized by DrawRow and its caller.
    return SPLIT.replace('$05', '$a384').replace('$06', '$02')


def check_cpu(draw=False):
    from coop_mario_kernel import MPU, assemble
    start = 0xa330 if draw else 0x8000
    blob = assemble(draw_source() if draw else SPLIT, start)
    if draw:
        assert start + len(blob) <= 0xa380, len(blob)
    cpu = MPU()
    cpu.memory[start:start+len(blob)] = blob
    cpu.memory[:8] = list(range(8))
    worst = 0
    for cursor in (0, *range(16, 256, 4)):
        for phase in range(256):
            cpu.pc, cpu.x, cpu.a, cpu.sp, cpu.p = start, cursor, phase, 244, 0x20
            cpu.stPushWord(0x7ffe)
            cycles = cpu.processorCycles
            for _ in range(150):
                if cpu.pc == 0x7fff:
                    break
                cpu.step()
            assert cpu.pc == 0x7fff and cpu.sp == 244 and cpu.x == cursor
            masks = (cpu.memory[4], cpu.memory[0xa384]) if draw else cpu.memory[4:6]
            assert tuple(masks) == split(cursor, phase, 0)
            if draw:
                assert all(cpu.memory[i] == i for i in (0, 1, 3, 5, 6, 7))
            worst = max(worst, cpu.processorCycles-cycles)
    return len(blob), worst


def stage_draw(parent):
    """Mount the worker in memory for CPU checks. No game dispatch or install."""
    from hashlib import sha256
    from pathlib import Path
    from coop_costume_fire import CHILD
    from coop_mario_kernel import assemble
    assert sha256(parent).hexdigest() == CHILD
    p = 1048592 + 214 * 1024
    cookie = 16 + 84 * 8192 + 0x1eec
    meta = parent[p-2048:p-1024]
    scene = Path('tools/reference/mega_giant_mario_selection_1110.s').read_bytes()

    def signature(code):
        return sha256(meta + code[:512] + bytes([255])*128 + code[640:] + scene).digest()[:8]

    row = bytearray(parent[p:p+1024])
    assert parent[cookie:cookie+12] == bytes((167, 0, 9, 2)) + signature(row)
    assert row[0x320:0x330] == bytes.fromhex('0e8ba39003ee8ba32d8ba32d8ea360ff')
    assert row[0x330:0x380] == bytes([255])*80
    blob = assemble(draw_source(), 0xa330)
    assert len(blob) == 79
    row[0x330:0x37f] = blob
    trial = bytearray(parent)
    trial[p:p+1024] = row
    trial[cookie+4:cookie+12] = signature(row)
    return bytes(trial)


def check_rows(parent):
    """Run the actual resident clip/rotate leaf with both proposed masks."""
    from coop_mario_kernel import MPU
    image = stage_draw(parent)
    p = 1048592 + 214 * 1024
    cpu = MPU()
    cpu.memory[0xa000:0xa400] = image[p:p+1024]

    def call(pc, a):
        cpu.pc, cpu.a, cpu.sp = pc, a, 244
        cpu.stPushWord(0x7ffe)
        for _ in range(150):
            if cpu.pc == 0x7fff:
                break
            cpu.step()
        assert cpu.pc == 0x7fff and cpu.sp == 244
        return cpu.a

    count = 0
    for cursor in (0, *range(16, 256, 4)):
        for phase in range(16):
            cpu.x = cursor
            call(0xa330, phase)
            for partner, address in enumerate((4, 0xa384)):
                cpu.memory[0xa38b] = cpu.memory[address]
                for row in range(8):
                    clip = (255, 127, 240, 0)[phase % 4]
                    body = (255, 85, 170, 60)[row % 4]
                    cpu.memory[0xa38e] = clip
                    expected = split(cursor, phase, row + 1)[partner]
                    assert call(0xa320, body) == expected & clip & body
                    assert cpu.memory[0xa38b] == expected and cpu.x == cursor
                    count += 1
    return count


def check_atlas(parent):
    """Every occupied cell must get a turn, including different simultaneous poses."""
    image = stage_draw(parent)
    p = 1048592 + 212 * 1024 + 16
    poses = [image[p+n*10:p+n*10+10] for n in range(13)]
    assert poses[0][:2] == bytes((168, 170))
    for top, bottom, *rows in poses:
        for y, occupied in enumerate(rows):
            for x in range(8):
                address = 1048592 + (top if y < 4 else bottom)*1024 + ((y % 4)*8+x)*32
                assert bool(occupied & (1 << x)) == any(image[address:address+32]), (top, bottom, y, x)
    count = 0
    for columns in range(1, 8):
        cursor = 256 - 32*columns
        masks = [[split(cursor, phase, y+1) for y in range(8)] for phase in range(16)]
        for first in poses:
            for second in poses:
                seen = [0]*16
                for phase in masks:
                    used = 0
                    for y, (left, right) in enumerate(phase):
                        a, b = left & first[2+y], right & second[2+y]
                        seen[y] |= a
                        seen[8+y] |= b
                        used += a.bit_count() + b.bit_count()
                    assert used <= columns*8
                    count += 1
                assert bytes(seen) == first[2:] + second[2:]
    return count


def reserve_source(parent):
    """Clear reserved sprites before the P2 drawing pass."""
    from coop_mario_kernel import assemble
    p = 1048592 + 214*1024
    code = bytearray(stage_draw(parent)[p:p+1024])
    old = bytes(code[0x280:0x2e6])
    assert old[18:23] == bytes.fromhex('a002adaa5d')
    assert old.endswith(bytes.fromhex('0001112555ad77ef'))
    assert code[0x2e6:0x300] == bytes([255])*26
    # Preserve the entire publisher, including the high byte of JMP $A186.
    assert code[0x30c:0x320] == bytes.fromhex('4c86a1') + bytes([255])*17
    # Use dead Mask for P2 and retired GridX for phase. The in-place
    # rotations save the space to clear the slots before drawing P1.
    worker = SPLIT.replace('$05', '$02').replace('$06', '$a384')
    for byte in ('$04', '$02'):
        worker = worker.replace(f'lda {byte}\ncmp #$80\nrol a\nsta {byte}',
                                f'asl {byte}\nbcc @rot{byte[1:]}\ninc {byte}\nrot{byte[1:]}:')
    worker = worker.replace('sbc $02\ntay', '''sbc $02
pha
asl a
asl a
asl a
jsr $a30f
pla
tay''')
    body = assemble(worker, 0xa32f)
    assert len(body) <= 81
    code[0x32f:0x380] = body.ljust(81, b'\xff')
    ready = 0xa280 + old.index(bytes.fromhex('8d8ba3a90160')) + 26
    guard = assemble(f"""
lda $0768
cmp #$23
bne @ordinary
lda $076b
cmp #$17
bne @ordinary
lda $5da3
jsr $a32f
lda $04
jmp ${ready:04x}
.hex ea
ordinary:
""", 0xa292)
    assert len(guard) == 26
    # All relative branches in the existing tail stay internal.
    table = 0xa2de + len(guard)
    moved = old[18:].replace(bytes.fromhex('b9dea2'), bytes((0xb9, table & 255, 0xa2)))
    # The rotation loop also has an absolute back edge.
    assert moved.count(bytes.fromhex('4ccda2')) == 1
    moved = moved.replace(bytes.fromhex('4ccda2'), bytes((0x4c, 0xcd + len(guard), 0xa2)))
    code[0x292:0x2e6+len(guard)] = guard + moved
    advance = assemble("""
tay
beq @done
lda #$f8
loop:
sta $0200,x
inx
inx
inx
inx
dey
bne @loop
done:
rts
""", 0xa30f)
    assert len(advance) == 16
    code[0x30f:0x31f] = advance
    return code


def check_reserve(parent):
    from coop_mario_kernel import MPU
    cpu = MPU()
    cpu.memory[0xa000:0xa400] = reserve_source(parent)
    cpu.memory[0x767:0x769] = [194, 35]
    cpu.memory[0x76b] = 23
    count = 0
    for cursor in range(16, 256, 4):
        for phase in range(16):
            cpu.memory[0xa380], cpu.memory[0x5da3] = cursor, phase
            cpu.pc, cpu.sp = 0xa280, 244
            cpu.stPushWord(0x7ffe)
            cpu.memory[0x200:0x300] = list(range(256))
            for _ in range(600):
                if cpu.pc == 0x7fff:
                    break
                cpu.step()
            first, second = split(cursor, phase, 0)
            assert cpu.pc == 0x7fff and cpu.sp == 244 and cpu.a == 1
            assert cpu.memory[0xa38b] == first and cpu.memory[2] == second
            assert cpu.x == (cursor + 32*second.bit_count()) % 256
            expected = list(range(256))
            for y in range(cursor, cursor + 32*second.bit_count(), 4):
                expected[y] = 248
            assert cpu.memory[0x200:0x300] == expected
            count += 1
    return count


def unchanged_reservations(parent):
    """Exercise the relocated ordinary loop including wrap, table reads and solo."""
    from coop_mario_kernel import MPU
    p = 1048592 + 214*1024
    old, new = MPU(), MPU()
    old.memory[0xa000:0xa400] = parent[p:p+1024]
    new.memory[0xa000:0xa400] = reserve_source(parent)
    count = 0
    for mode, hero, variant in ((0, 35, 23), (194, 0, 0), (194, 139, 23), (194, 35, 22)):
        for tier in range(3):
            for cursor in range(16, 256, 4):
                for phase in range(8):
                    results = []
                    for cpu in (old, new):
                        cpu.memory[0x767:0x769] = [mode, hero]
                        cpu.memory[0x76b], cpu.memory[0x5daa] = variant, tier
                        cpu.memory[0xa380], cpu.memory[0xa38c] = cursor, phase
                        cpu.memory[0x200:0x300] = list(range(256))
                        cpu.pc, cpu.sp, cpu.y, cpu.p = 0xa280, 244, 0, 32
                        cpu.stPushWord(0x7ffe)
                        for _ in range(256):
                            if cpu.pc == 0x7fff:
                                break
                            cpu.step()
                        assert cpu.pc == 0x7fff and cpu.sp == 244
                        results.append((cpu.a, cpu.x, cpu.y, cpu.memory[0xa380:0xa398],
                                        cpu.memory[0x200:0x300]))
                    assert results[0] == results[1], (mode, hero, variant, tier, cursor, phase)
                    count += 1
    return count
