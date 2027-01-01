"""Source experiment only. No reservation for code or WRAM and no ROM changes."""
import json
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler
from coop_ship_fraction import CHILD as PARENT, H, QA, at, assemble

SIZE = 26 * 256
HOST = 0xb907  # proposed cold entry between the two retained callbacks
# Enter with A75 and writable C destination. Carry set rejects a failed copy.
# X remembers the previous raw byte, including across page transitions.
LOADER = """
lda #$00
sta $03
sta $05
sta $07
tay
again:
lda #$a0
sta $04
lda #$c0
sta $06
ldx #$00
next:
lda ($03),y
cmp #$5c
bcc @keep
cmp #$60
bcs @keep
cpx #$4c
beq @keep
cpx #$f0
beq @keep
cpx #$20
bne @patch
ldx $04
cpx #$a2
bcs @keep
patch:
eor #$e0
keep:
ldx $07
bne @verify
sta ($05),y
jmp @advance
verify:
cmp ($05),y
bne @bad
advance:
lda ($03),y
tax
iny
bne @next
inc $06
inc $04
lda $04
cmp #$ba
bne @next
dec $07
lsr $07
bcs @again
rts
bad:
sec
rts
"""


def run(mem, entry, limit, heads=None):
    cpu = MPU(memory=mem)
    cpu.pc, cpu.sp = entry, 0xef
    cpu.stPushWord(0x7ffe)
    for _ in range(limit):
        if heads is not None:
            assert cpu.pc in heads, hex(cpu.pc)
        cpu.step()
        if cpu.pc == 0x7fff:
            assert cpu.sp == 0xef
            return cpu
    raise AssertionError(hex(cpu.pc))


def fold(src):
    first, second = src[0x1903:0x195e], src[0x195e:0x19b9]
    assert first[31:36] == bytes.fromhex('a9858d6c01')
    assert first[:32]+bytes([194])+first[33:] == second
    # Set the gateway low byte before saving registers. Both entries
    # overwrite A with TXA and overwrite N/Z before any flag consumer.
    common = bytes.fromhex('a9c28d6c01') + first[:31] + first[36:]
    code = assemble(LOADER, HOST)
    assert len(common) == 91 and len(code) <= 87
    merged = bytes.fromhex('a985d059') + code.ljust(87, bytes([234])) + common
    return src[:0x1903] + merged + src[0x19b9:]


