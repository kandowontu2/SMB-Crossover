"""Cue-scoped original PAL Mr. Gimmick WRAM music port, memory only.

External DMC mapping is required. The exact source APU intents and source
sample-bank requests are exported without claiming physical sample playback.
GmMusic A=1 restarts the component's fixed cue; A=0 advances one source tick.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import json
import sys
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import gimmick_music_1214 as S

sys.path.insert(0, str(S.ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble

LAYOUT = {'GIMMICK': (0xc000, 0x1c00)}
FIELDS = {'state': 0xdc00, 'write_callback': 0, 'bank_callback': 0}
BRANCH = ('BCC', 'BCS', 'BEQ', 'BNE', 'BMI', 'BPL', 'BVC', 'BVS')


@lru_cache(None)
def profile(cue):
    row, memory, codebytes = S.probe(cue)
    assert row['status'] in ('repeated driver state', 'ended'), 'Need a complete initialized source cue'
    return row, memory


def component(cue=0, layout=None, fields=None):
    assert cue in S.CUES
    row, native = profile(cue)
    layout = dict(LAYOUT if layout is None else layout)
    fields = dict(FIELDS, **(fields or {}))
    state = fields['state']
    projection = {a: state+a-0x600 for a in range(0x600, 0x800)}
    projection.update({a: state+0x200+a-0x70 for a in range(0x70, 0x85)})
    request, virtlo, virthi, tmpx = (state+0x220+i for i in range(4))
    jump, mapper, scorebank, dmcbank, ay, ayvalue, tmpy = (state+0x224+i for i in (0, 2, 3, 4, 5, 6, 7))
    tmpvalue = state+0x22c
    private = 0x22d
    prg = S.original()
    code = {}
    for pc in native.heads:
        op, mode = MPU.disassemble[native[pc]]
        size = S.SIZE[mode]
        value = native[pc+1] if size == 2 else native[pc+1] | native[pc+2] << 8 if size == 3 else None
        if mode == 'rel':
            value = pc+2+(value if value < 128 else value-256)
        code[pc] = dict(op=op, mode=mode, value=value, size=size)
    # Retain exactly the necessary fragment of each virtual source page. The
    # page-delta lookup is constant-time, including original indexed tables.
    pages = {}
    for physical in native.data_reads:
        bank, offset = divmod(physical, 8192)
        assert bank in (7, row['score_bank']), ('Source data bank', cue, bank)
        virtual = (0x8000 if bank == 7 else 0xa000)+offset
        pages.setdefault(virtual >> 8, []).append((virtual, physical))
    regions = []
    for page, values in sorted(pages.items()):
        low = min(v for v, _ in values)
        high = max(v for v, _ in values)+1
        regions.append((low, high))
    direct_addresses = {}
    for pc, q in code.items():
        if q['op'] == 'LDA' and q['mode'] in ('abs', 'abx', 'aby') and q['value'] >= 0x8000:
            physical = native.data_by_pc[pc]
            virtual = [(0x8000 if a//8192 == 7 else 0xa000)+(a & 8191) for a in physical]
            low, high = min(virtual), max(virtual)+1
            direct_addresses[pc] = (low, high)
            regions.append((low, high))
    merged = []
    for low, high in sorted(regions):
        if merged and low <= merged[-1][1]:
            merged[-1][1] = max(high, merged[-1][1])
        else:
            merged.append([low, high])
    spans = []
    for index, (low, high) in enumerate(merged):
        bank = 7 if low < 0xa000 else row['score_bank']
        source = bank*8192+(low & 8191)
        spans.append((low, high, f'GmData{index}', prg[source:source+high-low]))
    delta = {page: f'{label}-${lo:04x}' for lo, hi, label, blob in spans
             for page in range(lo >> 8, ((hi-1) >> 8)+1)}
    lines = ['.segment "GIMMICK"', 'GmMusic:', ' php', ' pha',
             f' sta ${request:04x}', ' txa', ' pha', ' tya', ' pha', ' cld',
             f' lda ${request:04x}', ' beq GmTick', ' lda #0', ' ldx #20',
             'GmClearZp:', f' sta ${state+0x200:04x},x', ' dex', ' bpl GmClearZp',
             f' sta ${dmcbank:04x}',
             ' jsr GmP8000', f' lda #{cue}', ' jsr GmP8006', ' jmp GmDone',
             'GmTick:', ' jsr GmP8009', 'GmDone:', ' pla', ' tay', ' pla',
             ' tax', ' pla', ' plp', ' rts']
    reads = set()
    indirect = set()
    writers = set()
    def label(address):
        return f'GmP{address:04X}' if address in code else 'GmUnhandled'
    for pc, q in sorted(code.items()):
        op, mode, value, size = (q[k] for k in ('op', 'mode', 'value', 'size'))
        lines.append(f'GmP{pc:04X}:')
        if op in BRANCH or op in ('JSR', 'JMP'):
            if mode == 'ind':
                assert value == 0x75
                text = 'jmp GmDispatch'
            else:
                text = f'{op.lower()} {label(value)}'
        elif mode in ('imp', 'acc'):
            text = op.lower()+(' a' if mode == 'acc' else '')
        elif mode == 'imm':
            text = f'{op.lower()} #${value:02x}'
        elif mode == 'iny':
            assert op == 'LDA' and value in (0x73, 0x75)
            indirect.add(value)
            text = f'jsr GmRead{value:02X}'
        elif value < 0x2000:
            assert value in projection, ('RAM domain', hex(pc), hex(value))
            suffix = ',x' if mode in ('zpx', 'abx') else ',y' if mode in ('zpy', 'aby') else ''
            text = f'{op.lower()} ${projection[value]:04x}{suffix}'
        elif 0x4000 <= value <= 0x4017:
            assert op in ('STA', 'STX', 'STY')
            if fields['write_callback']:
                assert mode in ('abs', 'abx', 'aby')
                writers.add((op, value, mode))
                text = f'jsr GmWrite{op}{value:04X}{mode}'
            else:
                suffix = ',y' if mode == 'aby' else ',x' if mode == 'abx' else ''
                text = f'{op.lower()} ${value:04x}{suffix}'
        elif value in (0x8000, 0xa000, 0xc000, 0xe000) and op in ('STA', 'STX', 'STY'):
            assert mode == 'abs'
            if value == 0xa000:
                assert op == 'STA'
                text = 'jsr GmBank'
            else:
                text = f'{op.lower()} ${dict([(0x8000, mapper), (0xc000, ay), (0xe000, ayvalue)])[value]:04x}'
        else:
            assert op == 'LDA' and mode in ('abs', 'abx', 'aby'), ('ROM read', hex(pc), op, mode)
            low, high = direct_addresses[pc]
            lo, hi, name, blob = next(s for s in spans if s[0] <= low < high <= s[1])
            suffix = ',x' if mode == 'abx' else ',y' if mode == 'aby' else ''
            text = f'lda {name}+({value}-{lo}){suffix}'
        lines.append(' '+text)
        if op not in ('RTS', 'JMP') and pc+size not in code:
            lines.append(' jmp GmUnhandled')

    lines += ['GmBank:', ' php', f' sty ${tmpy:04x}', f' ldy ${mapper:04x}',
              ' cpy #11', ' bne GmScoreBank', f' sta ${dmcbank:04x}',
              ' jmp GmBankCall', 'GmScoreBank:', f' sta ${scorebank:04x}', 'GmBankCall:']
    if fields['bank_callback']:
        lines += [f' jsr ${fields["bank_callback"]:04x}']
    lines += [f' ldy ${tmpy:04x}', ' plp', ' rts']
    for base, mode in sorted(reads):
        lines += [f'GmRead{base:04X}{mode}:', ' php']
        if mode in ('abx', 'aby'):
            lines += [' txa' if mode == 'abx' else ' tya', ' clc', f' adc #${base & 255:02x}',
                      f' sta ${virtlo:04x}', f' lda #${base >> 8:02x}', ' adc #0']
        else:
            lines += [f' lda #${base & 255:02x}', f' sta ${virtlo:04x}', f' lda #${base >> 8:02x}']
        lines += [f' sta ${virthi:04x}', ' jmp GmReadMap']
    for ptr in sorted(indirect):
        lines += [f'GmRead{ptr:02X}:', ' php', ' tya', ' clc',
                  f' adc ${projection[ptr]:04x}', f' sta ${virtlo:04x}',
                  f' lda ${projection[ptr+1]:04x}', ' adc #0', f' sta ${virthi:04x}', ' jmp GmReadMap']
    lines += ['GmReadMap:', f' stx ${tmpx:04x}', f' lda ${virthi:04x}', ' sec', ' sbc #$80', ' tax',
              f' lda ${virtlo:04x}', ' clc', ' adc GmDeltaLo,x', ' sta GmReadOp+1',
              f' lda ${virthi:04x}', ' adc GmDeltaHi,x', ' sta GmReadOp+2', f' ldx ${tmpx:04x}',
              ' plp', 'GmReadOp:', ' lda $ffff', ' rts',
              'GmDeltaLo:', '.byte '+','.join(f'<({delta[i]})' if i in delta else '0' for i in range(0x80, 0xc0)),
              'GmDeltaHi:', '.byte '+','.join(f'>({delta[i]})' if i in delta else '0' for i in range(0x80, 0xc0))]

    targets = sorted(native.dispatches)
    buckets = [255]*64
    following = [255]*len(targets)
    for index, target in enumerate(targets):
        bucket = target & 63
        following[index] = buckets[bucket]
        buckets[bucket] = index
    lines += ['GmDispatch:', ' php', ' pha', ' txa', ' pha', ' tya', ' pha',
              f' lda ${projection[0x75]:04x}', ' and #63', ' tay', ' lda GmBuckets,y', ' tay',
              'GmFindTarget:', f' lda ${projection[0x75]:04x}', ' cmp GmOldLo,y', ' bne GmNextTarget',
              f' lda ${projection[0x76]:04x}', ' cmp GmOldHi,y', ' beq GmFoundTarget',
              'GmNextTarget:', ' lda GmFollowing,y', ' tay', ' bpl GmFindTarget', ' brk',
              'GmFoundTarget:', ' lda GmNewLo,y', f' sta ${jump:04x}', ' lda GmNewHi,y',
              f' sta ${jump+1:04x}', ' pla', ' tay', ' pla', ' tax', ' pla', ' plp', f' jmp (${jump:04x})']
    for name, values in [('GmOldLo', [str(v & 255) for v in targets]), ('GmOldHi', [str(v >> 8) for v in targets]),
                         ('GmNewLo', ['<'+label(v) for v in targets]), ('GmNewHi', ['>'+label(v) for v in targets])]:
        lines += [name+':', '.byte '+','.join(values)]
    lines += ['GmBuckets:', '.byte '+','.join(map(str, buckets)),
              'GmFollowing:', '.byte '+','.join(map(str, following))]
    for op, reg, mode in sorted(writers):
        lines += [f'GmWrite{op}{reg:04X}{mode}:', ' php', ' pha', f' sty ${tmpy:04x}']
        if op == 'STX':
            lines += [' txa']
        elif op == 'STY':
            lines += [' tya']
        lines += [f' sta ${tmpvalue:04x}']
        if mode in ('aby', 'abx'):
            lines += [' tya' if mode == 'aby' else ' txa', ' clc', f' adc #{reg-0x4000}', ' tay']
        else:
            lines += [f' ldy #{reg-0x4000}']
        lines += [f' lda ${tmpvalue:04x}', f' jsr ${fields["write_callback"]:04x}',
                  f' ldy ${tmpy:04x}', ' pla', ' plp', ' rts']
    lines += ['GmUnhandled:', ' brk']
    for lo, hi, name, blob in spans:
        lines += [name+':', '.byte '+','.join(map(str, blob))]
    text = '\n'.join(lines)+'\n'
    inverse = dict(BCC='BCS', BCS='BCC', BEQ='BNE', BNE='BEQ', BMI='BPL', BPL='BMI', BVC='BVS', BVS='BVC')
    for n in range(128):
        try:
            out = assemble(text, layout)
            break
        except AssertionError as error:
            info = error.args[0]
            if not (isinstance(info, tuple) and isinstance(info[0], dict) and info[0].get('op') in BRANCH):
                raise
            instruction = info[0]
            source = text.splitlines()
            source[instruction['line']-1] = f' {inverse[instruction["op"]].lower()} GmSkip{n}\n jmp {instruction["operand"]}\nGmSkip{n}:'
            text = '\n'.join(source)+'\n'
    else:
        raise AssertionError('Long branch convergence')
    image = out['images']['GIMMICK']
    start = layout['GIMMICK'][0]
    assert not set(range(start, start+len(image))).intersection(range(state, state+private))
    return dict(out, layout=layout, fields=fields, projection=projection, private_bytes=private,
                cue=cue, source_profile=row, spans=[(lo, hi, name) for lo, hi, name, _ in spans],
                entry=out['symbols']['GmMusic'], scorebank=scorebank, dmcbank=dmcbank,
                ay=ay, ayvalue=ayvalue)


class PortBus(list):
    def __init__(self, port):
        super().__init__([0]*65536)
        self.port = port
        self.events = []
        self.expansion = []
        self.banks = []
        for name, image in port['images'].items():
            start = port['layout'][name][0]
            list.__setitem__(self, slice(start, start+len(image)), image)

    def __setitem__(self, address, value):
        p = self.port
        state = p['fields']['state']
        assert (0x100 <= address < 0x200 or 0x4000 <= address <= 0x4017 or
                state <= address < state+p['private_bytes'] or
                any(p['layout'][name][0] <= address < p['layout'][name][0]+len(image)
                    for name, image in p['images'].items())), ('Port store', hex(address))
        if 0x4000 <= address <= 0x4017:
            self.events.append((address, value))
        if address == p['ayvalue']:
            self.expansion.append((self[p['ay']], value))
        list.__setitem__(self, address, value)


def invoke(cpu, start=False, salt=0):
    memory = cpu.memory
    p = memory.port
    cpu.a, cpu.x, cpu.y = int(start), salt*17 & 255, salt*31 & 255
    cpu.p = (0x20, 0x21, 0x24, 0x28, 0x60, 0xa0, 0xe7, 0xef)[salt & 7]
    saved = cpu.a, cpu.x, cpu.y, cpu.p
    cpu.pc = p['entry']
    cpu.sp = 0xfd
    cpu.stPushWord(0x7eff)
    zero = bytes(memory[:256])
    memory.events.clear()
    memory.expansion.clear()
    memory.banks.clear()
    cycles = cpu.processorCycles
    for _ in range(50000):
        if cpu.pc == 0x7f00:
            break
        if p['fields']['write_callback'] and cpu.pc == p['fields']['write_callback']:
            assert 0 <= cpu.y < 0x18
            memory.events.append((0x4000+cpu.y, cpu.a))
            cpu.pc = cpu.stPopWord()+1
            continue
        if p['fields']['bank_callback'] and cpu.pc == p['fields']['bank_callback']:
            memory.banks.append((cpu.y, cpu.a))
            cpu.pc = cpu.stPopWord()+1
            continue
        assert any(p['layout'][name][0] <= cpu.pc < p['layout'][name][0]+len(image)
                   for name, image in p['images'].items()), ('Port PC', hex(cpu.pc))
        assert memory[cpu.pc] != 0, ('Unhandled source path', p['cue'], hex(cpu.pc))
        cpu.step()
    else:
        raise AssertionError('Call bound')
    assert cpu.sp == 0xfd and (cpu.a, cpu.x, cpu.y) == saved[:3] and (cpu.p^saved[3]) & 0xcf == 0
    assert bytes(memory[:256]) == zero
    return cpu.processorCycles-cycles


def qualify(port):
    source = S.Bus()
    native = NesMPU(memory=source)
    memory = PortBus(port)
    target = NesMPU(memory=memory)
    for a in range(256):
        list.__setitem__(memory, a, (a*73+port['cue']) & 255)
    state = port['fields']['state']
    for a in range(state, state+port['private_bytes']):
        list.__setitem__(memory, a, (a*97+port['cue']) & 255)
    S.call(native, 0x8000)
    initial_apu, initial_ay, initial_banks = list(source.events), list(source.expansion), list(source.bank_events)
    S.call(native, 0x8006, port['cue'])
    invoke(target, True, port['cue'])
    assert memory.events == initial_apu+source.events, ('Constructor APU', port['cue'])
    assert memory.expansion == initial_ay+source.expansion, ('Constructor AY', port['cue'])
    if port['fields']['bank_callback']:
        assert memory.banks == initial_banks+source.bank_events, ('Constructor banks', port['cue'])
    def compare(frame):
        for a, b in port['projection'].items():
            assert source[a] == memory[b], ('Source state', port['cue'], frame, hex(a), source[a], memory[b])
    compare(-1)
    frames = port['source_profile']['ticks']+32
    peak = 0
    digest = sha256()
    stores = 0
    for frame in range(frames):
        S.call(native, 0x8009)
        peak = max(peak, invoke(target, False, frame))
        assert memory.events == source.events, ('Ordered APU', port['cue'], frame, source.events, memory.events)
        assert memory.expansion == source.expansion, ('Ordered AY', port['cue'], frame)
        if port['fields']['bank_callback']:
            assert memory.banks == source.bank_events, ('Ordered banks', port['cue'], frame, source.bank_events, memory.banks)
        assert memory[port['dmcbank']] == source.banks[11], ('DMC bank', frame)
        assert memory[port['scorebank']] == source.banks[10], ('Score bank', frame)
        compare(frame)
        for a, v in memory.events:
            digest.update(bytes((a & 255, v)))
        digest.update(b'\xff')
        stores += len(memory.events)
    return dict(cue=port['cue'], passed=True, paired_ticks=frames,
                peak_port_cycles=peak, ordered_APU_writes=stores,
                ordered_APU_SHA256=digest.hexdigest(),
                source_state_and_ordered_APU_AY_exact=True, source_bank_requests_exact=True,
                caller_AXYP_SP_and_all_ZP_exact=True)


def main():
    rows = []
    for cue in S.CUES:
        p = component(cue, fields={'write_callback': 0x7e00, 'bank_callback': 0x7e03})
        image = p['images']['GIMMICK']
        print('Assembled', cue, len(image), flush=True)
        q = qualify(p)
        q.update(image_bytes=len(image), image_SHA256=sha256(image).hexdigest(),
                 source_repeat=p['source_profile']['repeat'])
        rows.append(q)
        print(json.dumps(q), flush=True)
    result = dict(passed=True, source_ROM_SHA256=S.SHA,
                  source_recipe_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
                  census_recipe_SHA256=sha256(Path(S.__file__).read_bytes()).hexdigest(),
                  API='component(cue, layout=None, fields=None). GmMusic A=1 restarts fixed cue, A=0 one original tick. AXYP/SP/ZP preserved.',
                  callback_ABI='write_callback: A=value Y=APU register offset; bank_callback: A=source bank Y=FME7 command10(score)/11(DMC). Callbacks preserve A/X/SP; flags/Y may change.',
                  default_image_CPU_start=LAYOUT['GIMMICK'][0], private_CPU_half_open=[FIELDS['state'], FIELDS['state']+0x22d],
                  callback_fixture_addresses=[0x7e00, 0x7e03], components=rows,
                  timing='PAL source has five ticks per four physical frames. This component exposes source ticks; caller must adapt cadence, APU timer pitch and DMC pitch for NTSC.',
                  DMC='External mapping required; exact original source requests exported. No sample ROM bank allocated or written. Replacing sample attacks with the CF kit is an explicit arrangement, not original-DMC fidelity.',
                  scope='Cue-specific finite source-cycle CPU closures. All executed initialized music paths are compiled; unobserved paths trap. Ordered source APU/AY requests and full source state compared, not physical DMC DMA or mixed playback.',
                  native_integration_qualified=False, installed=False)
    S.OUT.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
