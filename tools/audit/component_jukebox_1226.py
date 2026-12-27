"""Pure source-only BGM jukebox component; no files or emulator are produced.

``plan`` assembles a conditional child of the four retired Celeste art records
and returns exact reversible records.  It does not grant their retirement:
root must bind the small-art producer/cached-draw closure before composition.
The A14 foreground browser remains the cold-load admission path.  NMI only
increments one byte in the existing, menu-inactive helper header. Portrait
pointer buffers remain separate from the timer state.

The original static footer is literal. Mode8 queues a complete 20-glyph footer
after an empty-packet check. Playback follows the stopped hero-change phase,
its deferred details, and both packet flushes.
Qualification, actual cold/warm calls, interrupt cuts, timing, and delivery
remain separate root-owned work.  There is deliberately no command-line main.
"""
from hashlib import sha256
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]
PIN = 'e27b1ed23e2a059a0908c4555956f0c675deb3a89d1094d5154c8065c9718f65'
H = lambda value: sha256(value).hexdigest()
PRG_END = 1048592
BANK = 98
NESTED_BROWSER = (14, 0xa2ec)
MENU_CALL = (66, 0xa775)
ENTER = (99, 0xa126)
GATE = (5, 0xb79f)
TICK = 0xb7b4
TICKS = 7200
ALIASES = (1, 28, 47)
ALIAS_PC = 0xab8a
FOOTER = 'A SELECT JUKEBOX OFF'
RAM = dict(Clock=0x7383, Last=0x7384, TimerLo=0x7385,
           TimerHi=0x7386, Flags=0x7387, Random=0x7388,
           Delta=0x7389, Initialized=0x738a, Pressed=0x7308,
           Buttons=0x6003, Menu=0x7307, Hero=0x73c9,
           Kind=0x73ca, Index=0x73cb, Offset=0x04ae,
           Buffer=0x04af, Pending=0x02fb)
LEASES = (
    (0xbaa2, 0xbb6e, 'b8b3962be2e9c6ef3355d573ce73528e8ea764be6288801c11528218a8a61f5b'),
    (0xbbda, 0xbbfc, '2be3c9c270916b97c1d3bb2f0098b6037d1ea9e199919db4905acf711964b21b'),
    (0xbc30, 0xbcfc, '7a6174f6373f38cabb0b3e22c300e47e2a629c9c4f2c9529da3e964356b5fa5f'),
    (0xbd68, 0xbd8a, 'b61bfc7cb00849bd5616b17946abb4a98e40d08f7894a15decf860d0235cb52b'),
)
SLOTS = dict(MAIN=(0xbaa2, 204), SERVICES=(0xbc30, 204),
             SMALL=(0xbbda, 34), PHASE=(0xbd7a, 16))


def off(bank, pc):
    return 16 + bank * 8192 + (pc & 8191)


def span(raw, bank, pc, size):
    start = off(bank, pc)
    return bytes(raw[start:start + size])


def tiles(text):
    assert all(c == ' ' or 'A' <= c <= 'Z' for c in text)
    return bytes(0x24 if c == ' ' else ord(c) - 55 for c in text)


def farcall(bank, pc):
    """Ordinary foreground SMC FarCall, including the argument store."""
    assert 0 <= bank < 128 and 0xa000 <= pc < 0xc000
    return bytes((0x8d, 0x6a, 1, 0xa9, pc & 255, 0x8d, 0x6c, 1,
                  0xa9, pc >> 8, 0x8d, 0x6d, 1, 0xa9, bank | 128,
                  0x20, 0x5a, 1))


def apply(raw, records, inverse=False):
    """Apply only this child's exact bytes; disjoint Madeline edits commute."""
    result = bytearray(raw)
    occupied = set()
    for row in records:
        before, after = row['before'], row['after']
        if inverse:
            before, after = after, before
        start = row['offset']
        assert len(before) == len(after) and 0 <= start <= len(result) - len(before)
        owned = set(range(start, start + len(before)))
        assert not occupied.intersection(owned), 'Overlapping jukebox records'
        occupied.update(owned)
        assert result[start:start + len(before)] == before, (row['role'], hex(start))
        result[start:start + len(before)] = after
    assert len(result) == len(raw)
    return bytes(result)


