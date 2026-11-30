"""One preimage-local GuestAudioBegin tail call; stdout/in-memory proof only.

No clears, channel writes, bank-switch code, callee bytes or RTS entry move.
The old free return word is the sole permitted foreground RAM difference.
"""
from collections import Counter
from hashlib import sha256

TAG = 0x9D
ENTRY = 0xA425
SITE = 0xA4AC
CALLEE = 0xACC8
END = 0xAD93
OFFSET = 16 + (TAG & 127) * 8192 + SITE - 0xA000
OLD = bytes.fromhex('20c8ac')
NEW = bytes.fromhex('4cc8ac')
CONTEXT_SHA = 'ec8121d25ff9139ef1d8a8f8e8142b96591af2aa917e15065c89f31ad25d3cfe'
CALLEE_SHA = '52bf1bcc513faddd728d10d23e7eedfd0784a9dd00c6d0dad12aa080df59bf8e'


def _span(raw, lo, hi):
    base = 16 + (TAG & 127) * 8192 - 0xA000
    return raw[base + lo:base + hi]


def transform(raw, *, reverse=False):
    raw = bytes(raw)
    before, after = (NEW, OLD) if reverse else (OLD, NEW)
    assert raw[:4] == b'NES\x1a' and raw[OFFSET:OFFSET + 3] == before
    normalized = raw[:OFFSET] + OLD + raw[OFFSET + 3:]
    assert sha256(_span(normalized, 0xA493, 0xA4B0)).hexdigest() == CONTEXT_SHA
    assert sha256(_span(raw, CALLEE, END)).hexdigest() == CALLEE_SHA
    return raw[:OFFSET] + after + raw[OFFSET + 3:]


compose = transform


def inverse(raw):
    return transform(raw, reverse=True)


def static_extents(raw):
    inverse(raw)
    return [dict(bank=TAG, start=SITE, end=SITE + 3, file_offset=OFFSET,
                 old=OLD.hex(), new=NEW.hex())]


