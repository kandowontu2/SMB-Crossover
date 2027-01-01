"""Source-only stacked co-op names/scores; no ROM writer or installation.

The temporary-origin workers are intended for root's explicit packing pass.
Only after P2's commit restores all 32 P1 selector bytes may B800..<B810
become the retained P2 canonical name.  B810..<B820 remains untouched.
MMC5 ExRAM stays in CPU mode 2; ordinary nametable attributes color the HUD.
Run the CLI through run_bounded_build_v1, output build/coop-card-text.
"""
from hashlib import sha256
from pathlib import Path
import json

from coop_mario_kernel import assemble
from coop_expansion import call

P2_NAME = 0xb800
P1_SCORE, P2_SCORE = 0x07af, 0x07b5
QUEUE, QUEUE_OFFSET, QUEUE_CAPACITY = 0x04af, 0x04ae, 85
H = lambda data: sha256(data).hexdigest()


def restore_source():
    """Exact current 32-byte P1 restore, including the saved graphics mode."""
    import coop_full_selector as selector
    from coop_partner_skin import extended
    with extended():
        return selector.copy_source(False)


COMMIT_TAIL = """
lda $6002
eor #$12
bne @ordinary
sta $6d9c
sta $6daa
ordinary:
lda #$00
sta $5daa
lda #$02
sta $0766
lda #$c2
sta $0767
inc $076a
rts
"""


def capture_source():
    """Replace the current selector's complete second-commit body.

    Re-emit the real canonical P2 name while its selected identity is live.
    Keep the existing queue byte-exact, then retire the P1 snapshot only
    after its full native restoration.  The genuine stack carries the name
    across that restoration; there is no extra RAM or CHR allocation.
    """
    return """
php
tya
pha
ldx #$07
saveZp:
lda $03,x
pha
dex
bpl @saveZp
lda $016a
pha
lda $016c
pha
lda $016d
pha
lda $04ae
pha
ldx #$14
savePacket:
lda $04af,x
pha
dex
bpl @savePacket
lda #$00
sta $016a
tay
""" + call(194, 0xa32c, False) + """
ldx #$0f
saveName:
lda $04b2,x
pha
dex
bpl @saveName
""" + restore_source() + """
ldx #$00
keepName:
pla
sta $b800,x
inx
cpx #$10
bne @keepName
ldx #$00
restorePacket:
pla
sta $04af,x
inx
cpx #$15
bne @restorePacket
pla
sta $04ae
pla
sta $016d
pla
sta $016c
pla
sta $016a
ldx #$00
restoreZp:
pla
sta $03,x
inx
cpx #$08
bne @restoreZp
pla
tay
ldx #$ff
plp
""" + COMMIT_TAIL


def packet_template():
    """83 data bytes plus terminator; the native bottom writer adds coins.

    Names occupy columns 1..16, P1 rows 0/1 and P2 rows 2/3.  The icon at
    row1/column18 has its own 2x2 attribute cell above WORLD, outside names.
    The regular next screen task emits coin digits at2034 and world at2073.
    """
    world = bytes(0x24 if c == ' ' else ord(c)-55 for c in 'WORLD  TIME')
    result = (bytes.fromhex('23c07faa 23c401ae 20520b') + world
              + bytes.fromhex('200110') + bytes([0x24])*16
              + bytes.fromhex('204110') + bytes([0x24])*16
              + bytes.fromhex('202206') + bytes(6)
              + bytes.fromhex('206206') + bytes(6)
              + bytes.fromhex('2032022e29 00'))
    assert len(result) == 84 and len(result) <= QUEUE_CAPACITY
    return result


def header_source():
    """Call after the real canonical A0 writer; caller must admit co-op.

    Entry queue is the native40-byte top packet plus its20-byte full-name
    append.  The helper retains AXYP and scratch, uses the already mapped
    RAM12 P2 name and copies the two independent native six-digit scores.
    """
    return """
php
pha
txa
pha
tya
pha
ldx #$0f
savePrimary:
lda $04da,x
pha
dex
bpl @savePrimary
ldx #$53
copyTemplate:
lda @template,x
sta $04af,x
dex
bpl @copyTemplate
ldx #$00
names:
pla
sta $04c8,x
lda $b800,x
sta $04db,x
inx
cpx #$10
bne @names
ldx #$05
scores:
lda $07af,x
sta $04ee,x
lda $07b5,x
sta $04f7,x
dex
bpl @scores
lda $04ee
bne @primaryReady
lda #$24
sta $04ee
primaryReady:
lda $04f7
bne @partnerReady
lda #$24
sta $04f7
partnerReady:
lda #$53
sta $04ae
pla
tay
pla
tax
pla
plp
rts
template:
.hex """ + packet_template().hex() + '\n'


