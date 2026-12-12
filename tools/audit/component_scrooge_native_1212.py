"""Five-request DuckTales native component, built privately from retained assets.

One numeric aggregate; no source/assembly/score/sample payload is serialized.
The controlled API resets for requests0..4, clocks Play, and freezes on Pause.
Other original requests and altered engine state are outside this component.
"""
from functools import lru_cache
from pathlib import Path
import json
import traceback

import study_scrooge_native_1212 as N
import compose_parodius_core_1212 as Pa
import relocate_darkwing_original_music_1211 as A

ROOT, H, OUT = N.ROOT, N.H, N.OUT
PROFILE_SHA = 'd8ec14b3bfb7cc463a5eb1f39e110d1c3e9923044cc907cc65d0acd912ed7666'
START = 0xd500
CORE_BANK = 46
BORROW = tuple(range(0xd0, 0xe7))
TMP = 0x7417
PAUSED = 0x7420
TABLES = {0x85c0: 7, 0x87b8: 10}


def original():
    raw = N.SOURCE.read_bytes()
    assert H(raw) == N.EXPECTED
    return raw


def authority():
    raw = OUT.read_bytes()
    q = json.loads(raw)
    if 'component' not in q:
        assert H(raw) == PROFILE_SHA
    for path, digest in q['bindings'].items():
        assert H((ROOT / path).read_bytes()) == digest
    assert q['passed'] and q['source_SHA256'] == N.EXPECTED
    return q


def read_code(raw, spans):
    data = raw[16 + 3 * 16384:16 + 4 * 16384]
    code = {}
    for lo, hi in spans:
        pc = lo
        while pc < hi:
            name, mode = N.MPU.disassemble[data[pc - 0x8000]]
            n = N.SIZE[mode]
            assert pc + n <= hi and name not in ('BRK', '???')
            value = data[pc + 1 - 0x8000] if n == 2 else int.from_bytes(data[pc + 1 - 0x8000:pc + 3 - 0x8000], 'little') if n == 3 else None
            if mode == 'rel':
                value = pc + 2 + (value if value < 128 else value - 256)
            code[pc] = dict(name=name, mode=mode, value=value, bytes=n)
            pc += n
    return code


def static_cfg(raw):
    data = raw[16 + 3 * 16384:16 + 4 * 16384]
    byte = lambda at: data[at - 0x8000]
    word = lambda at: byte(at) | byte(at + 1) << 8
    vectors = {site: [word(site + 3 + i * 2) for i in range(count)] for site, count in TABLES.items()}
    todo = [0x8000, 0x8003]
    code = {}
    indirect = []
    while todo:
        pc = todo.pop()
        if pc in code:
            continue
        assert 0x8000 <= pc < 0x896b
        name, mode = N.MPU.disassemble[byte(pc)]
        assert name not in ('BRK', '???'), hex(pc)
        n = N.SIZE[mode]
        value = byte(pc + 1) if n == 2 else word(pc + 1) if n == 3 else None
        if mode == 'rel':
            value = pc + 2 + (value if value < 128 else value - 256)
        code[pc] = dict(name=name, mode=mode, value=value, bytes=n)
        if name in A.BRANCH:
            todo += [pc + n, value]
        elif name == 'JSR':
            todo.append(value)
            todo.extend(vectors[pc] if value == 0x8554 else [pc + n])
        elif name == 'JMP':
            if mode == 'abs':
                todo.append(value)
            else:
                assert value == 0xe4
                indirect.append(pc)
        elif name not in ('RTS', 'RTI'):
            todo.append(pc + n)
    occupied = {at for pc, row in code.items() for at in range(pc, pc + row['bytes'])}
    assert len(occupied) == sum(row['bytes'] for row in code.values())
    assert indirect == [0x8568]
    return code, vectors


