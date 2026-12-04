"""Physical, memory-only layout of internal FF helpers in proven gate spans.

No allocation is accepted by this fixture and no ROM file is emitted. The
symbolic lease property remains FFFF; real RAM/ingress/lifetime qualification
and a whole-game implementation are deliberately separate from this layout.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json

import study_shared_ff_internal_check_1203 as K
import study_shared_ff_gate_layout_1203 as L

H = lambda b: sha256(b).hexdigest()
ROOT = K.ROOT
SIZES = L.SIZES


def split_source(body, code, cuts, starts, prefix):
    rows, pending, cursor = [], [], 0
    for line in body.splitlines():
        text = line.split(';', 1)[0].strip()
        if not text:
            continue
        if text.endswith(':'):
            pending.append(text)
            continue
        op, mode = L.MPU.disassemble[code[cursor]]
        assert op == text.split()[0].upper(), (cursor, text, op)
        size = SIZES[mode]
        rows.append((cursor, pending + [text]))
        pending = []
        cursor += size
    assert not pending and cursor == len(code)
    assert set(cuts) <= {o for o, _ in rows} | {cursor}
    source, layout = [], {}
    for i, (lo, hi, start) in enumerate(zip(cuts, cuts[1:], starts)):
        name = prefix + str(i)
        layout[name] = start, 21
        source += ['.segment "' + name + '"', name + ':']
        for offset, lines in rows:
            if lo <= offset < hi:
                source += lines
        if i + 1 < len(starts):
            source.append('jmp ' + prefix + str(i + 1))
    return '\n'.join(source) + '\n', layout


def program(lease=K.LEASE):
    original = K.program(lease=lease)
    body = original['source'].split('.segment "CHECK"\n', 1)[1].split('.segment "REJECT"', 1)[0]
    text, layout = split_source(body, original['images']['CHECK'], (0, 16, 32, 49, 66, 80),
                               (0xacc5, 0xacdf, 0xacf9, 0xad13, 0xad2d), 'K')
    text = f'Lease=${lease:04x}\n' + text
    active = '''Active:
php
pha
lda $6002
cmp #22
bne NotActive
lda $0f
cmp #8
bne NotActive
lda $0777
and #1
bne NotActive
lda $074a
bne NotActive
lda $6007
bne NotActive
jmp Internal+2
NotActive:
jmp $b493
'''
    flat = K.Base.Frozen.assemble(f'.segment "FLAT"\n' + active.replace('Internal+2', '$acc7'), {'FLAT': (0x3000, 38)})
    part, more = split_source(active, flat['images']['FLAT'], (0, 18, 38), (0xae4b, 0xae65), 'A')
    text += part
    layout.update(more)
    typed = ((0xafa5, 0xb4b9), (0xafac, 0xb4d6), (0xafb3, 0xb52d),
             (0xb0a9, 0xb54a), (0xb0b0, 0xb5eb), (0xb0b7, 0xb625))
    for i, (start, old) in enumerate(typed):
        name = 'T' + str(i)
        layout[name] = start, 7
        text += f'.segment "{name}"\n{name}:\nphp\njsr Active\njmp ${old+4:04x}\n'
    layout['MOVE'] = 0xb111, 21
    text += '''.segment "MOVE"
Movement:
php
jsr Active
bcs MovementResult
pha
lda #0
sta $016c
lda #$b4
sta $016d
pla
MovementResult:
jmp $b49b
'''
    direct = ((0xac63, 0x03, 0xb0d8), (0xac7a, 0x66, 0xb056),
              (0xae7f, 0x1b, 0xb126), (0xae99, 0x06, 0xb31c))
    for i, (start, low, old) in enumerate(direct):
        name = 'D' + str(i)
        layout[name] = start, 15
        text += f'''.segment "{name}"
{name}:
php
jsr Internal
bcs {name}Success
pha
lda #${low:02x}
jmp DirectFailure
{name}Success:
jmp ${old+4:04x}
'''
    layout.update(FAIL=(0xb0c3, 12), UI=(0xb098, 12), REJ0=(0xb0cf, 8),
                  REJ1=(0xad3b, 7), INV0=(0xae8e, 6), INV1=(0xaea8, 4))
    text += '''.segment "FAIL"
DirectFailure:
sta $016c
lda #$b4
sta $016d
pla
plp
clc
rts
.segment "UI"
UiClear:
php
pha
lda #0
sta Lease
pla
plp
jmp $ae24
.segment "REJ0"
PublicReject:
lda #0
sta Lease
jmp RejectFinish
.segment "REJ1"
RejectFinish:
tsx
lda $0104,x
jmp $aa75
.segment "INV0"
Invalidate:
sta Lease
jmp HeaderStore
.segment "INV1"
HeaderStore:
sta $dfe0
rts
'''
    result = K.Base.Frozen.assemble(text, layout)
    occupied = {}
    for name, code in result['images'].items():
        start, capacity = layout[name]
        assert len(code) <= capacity
        for pc in range(start, start + len(code)):
            assert pc not in occupied, ('Code overlap', name, hex(pc))
            occupied[pc] = name
    return dict(result, layout=layout, occupied=occupied, source=text)


def construction(raw, lease=K.LEASE):
    image, cold, funding = L.construction(raw)
    result = bytearray(image)
    p = program(lease)
    for name, code in p['images'].items():
        start, _ = p['layout'][name]
        assert any(q['start'] <= start and start + len(code) <= q['end'] for q in funding['remaining_owned_chunks']), name
        result[L.off(start):L.off(start) + len(code)] = code
    at = L.off(0xaa71)
    assert raw[at:at + 4] == bytes.fromhex('babd0401')
    target = p['symbols']['PublicReject']
    result[at:at + 4] = bytes((0x4c, target & 255, target >> 8, 0xea))
    return bytes(result), p


class PhysicalMemory(K.Memory):
    def __init__(self, raw, image, trial):
        super().__init__(raw, trial)
        if trial:
            bytearray.__setitem__(self, slice(0xa000, 0xc000), image[L.off(0xa000):L.off(0xbfff) + 1])
        self.template = bytes(self)


def qualify(raw):
    image, p = construction(raw)
    cookie, _ = K.Base.native(raw)
    models = [PhysicalMemory(raw, image, trial) for trial in (False, True)]
    pairs, costs = 0, set()
    with K.Base.J.strict_context(), patch.object(K, 'ORIGIN', p['symbols']['Internal']):
        for lease in (0, 0xbf, 0xcf, 0x80):
            for status in range(256):
                pair, _ = K.compare(models, cookie, lease, status)
                costs.add((lease, *pair))
                pairs += 1
            for index in range(16):
                K.compare(models, cookie, lease, 0x49, corrupt=(index, 1), public=True)
                pairs += 1
    return dict(passed=True, fixture_only=True, runtime_qualified=False, RAM_allocations=0, ROM_files=0,
        input_SHA256=H(raw), memory_trial_SHA256=H(image), pairs=pairs, costs=sorted(costs),
        new_code_bytes=sum(p['used'].values()), available_bytes=321,
        occupied_bytes=len(p['occupied']), symbols=p['symbols'], source=p['source'],
        source_SHA256=H(Path(__file__).read_bytes()),
        components={name: dict(start=p['layout'][name][0], bytes=len(code), code=code.hex())
                    for name, code in p['images'].items()},
        open=['RAM allocation', 'Private routing and public/cold admission', 'Frame and header hooks',
              'ISR and retired stack', 'Whole-Main and Mesen measurements'])


if __name__ == '__main__':
    q = qualify(K.ROM.read_bytes())
    print(json.dumps({k: q[k] for k in ('passed', 'pairs', 'costs', 'new_code_bytes', 'available_bytes',
                     'source_SHA256', 'memory_trial_SHA256')}, separators=(',', ':')), flush=True)