# A small, two-pass, in-memory assembler.  No external assembler, temporary
# tree, Python eval, fixture files, or instruction execution is involved.
_OPS = {
    ('lda', 'imm'): 0xa9, ('lda', 'abs'): 0xad,
    ('lda', 'abx'): 0xbd, ('lda', 'aby'): 0xb9,
    ('ldx', 'imm'): 0xa2, ('ldx', 'abs'): 0xae,
    ('ldy', 'imm'): 0xa0, ('sta', 'abs'): 0x8d,
    ('sta', 'abx'): 0x9d, ('stx', 'abs'): 0x8e,
    ('inc', 'abs'): 0xee, ('bit', 'abs'): 0x2c,
    ('cmp', 'imm'): 0xc9, ('and', 'imm'): 0x29,
    ('ora', 'imm'): 0x09, ('ora', 'abs'): 0x0d,
    ('eor', 'imm'): 0x49, ('adc', 'imm'): 0x69,
    ('adc', 'abs'): 0x6d, ('sbc', 'imm'): 0xe9,
    ('sbc', 'abs'): 0xed, ('jsr', 'abs'): 0x20,
    ('jmp', 'abs'): 0x4c, ('bne', 'rel'): 0xd0,
    ('beq', 'rel'): 0xf0, ('bpl', 'rel'): 0x10,
    ('bmi', 'rel'): 0x30, ('bcc', 'rel'): 0x90,
    ('bcs', 'rel'): 0xb0, ('pha', 'imp'): 0x48,
    ('pla', 'imp'): 0x68, ('tax', 'imp'): 0xaa, ('txa', 'imp'): 0x8a,
    ('dex', 'imp'): 0xca, ('dey', 'imp'): 0x88,
    ('clc', 'imp'): 0x18, ('sec', 'imp'): 0x38,
    ('rts', 'imp'): 0x60, ('nop', 'imp'): 0xea,
    ('lsr', 'acc'): 0x4a,
}
_BRANCH = frozenset(('bne', 'beq', 'bpl', 'bmi', 'bcc', 'bcs'))
_SIZE = dict(imp=1, acc=1, imm=2, rel=2, abs=3, abx=3, aby=3)


def _value(expression, symbols):
    match = re.fullmatch(r'([A-Za-z_][A-Za-z_0-9]*|\$[0-9a-fA-F]+|[0-9]+)([+-][0-9]+)?', expression)
    assert match, expression
    token, adjustment = match.groups()
    if token.startswith('$'):
        value = int(token[1:], 16)
    elif token.isdecimal():
        value = int(token)
    else:
        value = symbols[token]
    return value + (int(adjustment) if adjustment else 0)


def _line(text):
    text = text.partition(';')[0].strip()
    if not text:
        return None
    if text.endswith(':'):
        return 'label', text[:-1], None
    opcode, *tail = text.split(None, 1)
    operand = tail[0].replace(' ', '') if tail else ''
    if opcode == '.byte':
        return opcode, operand.split(','), None
    if opcode in _BRANCH:
        mode = 'rel'
    elif not operand:
        mode = 'imp'
    elif operand == 'a':
        mode = 'acc'
    elif operand.startswith('#'):
        mode, operand = 'imm', operand[1:]
    elif operand.endswith(',x'):
        mode, operand = 'abx', operand[:-2]
    elif operand.endswith(',y'):
        mode, operand = 'aby', operand[:-2]
    else:
        mode = 'abs'
    assert (opcode, mode) in _OPS, text
    return opcode, operand, mode


