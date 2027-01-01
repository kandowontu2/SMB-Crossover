"""Source-only independent score credit for the private two-player image.

No installer, ROM file writer, new RAM byte, or implicit PRG allocation.
``compose`` requires the caller to supply an explicitly funded A3 envelope
and its exact preimage.  The popup core remains in its existing 93 bytes.

The live image uses P1 digits 07AF..07B4, P2 07B5..07BA, and CurrentPlayer
0758.  Historical 07DD/07E3 score addresses are not this representation.
"""
from hashlib import sha256

from coop_mario_kernel import assemble


H = lambda data: sha256(data).hexdigest()
CORE_START, CORE_END = 0x8964, 0x89c1
P1_SCORE, P2_SCORE, CURRENT_PLAYER = 0x07af, 0x07b5, 0x0758
P2_RETURN = 0xa9bb
P2_FRAME = bytes.fromhex('6d01f8bba9')


def at(bank, address):
    return 16 + bank * 8192 + (address & 8191)


CORE_OLD = """
lda $010d,x
beq @exitEarly
entry:
cmp #$0b
bcc @valid
lda #$0b
sta $010d,x
valid:
tay
lda $0129,x
bne @tick
sta $010d,x
exitEarly:
rts
tick:
dec $0129,x
cmp #$2b
bne @exit
cpy #$0b
bne @amount
inc $075f
lda #$40
sta $0104
amount:
ldx $89b5,y
lda $89aa,y
sta $0131,x
sta $016a
lda #$15
sta $016c
lda #$b8
sta $016d
lda #$83
jmp $015a
exit:
rts
.hex 0102040508010204050800
.hex 0303030303020202020200
"""


def core_source():
    """Preserve both native entries, clamping, modifiers, life and HUD path.

    Timer bit7 belongs only to P2 popups.  Their low-seven-bit lifetime is
    unchanged.  On the award tick, SafecallA receives the decremented timer
    (2A or AA) before X becomes the digit index.  A is dead in the native
    AddToScore body; the selector below authenticates its popup caller.

    Packing the eleven amount/digit pairs releases exactly the code bytes
    needed for the masked timer and this argument transport.  Control11
    still writes zero to modifier0, including nonzero surrounding modifiers.
    """
    return """
lda $010d,x
beq @exitEarly
entry:
cmp #$0b
bcc @valid
lda #$0b
sta $010d,x
valid:
tay
lda $0129,x
and #$7f
bne @tick
sta $010d,x
exitEarly:
rts
tick:
dec $0129,x
cmp #$2b
bne @exit
cpy #$0b
bne @amount
inc $075f
lda #$40
sta $0104
amount:
lda $0129,x
sta $016a
lda @packedMinusOne,y
pha
and #$0f
tax
pla
lsr a
lsr a
lsr a
lsr a
sta $0131,x
lda #$15
sta $016c
lda #$b8
sta $016d
lda #$83
jmp $015a
packedMinusOne:
exit:
rts
.hex 1323435383122242528200
"""