def pool():
    q = Pa.authority()
    p = Pa.program()
    storage = q['storage']
    spans = [tuple(r['file_half_open']) for r in storage['authenticated_existing_free']]
    spans += [tuple(r['file']) for r in storage['installed_streams']]
    spans.append((Pa.off(43, 0xf641), Pa.off(43, 0xfe11)))
    merged = []
    for lo, hi in sorted(spans):
        if merged and lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(hi, merged[-1][1]))
        else:
            merged.append((lo, hi))
    cuts = [(Pa.off(r['bank'], r['PC']), Pa.off(r['bank'], r['PC']) + len(r['data'])) for r in p['fragments']]
    free = Pa.Native.subtract(merged, cuts)
    assert sum(hi - lo for lo, hi in free) == 5101
    # Only current live Scrooge capture extents, not the unqualified172B prefix.
    free += [(Pa.off(7, 0xa000), Pa.off(7, 0xa029)),
             (Pa.off(7, 0xa0d5), Pa.off(7, 0xa7c7))]
    return sorted(free)


def assemble(text):
    for _ in range(40):
        try:
            p = A.assemble(text, {'SC_CORE': (START, 0xe000 - START)})
            p['source'] = text
            return p
        except AssertionError as error:
            z = error.args[0] if len(error.args) == 1 else None
            if not isinstance(z, tuple) or len(z) != 2 or not isinstance(z[0], dict) or z[0].get('op') not in A.BRANCH:
                raise
            item, delta = z
            lines = text.splitlines()
            inv = dict(BCC='bcs', BCS='bcc', BEQ='bne', BNE='beq', BMI='bpl', BPL='bmi', BVC='bvs', BVS='bvc')[item['op']]
            label = 'ScLong%d' % item['line']
            lines[item['line'] - 1] = ' %s %s\n jmp %s\n%s:' % (inv, label, item['operand'], label)
            text = '\n'.join(lines) + '\n'
    raise AssertionError('Branch expansion bound')