def route_source(status_data):
    """Same-bank replacement for LDA StatusBarData,Y in the numeric writer.

    Y2 is P1 score; Y4 P2 score remains2062.  Either player's coin count
    goes to2034.  All solo values, registers and public non-NZ flags remain
    literal.  Caller retains the original high-address and length loads.
    """
    return f"""
php
lda $0767
cmp #$c2
bne @native
cpy #$02
beq @primary
cpy #$06
beq @coins
cpy #$08
beq @coins
native:
plp
lda ${status_data:04x},y
rts
primary:
plp
lda #$22
rts
coins:
plp
lda #$34
rts
"""


def program(origin=0xa000, status_data=0x9800):
    """Temporary packing only: no origin in this module is a storage grant."""
    capture = bytes(assemble(capture_source(), origin))
    head_origin = origin+len(capture)
    header = bytes(assemble(header_source(), head_origin))
    route_origin = head_origin+len(header)
    route = bytes(assemble(route_source(status_data), route_origin))
    return dict(capture=capture, header=header, route=route,
                capture_origin=origin, header_origin=head_origin,
                route_origin=route_origin, total=len(capture)+len(header)+len(route))


def commands(packet):
    result = []
    cursor = 0
    while packet[cursor]:
        high, low, control = packet[cursor:cursor+3]
        size = 1 if control & 0x40 else control & 0x3f
        result.append((high*256+low, control, bytes(packet[cursor+3:cursor+3+size])))
        cursor += 3+size
    return result, cursor