def assemble(sources, slots=SLOTS):
    """Assemble this finite instruction vocabulary and check every branch/fit."""
    symbols = dict(RAM)
    parsed = {name: tuple(filter(None, map(_line, source.splitlines())))
              for name, source in sources.items()}
    sizes = {}
    for name, lines in parsed.items():
        pc = slots[name][0]
        for opcode, operand, mode in lines:
            if opcode == 'label':
                assert operand not in symbols, operand
                symbols[operand] = pc
            else:
                pc += len(operand) if opcode == '.byte' else _SIZE[mode]
        sizes[name] = pc - slots[name][0]
        assert sizes[name] <= slots[name][1], (name, sizes[name], slots[name][1])
    images, instructions = {}, []
    for name, lines in parsed.items():
        pc, data = slots[name][0], bytearray()
        for opcode, operand, mode in lines:
            if opcode == 'label':
                continue
            if opcode == '.byte':
                encoded = bytes(_value(part, symbols) for part in operand)
            else:
                encoded = bytearray((_OPS[opcode, mode],))
                if mode not in ('imp', 'acc'):
                    value = _value(operand, symbols)
                    if mode == 'rel':
                        value -= pc + 2
                        assert -128 <= value <= 127, (name, hex(pc), operand, value)
                        encoded.append(value & 255)
                    elif mode == 'imm':
                        assert 0 <= value <= 255, operand
                        encoded.append(value)
                    else:
                        assert 0 <= value <= 65535, operand
                        encoded.extend(value.to_bytes(2, 'little'))
                instructions.append(dict(segment=name, PC=pc, opcode=opcode,
                                         mode=mode, operand=operand,
                                         bytes=bytes(encoded).hex()))
            data.extend(encoded)
            pc += len(encoded)
        assert len(data) == sizes[name]
        images[name] = bytes(data)
    return dict(images=images, symbols=symbols, sizes=sizes,
                instructions=instructions)


def _promotions(promoted_aliases):
    promoted = tuple(promoted_aliases)
    assert promoted in ((), (1,)), ('Only the reviewed Madeline row1 promotion is supported', promoted)
    return promoted


def program(*, promoted_aliases=()):
    """Finite source recipe; MAIN/SMALL split avoids crossing live art tables."""
    promoted_aliases = _promotions(promoted_aliases)
    alias_checks = '\n'.join(f' cmp #{row}\n beq Pick' for row in ALIASES
                             if row not in promoted_aliases)
    original_call = ','.join(f'${value:02x}' for value in farcall(*NESTED_BROWSER))
    packet = bytes((0x23, 0x23, 20)) + tiles(FOOTER) + b'\0'
    assert len(FOOTER) == 20 and len(packet) == 24
    sources = dict(MAIN=f'''
Hook:
 lda Pressed
 pha
 ; Snapshot Clock once: an intervening NMI remains in the next delta.
 lda Clock
 tax
 sec
 sbc Last
 sta Delta
 stx Last
 lda Initialized
 bne Controls
 inc Initialized
 lda #$80
 sta Flags
Controls:
 lda Pressed
 and #$50
 beq Chord
 ; B/Start precede the chord.  Preserve a still-unpublished initial line.
 lda Flags
 and #$80
 ora #$40
 sta Flags
 jmp Original
Chord:
 lda Buttons
 and #$a0
 cmp #$a0
 bne Service
 lda Pressed
 and #$a0
 beq Service
 lda Flags
 eor #1
 ora #$40
 sta Flags
 and #1
 beq Consume
 lda #28
 sta TimerHi
 lda #32
 sta TimerLo
Consume:
 lda Pressed
 and #$5f
 sta Pressed
Service:
 lda Flags
 lsr a
 bcc Original
 jsr Timer
Original:
 ; Nested ordinary Main FarCall retains the actual A14 cold-load wrapper.
 .byte {original_call}
 lda Menu
 cmp #8
 beq Restore
 lda #0
 sta Flags
 sta Initialized
Restore:
 pla
 sta Pressed
 jsr Footer
 rts
Timer:
 ; Once due, stop accumulating until a real empty packet admits playback.
 lda TimerHi
 cmp #28
 bcc AddDelta
 bne JumpDue
 lda TimerLo
 cmp #32
 bcs JumpDue
AddDelta:
 lda TimerLo
 clc
 adc Delta
 sta TimerLo
 lda TimerHi
 adc #0
 sta TimerHi
 cmp #28
 bcc TimerDone
 bne JumpDue
 lda TimerLo
 cmp #32
 bcc TimerDone
JumpDue:
 jmp Due
TimerDone:
 rts
''', SMALL='''
NextRandom:
 lda Random
 bne ShiftRandom
 ; X retains the Clock snapshot taken at Hook entry.
 txa
 ora #1
ShiftRandom:
 lsr a
 bcc StoreRandom
 eor #$b8
StoreRandom:
 sta Random
 rts
Due:
 lda Offset
 ora Buffer
 bne DueDone
 bit Pending
 bmi DueDone
 jsr Pick
DueDone:
 rts
''', SERVICES=f'''
Pick:
 lda TimerHi
 cmp #$ff
 bne PickHero
 jmp StartPending
PickHero:
 jsr NextRandom
 cmp #225
 bcs Pick
ReduceHero:
 cmp #75
 bcc CheckHero
 sbc #75
 bcs ReduceHero
CheckHero:
{alias_checks}
 sta Hero
PickTrack:
 jsr NextRandom
 cmp #252
 bcs PickTrack
ReduceTrack:
 cmp #7
 bcc SetTrack
 sbc #7
 bcs ReduceTrack
SetTrack:
 sta Index
 lda #0
 sta Kind
 sta TimerLo
 lda #$ff
 sta TimerHi
 ; Publish the normal stopped changed-hero UI before starting playback.
 lda #$10
 sta Pressed
 rts
Footer:
 lda Flags
 and #$c0
 beq FooterDone
 lda Offset
 ora Buffer
 bne FooterDone
 ldx #23
 ldy #23
CopyFooter:
 stx Delta
CopyFooterByte:
 lda Packets,y
 sta Buffer,x
 dey
 dex
 bpl CopyFooterByte
 ldx Delta
 stx Offset
 lda Flags
 lsr a
 bcc FooterCommitted
 lda #$17
 sta Buffer-2,x
 lda #$24
 sta Buffer-1,x
FooterCommitted:
 lda Flags
 and #1
 sta Flags
FooterDone:
 lda #0
 sta Delta
 rts
Packets:
 .byte {','.join(f'${value:02x}' for value in packet)}
''', PHASE='''
StartPending:
 lda #0
 sta TimerLo
 sta TimerHi
 lda #$80
 sta Pressed
 rts
''')
    return sources