@lru_cache(None)
def program():
    raw = original()
    q = authority()
    code = read_code(raw, q['first_five']['executable_ranges'])
    full, vectors = static_cfg(raw)
    assert set(code) <= set(full)
    code = {pc: row for pc, row in code.items() if not 0x8554 <= pc <= 0x8568}
    target = lambda at: 'ScP%04X' % at if at in code else 'ScUnreachable'
    lines = ['.setcpu "6502"', '.segment "SC_CORE"']
    writer_sites = set()
    direct_tables = {0x8a40: 10, 0x896b: 8, 0x8973: 8}
    for pc, row in sorted(code.items()):
        name, mode, value, n = (row[k] for k in ('name', 'mode', 'value', 'bytes'))
        lines.append('ScP%04X:' % pc)
        if name in A.BRANCH:
            text = name.lower() + ' ' + target(value)
        elif name in ('JMP', 'JSR'):
            assert mode == 'abs'
            text = ('jmp ScDispatch%04X' % pc if value == 0x8554 else name.lower() + ' ' + target(value))
        elif name == 'STA' and mode in ('abs', 'abx') and 0x4000 <= value <= 0x4017:
            writer_sites.add((value, mode))
            text = 'jsr $f641' if value == 0x4000 and mode == 'abx' else 'jsr ScWrite%04X%s' % (value, mode)
        elif mode in ('imp', 'acc'):
            text = name.lower() + (' a' if mode == 'acc' else '')
        elif mode == 'imm':
            if pc == 0x8253:
                assert name == 'LDY' and value == 3
                value = 0x74
            text = name.lower() + ' #$%02x' % value
        elif mode == 'iny' and value in (0xd2, 0xe4):
            assert name == 'LDA'
            text = 'jsr ScRead%02X' % value
        elif mode == 'inx' and value == 0xe4:
            assert name == 'LDA'
            text = 'jsr ScReadE4X'
        else:
            assert mode in ('zpg', 'zpx', 'zpy', 'abs', 'abx', 'aby', 'iny'), row
            if mode in ('abs', 'abx', 'aby') and value >= 0x8000:
                bases = [lo for lo, count in direct_tables.items() if lo <= value < lo + count]
                assert len(bases) == 1, (hex(pc), hex(value))
                base = bases[0]
                operand = 'ScTable%04X+%d' % (base, value - base)
            else:
                if 0x370 <= value <= 0x3ed:
                    value += 0x7100
                assert value < 0x2000 or 0x7470 <= value <= 0x74ed
                operand = '$%04x' % value if mode in ('abs', 'abx', 'aby') else '$%02x' % value
            suffix = ',x' if mode in ('zpx', 'abx') else ',y' if mode in ('zpy', 'aby') else ''
            if mode == 'iny':
                assert value == 0xdc
                operand, suffix = '(' + operand + '),y', ''
            text = name.lower() + ' ' + operand + suffix
        lines.append(' ' + text)
        if name not in ('JMP', 'RTS', 'RTI') and not (name == 'JSR' and value == 0x8554) and pc + n not in code:
            lines.append(' jmp ScUnreachable')
    for site in TABLES:
        if site not in code:
            continue
        lines += ['ScDispatch%04X:' % site, ' txa', ' asl a', ' tay', ' iny',
                  ' lda ScVirtual%04X-1,y' % site, ' tax', ' iny',
                  ' lda ScVirtual%04X-1,y' % site, ' sta $e5', ' stx $e4',
                  ' php', ' pha', ' lda ScActual%04X-2,y' % site, ' sta $03',
                  ' lda ScActual%04X-1,y' % site, ' sta $04', ' pla', ' plp', ' jmp ($0003)',
                  'ScVirtual%04X:' % site, '.word ' + ','.join('$%04x' % at for at in vectors[site]),
                  'ScActual%04X:' % site, '.word ' + ','.join(target(at) for at in vectors[site])]
    for at, mode in sorted(writer_sites):
        if at == 0x4000 and mode == 'abx':
            continue
        lines += ['ScWrite%04X%s:' % (at, mode), ' php', ' stx $741d']
        if mode == 'abs':
            lines += [' ldx #$%02x' % (at - 0x4000)]
        else:
            lines += [' pha', ' txa', ' clc', ' adc #$%02x' % (at - 0x4000), ' tax', ' pla']
        lines += [' jsr $f641', ' ldx $741d', ' plp', ' rts']
    for ptr in (0xd2, 0xe4):
        lines += ['ScRead%02X:' % ptr, ' php', ' stx $7418', ' sty $7419', ' tya',
                  ' clc', ' adc $%02x' % ptr, ' sta $741a', ' lda $%02x' % (ptr + 1),
                  ' adc #0', ' jmp ScLookup']
    lines += ['ScReadE4X:', ' php', ' stx $7418', ' sty $7419', ' txa',
              ' clc', ' adc #$e4', ' tax', ' lda $00,x', ' sta $741a',
              ' lda $01,x', ' jmp ScLookup']
    lines += ['ScLookup:', ' sec', ' sbc #$89', ' asl a', ' asl a', ' sta $741b',
              ' lda $741a', ' lsr a', ' lsr a', ' lsr a', ' lsr a', ' lsr a', ' lsr a',
              ' ora $741b', ' tax', ' lda ScBlockBank,x', ' sta $5115',
              ' lda ScBlockLo,x', ' sta $03', ' lda ScBlockHi,x', ' sta $04',
              ' lda $741a', ' and #$3f', ' tay', ' lda ($03),y', ' sta $741c',
              ' ldx $7418', ' ldy $7419', ' plp', ' lda $741c', ' rts']
    lines += ['ScNativeInitTrack:', ' sta $7417', ' php', ' pha', ' txa', ' pha', ' tya', ' pha',
              ' lda $7417', ' cmp #5', ' bcs ScHostReturn',
              ' lda #0', ' sta $7420', ' ldx #22', 'ScClearZp:', ' sta $7400,x', ' dex', ' bpl ScClearZp',
              ' ldx #125', 'ScClearRam:', ' sta $7470,x', ' dex', ' bpl ScClearRam',
              ' lda #1', ' sta $741f', ' jmp ScBorrow',
              'ScNativePlay:', ' php', ' pha', ' txa', ' pha', ' tya', ' pha',
              ' lda $7420', ' bne ScHostReturn', ' lda #0', ' sta $741f',
              'ScBorrow:', ' lda $03', ' pha', ' lda $04', ' pha', ' ldx #22',
              'ScBorrowLoop:', ' lda $d0,x', ' pha', ' lda $7400,x', ' sta $d0,x', ' dex', ' bpl ScBorrowLoop',
              ' lda $741f', ' beq ScRunPlay', ' lda $7417', ' jsr ScP8003', ' jmp ScSave',
              'ScRunPlay:', ' jsr ScP8000',
              'ScSave:', ' ldx #0', 'ScRestoreLoop:', ' lda $d0,x', ' sta $7400,x', ' pla', ' sta $d0,x',
              ' inx', ' cpx #23', ' bne ScRestoreLoop', ' pla', ' sta $04', ' pla', ' sta $03',
              ' lda #$e6', ' sta $5115',
              'ScHostReturn:', ' pla', ' tay', ' pla', ' tax', ' pla', ' plp', ' rts',
              'ScUnreachable:', ' brk']
    data = raw[16 + 3 * 16384:16 + 4 * 16384]
    for at, count in direct_tables.items():
        lines += ['ScTable%04X:' % at, '.byte ' + ','.join('$%02x' % v for v in data[at - 0x8000:at - 0x8000 + count])]
    for name in ('Bank', 'Lo', 'Hi'):
        lines += ['ScBlock%s:' % name, '.byte ' + ','.join('0' for _ in range(72))]
    text = '\n'.join(lines) + '\n'
    assembled = assemble(text)
    size = len(assembled['images']['SC_CORE'])
    free = Pa.Native.subtract(pool(), [(Pa.off(CORE_BANK, START), Pa.off(CORE_BANK, START) + size)])
    indirect = set()
    for lo, hi in q['first_five']['indirect_read_ranges']:
        indirect.update(range(lo, hi))
    indirect.difference_update(range(0x87bb, 0x87cf))
    blocks = sorted({at & ~63 for at in indirect})
    assert all(0x8980 <= at < 0x9a80 for at in blocks)
    maps = [[0] * 72 for _ in range(3)]
    placements = []
    for block in blocks:
        used = [at for at in indirect if block <= at < block + 64]
        begin, end = min(used), max(used) + 1
        length = end - begin
        fits = [(hi - lo - length, i, lo) for i, (lo, hi) in enumerate(free) if hi - lo >= length]
        assert fits, ('No trimmed64B source-owned slot', hex(block), length, size)
        _, i, at = min(fits)
        lo, hi = free[i]
        assert (at - 16) // 8192 == (at + length - 1 - 16) // 8192
        bank = (at - 16) // 8192
        pc = 0xa000 + ((at - 16) & 8191)
        index = (block - 0x8900) // 64
        pointer = pc - (begin - block)
        maps[0][index], maps[1][index], maps[2][index] = bank | 0x80, pointer & 255, pointer >> 8
        placements.append(dict(source=[begin, end], virtual_block=block, bank=bank, PC=pc, offset=at,
                               data=bytes(data[begin - 0x8000:end - 0x8000])))
        free[i] = (at + length, hi)
    for name, values in zip(('Bank', 'Lo', 'Hi'), maps):
        text = text.replace('ScBlock%s:\n.byte %s' % (name, ','.join('0' for _ in range(72))),
                            'ScBlock%s:\n.byte %s' % (name, ','.join('$%02x' % value for value in values)))
    assembled = assemble(text)
    assert len(assembled['images']['SC_CORE']) == size
    assembled.update(score=placements, free=free, full_cfg=full, source_code=code,
                     bank=CORE_BANK, PC=START, borrowed_ZP=BORROW, paused=PAUSED,
                     source_RAM_bias=0x7100, private_ZP=0x7400,
                     existing_E_writer=0xf641, API_requests=(0, 1, 2, 3, 4))
    return assembled