def qualify(raw, *, interrupts=True, main=True):
    """Run actual linked CPU code, without producing files or using Mesen."""
    import check_shinobi_shared_epoch_1130 as E
    import check_shared_header_pair_1130 as Shared
    from py65.disassembler import Disassembler
    from unittest.mock import patch

    N, W, B, R = E.N, E.W, E.B, E.R
    image = compose(raw)
    assert inverse(image) == raw
    bundle = W.Symbols.bundle()
    seed = N.Bus(dict(bundle, raw=raw))
    seed[0x180:0x200] = bytes((i * 37 + 11) & 255 for i in range(128))
    code = [0] * 65536
    code[0xA000:0xC000] = _span(raw, 0xA000, 0xC000)
    dis = Disassembler(N.NesMPU(memory=code))
    pc = CALLEE
    instructions = []
    while pc < END:
        length, text = dis.instruction_at(pc)
        assert text[:3] not in ('JSR', 'JMP', 'PHA', 'PLA', 'PHP', 'PLP', 'TSX', 'TXS', 'RTI'), (pc, text)
        assert not text.split(' ', 1)[-1].startswith('$01'), (pc, text)
        instructions.append((pc, text))
        pc += length
    assert pc == END
    assert [(pc, t) for pc, t in instructions if t == 'RTS'] == [(0xACEC, 'RTS'), (0xAD92, 'RTS')]
    local_calls = []
    pc = ENTRY
    while pc < 0xA4EC:
        length, text = dis.instruction_at(pc)
        if text == 'JSR $acc8':
            local_calls.append(pc)
        if text[:3] in ('JMP', 'JSR', 'BCC', 'BCS', 'BEQ', 'BNE', 'BMI', 'BPL', 'BVC', 'BVS'):
            target = int(text.split('$')[-1], 16)
            assert not SITE < target < SITE + 3
        pc += length
    assert local_calls == [0xA42C, SITE]
    assert _span(raw, SITE + 3, SITE + 4) == b'\x60'
    prg_end = 16 + (raw[4] + ((raw[9] & 15) << 8)) * 16384
    public_far = []
    for target in (ENTRY, SITE, SITE + 1, SITE + 2, SITE + 3, CALLEE):
        pattern = bytes((0xA9, target & 255, 0x8D, 0x6C, 1, 0xA9, target >> 8, 0x8D, 0x6D, 1, 0xA9, TAG))
        found = []
        at = 16
        while True:
            at = raw.find(pattern, at, prg_end)
            if at < 0:
                break
            found.append(dict(bank=((at - 16) // 8192) | 128, offset=at))
            at += 1
        if target == ENTRY:
            public_far = found
        else:
            assert not found, ('Farcall interior ingress', target, found)
    for tag in (TAG, 254, 255):
        body = raw[16 + (tag & 127) * 8192:16 + ((tag & 127) + 1) * 8192]
        for target in range(SITE, SITE + 3):
            for op in (0x20, 0x4C):
                assert bytes((op, target & 255, target >> 8)) not in body, ('Near interior ingress', tag, target)

    def clear(m):
        for name in ('writes', 'ram_writes', 'ppu_log', 'blocked'):
            getattr(m, name).clear()

    def remap(m, payload):
        m.bundle = dict(m.bundle, raw=payload)
        for win, tag in enumerate(tuple(m.rawtags)):
            if tag & 128:
                m.raw_page(win, tag)

    def state(m, dead=()):
        low = bytearray(list.__getitem__(m, slice(0, 0x8000)))
        for at in dead:
            low[at] = 0
        return (bytes(low), tuple(map(bytes, m.ram)), tuple(m.rawtags),
                tuple(m.chr_latches), bytes(m.vram), m.ppuctrl)

    def compare(a, b, dead, name):
        assert state(a, dead) == state(b, dead), (name, 'state',
            [(hex(i), a[i], b[i]) for i in range(0x8000) if i not in dead and a[i] != b[i]][:12])
        assert a.ram_writes == b.ram_writes, (name, 'WRAM writes')
        assert a.ppu_log == b.ppu_log, (name, 'PPU writes')
        assert [(at, v) for at, v in a.writes if at not in dead] == [
            (at, v) for at, v in b.writes if at not in dead], (name, 'ordered bus excluding proved dead stack cells')

    cuts = {}
    ancestry = Counter()
    minimum = 255

    def execute(c, stop, *, capture=None, dead=None, stack_dead=False, removed=None):
        nonlocal minimum
        m = c.memory
        seen = 0
        changed_body = False
        for _ in range(250000):
            if (c.pc, c.sp) == stop:
                return seen
            minimum = min(minimum, c.sp)
            tag = m.rawtags[(c.pc - 0x8000) // 8192] if c.pc >= 0x8000 else -1
            if (tag, c.pc) == (TAG, SITE):
                seen += 1
                changed_body = True
                if dead is not None:
                    dead.update((0x100 + c.sp, 0x100 + ((c.sp - 1) & 255)))
            if (tag, c.pc) == (TAG, CALLEE):
                parent = m[0x100 + ((c.sp + 1) & 255)] + 256 * m[0x100 + ((c.sp + 2) & 255)]
                ancestry[parent] += 1
            if capture is not None and changed_body and tag == TAG and CALLEE <= c.pc < END:
                key = c.pc, c.p & 5
                if key not in capture:
                    capture[key] = Shared.clone(c)
            elif changed_body and not (tag == TAG and c.pc == SITE):
                changed_body = False
            assert m[c.pc], ('linked BRK', hex(c.pc), m.rawtags)
            if stack_dead and dead is not None and m[c.pc] in (0x20, 0x48, 0x08):
                dead.add(0x100 + c.sp)
                if m[c.pc] == 0x20:
                    dead.add(0x100 + ((c.sp - 1) & 255))
            at = len(m.writes)
            changed_jsr = (tag, c.pc) == (TAG, SITE) and m[c.pc] == 0x20
            entry_sp = c.sp
            c.step()
            if changed_jsr and removed is not None:
                assert m.writes[at:] == [(0x100 + entry_sp, 0xA4), (0x100 + ((entry_sp - 1) & 255), 0xAE)]
                removed.update(range(at, len(m.writes)))
        raise AssertionError(('audio tail bound', hex(c.pc), c.sp))

    def prepared(owner, index, payload, mode, sp=224):
        m = N.fork(seed)
        remap(m, payload)
        m.raw_page(1, TAG)
        N.put(m, CurrentBank=TAG, CurrentBankC=m.rawtags[2],
              SelectedCharacter=owner, GuestAudioCharacter=(owner + (index & 1)) & 255,
              BassAudioPreviousMask=index & 1, BassDmcActive=(0, 1, 2, 255)[index & 3],
              BassAudioLastGround=index & 1, BassAudioLastDeath=(index >> 1) & 1,
              MmDeathFlag=(index >> 2) & 1, Player_State=index & 3,
              GameEngineSubroutine=8 if index & 1 else 0, NmiDisable=255,
              DisableScreenFlag=1, OperMode=1, TimerControl=0, GamePauseStatus=0)
        for i, at in enumerate((0x105, 0x104, 0x103, 0x7E1D)):
            m[at] = (index * (1, 37, 93, 11)[i]) & 255
        for i in range(16):
            m[0x730C + i] = (index + i * 17) & 255
        c = N.NesMPU(memory=m, pc=ENTRY if mode == 'near' else 0x15A)
        c.a, c.x, c.y, c.p, c.sp = index & 255, index ^ 91, index ^ 167, index & 255, sp
        c.x &= 255
        c.y &= 255
        if mode == 'far':
            m[0x16A] = c.a
            m[0x16C:0x16E] = ENTRY.to_bytes(2, 'little')
            c.a = TAG
            N.put(m, CurrentBank=215)
            m.raw_page(1, 215)
        c.stPushWord(0x5AFF)
        clear(m)
        return c

    hist = Counter()
    leaf_pairs = 0
    for mode in ('near', 'far'):
        specs = [(owner, owner, 224) for owner in range(256)] + [(9, i, 224) for i in range(256)] + [(29, i, 224) for i in range(256)]
        # The resident farcall program occupies $015A..$017A; stack seeds
        # must leave that code intact through the real cold-reset callees.
        specs += [(owner, index, sp) for owner in (2, 9, 29) for index in (0, 1, 255) for sp in (160, 192, 248)]
        for owner, index, sp in specs:
            a, b = [prepared(owner, index, payload, mode, sp=sp) for payload in (raw, image)]
            dead = set()
            removed = [set(), set()]
            paircuts = ({}, {}) if sp == 224 and mode == 'far' and owner in (9, 29) and index in (0, 1, 255) else (None, None)
            counts = [execute(c, (0x5B00, sp), capture=k, dead=dead, removed=r)
                      for c, k, r in zip((a, b), paircuts, removed)]
            assert counts[0] == counts[1] == int(owner >= 6)
            assert (a.a, a.x, a.y, a.p, a.sp, a.pc) == (b.a, b.x, b.y, b.p, b.sp, b.pc)
            compare(a.memory, b.memory, dead, (mode, owner, index))
            assert [v for i, v in enumerate(a.memory.writes) if i not in removed[0]] == b.memory.writes
            assert not removed[1]
            assert bytes(a.memory[0x101 + a.sp:0x200]) == bytes(b.memory[0x101 + b.sp:0x200])
            saved = a.processorCycles - b.processorCycles
            assert saved == 9 * counts[0], (mode, owner, index, saved)
            hist[saved] += 1
            leaf_pairs += 1
            if paircuts[0] is not None:
                assert paircuts[0].keys() == paircuts[1].keys()
                for k in paircuts[0]:
                    cuts[owner, index, *k] = (paircuts[0][k], paircuts[1][k])

    isr_counts = Counter()
    if interrupts:
        for key, original in cuts.items():
            # Busy native NMI still runs actual audio; compare its complete side effects.
            for kind in ('IRQ', 'busy_NMI'):
                pair = [Shared.clone(c) for c in original]
                if kind == 'IRQ' and any(c.p & 4 for c in pair):
                    continue
                for c in pair:
                    c.p |= 32  # Hardware P always reads the unused bit set.
                dead = set()
                before = [(c.pc, c.sp, c.a, c.x, c.y, c.p & 0xEF,
                           bytes(c.memory[0x15A:0x17B]), tuple(c.memory.rawtags),
                           bytes(c.memory[0x101 + c.sp:0x200])) for c in pair]
                for i, c in enumerate(pair):
                    N.put(c.memory, NmiDisable=255)
                    clear(c.memory)
                    dead.update(0x100 + ((c.sp - n) & 255) for n in range(3))
                    if kind == 'IRQ':
                        c.irq()
                    else:
                        c.nmi()
                    execute(c, before[i][:2], dead=dead, stack_dead=True)
                for c, expected in zip(pair, before):
                    actual = (c.pc, c.sp, c.a, c.x, c.y, c.p & 0xEF,
                              bytes(c.memory[0x15A:0x17B]), tuple(c.memory.rawtags),
                              bytes(c.memory[0x101 + c.sp:0x200]))
                    assert actual == expected, ('ISR foreground restore', kind, key)
                compare(pair[0].memory, pair[1].memory, dead, ('ISR', kind, key))
                for c in pair:
                    execute(c, (0x5B00, 224), dead=dead, stack_dead=True)
                assert (pair[0].a, pair[0].x, pair[0].y, pair[0].p, pair[0].sp) == (pair[1].a, pair[1].x, pair[1].y, pair[1].p, pair[1].sp)
                compare(pair[0].memory, pair[1].memory, dead, ('ISR continuation', kind, key))
                isr_counts[kind] += 1

    main_rows = []
    if main:
        original_step = B.main_step

        def startup(m, pad, trace=None):
            return original_step(m, pad, trace or E.Cold())

        for name, slot in (('BASS', 9), ('HULK HOGAN', 28)):
            with patch.dict(R.ROSTER, {name: (slot, 0)}), patch.object(B, 'main_step', startup):
                base = R.start(raw, bundle, name)
            pair = [N.fork(base), N.fork(base)]
            remap(pair[1], image)
            for frame in range(4):
                dead = set()
                calls = [0, 0]
                cycles = []
                original_cpu = N.NesMPU

                class Observe(original_cpu):
                    def step(self):
                        m = self.memory
                        tag = m.rawtags[(self.pc - 0x8000) // 8192] if self.pc >= 0x8000 else -1
                        if (tag, self.pc) == (TAG, SITE):
                            calls[which] += 1
                            dead.update((0x100 + self.sp, 0x100 + ((self.sp - 1) & 255)))
                        if (tag, self.pc) == (TAG, CALLEE):
                            parent = m[0x100 + ((self.sp + 1) & 255)] + 256 * m[0x100 + ((self.sp + 2) & 255)]
                            ancestry[parent] += 1
                        return super().step()

                with patch.object(N, 'NesMPU', Observe):
                    for which, m in enumerate(pair):
                        costs = B.main_step(m, 0, E.Cold())
                        cycles.append(sum(costs))
                assert calls[0] == calls[1]
                compare(pair[0], pair[1], dead, ('Main', name, frame))
                assert cycles[0] - cycles[1] == 9 * calls[0]
                apu = [(a, v) for a, v in pair[0].writes if 0x4000 <= a <= 0x4017 or 0x5000 <= a <= 0x5015]
                main_rows.append(dict(owner=name, update=frame, saves=cycles[0] - cycles[1],
                                      calls=calls[0], audio_register_writes=len(apu)))

    return dict(passed=True, parent_SHA256=sha256(raw).hexdigest(), candidate_SHA256=sha256(image).hexdigest(),
                bytes_changed=1, extent=static_extents(image), inverse_exact=True,
                callee_instructions=len(instructions), callee_no_calls_or_stack_access=True,
                leaf_pairs=leaf_pairs, cycle_saving_histogram=dict(hist),
                actual_callee_return_words={hex(k): v for k, v in sorted(ancestry.items())},
                ingress=dict(public_near='FF:F080 and unchanged fixed aliases', public_far_setups=public_far,
                             BassAudioBegin_near_calls=local_calls, no_interior_near_or_far_entries=True,
                             old_A4AF_RTS_retained=True),
                ISR_cuts=len(cuts), ISR_cases=dict(isr_counts), minimum_SP=minimum,
                Main_pairs=main_rows, live_stack_SMC_RAM_WRAM_maps_PPU_and_ordered_audio_writes_exact=True,
                scope='Linked source CPU only; no emulator, audible waveform or physical cadence claim.')
