"""Configurable one-WRAM-bank original Shinobi music driver projection.

The returned image is memory only. ShMusic accepts A=1..10 to reset/start
one original cue and A=0 for one original update. AXYP, SP and every ZP byte
are preserved. APU stores are literal by default, or use a caller-supplied
STA callback receiving the original A and Y=register offset; that callback
must preserve A/X and SP. Its Y/flags may change.
"""
from pathlib import Path
from hashlib import sha256
import json
import sys
import shinobi_music_1214 as S
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU

sys.path.insert(0, str(S.ROOT / 'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble

LAYOUT = {'SHINOBI': (0xc000, 0x1e00)}
FIELDS = {'state': 0xde00, 'write_callback': 0}
SPANS = ((0xa114, 0xa134, 'ShNativeTargets'),
         (0xa2ca, 0xa55e, 'ShTables'), (0xacee, 0xba00, 'ShScores'))
BRANCH = ('BCC', 'BCS', 'BEQ', 'BNE', 'BMI', 'BPL', 'BVC', 'BVS')


def component(layout=None, fields=None):
    layout = dict(LAYOUT if layout is None else layout)
    fields = dict(FIELDS, **(fields or {}))
    prg = S.original()
    word = lambda a: int.from_bytes(prg[a-0x8000:a+2-0x8000], 'little')
    handlers = [word(0xa114 + i * 2) for i in range(16)]
    todo = [0x9eb2, 0x9eac, 0x9eaf, *handlers]
    code = {}
    while todo:
        pc = todo.pop()
        if pc in code:
            continue
        assert 0x9eac <= pc < 0xa2ca and not 0xa114 <= pc < 0xa134, ('Code domain', hex(pc))
        op, mode = MPU.disassemble[prg[pc-0x8000]]
        assert op not in ('???', 'BRK', 'RTI'), (hex(pc), op)
        size = S.SIZE[mode]
        v = prg[pc+1-0x8000] if size == 2 else word(pc+1) if size == 3 else None
        if mode == 'rel':
            v = pc+2+(v if v < 128 else v-256)
        code[pc] = dict(op=op, mode=mode, size=size, value=v)
        if mode == 'rel':
            # Native music volume/duty bytes are nonnegative. The original
            # uses this BPL as an unconditional return into the tick loop;
            # its fallthrough is the handler word table, not executable code.
            todo.extend((v,) if pc == 0xa112 else (v, pc+size))
        elif op in ('JSR', 'JMP'):
            if mode == 'ind':
                assert pc == 0xa01e and v == 0x7e3
            else:
                todo.append(v)
            if op == 'JSR':
                todo.append(pc+size)
        elif op != 'RTS':
            todo.append(pc+size)

    projection = {a: fields['state']+a-0xd3 for a in range(0xd3, 0xe2)}
    projection.update({a: fields['state']+0x20+a-0x753 for a in range(0x753, 0x7e5)})
    request = fields['state']+0xd0
    jump = request+1
    tmp = jump+2
    private = 0xd5

    def data(v):
        for lo, hi, label in SPANS:
            if lo <= v < hi:
                return f'{label}+{v-lo}'
        raise AssertionError(('Data domain', hex(v)))

    lines = ['.segment "SHINOBI"', 'ShMusic:', ' php', ' pha',
             f' sta ${request:04x}', ' txa', ' pha', ' tya', ' pha', ' cld',
             f' lda ${request:04x}', ' beq ShTick', ' cmp #11', ' bcs ShDone',
             ' jsr ShClear', ' jsr ShP9EB2', f' lda ${request:04x}',
             ' jsr ShP9EAC', ' jmp ShDone', 'ShTick:', ' jsr ShP9EAF',
             'ShDone:', ' pla', ' tay', ' pla', ' tax', ' pla', ' plp', ' rts',
             'ShClear:', ' lda #0', ' ldx #0', 'ShClearLoop:',
             f' sta ${fields["state"]:04x},x', ' inx', ' cpx #$d0',
             ' bne ShClearLoop', ' rts']
    indirect = set()
    writers = set()
    for pc, q in sorted(code.items()):
        op, mode, v = q['op'], q['mode'], q['value']
        lines.append(f'ShP{pc:04X}:')
        if pc == 0xa112:
            lines.append(f' jmp ShP{v:04X}')
            continue
        if op in BRANCH or op in ('JSR', 'JMP'):
            text = 'jmp ShDispatch' if mode == 'ind' else f'{op.lower()} ShP{v:04X}'
        elif mode in ('imp', 'acc'):
            text = op.lower()+(' a' if mode == 'acc' else '')
        elif mode == 'imm':
            text = f'{op.lower()} #${v:02x}'
        elif mode == 'iny':
            assert op == 'LDA' and v in (0xda, 0xde, 0xe0), ('Indirect', hex(pc), op, hex(v))
            indirect.add(v)
            text = f'jsr ShRead{v:02X}'
        elif v < 0x2000:
            assert v in projection, ('RAM', hex(pc), hex(v))
            suffix = ',x' if mode in ('zpx', 'abx') else ',y' if mode in ('zpy', 'aby') else ''
            text = f'{op.lower()} ${projection[v]:04x}{suffix}'
        elif 0x4000 <= v <= 0x4017:
            assert op == 'STA' and mode in ('abs', 'abx')
            if fields['write_callback']:
                writers.add((v, mode))
                text = f'jsr ShWrite{v:04X}{mode}'
            else:
                text = f'sta ${v:04x}'+(',x' if mode == 'abx' else '')
        else:
            assert mode in ('abs', 'abx', 'aby')
            suffix = ',x' if mode == 'abx' else ',y' if mode == 'aby' else ''
            text = f'{op.lower()} {data(v)}{suffix}'
        lines.append(' '+text)

    lines += ['ShDispatch:', ' php', ' pha', ' lda ShTargets,x',
              f' sta ${jump:04x}', ' lda ShTargets+1,x', f' sta ${jump+1:04x}',
              ' pla', ' plp', f' jmp (${jump:04x})', 'ShTargets:',
              '.word '+','.join(f'ShP{v:04X}' for v in handlers)]
    # Native pointers retain their original values in the complete state image.
    # Translate each source read into a self-modifying absolute LDA; no ZP is used.
    for ptr in sorted(indirect):
        lines += [f'ShRead{ptr:02X}:', ' php', ' tya', ' clc',
                  f' adc ${projection[ptr]:04x}', f' sta ${tmp:04x}',
                  f' lda ${projection[ptr+1]:04x}', ' adc #0',
                  ' cmp #0', f' beq ShReadLow{ptr:02X}',
                  ' cmp #7', f' beq ShReadHigh{ptr:02X}',
                  ' cmp #$ac', f' bcs ShReadScore{ptr:02X}',
                  f' sta ShRead{ptr:02X}Op+2', f' lda ${tmp:04x}', ' clc',
                  ' adc #<(ShTables-$a2ca)', f' sta ShRead{ptr:02X}Op+1',
                  f' lda ShRead{ptr:02X}Op+2', ' adc #>(ShTables-$a2ca)',
                  f' jmp ShReadReady{ptr:02X}', f'ShReadScore{ptr:02X}:',
                  f' sta ShRead{ptr:02X}Op+2', f' lda ${tmp:04x}', ' clc',
                  ' adc #<(ShScores-$acee)', f' sta ShRead{ptr:02X}Op+1',
                  f' lda ShRead{ptr:02X}Op+2', ' adc #>(ShScores-$acee)',
                  f' jmp ShReadReady{ptr:02X}', f'ShReadLow{ptr:02X}:',
                  f' sta ShRead{ptr:02X}Op+2', f' lda ${tmp:04x}', ' clc',
                  f' adc #<(${fields["state"]:04x}-$d3)', f' sta ShRead{ptr:02X}Op+1',
                  f' lda ShRead{ptr:02X}Op+2', f' adc #>(${fields["state"]:04x}-$d3)',
                  f' jmp ShReadReady{ptr:02X}', f'ShReadHigh{ptr:02X}:',
                  f' sta ShRead{ptr:02X}Op+2', f' lda ${tmp:04x}', ' clc',
                  f' adc #<(${fields["state"]+0x20:04x}-$753)', f' sta ShRead{ptr:02X}Op+1',
                  f' lda ShRead{ptr:02X}Op+2', f' adc #>(${fields["state"]+0x20:04x}-$753)',
                  f'ShReadReady{ptr:02X}:', f' sta ShRead{ptr:02X}Op+2',
                  ' plp', f'ShRead{ptr:02X}Op:', ' lda $ffff', ' rts']
    for reg, mode in sorted(writers):
        lines += [f'ShWrite{reg:04X}{mode}:', ' php', f' sty ${tmp+1:04x}']
        if mode == 'abx':
            lines += [' pha', ' txa', ' clc', f' adc #{reg-0x4000}', ' tay', ' pla']
        else:
            lines += [f' ldy #{reg-0x4000}']
        lines += [f' jsr ${fields["write_callback"]:04x}',
                  f' ldy ${tmp+1:04x}', ' plp', ' rts']
    for lo, hi, label in SPANS:
        lines += [label+':', '.byte '+','.join(map(str, prg[lo-0x8000:hi-0x8000]))]
    text = '\n'.join(lines)+'\n'
    inverse = dict(BCC='BCS', BCS='BCC', BEQ='BNE', BNE='BEQ', BMI='BPL', BPL='BMI', BVC='BVS', BVS='BVC')
    for i in range(128):
        try:
            result = assemble(text, layout)
            break
        except AssertionError as error:
            info = error.args[0]
            if not (isinstance(info, tuple) and isinstance(info[0], dict) and info[0].get('op') in BRANCH):
                raise
            q = info[0]
            source = text.splitlines()
            source[q['line']-1] = f' {inverse[q["op"]].lower()} ShSkip{i}\n jmp {q["operand"]}\nShSkip{i}:'
            text = '\n'.join(source)+'\n'
    else:
        raise AssertionError('Long branch convergence')
    image = result['images']['SHINOBI']
    start = layout['SHINOBI'][0]
    assert not set(range(start, start+len(image))).intersection(range(fields['state'], fields['state']+private))
    return dict(result, layout=layout, fields=fields, projection=projection,
                private_bytes=private, source_code=code, spans=SPANS,
                entry=result['symbols']['ShMusic'])


class PortBus(list):
    def __init__(self, port):
        super().__init__([0]*65536)
        self.port = port
        self.events = []
        self.writes = set()
        for name, image in port['images'].items():
            start = port['layout'][name][0]
            list.__setitem__(self, slice(start, start+len(image)), image)

    def __setitem__(self, address, value):
        p = self.port
        f = p['fields']
        start = p['layout']['SHINOBI'][0]
        assert (0x100 <= address < 0x200 or 0x4000 <= address <= 0x4017 or
                f['state'] <= address < f['state']+p['private_bytes'] or
                start <= address < start+len(p['images']['SHINOBI'])), ('Store domain', hex(address))
        self.writes.add(address)
        if 0x4000 <= address <= 0x4017:
            self.events.append((address, value))
        list.__setitem__(self, address, value)


def invoke(cpu, cue=0, salt=0):
    memory = cpu.memory
    port = memory.port
    cpu.a, cpu.x, cpu.y = cue, salt*17 & 255, salt*31 & 255
    cpu.p = (0x20, 0x21, 0x24, 0x28, 0x60, 0xa0, 0xe7, 0xef)[salt & 7]
    saved = cpu.a, cpu.x, cpu.y, cpu.p
    cpu.pc = port['entry']
    cpu.sp = 0xfd
    cpu.stPushWord(0x7eff)
    zero = bytes(memory[:256])
    memory.events.clear()
    start = cpu.processorCycles
    for _ in range(30000):
        if cpu.pc == 0x7f00:
            break
        if port['fields']['write_callback'] and cpu.pc == port['fields']['write_callback']:
            assert cpu.y <= 0x17
            memory.events.append((0x4000+cpu.y, cpu.a))
            cpu.pc = cpu.stPopWord()+1
            continue
        assert any(port['layout'][name][0] <= cpu.pc < port['layout'][name][0]+len(image)
                   for name, image in port['images'].items()), ('Port PC', hex(cpu.pc))
        assert memory[cpu.pc] != 0, ('BRK', hex(cpu.pc))
        cpu.step()
    else:
        raise AssertionError(('Port call bound', hex(cpu.pc)))
    assert cpu.sp == 0xfd and (cpu.a, cpu.x, cpu.y) == saved[:3] and (cpu.p^saved[3]) & 0xcf == 0
    assert bytes(memory[:256]) == zero
    return cpu.processorCycles-start


def qualify(port):
    rows = []
    total = 0
    for cue in range(1, 11):
        source = S.Bus()
        native = NesMPU(memory=source)
        memory = PortBus(port)
        target = NesMPU(memory=memory)
        for address in range(256):
            list.__setitem__(memory, address, (address*73+cue) & 255)
        for address in range(port['fields']['state'], port['fields']['state']+port['private_bytes']):
            list.__setitem__(memory, address, (address*97+cue) & 255)
        S.call(native, 0x9eb2)
        initial = list(source.events)
        S.call(native, 0x9eac, cue)
        invoke(target, cue, cue)
        assert memory.events == initial, ('Constructor APU', cue)
        for a, b in port['projection'].items():
            assert source[a] == memory[b], ('Constructor state', cue, hex(a))
        census = S.probe(cue)[0]
        frames = census['frames']+32
        peak = 0
        digest = sha256()
        stores = 0
        for frame in range(frames):
            S.call(native, 0x9eaf)
            peak = max(peak, invoke(target, 0, frame))
            assert source.events == memory.events, ('Ordered APU', cue, frame, source.events, memory.events)
            for a, b in port['projection'].items():
                assert source[a] == memory[b], ('State', cue, frame, hex(a), source[a], memory[b])
            for a, v in memory.events:
                digest.update(bytes((a & 255, v)))
            digest.update(b'\xff')
            stores += len(memory.events)
            total += 1
        rows.append(dict(cue=cue, paired_frames=frames, peak_port_cycles=peak,
                         ordered_APU_writes=stores, ordered_APU_SHA256=digest.hexdigest(),
                         source_status=census['status'], source_repeat=census['repeat']))
        print(json.dumps(rows[-1]), flush=True)
    return dict(passed=True, paired_frames=total, tracks=rows,
                complete_projected_source_state_exact=True, all_ordered_APU_stores_exact=True,
                caller_AXYP_SP_and_entire_zero_page_preserved=True,
                scope='Initialized music-only source/relocated CPU comparison; ten cues, two ended cues and finite loops where found. No host/mapping/IRQ/native integration claim.')


def main():
    port = component()
    print('Component bytes', len(port['images']['SHINOBI']), 'entry', hex(port['entry']), flush=True)
    direct = qualify(port)
    callback_port = component(fields={'write_callback': 0x7e00})
    callback = qualify(callback_port)
    result = dict(source_ROM_SHA256=S.SOURCE_SHA,
                  source_recipe_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
                  layout={name: dict(start=port['layout'][name][0], bytes=len(image), SHA256=sha256(image).hexdigest())
                          for name, image in port['images'].items()},
                  entry=port['entry'], private_state=[port['fields']['state'], port['fields']['state']+port['private_bytes']],
                  API='A=1..10 reset/start original cue; A=0 one update. AXYP/SP/ZP preserved. Literal APU stores by default; configurable STA callback.',
                  qualification=direct,
                  callback_qualification=dict(passed=callback['passed'], paired_frames=callback['paired_frames'],
                      image_bytes=len(callback_port['images']['SHINOBI']),
                      image_SHA256=sha256(callback_port['images']['SHINOBI']).hexdigest(),
                      ABI='A=value, Y=register offset; callback preserves A/X/SP; flags/Y may change.'),
                  native_integration_qualified=False)
    S.OUT.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