class ComponentBus(list):
    def __init__(self, p):
        super().__init__([0] * 65536)
        self.banks = {}
        for row in p['score']:
            block = self.banks.setdefault(row['bank'], bytearray(8192))
            at = row['PC'] & 8191
            block[at:at + len(row['data'])] = row['data']
        blob = p['images']['SC_CORE']
        list.__setitem__(self, slice(START, START + len(blob)), blob)
        writer = Pa.program()['writer']['images']['OM23_WRITER']
        list.__setitem__(self, slice(0xf641, 0xf641 + len(writer)), writer)
        self.A = 0xe6
        self.apu = bytearray(24)
        self.events, self.intents, self.maps = [], [], []
        self.allowed_reads = set()
        for r in p['score']:
            self.allowed_reads.update((r['bank'], at) for at in range(r['PC'], r['PC'] + len(r['data'])))
        self.data_reads = set()

    def peek(self, at):
        if 0xa000 <= at < 0xc000:
            return self.banks[self.A & 127][at & 8191]
        return list.__getitem__(self, at)

    def __getitem__(self, at):
        if not isinstance(at, int):
            return list.__getitem__(self, at)
        if 0xa000 <= at < 0xc000:
            key = (self.A & 127, at)
            assert key in self.allowed_reads, ('Unmapped score read', key)
            self.data_reads.add(key)
        return self.peek(at)

    def __setitem__(self, at, value):
        assert isinstance(at, int)
        value &= 255
        if at == 0x5115:
            self.A = value
            self.maps.append(value)
        elif 0x4000 <= at <= 0x4017:
            self.events.append((at, value))
            self.apu[at - 0x4000] = value
        else:
            assert at < 0x8000 and at not in (0x5114, 0x5116, 0x5117), ('Outside component write', hex(at))
            list.__setitem__(self, at, value)