def helper_source(frame_return=P2_RETURN):
    """One A3 block; entry0 selects X/Y for both native score entries.

    The native root P2 SOURCE frame is 016D / F8 / A9BB.  It starts only
    after P1 draw, survives native nested block/coin/Giant calls, and is
    absent from P1 world updates.  Scan only the active page1 stack and
    never cross into OAM.  The scanner preserves X/Y and returns C=P2.

    A=AA is accepted as delayed P2 credit only under the real native
    FloateyNumbersCore caller return83D5.  Other public A values are dead.
    Source qualification is for the current initialized native call trees,
    not arbitrary fabricated page1 contents or old savestates.
    """
    lo, hi = frame_return & 255, frame_return >> 8
    return f"""
select:
lda $016a
cmp #$aa
bne @immediate
tsx
lda $0106,x
cmp #$d5
bne @immediate
lda $0107,x
cmp #$83
beq @guest
immediate:
jsr @isP2
bcs @guest
ldx $0758
txa
tay
rts
guest:
ldx #$01
txa
tay
rts
setup:
sta $010d,x
php
jsr @isP2
lda #$60
ror a
sta $0129,x
plp
lda $be,x
sta $011b,x
php
lda $76,x
sec
sbc $071f
plp
ora #$00
sta $0114,x
jsr $9495
lda #$00
sta $7ff6
rts
isP2:
txa
pha
tya
pha
tsx
inx
inx
inx
inx
scan:
inx
beq @absent
txa
pha
ldy #$04
match:
lda $0100,x
cmp @signature,y
bne @mismatch
dex
dey
bpl @match
pla
sec
bcs @restore
mismatch:
pla
tax
bne @scan
absent:
clc
restore:
pla
tay
pla
tax
rts
signature:
.hex 6d01f8{lo:02x}{hi:02x}
"""


def helper(base, frame_return=P2_RETURN):
    text = helper_source(frame_return)
    code = bytes(assemble(text, base))
    labels = {}
    for label in ('select', 'setup', 'isP2'):
        labels[label] = int.from_bytes(assemble(text+'\njmp @'+label, base)[-2:], 'little')
    return code, labels


def far_tail(pc):
    return bytes(assemble(f"""
sta $016a
lda #${pc & 255:02x}
sta $016c
lda #${pc >> 8:02x}
sta $016d
lda #$83
jmp $015a
""", 0xbfc0))


def compose(parent, *, helper_pc, helper_preimage, frame_return=P2_RETURN):
    """Apply only exact owned spans plus the caller's funded A3 envelope.

    The parent should already contain the independently composed current
    P2 Giant sweep.  No whole-host or historical composer is replayed.
    Returns (image, receipt); never writes either to disk.
    """
    parent = bytes(parent)
    code, labels = helper(helper_pc, frame_return)
    assert 0xa000 <= helper_pc < helper_pc+len(helper_preimage) <= 0xc000
    assert len(code) <= len(helper_preimage), (len(code), len(helper_preimage))
    old = bytes(assemble(CORE_OLD, CORE_START))
    new = bytes(assemble(core_source(), CORE_START))
    assert len(old) == len(new) == CORE_END-CORE_START == 93
    assert old[:4] == new[:4] and new[4]==old[4]+2 and new[5:7] == bytes.fromhex('c90b')
    # Both the real P2 outer frame and the delayed native popup caller are
    # authenticated by literal current instructions, not historical names.
    caller = frame_return-2
    assert parent[at(120, caller):at(120, caller)+6] == bytes.fromhex('205a014c65a9')
    assert parent[at(126, 0x83d3):at(126, 0x83d6)] == bytes.fromhex('206989')
    popup = bytes.fromhex('9d0d01a9309d2901b5be9d1b0108b57638ed1f072809009d1401209594a9008df67f60')
    assert len(popup) == 35
    journal = []
    def put(bank, address, before, after, role):
        assert len(before) == len(after), role
        pos = at(bank, address)
        assert parent[pos:pos+len(before)] == before, (role, bank, hex(address))
        journal.append(dict(offset=pos, bank=bank, address=address,
                            before=before.hex(), after=after.hex(), role=role))
    put(126, CORE_START, old, new, 'native popup lifetime and score transport')
    put(3, 0xb815, bytes.fromhex('ae5807'), bytes(assemble(f'jsr ${labels["select"]:04x}', 0xb815)), 'score owner selector')
    put(3, 0xb820, bytes.fromhex('ac5807'), bytes(assemble(f'jsr ${labels["select"]:04x}', 0xb820)), 'score HUD owner selector')
    put(36, 0xbfc0, popup, far_tail(labels['setup']).ljust(len(popup), b'\xea'), 'relocated native popup setup')
    put(3, helper_pc, bytes(helper_preimage), code.ljust(len(helper_preimage), b'\xea'), 'explicit caller-funded A3 envelope')
    put(43, 0xac71, bytes.fromhex('a930'), bytes.fromhex('a9b0'), 'P2 direct stomp popup owner')
    # The same collect worker is called by every P2 body renderer.  Keep
    # 1-Up's timer2A literal: its reserve was already credited to P2.
    seed = bytes.fromhex('202f8da030b534c903a9069004a02aa90b')
    locations = [i for i in range(16, 1048592) if parent.startswith(seed, i)]
    assert len(locations) == 1, locations
    collect = locations[0]
    bank, offset = divmod(collect-16, 8192)
    put(bank, 0xa000+offset+3, bytes.fromhex('a030'), bytes.fromhex('a0b0'), 'P2 pickup popup owner')
    out = bytearray(parent)
    for change in journal:
        pos, data = change['offset'], bytes.fromhex(change['after'])
        out[pos:pos+len(data)] = data
    image = bytes(out)
    return image, dict(source_only=True, parent_SHA256=H(parent), candidate_SHA256=H(image),
        helper_bank=3, helper_start=helper_pc, helper_bytes=len(code), labels=labels,
        popup_core_bytes=93, new_RAM_bytes=0, P1_score=P1_SCORE, P2_score=P2_SCORE,
        CurrentPlayer_written=False, native_life_and_coin_logic_changed=False,
        journal=journal, native_qualified=False,
        remaining=['Explicit A3 helper funding and current reader closure.',
                   'Current initialized P1 call-tree exclusion for the P2 stack signature.',
                   'Real IRQ/NMI cuts, mapper transport and complete native score/HUD checks.',
                   'P2-created shells that later hit another enemy still use native shared shell ownership.'])


