"""Link a private Vic partner worker beside the native Parodius weapon engine."""
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler
from coop_ship_clone import PARENT, H, at, assemble, SIZE

BEGIN, END = 0xa8dc, 0xb156


def compact(src):
    mem = bytearray(65536)
    mem[0xa000:0xa000+len(src)] = src
    dis = Disassembler(MPU(memory=mem))
    inst, targets = {}, {}
    for pc, end in ((0xa000,0xa410), (0xa41f,0xb9b9)):
        while pc < end:
            n, op = dis.instruction_at(pc)
            assert '?' not in op
            inst[pc] = mem[pc:pc+n]
            if mem[pc] in (32,76):
                targets[pc] = mem[pc+1]+256*mem[pc+2]
            if mem[pc] & 31 == 16:
                targets[pc] = pc+2+int.from_bytes(inst[pc][1:], 'little', signed=True)
            pc += n
        assert pc == end
    assert mem[END-1] == 96
    assert not any(BEGIN < t < END and not BEGIN <= p < END for p,t in targets.items())
    local = [p for p in inst if BEGIN <= p < END]
    pinned = set(targets.values())
    short = {p for p in local if inst[p][0] & 31 == 16 and inst[p][1] == 3
             and mem[p+2] == 76 and p+2 not in pinned and BEGIN <= targets[p+2] < END}
    while True:
        cursor = BEGIN
        reloc = {}
        for p in local:
            if p-2 not in short:
                reloc[p] = cursor
                cursor += len(inst[p])
        retry = set()
        body = bytearray()
        for p, new in reloc.items():
            op = inst[p].copy()
            if p in short:
                op[0] ^= 32
            if p in targets:
                target = targets[p+2 if p in short else p]
                dst = reloc.get(target,target)
                if len(op) == 2:
                    distance = dst-new-2
                    if not -128 <= distance <= 127 or 92 <= distance <= 95:
                        # Avoid a branch operand looking like an ExRAM address.
                        if p in short:
                            retry.add(p)
                        else:
                            retry.add(next(q for q in sorted(short) if p < q < target))
                    op[1] = distance & 255
                else:
                    op[1:] = dst.to_bytes(2,'little')
            body.extend(op)
        if not retry:
            break
        short -= retry
    assert len(body) == cursor-BEGIN
    for p, new in reloc.items():
        op = body[new-BEGIN:new-BEGIN+len(inst[p])]
        if p in targets:
            dst = new+2+int.from_bytes(op[1:],'little',signed=True) if len(op)==2 else int.from_bytes(op[1:],'little')
            target = targets[p+2 if p in short else p]
            assert dst == reloc.get(target,target)
            if p in short:
                assert op[0] == inst[p][0]^32 and reloc[p+5] == new+2
        else:
            assert op == inst[p]
    return body, cursor


def inspect(image):
    assert H(image) == PARENT
    src = image[at(75,0xa000):at(75,0xa000)+SIZE]
    body, start = compact(src)
    return hex(start), END-start


def worker(start):
    from coop_expansion import call
    from coop_ship_clone import HOST
    return assemble("""
lda $6002
cmp #$12
bne @dispatch
lda $071f
cmp $5db7
beq @dispatch
inc $5d9d
dispatch:
cpy #$35
beq @vic
clc
rts
vic:
ldx #$07
save:
lda $00,x
pha
dex
bpl @save
lda $7da1
pha
lda #$0d
sta $7da1
sta $5116
lda $5da6
cmp #$a5
bne @mount
lda $da00
cmp #$56
beq @active
mount:
jsr $b907
bcc @ready
jmp @exit
ready:
lda #$00
tax
clear:
sta $dc00,x
sta $dd00,x
sta $de00,x
sta $df00,x
inx
bne @clear
lda #$01
sta $dde8
lda #$14
sta $dde2
lda #$56
sta $da00
lda #$a5
sta $5da6
active:
lda #$00
sta $5dab
sta $5da2
lda $5daa
beq @control
cmp #$03
bcs @control
lda #$00
sta $5daa
lda $07ba
sta $dde9
""" + call(13,0xa15f,False) + """
control:
lda $dd
sta $dde3
sta $5da0
lda $5d9d
sta $dd40
lda $5d9e
sta $dd00
""" + call(13,0xa000,False) + call(13,0xa18e,False) + """
lda $ddd8
sta $5da7
lda $dd40
sta $5d9d
lda $dd00
sta $5d9e
exit:
pla
sta $7da1
sta $5116
ldx #$00
restore:
pla
sta $00,x
inx
cpx #$08
bne @restore
sec
rts
""",start)


def compose(image):
    from coop_ship_clone import fold
    from coop_ship_fraction import CHR, PAGES
    from coop_expansion import call
    assert H(image) == PARENT
    offset = at(75,0xa000)
    src = image[offset:offset+SIZE]
    body, start = compact(src)
    work = worker(start)
    assert len(work) <= END-start
    out = bytearray(image)
    out[offset:offset+SIZE] = fold(src[:BEGIN-0xa000]+body+work.ljust(END-start,bytes([234]))+src[END-0xa000:])
    pos = CHR + PAGES[5]*1024 + 0xb6
    assert image[pos:pos+18] == bytes.fromhex('ad0260c912d00bad1f07cdb75df003ee9d5d')
    gateway = assemble(call(0xcb,start,False)+"""
bcs @done
nop
.org b50b
done:
""",0xb4b6)
    assert len(gateway)==0xb50b-0xb4b6
    out[pos:pos+18] = gateway[:18]
    return bytes(out)


def matching(image, n):
    import coop_ship_fraction as flight
    from unittest.mock import patch
    original = flight.prev.observe
    def record(rom, index, key):
        original(rom, index, 'link')
    with patch.object(flight.prev, 'observe', record):
        flight.observe(image,n)
    receipt = flight.read('shipmotion-link'+str(n))
    assert receipt['candidate_SHA256'] == H(image)
    rows = receipt['checks']['motion']
    assert len(rows)==78 and any(r[-1] or r[-2] for r in rows)
    for row in rows:
        assert row[1]==row[2] and row[5]-row[3]==16 and row[6]-row[4]==40
        if n:
            assert row[10:12] == row[12:14]
        else:
            assert row[12:14] == [165,0]
    return flight.SHIPS[n]