def mount(image, linked=None):
    assert H(image) == PARENT
    src = image[at(75, 0xa000):at(75, 0xa000)+SIZE]
    src = fold(src) if linked is None else linked[at(75,0xa000):at(75,0xa000)+SIZE]
    mem = bytearray(65536)
    mem[0xa000:0xba00] = src
    expected = bytearray(src)
    heads = set()
    decoder = Disassembler(MPU(memory=mem))
    count = 0
    for pc, end in ((0xa000, 0xa410), (0xa41f, HOST), (0xb95e, 0xb9b9), (0xb9c0, 0xb9ff)):
        while pc < end:
            heads.add(pc)
            length, instruction = decoder.instruction_at(pc)
            assert '?' not in instruction
            if length == 3 and 0x5c <= mem[pc+2] < 0x60:
                expected[pc+2-0xa000] ^= 0xe0
                count += 1
            pc += length
        assert pc == end
    if linked is None:
        assert count == 805
    else:
        # The gateway runs in ROM only. Its parked WRAM copy is never entered.
        from coop_ship_link import compact, END
        _, start, _ = compact(image[at(75,0xa000):at(75,0xa000)+SIZE])
        heads.difference_update(range(start, END))
        # Loader also rewrites the unused immediate in the parked A15F call.
        operand = src.index(bytes.fromhex('a95f8d6c01'), start-0xa000, END-0xa000)+1
        expected[operand] ^= 0xe0
    # A mounted copy cannot mount itself. Its retired loader is not code.
    for idx in range(HOST-0xa000, 0x195e):
        if 0x5c <= expected[idx] < 0x60:
            expected[idx] ^= 0xe0
    code = assemble(LOADER, HOST)
    assert mem[HOST:HOST+len(code)] == code
    cpu = run(mem, HOST, 350000)
    assert not cpu.p & 1
    assert mem[0xc000:0xda00] == expected, [hex(0xa000+k) for k,v in enumerate(expected) if mem[0xc000+k]!=v][:12]
    assert mem[0xa000:0xba00] == src
    faults = [0, 0x123, SIZE//2, SIZE-1]
    class Corrupt(bytearray):
        def __getitem__(self, key):
            return super().__getitem__(key) ^ int(key == 0xc000+offset)
    for offset in faults:
        assert run(Corrupt(mem), HOST, 350000).p & 1
    return heads, expected, dict(loader_bytes=len(code), cycles=cpu.processorCycles,
                                 operand_count=count, verified_bytes=SIZE, rejected_offsets=faults)


def qualify(image, save=False, linked=None):
    heads, clone, result = mount(image, linked)
    result.update(source_only=True, parent=PARENT)
    base = bytearray(65536)
    base[0xa000:0xba00] = image[at(75, 0xa000):at(75, 0xa000)+SIZE]
    base[0xc000:0xe000] = image[at(76, 0xc000):at(76, 0xc000)+8192]
    # Model a map query returning empty terrain on both sides.
    base[0x15a:0x15e] = bytes.fromhex('a9001860')
    heads.update((0x15a, 0x15c, 0x15d))
    result['callback_model'] = 'Empty world. No mapper, video, collision or interrupt qualification.'
    original_heads = heads.copy()
    decoder = Disassembler(MPU(memory=base))
    for pc, stop in ((0xa000,0xa410),(0xa41f,0xb9b9)):
        while pc < stop:
            original_heads.add(pc)
            pc += decoder.instruction_at(pc)[0]
        assert pc == stop
    class Isolated(bytearray):
        def __getitem__(self, key):
            if isinstance(key, int):
                assert not 0x5c00 <= key < 0x6000, hex(key)
            return super().__getitem__(key)

        def __setitem__(self, key, value):
            if isinstance(key, int):
                assert not (0x5c00 <= key < 0x6000 or 0xa000 <= key < 0xbc00), hex(key)
            super().__setitem__(key, value)
    partner = base.copy()
    partner[0xa000:0xba00] = clone
    sentinel = bytes(range(256))*4
    partner[0x5c00:0x6000] = sentinel
    cases = {}
    def compare(pc, state):
        left, right = base.copy(), Isolated(partner)
        left[0x5c00:0x6000] = right[0xbc00:0xc000] = state
        a = run(left, pc, 20000, original_heads)
        b = run(right, pc, 20000, heads)
        assert right[0x5c00:0x6000] == sentinel
        assert right[0xa000:0xba00] == clone
        assert left[0x5c00:0x6000] == right[0xbc00:0xc000], hex(pc)
        assert (a.a,a.x,a.y,a.p) == (b.a,b.x,b.y,b.p)
        # Retired stack return PCs differ when the terrain helper is shared.
        assert left[:0x180] == right[:0x180] and left[0x1f0:0x5c00] == right[0x1f0:0x5c00]
        assert left[0xc000:] == right[0xc000:]
        cases[hex(pc)] = cases.get(hex(pc), 0)+1
        return left[0x5c00:0x6000]

    for pc, target in ((0xb903, 0x85), (0xb95e, 0xc2)):
        for value in range(256):
            # Verify the folded dispatch and all possible terrain return bytes.
            base[0x15b] = partner[0x15b] = value
            left, right = base.copy(), Isolated(partner)
            left[:16] = right[:16] = bytes(range(16))
            a = run(left, pc, 128, original_heads)
            b = run(right, pc, 128, heads)
            assert left[0x16a:0x16e] == right[0x16a:0x16e] == bytes([10, 0, target, 0xb3])
            assert a.a == b.a == left[0x5dd3] == right[0xbdd3] == value
            assert (a.x, a.y, a.p) == (b.x, b.y, b.p)
            assert left[:16] == right[:16] == bytes(range(16))
    result['dispatch_checks'] = 512
    base[0x15b] = partner[0x15b] = 0
    for variant in range(4):
        for meter in range(8):
            for button in (0, 0x40, 0x80, 0xc0):
                state = bytearray(1024)
                state[0x3ea] = variant
                state[0x1e8] = 1
                state[0x1e3] = state[0x1e4] = button
                if variant:
                    state[0x1da] = (1 << meter) >> 1
                    for mask in (0, 0x7f):
                        state[0x1e6] = mask
                        state[0] = state[0x21c] = 1
                        state[0x2c4] = 128
                        state[0x1ac] = variant
                        state[0x38] = state[0x70] = 80
                        upgraded = compare(0xa790, state)
                        compare(0xa8dc, upgraded)
                else:
                    state[0x1da] = meter
                    for digit in range(10):
                        state[0x1e9] = digit
                        compare(0xa15f, state)
                    for gun in range(3):
                        for options in range(3):
                            state[0x1db] = gun
                            state[0x1dc] = options
                            upgraded = compare(0xa18e, state)
                            compare(0xa1fe, upgraded)
    witnesses = []
    for variant in range(4):
        state = bytearray(1024)
        state[0x3ea] = state[0x1ac] = variant
        state[0x1e8] = state[0] = state[0x21c] = 1
        state[0x2c4] = 128
        state[0x1e2] = 20
        x, y = (0x38, 0x70) if variant else (0x140, 0x100)
        state[x] = state[y] = 80
        shots = slice(0x2c5, 0x2e0) if variant else slice(0x183, 0x18c)
        peak = 0
        for tick in range(96):
            # Feed the same post-adapter commands into both engines.
            held = (1,5,4,6,2,10,8,9)[tick//12]
            if tick % 8 < 4:
                held |= 0x40 if variant else 0x80
            if tick in (0, 24, 48, 72):
                cell = (1,2,4,5)[tick//24]
                state[0x1da] = 1 << (cell-1) if variant else cell
                held |= 0x80 if variant else 0x40
            state[0x1e4] = held & ~state[0x1e3]
            state[0x1e3] = held
            for entry in ((0xa598, 0xa790, 0xa8dc) if variant else (0xa000, 0xa18e, 0xa1fe)):
                state = compare(entry, state)
            peak = max(peak, sum(bool(v) for v in state[shots]))
        assert peak and state[0x1d8], (variant, peak, state[0x1d8])
        witnesses.append(dict(variant=variant, peak_active=peak, speed=state[0x1d8],
                              final_state=H(state)))
    result['sequences_96_updates'] = witnesses
    result['paired_calls'] = cases
    if save:
        (QA/'coop-shipclone-source.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


def probe(image, *, natural=False):
    """Disposable bank-switch check for Vic as partner only."""
    from coop_expansion import call
    from coop_ship_fraction import CHR, PAGES
    assert H(image) == PARENT
    data = bytearray(image)
    offset = at(75, 0xa000)
    data[offset:offset+SIZE] = fold(image[offset:offset+SIZE])
    start = CHR+PAGES[5]*1024
    fire = data[start+0x8b:start+0xb6]
    if natural:
        assert fire[:6] == bytes.fromhex('a2ff8eab5de8')
        # The FF floor sentinel skips the entire enemy and item scan.
        fire = bytes.fromhex('a2008eab5d') + fire[6:]
    source = """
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
bmi @active
""" + call(0xcb, HOST, False) + """
lda $c000
cmp #$ad
bne @failure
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
""" + call(13, 0xa15f, False) + """
lda #$a5
sta $5da6
active:
lda $dd
sta $dde3
sta $5da0
lda $071f
cmp $5db7
beq @still
inc $5d9d
still:
lda $5d9d
sta $dd40
lda $5d9e
sta $dd00
""" + call(13, 0xa18e, False) + call(13, 0xa000, False) + """
lda $ddd8
sta $5da7
lda $dd40
sta $5d9d
lda $dd00
sta $5d9e
failure:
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
ldy $076b
.hex """ + fire.hex() + """
lda #$00
sta $5da2
sec
rts
"""
    if natural:
        take = call(13, 0xa15f, False)
        assert source.count(take) == 1
        source = source.replace(take, '').replace('active:', '''active:
lda $5daa
beq @control
cmp #$03
bcs @control
lda #$00
sta $5daa
lda $07ba
sta $dde9
''' + take + '''
control:''')
        source = source.replace('lda $071f', 'lda $6002\ncmp #$12\nbne @still\nlda $071f')
        source = source.replace('bne @failure', 'beq @ok\njmp @failure\nok:')
    code = assemble(source, 0xb400)
    assert len(code) <= 271
    data[start:start+len(code)] = code
    return bytes(data)


def native(image):
    import coop_mini_walk as mini
    from coop_ship_fraction import read
    from unittest.mock import patch
    import coop_ship_motion as flight
    original = mini.observe
    def observe(*args, transform, **kw):
        def track(text, marker):
            old = 'r(0x6dac),r(0x6dad)'
            script = transform(text, marker)
            assert old in script
            script = script.replace(' emu.setInput(pad,1,1)', """
 pad.b=n>=89 and n<96
 pad.right=pad.right or (n>=92 and n<106)
 emu.setInput(pad,1,1)""")
            return script.replace(old, old+',r(0x6da6),r(0x6da7)')
        return original(*args, transform=track, **kw)
    candidate = probe(image)
    with patch.object(mini, 'observe', observe):
        flight.observe(candidate, 0, 'clone')
    report = read('shipmotion-clone0')
    assert report['candidate_SHA256'] == H(candidate)
    rows = report['checks']['motion']
    assert len(rows) == 78 and all(r[-2] == 165 and r[7] == 0 for r in rows)
    edge = next(k for k, row in enumerate(rows) if row[2]&64)
    assert all(row[-1] == int(k >= edge) for k, row in enumerate(rows))
    moving = [row for row in rows[edge:] if row[2]&1]
    print('Speed purchase', edge, 'P2 movement', [r[5] for r in moving])
    assert all(row[5]-row[3] == 16 and row[6]-row[4] == 40 for row in rows[:edge])
    assert len(moving) == 14
    assert [r[5]-rows[edge][5] for r in moving] == [k*3//2 for k in range(1,15)]
    report['scope'] = ('Temporary two-Vic route only. Capsule seeded at entry. Controller 2 buys '
                       'speed on B. No natural pickup, terrain, full arsenal or release qualification.')
    report['purchase'] = dict(update=rows[edge][0], right_ticks=len(moving),
                              displacement=moving[-1][5]-rows[edge][5], lead_speed=0)
    (QA/'coop-shipmotion-clone0.json').write_text(json.dumps(report, indent=1)+'\n')


def natural_test(image, candidate=None, n=0):
    import coop_mini_walk as mini
    from coop_ship_fraction import read
    def track(text, marker):
        text = text.replace('#qm.stage_Main_costs>=186','#qm.stage_Main_costs>=560')
        begin = text.index(' emu.setInput({right=(n>=50')
        end = text.index('},1,1)',begin)+len('},1,1)')
        return text[:begin]+"""
 local cam=r(0x71d)*256+r(0x71f)
 local x=r(0x5d9d)+cam
 local y=r(0x5d9e)
 local px=r(0x75)+r(0x5c)*256
 local mark={}
 for i=0,5 do
  if r(16+i)==1 then
   table.insert(mark,{r(23+i),r(31+i),r(0x76+i)+256*r(0x5d+i),r(0xbe+i)})
  end
 end
 if n<186 then
  emu.setInput({},0,0)
  emu.setInput({right=n>=70 and n<76,up=n>=31 and n<89,down=n>=116 and y<192,a=n>=40 and n<155 and n%10<4},1,1)
 else
  emu.setInput({right=px<306,a=n>=432 and n<450},0,0)
  emu.setInput({right=x<350 or (n>=538 and n<552),up=y>128 and (n>305 or y>184),a=n<305 and n%10<4,b=n>=525 and n<532},1,1)
 end
 qm.motion=qm.motion or {}
 if n%20==0 or (n>=500 and n<555) or r(0x5daa)>0 then
  local function ship(off) return emu.read(13*8192+off,emu.memType.nesWorkRam) end
  table.insert(qm.motion,{n,px,r(0xbd),cam,x,y,r(0x5daa),r(0x75b),r(0x5da7),mark,
      ship(0x1fea),ship(0x1dda),ship(ship(0x1fea)==0 and 0x1d60 or 0x1c54),r(0xdd)})
 end
""" + text[end:]
    if candidate is None:
        candidate = probe(image, natural=True)
    from coop_ship_fraction import SHIPS
    key = 'ship-natural'+(str(n) if n else '')
    mini.observe(candidate,SHIPS[n],key,mirror=False,transform=track)
    return check_natural(candidate,key)


def check_natural(candidate, key='ship-natural'):
    from coop_ship_fraction import read
    report = read(key)
    assert H(candidate) == report['candidate_SHA256']
    rows = report['checks']['motion']
    assert all(r[7] == 0 for r in rows)
    active = [r for r in rows if any(o[0] == 46 and o[1] >= 128 for o in r[9])]
    pickup, = [r for r in rows if r[6]]
    assert active and active[-1][0]+1 == pickup[0] and pickup[6] == 1 and not pickup[9]
    assert all(r[8] == int(r[0] >= 526) for r in rows)
    movement = [r[4]-pickup[4] for r in rows if 539 <= r[0] <= 552]
    from coop_ship_fraction import SHIPS
    variant = SHIPS.index(report['name'])
    assert all(r[10] == variant for r in rows if r[0] >= 40)
    assert all(r[11] == int(pickup[0] < r[0] < 526) for r in rows if r[0] >= 40)
    assert next(r[0] for r in rows if r[13]&64) == 526
    fixed = [r[4]*256+r[12] for r in rows if 538 <= r[0] <= 552]
    assert len(fixed)==15 and all(b-a == 384 for a,b in zip(fixed,fixed[1:]))
    report['scope'] = ('Mario and '+report['name']+'. Stock 1-1 question block. '
                       'P2 accepts the mushroom and spends it on speed. No seeded items.')
    report['events'] = dict(pickup=pickup[0], purchase=526, right_ticks=14, distance=movement[-1])
    (QA/('coop-'+key+'.json')).write_text(json.dumps(report, indent=1)+'\n')
    return report['events']
