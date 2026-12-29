"""Pure source packing proposal for the current private co-op native reader.

No ROM writes or allocation grant. Existing A109 AC55..<AD0A and the
A120 native scanner AC8E..<ACEB are the only proposed worker containers.
"""


def farcall(target, bank, *, tail=False):
    return f"""
lda #${target & 255:02x}
sta $016c
lda #${target >> 8:02x}
sta $016d
lda #${bank | 128:02x}
{'jmp' if tail else 'jsr'} $015a
"""


RESTORE_C = 'pla\nsta $7da1\nsta $5116\nrts\n'


def common_source():
    from coop_shared_pose import source
    text = source()
    old = '''ora $06
jmp @storePalette
nativePalette:
and #$c3
sta $0202,x
and #$03
bne @paletteReady
inc $0202,x
jmp @paletteReady
storePalette:
sta $0202,x
paletteReady:'''
    new = '''ora $06
sta $0202,x
jmp @paletteReady
nativePalette:
and #$c3
sta $0202,x
and #$03
bne @paletteReady
inc $0202,x
paletteReady:'''
    # Permit the root to adopt the same safe fallthrough optimization.
    if old in text:
        assert text.count(old) == 1
        text = text.replace(old, new)
    assert new in text
    header = 'lda ($09),y\nsta $05\n'
    return text if text.startswith(header) else header + text


def layout():
    from coop_mario_kernel import assemble
    from coop_native_pose import READER
    common_base = 0xac55
    common = assemble(common_source(), common_base)
    assert len(common) == 98
    front_base = common_base + len(common)
    continuation_base = 0xaca9
    prefix = READER.split('sta $05', 1)[0] + 'sta $05\n'
    first, second = prefix.split('pose:\nlda $04\n', 1)
    assert len(assemble(first + 'pose:\nrts\n', 0xa000)) - 1 == 50
    # The original C save is below the genuine FarCall frame. Only this
    # front restores it, after that frame has returned completely.
    front = assemble(first + '''pose:
lda $04
sta $016a
lda #$18
sta $04
''' + farcall(continuation_base, 120) + RESTORE_C, front_base)
    assert len(front) == 82
    header = 'lda ($09),y\nsta $05\n'
    assert second.endswith(header)
    # A is transported through SafecallA; X is the already selected pose.
    # The first CPX establishes every flag used by this continuation.
    continuation = assemble(second + 'lda #$01\nsta $06\n' +
                            farcall(common_base, 109, tail=True),
                            continuation_base)
    assert len(continuation) == 66
    # A120's existing native/SMB2 shared entry remains exactly AC8E.
    native_gateway = assemble('lda #$81\nsta $06\n' +
                              farcall(common_base, 109) + RESTORE_C,
                              0xac8e)
    assert len(native_gateway) == 27
    assert 0xac8e + len(native_gateway) == continuation_base
    assert continuation_base + len(continuation) <= 0xaceb
    assert front_base + len(front) <= 0xad0a
    return dict(common=(109, common_base, common),
                Pit_front=(109, front_base, front),
                native_gateway=(120, 0xac8e, native_gateway),
                Pit_continuation=(120, continuation_base, continuation))


def measure():
    chunks = layout()
    return dict(
        chunks={name: dict(physical_PRG=bank, start=f'{addr:04X}',
                           end=f'{addr + len(code):04X}', bytes=len(code))
                for name, (bank, addr, code) in chunks.items()},
        required_pointer_edit='A109 COINS sole JSR AC55 -> ACB7',
        reserved_after_front='A109 AD09..<AD0A (1 byte)',
        reserved_after_continuation='None; A120 continuation ends exactly ACEB.',
        entry_preserved='A120 AC8E native/SMB2 count-loading gateway',
        remaining_savings='A119 and A125 native scans can become gateways; not needed for the placement above.',
        proof_boundary='Source assembly and byte packing only. Genuine FarCall, scratch lifetime, IRQ/NMI and native checks remain required.',
        no_ROM_writes=True)


def _native_tail():
    from coop_native_pose import READER
    old = 'ora #$01\nsta $0202,x'
    new = ('and #$c3\nsta $0202,x\nand #$03\nbne @palette\n'
           'inc $0202,x\npalette:')
    tail = READER.split('sta $05', 1)[1]
    assert tail.count(old) == 1
    return tail.replace(old, new)


