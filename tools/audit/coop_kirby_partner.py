"""Source-only Kirby P2 body using the supplied native pose records.

Install after ``coop_pose_space.install``. The caller admits an ordinary
completed P2 draw ($013C == 0), then FarCalls 119:AA5C for partner ID $21.
This frontend owns no movement, attack, palette upload or menu behavior.
"""
from hashlib import sha256

from coop_mario_kernel import assemble
from coop_pose_space import farcall


PARTNER_ID = 0x21
ENTRY = (119, 0xAA5C)
CONTINUATION = (125, 0xACD3)
ART_BANK = 73
CHR_TABLE, LO_TABLE, HI_TABLE = 0xC000, 0xC07A, 0xC0F4
POSES = (0x00, 0x12, 0x14, 0x16, 0x22, 0x2A)


def sources():
    """Return two bounded workers; P1 identity and native state stay literal."""
    front = """
ldx #$00
lda $5d9f
beq @ground
bpl @falling
ldx #$22
bne @facing
falling:
ldx #$2a
bne @facing
ground:
lda $dd
and #$03
beq @facing
lda $5da3
lsr a
lsr a
and #$03
tax
lda @walk,x
tax
facing:
bit $5da2
bvc @ready
inx
ready:
""" + farcall(CONTINUATION[1], CONTINUATION[0], tail=True) + """
walk:
.hex 12141614
"""
    # ACB8 is the retained turtle gateway: origin16, common109:AC55,
    # then restoration of this exact saved C mapping below its FarCall frame.
    body = """
lda $7da1
pha
lda #$c9
sta $7da1
sta $5116
lda $c000,x
sta $014e
inc $0146
lda #$81
sta $73e7
lda #$01
sta $73ee
sta $06
lda $c07a,x
sta $09
lda $c0f4,x
sta $0a
ldy #$00
jmp $acb8
"""
    return front, body


def layout():
    front, body = sources()
    chunks = ((ENTRY, assemble(front, ENTRY[1]), 60),
              (CONTINUATION, assemble(body, CONTINUATION[1]), 55))
    assert len(chunks[0][1]) == 60
    assert len(chunks[1][1]) == 48
    assert all(len(code) <= size for _, code, size in chunks)
    return chunks


def install(image):
    """Modify only the exact released EA preimages, returning an inverse journal."""
    from coop_pose_space import layout as shared_layout
    assert isinstance(image, bytearray)
    for name in ('common', 'native_gateway'):
        bank, addr, code = shared_layout()[name]
        at = 16 + bank * 8192 + (addr & 8191)
        assert image[at:at + len(code)] == code, ('shared reader missing', name)
    # This existing tail must remain available, including its C restoration.
    gateway = assemble('lda #$10\nsta $04\n' + farcall(0xAC55, 109) +
                       'pla\nsta $7da1\nsta $5116\nrts\n', 0xACB8)
    at = 16 + 125 * 8192 + 0xCB8
    assert len(gateway) == 27 and image[at:at + 27] == gateway
    chunks = layout()
    journal = []
    for (bank, addr), code, size in chunks:
        at = 16 + bank * 8192 + (addr & 8191)
        assert image[at:at + size] == b'\xea' * size, (bank, hex(addr))
        journal.append(dict(offset=at, before=bytes(image[at:at + len(code)]).hex(),
                            after=bytes(code).hex()))
    before = sha256(image).hexdigest()
    for change in journal:
        at = change['offset']
        code = bytes.fromhex(change['after'])
        image[at:at + len(code)] = code
    return dict(parent_SHA256=before, candidate_SHA256=sha256(image).hexdigest(),
                journal=journal, partner_ID=PARTNER_ID, entry='119:AA5C',
                bytes=sum(len(code) for _, code, _ in chunks),
                reserved='125:AD03..<AD0A (7 bytes)', new_RAM_bytes=0,
                source_only=True, native_qualification=False)


def pose_records(image,poses=POSES):
    """Bind all selected original records to their supplied source and pages."""
    import re
    from pathlib import Path
    text = Path('src/kirby_art.inc').read_text()
    source_pages = [int(v) for v in re.findall(r'\b\d+\b',
                    text.split('KbBodyChr:\n', 1)[1].split('KbBodyLo:', 1)[0])]
    assert len(source_pages) == 122
    at = 16 + ART_BANK * 8192
    art = image[at:at + 8192]
    assert art[:122] == bytes(source_pages)
    records = {}
    for index in sorted({p + left for p in poses for left in (0, 1)}):
        p = art[LO_TABLE - 0xC000 + index] + 256 * art[HI_TABLE - 0xC000 + index]
        assert 0xC16E <= p < 0xE000
        start = p - 0xC000
        size = art[start]
        data = bytes(art[start:start + size + 1])
        name = f'KbBody{index:02x}'
        body = text.split(name + ':\n', 1)[1].split('KbBody', 1)[0]
        supplied = bytes(int(v)&255 for v in re.findall(r'-?\b\d+\b', body))
        assert data == supplied and size and size % 4 == 0, name
        assert all(tile < 64 and not attr & 0x3C
                   for tile, attr in zip(data[1::4], data[2::4]))
        records[index] = dict(pointer=p, page=256 + art[index], data=data)
    return records