def _gate_alias_proof(raw, source_root):
    """Classify the live Roll numeric alias in both native execution views.

    Physical78's A:$B204 JMP$B79F belongs to Roll.  Mapping the same ROM into
    C instead exposes it at$D204, but the CF resident's actual public entry
    and complete local CFG do not reach that address.  Neither fact follows
    merely from a linear byte scan or the historical segment's A alias.
    """
    roll_call = farcall(78, 0xb000)
    assert span(raw, 79, 0xad19, 18) == roll_call
    roll_branch = bytes.fromhex('a901c901d008ade17ff0034c9fb7')
    assert span(raw, 78, 0xb1f9, 14) == roll_branch
    roll_target = bytes.fromhex('a5dc2903c901f004c902d04f')
    assert span(raw, 78, 0xb79f, 12) == roll_target
    # The branch block contains only loads/comparisons/branches and this JMP;
    # it cannot replace the A mapping while executing the source B204 site.
    # Its target B79F is consequently the same physical78, not musicPRG5.
    c_map = bytes.fromhex('a9ce8da17d8d1651')
    c_leads = []
    for bank in range(128):
        data = span(raw, bank, 0xa000, 8192)
        c_leads += [(bank, 0xa000 + i) for i in range(8192 - len(c_map) + 1)
                    if data[i:i + len(c_map)] == c_map]
    assert c_leads == [(115, 0xbf91)], c_leads
    outer = bytes.fromhex('ada17d48a9ce8da17d8d16512068ce688da17d8d1651')
    assert span(raw, 115, 0xbf8d, len(outer)) == outer
    # Follow every local conditional edge from the real C78 entry.  External
    # JSRs have exact source-bound targets: the genuine A62 publisher and the
    # freshly mounted RAM2 decoder.  Both existing protocols return to C78.
    sizes = {0xad: 3, 0x48: 1, 0xa9: 2, 0x8d: 3, 0x20: 3,
             0xa2: 2, 0x8e: 3, 0xe8: 1, 0xe0: 2, 0xd0: 2,
             0x29: 2, 0x09: 2, 0x85: 2, 0x91: 2, 0xc8: 1,
             0xe6: 2, 0xca: 1, 0x90: 2, 0xa0: 2, 0xd1: 2,
             0x4c: 3, 0xbd: 3, 0x9d: 3, 0x4a: 1, 0x38: 1,
             0xb0: 2, 0x18: 1, 0x08: 1, 0xf0: 2, 0x30: 2,
             0xac: 3, 0xb9: 3, 0x2c: 3, 0x28: 1, 0x68: 1,
             0x60: 1, 0x8c: 3}
    branches = {0xd0, 0x90, 0xb0, 0xf0, 0x30}
    pending, decoded, external, returns = [0xce68], {}, [], []
    while pending:
        pc = pending.pop()
        if pc in decoded:
            continue
        assert 0xce68 <= pc < 0xcf82, ('CF C78 local CFG escaped', hex(pc))
        opcode = span(raw, 78, pc, 1)[0]
        assert opcode in sizes, ('CF C78 unknown opcode', hex(pc), hex(opcode))
        size = sizes[opcode]
        code = span(raw, 78, pc, size)
        decoded[pc] = code
        target = int.from_bytes(code[1:], 'little') if size == 3 else None
        if opcode == 0x60:
            returns.append(pc)
        elif opcode == 0x4c:
            pending.append(target)
        elif opcode == 0x20:
            if 0xce68 <= target < 0xcf82:
                pending.append(target)
            else:
                assert (pc, target) in ((0xce74, 0xa03d), (0xceb5, 0xa000))
                external.append((pc, target))
            pending.append(pc + size)
        elif opcode in branches:
            displacement = code[1] - (256 if code[1] & 128 else 0)
            pending.extend((pc + size, pc + size + displacement))
        else:
            pending.append(pc + size)
    assert sorted(external) == [(0xce74, 0xa03d), (0xceb5, 0xa000)]
    assert sorted(returns) == [0xcf66, 0xcf81]
    assert 0xd204 not in decoded
    clauses = {
        'src/roll_motion.inc': (
            '.segment "ROLL_WORLD"\n.proc RlSourceMovement',
            'Walk:\n  lda #CHARACTER_MEGAMAN\n  cmp #CHARACTER_MEGAMAN\n  bne WalkClassic\n  lda CrossoverBehaviorVersion\n  jne Walk202',
            'Walk202:\n  lda SavedJoypadBits\n  and #3'),
        'src/roll_core.s': ('farcall RlSourceMovement',),
        'tools/reference/contra_force_loader_checkpoint_v1.s': (
            'lda #.lobyte(.bank(CfLoaderCoreProposal)|$80)\n sta CurrentBankC\n sta $5116\n jsr CfLoaderCoreProposal',
            '; C78 remains executable while the genuine A62 publisher owns A.',
            'jsr X5PublishChr'),
        'tools/audit/compose_cf_resident_mount_1214.py': (
            'BANK, CORE, CORE_END = 78, 0xCE68, 0xCF86',
            'jsr DECODER_ENTRY\n bcc $cf12',
            'jmp $ceec'),
        'tools/audit/prepare_contra_force_checkpoint_loader_cart_v1.py': (
            'CF_BOOT_C:start=$ce68,size=$12e',
            'CF_BOOT_C_POST:start=$af96,size=$106a',),
    }
    bindings = {}
    for name, required in clauses.items():
        data = (Path(source_root) / name).read_bytes()
        text = data.decode().replace('\r\n', '\n')
        assert all(piece in text for piece in required), name
        bindings[name] = dict(SHA256=H(data), clauses=list(required))
    return dict(
        occurrence=dict(bank=78, bank_offset=0x1204,
                        A_PC=0xb204, C_PC=0xd204, bytes='4c9fb7'),
        classification='Live Roll same-A-bank JMP to its own Walk202; not a SoundTestAudioGate caller.',
        A_ingress=dict(bank=79, PC=0xad19, target_bank=78,
                       target_PC=0xb000, bytes=roll_call.hex()),
        branch_block=dict(PC=0xb1f9, bytes=roll_branch.hex(), no_mapper_write=True),
        target=dict(bank=78, PC=0xb79f, source='RlSourceMovement::Walk202',
                    bytes=roll_target.hex()),
        C_immediate_shadow_map_leads=[dict(bank=b, A_PC=p) for b, p in c_leads],
        C_ingress=dict(bank=115, PC=0xbf8d, bytes=outer.hex(),
                       mapped_bank=78, target_PC=0xce68),
        C_local_CFG=dict(instructions=len(decoded),
                         half_open=[min(decoded), max(p + len(v) for p, v in decoded.items())],
                         instruction_bytes_SHA256=H(b''.join(decoded[p] for p in sorted(decoded))),
                         RTS_PCs=sorted(returns), D204_reachable=False,
                         external_JSRs=[dict(PC=p, target=t) for p, t in sorted(external)]),
        source_bindings=bindings,
        scope='Current normal Roll A ingress and source-bound CF C resident mapping/CFG, including its existing external return protocols. Arbitrary computed foreign mappings and old savestates are excluded.')


