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
    return SPLIT.replace('$05', '$a384').replace('$06', '$05').replace('$04', '$07')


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
            masks = (cpu.memory[7], cpu.memory[0xa384]) if draw else cpu.memory[4:6]
            assert tuple(masks) == split(cursor, phase, 0)
            if draw:
                assert all(cpu.memory[i] == i for i in (0, 1, 2, 3, 4, 6))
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
            for partner, address in enumerate((7, 0xa384)):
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
    worker = SPLIT.replace('$04', '$07').replace('$06', '$a384')
    for byte in ('$07', '$05'):
        worker = worker.replace(f'lda {byte}\ncmp #$80\nrol a\nsta {byte}',
                                f'asl {byte}\nbcc @rot{byte[1:]}\ninc {byte}\nrot{byte[1:]}:')
    worker = worker.replace('sbc $05\ntay', '''sbc $05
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
lda $05
sta $a384
lda $07
; The last ADC in the split is a column count in 0..7 plus 0..1.
; It clears V and the rest of the worker never sets V.
bvc ${ready:04x}
ordinary:
""", 0xa292)
    assert len(guard) == 29
    # Fold both INYs into the three constants. On the full path X just
    # wrapped, so TXA supplies the zero mask. Ready and its table stay fixed.
    assert old[18:37] == bytes.fromhex('a002adaa5df002a004ad68074a9002a00ac8c8')
    moved = bytes.fromhex('a004adaa5df002a006ad68074a9002a00c') + old[37:]
    moved = moved.replace(bytes.fromhex('b9dea2'), bytes.fromhex('b9f8a2'))
    moved = moved.replace(bytes.fromhex('4ccda2a900'), bytes.fromhex('4ce8a28a'))
    moved = moved.replace(bytes.fromhex('883008c980'), bytes.fromhex('883007c980'))
    assert len(guard + moved) == 110
    code[0x292:0x300] = guard + moved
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
            assert cpu.memory[0xa38b] == first and cpu.memory[0xa384] == second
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


def check_lead_draw(parent):
    """Run the resident body from screen conversion through the final OAM write."""
    from coop_mario_kernel import MPU
    cpu = MPU()
    m = cpu.memory
    m[0xa000:0xa400] = reserve_source(parent)
    atlas = 1048592 + 212*1024
    m[0xd000:0xd400] = parent[atlas:atlas+1024]
    m[0x767:0x769] = [194, 35]
    m[0x76b], m[0xbd], m[0xa4] = 23, 176, 1
    count = 0
    for pose in range(13):
        offset = 16 + 10*pose
        for phase in range(16):
            for pos, left in ((4, False), (96, True), (236, True), (120, False)):
                cursor = 16 + 4*((pose*16+phase) % 60)
                m[0x200:0x300] = [99]*256
                m[0x75], m[0x53e] = pos, 2 if left else 1
                m[0xa380], m[0x5da3] = cursor, phase
                m[3:5] = [offset, 0xd0]
                cpu.pc, cpu.sp, cpu.p = 0xa07b, 244, 32
                cpu.stPushWord(0x7ffe)
                for _ in range(2500):
                    if cpu.pc == 0x7fff:
                        break
                    cpu.step()
                assert cpu.pc == 0x7fff and cpu.sp == 244
                assert m[3:5] == [offset, 0xd0]
                assert m[0xa384] == split(cursor, phase, 0)[1]
                expected = [99]*256
                end = cursor + 32*split(cursor, phase, 0)[1].bit_count()
                for index in range(cursor, end, 4):
                    expected[index] = 248
                for y in range(8):
                    mask = m[0xd000+offset+2+y] & split(cursor, phase, y+1)[0]
                    for col in range(8):
                        x = pos + (32-col*8 if left else col*8-24)
                        if 0 <= x < 256 and mask & (1 << col):
                            expected[end:end+4] = [80+16*y, 1+16*y+2*col, 64 if left else 0, x]
                            end += 4
                assert m[0x200:0x300] == expected, (pose, phase, pos, left, cursor)
                count += 1
    return count

# After column preparation, draw P1 past the reserved slots. The P2 pass
# reuses the same coordinate and row routines with a fresh page pair.
HEAD = """
bit $a381
bmi @second
jsr $a280
jsr $a120
lda $0767
cmp #$c2
bne @finish
lda $0768
cmp #$23
bne @finish
lda $076b
cmp #$17
bne @finish
; This call is inside DrawAll. The dispatcher's throttle is reset only
; after DrawAll returns, so $013c still counts prior skipped updates.
lda $a384
beq @finish
sta $a38b
txa
pha
lda $a381
pha
lda #$80
sta $a381
jsr $a398
pla
sta $a381
pla
tax
finish:
sec
rts
second:
ldx $a380
lda #$81
jmp $a120
.org a1f2
inc $0146
bit $5da2
bvc @right
jmp $a0c0
right:
jmp $a0a5
"""

PARTNER = """
lda $5d9f
bmi @jump
bne @fall
lda $dd
and #$07
beq @idle
cmp #$04
bcs @duck
lda $5da3
lsr a
lsr a
and #$03
tax
lda @walking,x
bne @pose
fall:
lda #$1a
bne @pose
jump:
lda #$42
bne @pose
duck:
lda #$7e
bne @pose
idle:
lda #$10
pose:
; Branch targets supply the row offset directly.
sta $03
; The lead's row pointer high byte is still D0.
ldy #$00
lda ($03),y
sta $014d
iny
lda ($03),y
sta $014e
lda #$80
sta $73e6
sta $73e7
sty $73ee
sty $06
lda $5d9d
sta $a382
dey
sty $a383
lda $5d9e
sec
sbc #$70
sta $09
tya
sbc #$00
sta $0a
jmp $a1f2
walking:
.hex 1a242e1a
"""

def paired_source(parent):
    from coop_mario_kernel import assemble
    code = reserve_source(parent)
    assert code[0x11b:0x120] == bytes.fromhex('2080a2eaea')
    code[0x11b:0x11e] = assemble('jmp $a1a7', 0xa11b)
    for origin, limit, src in ((0xa1a7, 0xa200, HEAD), (0xa398, 0xa400, PARTNER)):
        data = assemble(src, origin)
        assert len(data) <= limit-origin
        index = origin-0xa000
        assert code[index:index+len(data)] == b'\xff'*len(data)
        code[index:index+len(data)] = data
    return code


def check_pair(parent):
    from coop_mario_kernel import MPU
    cpu = MPU()
    m = cpu.memory
    m[0xa000:0xa400] = paired_source(parent)
    atlas = 1048592 + 212*1024
    m[0xd000:0xd400] = parent[atlas:atlas+1024]
    m[0x767:0x769] = [194, 35]
    m[0x76b], m[0xbd], m[0xa4] = 23, 176, 1
    count = peak = 0
    for pose in range(13):
        offset = 16 + 10*pose
        for phase in range(16):
            for pad, vy, row in ((0, 0, 0), (1, 0, (1, 2, 3, 1)[phase//4]),
                                 (4, 0, 11), (2, 254, 5), (0, 1, 1)):
                for x2, left, top in ((4, False, 80), (152, True, -16), (236, True, 96)):
                    cursor = 16 + 4*((pose*16+phase) % 60)
                    m[0x200:0x300] = [99]*256
                    m[0x75], m[0x53e] = 88, 1
                    m[0xa380], m[0x5da3], m[0xa381] = cursor, phase, pose
                    m[0x5d9d:0x5da0] = [x2, top+112, vy]
                    m[0x5da2], m[0xdd] = int(left)*64, pad
                    m[3:5] = [offset, 0xd0]
                    m[0x14d:0x14f] = [0, 0]
                    cpu.pc, cpu.sp, cpu.p = 0xa07b, 244, 32
                    cpu.stPushWord(0x7ffe)
                    start = cpu.processorCycles
                    for _ in range(4000):
                        if cpu.pc == 0x7fff:
                            break
                        cpu.step()
                    assert cpu.pc == 0x7fff and cpu.sp == 244 and cpu.p & 1
                    peak = max(peak, cpu.processorCycles-start)
                    assert m[0xa381] == pose
                    expected = [99]*256
                    cut = cursor + 32*split(cursor, phase, 0)[1].bit_count()
                    for j in range(cursor, cut, 4):
                        expected[j] = 248
                    for p, index, origin, flip, base_y, frame in (
                            (0, cut, 88, False, 80, pose), (1, cursor, x2, left, top, row)):
                        record = 0xd010 + 10*frame
                        if p and cut > cursor:
                            assert m[0x14d:0x14f] == m[record:record+2], (pose, phase, pad, vy)
                        for y in range(8):
                            mask = m[record+2+y] & split(cursor, phase, y+1)[p]
                            for col in range(8):
                                x = origin + (32-col*8 if flip else col*8-24)
                                sy = base_y+16*y
                                if 0 <= x < 256 and 0 <= sy < 240 and mask & (1 << col):
                                    expected[index:index+4] = [sy, 1+128*p+16*y+2*col, 64*flip+p, x]
                                    index += 4
                        if p:
                            assert index <= cut
                        else:
                            assert cpu.x == index % 256
                    assert m[0x200:0x300] == expected, (pose, phase, pad, vy, x2)
                    count += 1
    return count, peak

def compose(parent):
    """Private double-Giant candidate only. Keep the solo selection overlay."""
    from pathlib import Path
    from hashlib import sha256
    from coop_mario_kernel import assemble
    from coop_guest_marios import CHR, PAGES
    code = paired_source(parent)
    meta = parent[CHR+212*1024:CHR+213*1024]
    scene = Path('tools/reference/mega_giant_mario_selection_1110.s').read_bytes()
    signature = sha256(meta+code[:512]+bytes([255])*128+code[640:]+scene).digest()[:8]
    out = bytearray(parent)
    p = CHR+214*1024
    out[p:p+1024] = code
    k = 16+84*8192+0x1eec
    out[k+4:k+12] = signature
    # Defer only when both Giant actors are in normal play. P1 spectator
    # and scripted transitions retain the generic P2 renderer.
    gate = assemble("""
lda $013c
bne @end
ldx $076b
cpx #$17
bne @normal
lda $6002
bne @normal
lda $730a
cmp #$09
bne @normal
lda $075f
bmi @normal
lda $0f
cmp #$08
beq @end
normal:
jmp $a009
end:
rts
""", 0xa800)
    assert len(gate) <= 48
    p = CHR+PAGES[2]*1024
    assert parent[p:p+48] == bytes([234])*48
    out[p:p+len(gate)] = gate
    p = CHR+PAGES[0]*1024
    assert parent[p:p+11] == bytes.fromhex('ad3c01f00160ae6b07e037')
    out[p:p+3] = assemble('jmp $a800', 0xa000)
    return bytes(out)


def observe(image, tag='dual-giant', diagnostic=False):
    def track(text, marker):
        if diagnostic:
            text=text.replace("assert(count>0,'Missing P2 sprites '..update)", "")
        return text.replace(marker, marker+"""
   qm.motion=qm.motion or {}
   local top,lower,lead=0,0,0
   for j=0x210,0x2fc,4 do
    if r(j)<240 then
     local slot=r(j+1)&193
     if slot==129 then top=top+1 elseif slot==193 then lower=lower+1
     elseif slot==1 or slot==65 then lead=lead+1 end
    end
   end
   table.insert(qm.motion,{update,lead,top,lower,r(0x14b),r(0x14c),r(0x14d),r(0x14e),r(0x5d9f),r(0xdd)})
""")
    guest.runs.mini.observe(image, guest.GIANT, tag, transform=track,
                            expected_pages=range(1024) if diagnostic else [170,174,178,182,190,202])

CHILD = '6ce67523f82c4f59ad9a4f25df339f7dc7220bfe99de813812789df073f303d2'


def build():
    import coop_costume_fire as prior
    return compose(prior.build())


def qualify():
    import json
    import coop_costume_fire as prior
    from coop_expanded_checks import check_mount
    from coop_edn8_pair import PIN
    read = guest.read
    parent = prior.build()
    image = compose(parent)
    assert guest.H(image) == CHILD and guest.H(parent) == read('costume-gate')['candidate_SHA256']
    assert check_mount(image) == read('wall-gate')['bootstrap']
    assert check_reserve(parent) == 960 and unchanged_reservations(parent) == 5760
    assert check_atlas(parent) == 18928 and check_lead_draw(parent) == 832
    cases, peak = check_pair(parent)
    assert cases == 3120
    row = read('dual-giant')
    assert row['candidate_SHA256'] == CHILD and row['name'] == guest.GIANT
    q = row['checks']
    assert q['readback'] == 6144 and q['cookie'] == 165
    trace = q['motion']
    assert len(trace) == q['bodyChecks'] >= 70
    assert all(min(t[1:4]) > 0 for t in trace)
    assert any(t[4:6] != t[6:8] for t in trace)
    assert {168, 172, 176, 180, 188} <= {t[6] for t in trace}
    for pose in ('standing', 'duck'):
        row = read('rygar-dualgiant-' + pose)
        assert row['candidate_SHA256'] == CHILD and row['passed']
        assert row['trace'] == read('rygar-costume-' + pose)['trace']
    stage = read('dualgiant-stage')
    assert stage['candidate_SHA256'] == CHILD and stage['passed']
    for name in ('MARIO', 'LUIGI'):
        qm = stage['rows'][name]['receipt']['qm']
        assert qm['pole'] < qm['finished'] and qm['route'][-1][9] == 194
    opening = read('dualgiant-opening')
    assert opening['candidate_SHA256'] == CHILD and set(opening['rows']) == {'QUICK MAN', 'VIC VIPER', 'DONKEY KONG'}
    report = dict(candidate_SHA256=CHILD, parent_SHA256=prior.CHILD, mapper_SHA256=PIN,
                  private_only=True, paired_draw_cases=cases, peak_draw_cycles=peak,
                  native_redraws=len(trace), p2_top_min=min(t[2] for t in trace),
                  p2_bottom_min=min(t[3] for t in trace), unchanged_reservations=5760,
                  scope='Both Giants in ordinary 1-1 play. Checks OAM and CHR shadows, not scanline output. Mixed leads still show small P2. P2 collision and demolition unchanged. No hardware test.')
    (guest.QA/'coop-dualgiant-gate.json').write_text(json.dumps(report, indent=2)+'\n')
    return image


def install():
    from pathlib import Path
    import coop_costume_fire as prior
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image = qualify()
    assert guest.H(TARGET.with_suffix('.rbf').read_bytes()) == PIN
    assert guest.H(TARGET.with_name('LICENSE.txt').read_bytes()) == guest.read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent == Path.cwd()/'build'/'coop-physics'
    assert guest.H(TARGET.read_bytes()) in (prior.CHILD, CHILD)
    if TARGET.read_bytes() != image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes() == image
    print(TARGET, guest.H(image))