def call(cpu, p, entry, request=0, paused=False):
    m = cpu.memory
    cpu.pc, cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = p['symbols'][entry], request, 0x35, 0xa6, 0x20, 0xfd
    list.__setitem__(m, 0x1fe, 0xff)
    list.__setitem__(m, 0x1ff, 0x7e)
    before_zp = bytes(list.__getitem__(m, slice(0, 256)))
    m.events, m.intents, m.maps = [], [], []
    before = cpu.processorCycles
    minimum_sp = cpu.sp
    for _ in range(30000):
        pc = cpu.pc
        if pc == 0x7f00:
            break
        assert pc != p['symbols']['ScUnreachable'], ('Controlled-domain coverage fault', hex(pc))
        assert START <= pc < START + len(p['images']['SC_CORE']) or 0xf641 <= pc < 0xf6b5, hex(pc)
        if pc == 0xf641:
            m.intents.append((0x4000 + cpu.x, cpu.a))
        cpu.step()
        minimum_sp = min(minimum_sp, cpu.sp)
    else:
        raise AssertionError('Bounded component call')
    assert cpu.sp == 255 and (cpu.a, cpu.x, cpu.y, cpu.p) == (request, 0x35, 0xa6, 0x30)
    assert before_zp == bytes(list.__getitem__(m, slice(0, 256)))
    assert m.A == 0xe6
    return tuple(m.intents), cpu.processorCycles - before, minimum_sp


def normalized(m):
    result = bytearray(0x800)
    for at in BORROW:
        result[at] = m.peek(0x7400 + at - 0xd0)
    if result[0xdd] >= 0x71:
        result[0xdd] -= 0x71
    for at in range(0x370, 0x3ee):
        result[at] = m.peek(at + 0x7100)
    return bytes(result[:0x100]) + bytes(result[0x200:])