def source_checks():
    """Small in-memory CPU checks; caller must use the bounded runner."""
    from itertools import product
    from pathlib import Path
    from py65.devices.mpu6502 import MPU
    old, new = bytes(assemble(CORE_OLD, CORE_START)), bytes(assemble(core_source(), CORE_START))
    assert len(old) == len(new) == 93
    code, labels = helper(0xa000)
    c = MPU(memory=bytearray(65536))
    m = c.memory
    m[0xa000:0xa000+len(code)] = code
    def call(pc, *, stack=(), sp=0xc0, argument=None):
        m[0x100:0x200] = bytes([0x24])*256
        m[0x101+sp:0x101+sp+len(stack)] = stack
        if argument is not None:
            m[0x16a] = argument
        c.pc, c.sp, c.x, c.y, c.p = pc, sp, 37, 211, 0x61
        c.stPushWord(0x7ffe)
        for _ in range(3000):
            if c.pc == 0x7fff:
                assert c.sp == sp
                return c.a
            c.step()
        raise AssertionError(('bounded source call', hex(c.pc)))
    scanner = negatives = 0
    for start in range(0, 55):
        stack = bytearray([0x24])*63
        stack[start:start+5] = P2_FRAME
        call(labels['isP2'], stack=stack)
        assert c.p & 1
        assert (c.x, c.y) == (37, 211)
        scanner += 1
        for byte, bit in product(range(5), range(8)):
            damaged = bytearray(stack)
            damaged[start+byte] ^= 1 << bit
            call(labels['isP2'], stack=damaged)
            assert not c.p & 1
            assert (c.x, c.y) == (37, 211)
            negatives += 1
    selectors = 0
    # Both public entry A and the unrelated native caller's A remain dead.
    # Only the exact delayed native frame may interpret the AA transport.
    for current, argument, frame, delayed in product(range(2), range(256), (False, True), (False, True)):
        stack = bytearray([0x24])*63
        # call() contributes the selector's own JSR return; the remaining
        # native FarCall target return / saved bank / caller return follow.
        stack[:5] = bytes.fromhex('6d0181d583' if delayed else '6d018110a0')
        if frame:
            stack[24:29] = P2_FRAME
        m[0x758], m[0x16a] = current, argument
        result = call(labels['select'], stack=stack, argument=argument)
        expected = 1 if frame or delayed and argument == 0xaa else current
        assert result == c.x == c.y == expected, (current, argument, frame, delayed, result, c.x, c.y)
        assert m[0x758] == current
        selectors += 1
    # Compare every valid control, every low-seven-bit lifetime, both native
    # entries and every slot.  Stop at real FarCall ingress, retaining the
    # complete modifier array and native life/SFX/public registers.  New A
    # and SafecallA carry the explicitly changed, dead argument contract.
    cpus = [MPU(memory=bytearray(65536)) for _ in range(2)]
    for cpu, data in zip(cpus, (old, new)):
        cpu.memory[CORE_START:CORE_END] = data
    popups = 0
    for control, timer, slot, flags in product(range(12), range(128), range(7), (0x20, 0xe5)):
        rows = []
        for which, cpu in enumerate(cpus):
            mem = cpu.memory
            mem[0x100:0x15a] = bytes((i*13+7)&255 for i in range(90))
            mem[0x10d+slot], mem[0x129+slot] = control, timer
            mem[0x75f], mem[0x104] = 3, 9
            cpu.pc, cpu.sp, cpu.p, cpu.x, cpu.y, cpu.a = CORE_START, 0xf0, flags, slot, 217, 17
            cpu.stPushWord(0x7ffe)
            for _ in range(100):
                if cpu.pc in (0x15a, 0x7fff):
                    break
                cpu.step()
            else:
                raise AssertionError(hex(cpu.pc))
            # The packed reader changes carry only for the control11 zero
            # amount.  AddToScore's initial native math CMP overwrites it
            # before any read, including title-mode locking.  Other flags
            # and the complete modifier array stay literal.
            flags_out = cpu.p & (0xfe if cpu.pc == 0x15a else 0xff)
            rows.append((cpu.pc, cpu.sp, cpu.x, cpu.y, flags_out,
                         bytes(mem[0x10d:0x137]), mem[0x75f], mem[0x104]))
        assert rows[0] == rows[1], (control, timer, slot, flags, rows)
        popups += 1
    # Bind to the live native math and score body without composing a ROM or
    # claiming the detached helper's test address as a PRG allocation.
    path = Path('build/coop-physics/SMB-Crossover-2P-Physics-MMC5.nes')
    parent = path.read_bytes()
    assert parent[at(126, CORE_START):at(126, CORE_END)] == old
    assert parent[at(3, 0xb815):at(3, 0xb826)] == bytes.fromhex('ae5807bc3bb8a20520c189ac5807b93db8')
    setup_old = parent[at(36, 0xbfc0):at(36, 0xbfe3)]
    setups = [MPU(memory=bytearray(65536)) for _ in range(2)]
    for cpu in setups:
        cpu.memory[0x9495:0x94a1] = parent[at(126, 0x9495):at(126, 0x94a1)]
    setups[0].memory[0x6000:0x6000+len(setup_old)] = setup_old
    setups[1].memory[0xa000:0xa000+len(code)] = code
    setup_cases = 0
    for slot, x, scroll, y, flags, p2 in product(range(7), (0, 40, 248), (0, 1, 254),
            (0, 199, 255), (0x20, 0x21, 0x60, 0xa0, 0xe5), (False, True)):
        rows = []
        for which, cpu in enumerate(setups):
            mem = cpu.memory
            mem[0x100:0x200] = bytes([0x24])*256
            mem[0x76+slot], mem[0xbe+slot], mem[0x71f] = x, y, scroll
            if p2:
                mem[0x1d0:0x1d5] = P2_FRAME
            cpu.pc, cpu.sp, cpu.p, cpu.a, cpu.x, cpu.y = (0x6000 if not which else labels['setup']), 0xc0, flags, 6, slot, 37
            cpu.stPushWord(0x7ffe)
            for _ in range(3000):
                if cpu.pc == 0x7fff:
                    break
                cpu.step()
            else:
                raise AssertionError(('setup bound', hex(cpu.pc)))
            timer = mem[0x129+slot] & (0x7f if which else 0xff)
            rows.append((cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp, mem[0x10d+slot],
                         mem[0x114+slot], mem[0x11b+slot], timer, bytes(mem[0x7ff4:0x7ff7])))
            assert not which or bool(mem[0x129+slot] & 0x80) == p2
        assert rows[0] == rows[1], (slot, x, scroll, y, flags, p2, rows)
        setup_cases += 1
    m[0x89c1:0x89f7] = parent[at(126, 0x89c1):at(126, 0x89f7)]
    m[0xb815:0xb83f] = parent[at(3, 0xb815):at(3, 0xb83f)]
    m[0xb815:0xb818] = assemble(f'jsr ${labels["select"]:04x}', 0xb815)
    m[0xb820:0xb823] = assemble(f'jsr ${labels["select"]:04x}', 0xb820)
    credits = 0
    for current, argument, scope, initial, control in product(range(2), (0, 1, 42, 170, 255),
            ('P1', 'P2', 'popup'), (0, 999, 999998), range(1, 12)):
        digits = bytes(int(v) for v in f'{initial:06d}')
        m[P1_SCORE:P1_SCORE+6] = digits
        m[P2_SCORE:P2_SCORE+6] = bytes((2, 3, 4, 5, 6, 7))
        before = bytes(m[P1_SCORE:P2_SCORE+6])
        modifier = (3 if control <= 5 else 2) if control < 11 else 0
        amount = (1, 2, 4, 5, 8)[(control-1) % 5] if control < 11 else 0
        m[0x130:0x137] = bytes(7)
        m[0x131+modifier] = amount
        m[0x771], m[0x758], m[0x16a] = 1, current, argument
        m[0x100:0x130] = bytes(48)
        c.pc, c.sp, c.x, c.y, c.a, c.p = 0xb815, 0xc0, 17, 29, argument, 0x61
        frame = bytearray([0x24])*63
        frame[:5] = bytes.fromhex('6d0181d583' if scope == 'popup' else '6d018110a0')
        if scope == 'P2':
            frame[24:29] = P2_FRAME
        m[0x1c1:0x200] = frame
        for _ in range(3000):
            if c.pc == 0xb826:
                break
            c.step()
        else:
            raise AssertionError(('native score bound', hex(c.pc)))
        owner = 1 if scope == 'P2' or scope == 'popup' and argument == 0xaa else current
        expected = bytearray(before)
        target = 6*owner
        prior = int(''.join(str(v) for v in before[target:target+6]))
        value = (prior+amount*10**(5-modifier)) % 1000000
        expected[target:target+6] = bytes(int(v) for v in f'{value:06d}')
        assert bytes(m[P1_SCORE:P2_SCORE+6]) == expected, (current, argument, scope, initial, control, owner)
        assert c.a == (0x13 if owner else 0x02) and c.sp == 0xc0
        assert m[0x758] == current and m[0x130:0x137] == bytes(7)
        credits += 1
    return dict(source_only=True, core_bytes=len(new), helper_bytes=len(code),
                scanner_positive_cases=scanner, scanner_damaged_cases=negatives,
                owner_selector_cases=selectors, native_credit_and_HUD_selector_cases=credits,
                native_popup_setup_cases=setup_cases,
                native_popup_cases=popups, new_RAM_bytes=0, ROM_written=False,
                scope='CPU source helpers only. No allocation, native ISR, HUD, hardware or delivery qualification.')


if __name__ == '__main__':
    import json
    print(json.dumps(source_checks(), sort_keys=True))
