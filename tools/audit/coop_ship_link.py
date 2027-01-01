"""Link a private Vic partner worker beside the native Parodius weapon engine."""
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler
from coop_ship_clone import PARENT, H, at, assemble, SIZE

BEGIN, END = 0xa8dc, 0xb7e4


def compact(src, begin=BEGIN, end_exclusive=END):
    first, stop = begin, end_exclusive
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
    assert mem[stop-1] == 96
    external = {p:t for p,t in targets.items() if first < t < stop and not first <= p < stop}
    expected = {BEGIN:{0xa5dd:0xb25d, 0xa63e:0xb156, 0xa8ab:0xb25d},
                0xa598:{p:0xa5c7 for p in (0xa4e6,0xa525,0xa56c,0xa57f)}}
    assert external == expected.get(first,{})
    local = [p for p in inst if first <= p < stop]
    pinned = set(targets.values())
    short = {p for p in local if inst[p][0] & 31 == 16 and inst[p][1] == 3
             and mem[p+2] == 76 and p+2 not in pinned and first <= targets[p+2] < stop}
    while True:
        cursor = first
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
    assert len(body) == cursor-first
    for p, new in reloc.items():
        op = body[new-first:new-first+len(inst[p])]
        if p in targets:
            dst = new+2+int.from_bytes(op[1:],'little',signed=True) if len(op)==2 else int.from_bytes(op[1:],'little')
            target = targets[p+2 if p in short else p]
            assert dst == reloc.get(target,target)
            if p in short:
                assert op[0] == inst[p][0]^32 and reloc[p+5] == new+2
        else:
            assert op == inst[p]
    return body, cursor, {p:reloc[t] for p,t in external.items()}


def inspect(image):
    assert H(image) == PARENT
    src = image[at(75,0xa000):at(75,0xa000)+SIZE]
    body, start, links = compact(src)
    return hex(start), END-start, links


def worker(start, vic='', fixture='', reuse_map=False):
    from coop_expansion import call
    source = """
lda $6002
cmp #$12
bne @dispatch
lda $071f
cmp $5db7
beq @dispatch
inc $5d9d
dispatch:
ldx #$07
save:
lda $00,x
pha
dex
bpl @save
ldx #$00
cpy #$35
beq @identified
inx
cpy #$1d
beq @identified
inx
cpy #$34
beq @identified
inx
identified:
stx $01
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
bne @mount
cpx $dfea
beq @active
mount:
jsr @probe
bcs @failed
jsr $b907
bcc @ready
failed:
lda #$00
sta $5da6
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
sta $dd80
sta $dc00
sta $de1c
lda #$80
sta $dec4
lda $01
sta $dfea
sta $ddac
lda #$14
sta $dde2
""" + fixture + """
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
lda $dfea
beq @gradius
lda $ddda
beq @first
asl $ddda
bpl @control
first:
lda #$01
sta $ddda
bne @control
gradius:
lda $07ba
sta $dde9
""" + call(13,0xa15f,False) + """
control:
lda $5d9d
clc
adc #$08
sta $dd40
sta $dc38
lda $5d9e
sec
sbc #$18
sta $dd00
sta $dc70
lda $dd
sta $5da0
ldx $dfea
beq @inputs
and #$c0
beq @unchanged
cmp #$c0
beq @unchanged
lda $dd
eor #$c0
jmp @inputs
unchanged:
lda $dd
inputs:
sta $dde3
eor $dde5
and $dde3
sta $dde4
lda $dde3
sta $dde5
cpx #$00
bne @parodius
""" + call(13,0xa000,False) + call(13,0xa18e,False) + vic + """
jmp @export
parodius:
lda #$cc
sta $7da1
sta $5116
ldx #$00
""" + call(13,0xa598,False) + """
ldx #$00
""" + call(13,0xa790,False) + """
lda #$0d
sta $7da1
sta $5116
lda $dc38
sta $dd40
lda $dc70
sta $dd00
export:
lda $ddd8
sta $5da7
lda $dd40
sec
sbc #$08
sta $5d9d
lda $dd00
clc
adc #$18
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
; Test the exact C window for mirroring before writing the image.
; Compare one byte from every lower bank and restore the probe byte
; before proceeding to the next mapping, including failed writes.
probe:
lda $dbff
sta $00
ldx #$0c
test:
stx $7da1
stx $5116
lda $dbff
sta $02
jsr @ram
lda $00
eor #$ff
sta $dbff
cmp $dbff
bne @bad
stx $7da1
stx $5116
lda $dbff
cmp $02
bne @bad
jsr @restoreProbe
bne @bad
dex
bpl @test
clc
rts
bad:
jsr @restoreProbe
sec
rts
restoreProbe:
jsr @ram
lda $00
sta $dbff
cmp $dbff
rts
ram:
lda #$0d
sta $7da1
sta $5116
rts
"""
    if reuse_map:
        setup = 'lda #$0d\nsta $7da1\nsta $5116'
        assert source.count(setup) == 3
        source = source.replace(setup, 'jsr @ram', 2)
    return assemble(source,start)