def check(image):
    """Execute assembled frontends/common reader with mapped FarCall transport.

    The transport preserves genuine JSR/RTS frames but is simulated here;
    root's native/interrupt verification remains the delivery authority.
    """
    from itertools import product
    from py65.devices.mpu6502 import MPU
    from coop_pose_space import layout as shared_layout
    chunks = layout()
    for (bank, addr), code, _ in chunks:
        at = 16 + bank * 8192 + (addr & 8191)
        assert image[at:at + len(code)] == code
    records = pose_records(image)
    pages = {bank: image[16 + bank * 8192:16 + (bank + 1) * 8192]
             for bank in (119, 125, 109)}
    cpu = MPU(memory=bytearray(65536))
    m = cpu.memory
    art = 16 + ART_BANK * 8192
    m[0xC000:0xE000] = image[art:art + 8192]
    count = 0
    for state, left, x, y, free in product(range(7), (0, 1),
                                         (0, 120, 252), (0, 192, 239), (0, 1, 3, 48)):
        m[:0x8000] = bytes(0x8000)
        m[0xA000:0xC000] = pages[119]
        m[0x200:0x300] = bytes([42]) * 256
        slots = [0x210 + 4 * j for j in range(60) if j % 5][:free]
        for slot in slots:
            m[slot] = 248
        m[0x768] = PARTNER_ID
        m[0x5D9D], m[0x5D9E], m[0x5DA2] = x, y, left * 64
        m[0x7DA1] = m[0x5116] = 0x93
        m[0xDD] = 1 if 1 <= state <= 4 else 0
        m[0x5DA3] = (state - 1) * 4 & 255
        m[0x5D9F] = 0xFC if state == 5 else 3 if state == 6 else 0
        # A nonzero publication epoch catches accidental clearing.
        m[0x146] = 17
        before = bytes(m[0x200:0x300])
        identity = bytes(m[0x6000:0x8000])
        cpu.pc, cpu.sp, cpu.a, cpu.x, cpu.y = ENTRY[1], 255, 0x83, 0xA1, 0xB2
        cpu.stPushWord(0x7FFF)
        active_bank = 119
        returns = []
        for _ in range(5000):
            if cpu.pc == 0x8000:
                break
            if cpu.pc == 0x015A:
                bank = cpu.a & 127
                target = m[0x16C] + 256 * m[0x16D]
                assert (bank, target) in ((125, 0xACD3), (109, 0xAC55))
                # Substitute a resident return address for the real nested
                # transport. Tail entry also has a genuine existing frame.
                returns.append((active_bank, cpu.stPopWord()))
                cpu.stPushWord(0x7FFE)
                m[0xA000:0xC000] = pages[bank]
                active_bank, cpu.pc = bank, target
            elif cpu.pc == 0x7FFF:
                active_bank, ret = returns.pop()
                m[0xA000:0xC000] = pages[active_bank]
                cpu.pc = ret + 1
            else:
                cpu.step()
        assert cpu.pc == 0x8000 and cpu.sp == 255 and not returns
        frame = (0x00, 0x12, 0x14, 0x16, 0x14, 0x22, 0x2A)[state] + left
        record = records[frame]
        data = record['data']
        expected = bytearray(before)
        for slot, j in zip(slots, range(1, len(data), 4)):
            tile, attr, dy, dx = data[j:j + 4]
            sx = x + (dx + 128) % 256 - 128
            expected[slot - 512:slot - 508] = bytes((
                (y + dy - 16) & 255 if 0 <= sx < 256 else 248,
                tile | 193, attr | 1, sx if 0 <= sx < 256 else 248))
        assert bytes(m[0x200:0x300]) == expected, (state, left, x, y, free)
        assert (m[0x73E7], m[0x14E], m[0x73EE], m[0x146]) == (
            0x81, record['page'] & 255, 1, 18)
        assert m[0x7DA1] == m[0x5116] == 0x93
        # C shadow is restored; private identity/audio/native state is literal.
        assert all(m[a] == identity[a - 0x6000]
                   for a in range(0x6000, 0x8000)
                   if a not in (0x73E7, 0x73EE, 0x7DA1))
        count += 1
    return dict(cases=count, native_records=len(records),
                pages=sorted({v['page'] for v in records.values()}),
                worker_bytes=sum(len(code) for _, code, _ in chunks),
                source_only=True, FarCall_transport='simulated',
                native_qualification=False)