def qualify(output):
    """In-memory worker boundaries; native canonical transport is root scope."""
    from py65.devices.mpu6502 import MPU
    from itertools import product
    import coop_full_selector as selector
    from coop_partner_skin import extended
    p = program()
    m = bytearray(65536)
    for key in ('capture', 'header', 'route'):
        at = p[key+'_origin']
        m[at:at+len(p[key])] = p[key]
    cpu = MPU(memory=m)
    m[0x5104] = 2
    with extended():
        saved = selector.SAVED
    cases = minimum = 0
    minimum = 255
    # Distinct real-world classes: native, extended, alternate, Madeline;
    # arbitrary queue contents ensure capture never depends on stale text.
    for seed, flags, owner in product(range(4), (0x20,0x61,0xe7), (0,18,35,41)):
        old_queue = bytes((seed+37*i)&255 for i in range(85))
        name = bytes((seed+3*i)%37 for i in range(16))
        snapshot = bytes((seed+11*i)&255 for i in range(32))
        snapshot = bytearray(snapshot)
        snapshot[saved.index(0x6002)] = owner
        m[QUEUE:QUEUE+85] = old_queue
        m[QUEUE_OFFSET] = 27+seed
        m[0xb800:0xb820] = snapshot
        m[3:11] = bytes(range(91,99))
        m[0x16a],m[0x16c],m[0x16d] = 37,49,73
        m[0x76a] = 2
        cpu.pc,cpu.sp,cpu.p,cpu.y = p['capture_origin'],0xdf,flags,seed+3
        cpu.stPushWord(0x5aff)
        reached = 0
        for _ in range(3000):
            minimum = min(minimum,cpu.sp)
            if cpu.pc == 0x5b00:
                break
            if cpu.pc == 0x015a:
                assert (cpu.a,m[0x16c],m[0x16d],m[0x16a],cpu.y) == (194,0x2c,0xa3,0,0)
                # Typed canonical continuation: its real mapper/reader paths
                # are not modeled by these isolated stack/packet vectors.
                m[QUEUE:QUEUE+21] = bytes.fromhex('204111')+name+bytes((0x24,0))
                m[QUEUE_OFFSET] = 20
                m[3:11] = bytes(8)
                cpu.a,cpu.x,cpu.y,cpu.p = 0,19,0,0xff
                cpu.pc = cpu.stPopWord()+1
                reached += 1
            else:
                cpu.step()
        else:
            raise AssertionError(('capture bound',hex(cpu.pc)))
        assert reached == 1 and cpu.sp == 0xdf and cpu.y == seed+3 and cpu.x == 255
        assert m[QUEUE:QUEUE+85] == old_queue and m[QUEUE_OFFSET] == 27+seed
        assert m[0xb800:0xb810] == name and m[0xb810:0xb820] == snapshot[16:]
        assert bytes(m[a] for a in saved) == bytes(snapshot)
        assert m[3:11] == bytes(range(91,99))
        assert (m[0x16a],m[0x16c],m[0x16d]) == (37,49,73)
        assert (cpu.a,m[0x766],m[0x767],m[0x76a]) == (194,2,194,3)
        assert cpu.p & 0x7d == (flags | 0x30) & 0x7d
        cases += 1
    header_cases = 0
    for zero, flags in product((False,True),(0x20,0x61,0xe7)):
        one = bytes(range(10,26))
        two = bytes(range(20,36))
        m[0x4da:0x4ea],m[0xb800:0xb810] = one,two
        m[P1_SCORE:P1_SCORE+6] = bytes((0 if zero else 1,2,3,4,5,6))
        m[P2_SCORE:P2_SCORE+6] = bytes((0 if zero else 9,8,7,6,5,4))
        before_zp = bytes(m[:256])
        cpu.pc,cpu.sp,cpu.a,cpu.x,cpu.y,cpu.p = p['header_origin'],0xdf,53,71,83,flags
        cpu.stPushWord(0x5aff)
        for _ in range(2000):
            if cpu.pc == 0x5b00:break
            cpu.step()
        else:raise AssertionError('header bound')
        assert (cpu.a,cpu.x,cpu.y,cpu.sp,cpu.p) == (53,71,83,0xdf,flags|0x30)
        rows,size = commands(m[QUEUE:QUEUE+85])
        assert size == m[QUEUE_OFFSET] == 83
        by_address = {a:v for a,_,v in rows}
        assert by_address[0x2001] == one and by_address[0x2041] == two
        assert by_address[0x2022] == bytes((36 if zero else 1,2,3,4,5,6))
        assert by_address[0x2062] == bytes((36 if zero else 9,8,7,6,5,4))
        assert by_address[0x2032] == bytes.fromhex('2e29')
        assert by_address[0x23c4] == bytes.fromhex('ae')
        assert bytes(m[:256]) == before_zp and m[0x5104] == 2
        header_cases += 1
    route_cases = 0
    status = bytes.fromhex('f006620662066d026d027a03')
    m[0x9800:0x980c] = status
    for cooperative,y,flags in product((False,True),range(12),(0x20,0x61,0xe7)):
        m[0x767] = 194 if cooperative else 0
        cpu.pc,cpu.sp,cpu.x,cpu.y,cpu.p = p['route_origin'],0xdf,53,y,flags
        cpu.stPushWord(0x5aff)
        for _ in range(40):
            if cpu.pc == 0x5b00:break
            cpu.step()
        else:raise AssertionError('route bound')
        value = 0x22 if cooperative and y==2 else 0x34 if cooperative and y in (6,8) else status[y]
        assert (cpu.a,cpu.x,cpu.y,cpu.sp) == (value,53,y,0xdf)
        assert cpu.p & 0x7d == (flags|0x30) & 0x7d
        route_cases += 1
    assert m[0x5104] == 2
    parent = Path('build/coop-physics/SMB-Crossover-2P-Physics-MMC5.nes').read_bytes()
    report = dict(source_only=True,ROM_files=0,Mesen=False,composition=False,
                  parent_SHA256=H(parent),source_SHA256=H(Path(__file__).read_bytes()),
                  temporary_origins=True,storage_grant=False,
                  bytes={k:len(p[k]) for k in ('capture','header','route')},
                  total_bytes=p['total'],capture_cases=cases,
                  isolated_capture_stack_bytes=0xdf-minimum,
                  header_cases=header_cases,route_cases=route_cases,
                  queue_bytes_including_terminator=84,queue_capacity=85,
                  retired_after_commit='RAM12 B800..<B810 only',
                  pending=['Root code funding and exact integration preimages',
                           'Genuine canonical FarCall and every102 menu name',
                           'IRQ/NMI closure, life loss/continue lifetime and native visibility'])
    output = Path(output)
    output.mkdir(parents=True,exist_ok=True)
    (output/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    return report


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--output',required=True)
    qualify(ap.parse_args().output)