def qualify():
    q = authority()
    raw = original()
    p = program()
    profiles = []
    total = 0
    pause_calls = 0
    masked_calls = 0
    for request in range(5):
        source = N.Bus(raw)
        source_cpu = N.NesMPU(memory=source)
        target = ComponentBus(p)
        # Different borrowed values ensure the wrapper restores caller ownership.
        for at in range(256):
            list.__setitem__(target, at, (at * 73 + 19) & 255)
        target_cpu = N.NesMPU(memory=target)
        shared = dict(code={}, minimum_sp=255, calls=0)
        source_events, _ = N.invoke(source_cpu, 0x8003, request, shared)
        target_events, _, minimum = call(target_cpu, p, 'ScNativeInitTrack', request)
        assert target_events == source_events and tuple(target.events) == source_events
        assert normalized(target) == N.state(source)[:-24]
        row = q['tracks'][request]
        costs = []
        source_costs = []
        count = row['first'] + 2 * row['full_state_period']
        for frame in range(count):
            if frame % 257 == 113:
                frozen = normalized(target)
                list.__setitem__(target, PAUSED, 1)
                for _ in range(3):
                    events, _, depth = call(target_cpu, p, 'ScNativePlay', request)
                    assert not events and not target.events and normalized(target) == frozen
                    pause_calls += 1
                list.__setitem__(target, PAUSED, 0)
            mask = 8 if frame % 997 in range(100, 109) else 0
            list.__setitem__(target, Pa.program()['symbols']['GuestMixMask'], mask)
            source_events, source_cost = N.invoke(source_cpu, 0x8000, profile=shared)
            target_events, cost, depth = call(target_cpu, p, 'ScNativePlay', request)
            assert source_events == target_events, ('Ordered APU intents', request, frame)
            assert normalized(target) == N.state(source)[:-24], ('Complete engine RAM', request, frame)
            expected_hardware = tuple((at, value | mask if at == 0x4015 else value)
                                      for at, value in source_events if not (mask and 0x400c <= at <= 0x400f))
            assert tuple(target.events) == expected_hardware, ('Shared typed writer policy', request, frame)
            if mask:
                masked_calls += 1
            costs.append(cost)
            source_costs.append(source_cost)
            minimum = min(minimum, depth)
        total += count
        summary = dict(request=request, play_calls=count, complete_RAM_and_ordered_intents_exact=True,
                       original_mean_cycles=sum(source_costs) / count,
                       component_mean_cycles=sum(costs) / count, component_peak_cycles=max(costs),
                       minimum_sp=minimum, source_data_reads=len(source.rom_reads),
                       placed_data_reads=len(target.data_reads))
        profiles.append(summary)
        print('SCROOGE_COMPONENT_TRACK ' + json.dumps(summary, separators=(',', ':')), flush=True)
    exact_code = sum(r['bytes'] for r in p['full_cfg'].values())
    core_size = len(p['images']['SC_CORE'])
    score_size = sum(len(r['data']) for r in p['score'])
    result = dict(passed=True, mounted=False, source_only=True, ROM_files=0,
                  native_run=False, retained_requests=5, component_bytes=core_size,
                  score_block_bytes=score_size, source64B_blocks=len(p['score']),
                  total_bytes=core_size + score_size, conditional_budget=6920,
                  remaining_bytes=sum(hi - lo for lo, hi in p['free']),
                  core_bank=CORE_BANK, core_PC=[START, START + core_size],
                  score_placements=[{key: value for key, value in r.items() if key != 'data'} for r in p['score']],
                  complete_static_cfg_instructions=len(p['full_cfg']), complete_static_cfg_code_bytes=exact_code,
                  controlled_domain_instructions=len(p['source_code']),
                  reuse_existing_E43_writer=True, E_writer_PC=0xf641, additional_E_bytes=0,
                  source_ZP_bytes=len(BORROW), borrowed_ZP_ranges=N.ranges(set(BORROW) | {3, 4}),
                  private_RAM_reservation=[0x7400, 0x74ee], paused=PAUSED,
                  public_symbols={name: p['symbols'][name] for name in ('ScNativeInitTrack', 'ScNativePlay', 'ScUnreachable')},
                  calls=total, pause_noop_calls=pause_calls, masked_noise_calls=masked_calls,
                  profiles=profiles,
                  controlled_domain='InitTrack0..4 clears engine; Play and external Pause only. Original SFX/fade/speed commands are excluded.',
                  production_pending=['Reprove all old capture aliases and pool ownership on exact target',
                                      'A102 lifecycle/routing and dedicated C/E bridge',
                                      'Host SFX/pause restoration and IRQ qualification',
                                      'Native playback and lag'])
    q['component'] = result
    q['bindings'][str(Path(__file__).relative_to(ROOT))] = H(Path(__file__).read_bytes())
    OUT.write_text(json.dumps(q, indent=2) + '\n', encoding='utf-8')
    print('SCROOGE_COMPONENT_DONE ' + json.dumps(dict(bytes=result['total_bytes'], calls=total,
          remaining=result['remaining_bytes'], receipt_SHA256=H(OUT.read_bytes())), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    try:
        qualify()
    except Exception:
        traceback.print_exc()
        raise