def install(image):
    """Mutate only bound current co-op reader spans, returning small receipts.

    Input must already be the exact current M.compose(K.probe(parent))
    representation. This does not call a whole-host composer or write files.
    Every overwritten span is checked before the first mutation.
    """
    from hashlib import sha256
    from coop_mario_kernel import assemble
    from coop_native_pose import READER
    from coop_second_guest import DIRECT
    from coop_pair_shots import COINS
    from coop_turtles import renderer
    assert isinstance(image, bytearray)
    chunks = layout()
    changes = []
    free = []

    def put(bank, addr, old, new, name, *, released=False):
        assert len(new) <= len(old), (name, len(old), len(new))
        at = 16 + bank * 8192 + (addr & 8191)
        assert image[at:at + len(old)] == old, (name, bank, hex(addr))
        changes.append((at, old, new, name, bank, addr, released))

    old_pit = assemble(READER, 0xac55)
    assert len(old_pit) == 181
    new_pit = chunks['common'][2] + chunks['Pit_front'][2]
    assert len(new_pit) == 180
    # Preserve the final source byte rather than claiming unused capacity.
    put(109, 0xac55, old_pit[:-1], new_pit, 'Pit/common container')
    at = 16 + 109*8192 + 0xc55
    assert image[at:at+181] == old_pit

    coins = assemble(COINS, 0xab92)[:58]
    assert coins[:6] == bytes.fromhex('2085a92055ac')
    coins_at = 16 + 109*8192 + 0xb92
    assert image[coins_at:coins_at+58] == coins
    put(109, 0xab95, coins[3:6], bytes.fromhex('20b7ac'), 'Pit entry call')

    header = 'lda ($09),y\nsta $05\n'
    old_native = assemble(header + _native_tail().replace('sbc #$18', 'sbc $04'), 0xac8e)
    assert len(old_native) == 93
    put(120, 0xac8e, old_native,
        chunks['native_gateway'][2] + chunks['Pit_continuation'][2],
        'Native/SMB2 gateway and Pit continuation')

    mega_base = 0xa980 + len(assemble(DIRECT, 0xa980))
    assert mega_base == 0xaa3d
    old_mega = assemble(_native_tail(), mega_base)
    mega_gateway = assemble('lda #$18\nsta $04\nlda #$81\nsta $06\n' +
                            farcall(0xac55, 109) + RESTORE_C, mega_base)
    put(119, mega_base, old_mega, mega_gateway,
        'Mega/Chip/Dale native scanner', released=True)

    turtle_tail = READER.split('sta $05', 1)[1].replace(
        'sbc #$18', 'sbc #$10').replace('ora #$01', 'ora $06')
    old_turtle = assemble(turtle_tail, 0xa000)
    turtle = renderer()
    turtle_base = 0xac0b + len(turtle) - len(old_turtle)
    assert turtle_base == 0xacb8
    old_turtle = assemble(turtle_tail, turtle_base)
    assert turtle[-len(old_turtle):] == old_turtle
    turtle_gateway = assemble('lda #$10\nsta $04\n' +
                              farcall(0xac55, 109) + RESTORE_C, turtle_base)
    put(125, turtle_base, old_turtle, turtle_gateway,
        'Turtle/Ice native scanner', released=True)

    before = sha256(image).hexdigest()
    spans = []
    journal = []
    for at, old, new, name, bank, addr, released in changes:
        payload = new.ljust(len(old), b'\xea') if released else new
        assert len(payload) == len(old)
        image[at:at+len(old)] = payload
        spans.append(dict(name=name, physical_PRG=bank, start=f'{addr:04X}',
                          end=f'{addr+len(old):04X}', bytes=len(old),
                          old_SHA256=sha256(old).hexdigest(),
                          new_SHA256=sha256(payload).hexdigest()))
        journal.append(dict(offset=at, before=bytes(old).hex(),
                            after=bytes(payload).hex()))
        if released:
            free.append(dict(physical_PRG=bank, start=f'{addr+len(new):04X}',
                             end=f'{addr+len(old):04X}',
                             bytes=len(old)-len(new)))
    return dict(parent_SHA256=before, candidate_SHA256=sha256(image).hexdigest(),
                spans=spans, released=free,
                released_bytes=sum(v['bytes'] for v in free),
                journal=journal, new_RAM_bytes=0, source_only=True,
                native_qualification=False)


if __name__ == '__main__':
    import json
    print(json.dumps(measure()))