def source_proofs(raw, source_root=ROOT):
    """Static caller/byte binding only; this does not execute the component."""
    assert H(raw) == PIN and len(raw) == 2097168
    assert span(raw, *MENU_CALL, 18) == farcall(*NESTED_BROWSER)
    old_enter = bytes.fromhex('a9008d8273a20b9dc573ca10faa9078d0773a9018d750760')
    assert span(raw, *ENTER, 24) == old_enter
    old_gate = bytes.fromhex('a9008d04522c0452ad0773c908f006a9008d154060')
    assert len(old_gate) == 21 and span(raw, *GATE, 21) == old_gate
    # Branch relaxation retains the original title predicate: only OperMode0
    # falls through the JMP.  A is therefore exactly0 at the public gate.
    engine = bytes.fromhex('ad7107f0034c92bb4c9fb7')
    assert span(raw, 5, 0xaa23, len(engine)) == engine
    needle, leads = bytes.fromhex('4c9fb7'), []
    for bank in range(128):
        data = span(raw, bank, 0xa000, 8192)
        leads += [(bank, 0xa000 + i) for i in range(8190)
                  if data[i:i + 3] == needle]
    assert leads == [(5, 0xaa2b), (78, 0xb204)], leads
    alias_proof = _gate_alias_proof(raw, source_root)
    tick = span(raw, 5, TICK, 222)
    assert tick.startswith(bytes.fromhex('ad450148'))
    assert bytes.fromhex('aec973') in tick  # original tick already changes X.
    nmi = span(raw, 127, 0xe33c, 212)
    assert nmi.startswith(bytes.fromhex('488a489848'))
    assert nmi.endswith(bytes.fromhex('68a868aa6840'))
    assert span(raw, 99, ALIAS_PC, 3) == bytes(ALIASES)
    footer = span(raw, 99, 0xa33c, 14)
    assert footer == bytes.fromhex('232a0b1c0e150e0c1d241d22190e')
    clauses = {
        'src/music_drivers/vanilla_music.s': (
            'lda OperMode', 'bne SndOn', 'jmp SoundTestAudioGate',
            'jsr SoundEngine'),
        'src/music_drivers/audio.s': ('MusicPlayback', 'pla\n  BankPRGA a\n  rts'),
        'src/sound_test.s': (
            'SoundTestVariantActive=HpDrawBuffer+11',
            'SoundTestReserved=HpDrawBuffer+22',
            'ldx SoundTestHero', '.proc SoundTestAudioTick'),
        'src/reset.s': ('phx\n  phy', 'ply\n  plx\n  pla\n  rti'),
        'src/character_select.s': ('SoundInput:\n  farcall SoundTestInput',),
    }
    bindings = {}
    for name, required in clauses.items():
        data = (Path(source_root) / name).read_bytes()
        text = data.decode().replace('\r\n', '\n')
        assert all(piece in text for piece in required), name
        bindings[name] = dict(SHA256=H(data), clauses=list(required))
    return dict(
        entry_A_exactly_zero=True,
        gate_direct_JMP_byte_leads=[dict(bank=b, A_alias=p) for b, p in leads],
        gate_actual_music_PRG_callers=[dict(bank=5, PC=0xaa2b)],
        classified_numeric_alias=alias_proof,
        gate_title_ingress=engine.hex(),
        X_contract='SoundEngine/AudioUpdate X is volatile. The original mode8 tick already loads X from SoundTestHero; AudioUpdate returns without an X-dependent continuation. NMI saves and restores X.',
        NMI_AXY_save_and_restore_byte_bound=True,
        new_NMI_shared_FarCall=False,
        old_gate=old_gate, old_enter=old_enter,
        original_static_footer=footer, Music_aliases=list(ALIASES),
        nested_foreground_target=dict(bank=14, PC=0xa2ec,
                                      continuation_bank=99, continuation_PC=0xa13e),
        source_bindings=bindings,
        scope='Finite current native bytes and named source clauses. Not complete computed-transport closure, CPU equivalence, interrupt timing or a grant.')