def compose(image):
    from coop_ship_clone import fold
    from coop_ship_fraction import CHR, PAGES
    from coop_expansion import call
    assert H(image) == PARENT
    offset = at(75,0xa000)
    src = image[offset:offset+SIZE]
    body, start, links = compact(src)
    work = worker(start)
    assert len(work) <= END-start
    out = bytearray(image)
    out[offset:offset+SIZE] = fold(src[:BEGIN-0xa000]+body+work.ljust(END-start,bytes([234]))+src[END-0xa000:])
    for pc, dst in links.items():
        assert out[offset+pc-0xa000]==32
        out[offset+pc+1-0xa000:offset+pc+3-0xa000] = dst.to_bytes(2,'little')
    pos = CHR + PAGES[5]*1024 + 0xb6
    assert image[pos:pos+18] == bytes.fromhex('ad0260c912d00bad1f07cdb75df003ee9d5d')
    # Center point matches VvObjX and VvObjY+32. C78's cell lookup
    # carries one into its X calculation. The normal contact code owns death.
    gateway = assemble(call(0xcb,start,False)+"""
lda $5da6
cmp #$a5
bne @done
lda $7ffb
and #$01
bne @done
lda $5da8
bne @done
lda #$07
sta $05
lda $5d9e
clc
adc #$08
jsr $c7fb
beq @done
tay
lda $ef36,y
and #$01
beq @done
lda #$ff
sta $5daa
sta $5dab
done:
sec
rts
""",0xb4b6)
    assert len(gateway)<=0xb50d-0xb4b6
    out[pos:pos+87] = gateway.ljust(87,bytes([234]))
    return bytes(out)


def matching(image, n):
    import coop_ship_fraction as flight
    from unittest.mock import patch
    original = flight.prev.observe
    import coop_mini_walk as mini
    saved = mini.observe
    def record(rom, index, key):
        original(rom, index, 'link')
    def redirect(*args, transform, **kwargs):
        def target(text, marker):
            t = transform(text, marker)
            return t.replace('n>=116 and n<165', 'n>=116 and n<165 and r(0x6d9e)<192').replace(
                'r(0x6da6),r(0x6da7)', 'emu.read(13*8192+0x1c54,emu.memType.nesWorkRam),emu.read(13*8192+0x1c8c,emu.memType.nesWorkRam)')
        return saved(*args, transform=target, **kwargs)
    with patch.object(flight.prev, 'observe', record), patch.object(mini,'observe',redirect):
        flight.observe(image,n)
    receipt = flight.read('shipmotion-link'+str(n))
    assert receipt['candidate_SHA256'] == H(image)
    rows = receipt['checks']['motion']
    assert len(rows)==78 and any(r[-1] or r[-2] for r in rows)
    for row in rows:
        assert row[1]==row[2] and row[5]-row[3]==16 and row[6]-row[4]==40
        if n:
            assert row[10:12] == row[12:14]
    return flight.SHIPS[n]


CHILD = 'a0ac04f827cdf1033e928bc6498be2f711c48d758940add17e1266aef1860665'


def alias_checks(image):
    from coop_ship_clone import run
    src = image[at(75,0xa000):at(75,0xa000)+SIZE]
    probe = 0xa000+src.index(bytes.fromhex('adffdb8500a20c'))
    class Bus(bytearray):
        bank = 13
        def __getitem__(self, key):
            if key == 0xdbff:
                return arena[self.bank]
            return super().__getitem__(key)
        def __setitem__(self, key, value):
            if key == 0x5116:
                self.bank = alias if value == 13 else value
            if key == 0xdbff:
                if not readonly:
                    arena[self.bank] = value
                return
            super().__setitem__(key,value)
    count = 0
    for alias in range(14):
        for readonly in (False,True):
            for pattern in (bytes(range(14)),bytes([0])*14,bytes([255])*14):
                arena = bytearray(pattern)
                bus = Bus(65536)
                bus.bank = alias
                bus[0xa000:0xba00] = src
                cpu = run(bus,probe,1500)
                assert bool(cpu.p&1) == (alias!=13 or readonly)
                assert arena == pattern and bus.bank == alias and bus[0x7da1]==13
                count += 1
    return count


def build():
    import coop_ship_fraction as prior
    result = compose(prior.build())
    assert H(result)==CHILD
    return result


def qualify(parent):
    import json
    import coop_ship_clone as clone
    from coop_ship_fraction import QA, SHIPS, read
    from coop_edn8_pair import PIN
    image = compose(parent)
    assert H(image)==CHILD
    cpu = clone.qualify(parent,linked=image)
    cpu.pop('source_only')
    proof = dict(parent_SHA256=PARENT, candidate_SHA256=CHILD, private_only=True,
                 mapper_SHA256=PIN, cpu=cpu, memory_checks=alias_checks(image), native={},
                 scope='MMC5 private emulator test. 128 KiB WRAM, C13 mount and A13 partner ship state.',
                 remaining=['Weapon slots and rendering','P2 upgrade bar','Bell and enemy drops',
                            'Shield and death handling','Pipes and campaign','Hardware timing'])
    for n,name in enumerate(SHIPS):
        same = read('shipmotion-link'+str(n))
        key = 'ship-natural'+(str(n) if n else '')
        natural = read(key)
        for rec in (same,natural):
            assert rec['candidate_SHA256']==CHILD and rec['name']==name
            assert rec['checks']['cookie']==165 and rec['checks']['readback']==6144
        rows = same['checks']['motion']
        assert [r[0] for r in rows]==list(range(35,113))
        assert all(r[1]==r[2] and r[5]-r[3]==16 and r[6]-r[4]==40 for r in rows)
        assert any(r[-1] or r[-2] for r in rows)
        if n:
            assert all(r[10:12]==r[12:14] for r in rows)
        proof['native'][name] = dict(matched_inputs=len(rows), natural=clone.check_natural(image,key))
    (QA/'coop-shiplink-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    return image


def install():
    from pathlib import Path
    from coop_ship_fraction import build as prior, read
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image = qualify(prior())
    assert TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics' and not TARGET.is_symlink()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert H(TARGET.read_bytes()) in (PARENT,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET, H(image))