def plan(raw, *, source_root=ROOT, retirement_evidence=None,
         promoted_aliases=(), promoted_identity_evidence=None):
    """Return conditional, exact records and an unqualified source-only receipt.

    Plan against E27B before disjoint Madeline changes; ``apply`` then accepts
    those changes because it checks only the exact bytes owned by each record.
    Root may retain its art-closure identity in ``retirement_evidence``.  This
    module neither fabricates that evidence nor treats it as native validation.
    """
    raw = bytes(raw)
    promoted_aliases = _promotions(promoted_aliases)
    proof = source_proofs(raw, source_root)
    for start, end, expected in LEASES:
        assert H(span(raw, BANK, start, end - start)) == expected
    sources = program(promoted_aliases=promoted_aliases)
    compiled = assemble(sources)
    records = []

    def add(bank, pc, after, role):
        after = bytes(after)
        before = span(raw, bank, pc, len(after))
        assert len(before) == len(after)
        if before != after:
            records.append(dict(bank=bank, PC=pc, offset=off(bank, pc),
                                before=before, after=after, role=role))

    claims = []
    for name, blob in compiled['images'].items():
        pc, capacity = SLOTS[name]
        assert any(begin <= pc <= pc + len(blob) <= end
                   for begin, end, _ in LEASES)
        add(BANK, pc, blob, 'Conditional retired Celeste record: jukebox ' + name)
        claims.append(dict(name=name, bank=BANK, A_half_open=[pc, pc + len(blob)],
                           bytes=len(blob), capacity=capacity,
                           reserved_unused_bytes=capacity - len(blob)))
    enter = bytearray(proof['old_enter'])
    enter[:13] = bytes.fromhex('a900a20b9d82739dc573ca10f7')
    assert enter[13:] == proof['old_enter'][13:]
    add(*ENTER, enter, 'Clear inactive helper header and original12 browser bytes on SoundTestEnter')
    # A remains0 through STA/BIT/LDX/CPX.  INC changes N/Z only; Tick's first
    # LDA CurrentBank kills those flags.  Non-menu STA4015 still writes0.
    gate = bytes.fromhex('8d04522c0452ae0773e008f0048d154060ee') + RAM['Clock'].to_bytes(2, 'little') + b'\xea'
    assert len(gate) == 21
    add(*GATE, gate, '21-byte NMI-only mode8 physical clock; original IRQ cancellation retained')
    add(*MENU_CALL, farcall(BANK, compiled['symbols']['Hook']),
        'Existing foreground browser descriptor now enters jukebox hook')
    records.sort(key=lambda row: row['offset'])
    assert all(a['offset'] + len(a['after']) <= b['offset']
               for a, b in zip(records, records[1:]))
    image = apply(raw, records)
    assert apply(image, records, True) == raw
    assert span(image, 99, 0xa33c, 14) == proof['original_static_footer']
    assert image[PRG_END:] == raw[PRG_END:]
    # Preserve the live small records and their four pointer tables, whether
    # the unused parts of each proposed child lease later fund Madeline.
    for begin, end in ((0xbb6e, 0xbbda), (0xbbfc, 0xbc30),
                       (0xbcfc, 0xbd68), (0xbd8a, 0xbdd8)):
        assert span(image, BANK, begin, end - begin) == span(raw, BANK, begin, end - begin)
    used = sum(compiled['sizes'].values())
    public_proof = {key: value for key, value in proof.items()
                    if key not in ('old_gate', 'old_enter', 'original_static_footer')}
    receipt = dict(
        source_only=True, qualified=False, installed=False, Mesen=False,
        source_CPU_executions=0, ROM_files=0, new_ROM_or_RAM_allocation=0,
        parent_SHA256=H(raw), candidate_SHA256=H(image), reversible=True,
        resource_grant='Conditional on root current normal-producer/cached-draw retirement closure; not granted by this module.',
        root_retirement_evidence=retirement_evidence,
        promoted_aliases=list(promoted_aliases),
        promoted_identity_evidence=promoted_identity_evidence,
        promoted_identity_contract='Row1 may be selected only in the root combined Madeline composition with its descriptor/name change. E27 source proofs still authenticate the original alias tuple1/28/47. This parameter is source-only and does not qualify the promoted identity.',
        excluded_random_aliases=[row for row in ALIASES if row not in promoted_aliases],
        source_SHA256=H(Path(__file__).read_bytes()),
        retired_record_pool_bytes=476, child_bytes=used,
        unclaimed_retired_pool_bytes=476 - used, placements=claims,
        symbols={name: value for name, value in compiled['symbols'].items() if name not in RAM},
        source=sources, source_proofs=public_proof,
        RAM=dict(RAM), RAM_half_open=[0x7383, 0x738b],
        untouched_pointer_buffer=[0x73ba, 0x73c5],
        original_variant_transaction_half_open=[0x73c5, 0x73d1],
        flags=dict(initial_full_footer=128, status_pending=64, enabled=1),
        native_clock_gate_bytes=21, interval_NTSC_ticks=TICKS,
        clock_contract='Unsigned one-byte NMI clock delta, sampled once per Main; catch-up Main with no clock change adds0. A due timer waits without further accumulation for a genuinely empty packet.',
        controls='Fresh A/Select edge while both are held toggles; consume only those two edges. Select alone keeps Music/SFX. B or Start disables before normal input; leaving mode8 clears flags and initialized marker. Preserve the original Pressed byte after synthetic input.',
        random_contract='Nonzero8-bit right-shift B8 LFSR seeded from the Clock snapshot in X OR1. Reject225..255, reduce modulo75 and skip unpromoted aliases. Tracks reject252..255 then reduce modulo7. Synthetic Start publishes the stopped hero change. TimerHiFF waits for empty queues and nonnegative02FB details before synthetic A.',
        publication=dict(full_PPU=0x2323, full_glyphs=20,
                         status_PPU=0x2323, status_glyphs=20,
                         initial_packet_bytes=23, status_packet_bytes=23,
                         admission='VRAM_Buffer1_Offset==0 AND VRAM_Buffer1[0]==0; never append. Pending flags clear only after the complete packet and terminator are written.',
                         static_footer_literal=True, inactive_helper_header_only=True),
        remaining=[
            'Root art retirement and exact disjoint Madeline pool placement before composition.',
            'For promoted row1, root must bind actual Madeline descriptor/name identity and full combined qualification; the source parameter alone is not admission or delivery.',
            'Actual Enter, mode7->8, initialized footer, chord precedence, manual controls, B/Start exits and reentry source CPU calls.',
            'Actual A14->A99 cold/warm random playback, all75 stable rows/three excluded aliases and all seven background indices.',
            'Both pending-packet fields, repeated Main before NMI, delta0/wrap/threshold, due-wait and Pressed restoration cases.',
            'NMI entry A0/X-volatile proof continuation, all changed-cut IRQ/NMI/live SMC/map/stack lifetime checks; no NMI shared FarCall.',
            'Prove actual Main clock sampling gaps remain below256 physical ticks, including every synchronous cold producer; one-byte wrap cannot measure a longer unseen gap.',
            'Native stable header/footer/OAM/CHR, timer cadence, gameplay/lives controls and Downloads delivery remain unqualified.',
        ])
    return records, receipt


def build(raw, *, source_root=ROOT, retirement_evidence=None,
          promoted_aliases=(), promoted_identity_evidence=None):
    records, receipt = plan(raw, source_root=source_root,
                            retirement_evidence=retirement_evidence,
                            promoted_aliases=promoted_aliases,
                            promoted_identity_evidence=promoted_identity_evidence)
    return apply(raw, records), dict(receipt, records=records)
