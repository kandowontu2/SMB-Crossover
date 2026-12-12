"""Strict source-owned six-pointer Ryu loan and flag/reader cycle reductions.

Builds on exact 9997 in memory. Existing private RAM holds eight non-pointer
source cells directly; six pointer cells still borrow native ZP. Every score,
sample, source tick, A102 fix, and E footer is retained. No output writer.
"""
from functools import lru_cache
import re
from unittest.mock import patch

import profile_ryu_music_cycles_1212 as Profile

I, C = Profile.I, Profile.C
ROOT, H, off, Joint, Ry, Base = C.ROOT, C.H, C.off, C.Joint, C.Ry, C.Base
PARENT = 'a5679b5b48adc0c550122fae9a4bc7c10521b04b5c3ddbbaab87b068b85e2fa3'
BASE_TRIAL = I.PIN
BORROWED = (0, 1, 4, 5, 6, 7)
DIRECT = tuple(i for i in range(14) if i not in BORROWED)


def nz_proof(p):
    code, tables = p['source_code'], p['tables']
    pred = {pc: set() for pc in code}
    for pc, row in code.items():
        op, mode, value = row['name'], row['mode'], row['value']
        nxt = pc + Ry.Base.B.SIZES[mode]
        if op == 'JMP':
            targets = tables[pc]['targets'] if mode == 'ind' else (value,)
        elif op in Ry.Base.B.BRANCH:
            targets = (nxt, value)
        elif op in ('RTS', 'RTI', 'BRK'):
            targets = ()
        else:
            targets = (nxt,)
        for target in targets:
            if target in pred:
                pred[target].add(pc)
    produces = {'LDA', 'ORA', 'AND', 'EOR', 'ADC', 'SBC', 'TXA', 'TYA', 'PLA', 'TAX', 'TAY'}
    preserves = {'STA', 'STX', 'STY', 'PHA', 'PHP', 'NOP', 'JMP', 'CLC', 'SEC', 'CLD', 'SED', 'CLI', 'SEI', 'CLV', *Ry.Base.B.BRANCH}

    def coherent(pc, seen):
        if pc in seen:
            return False
        row = code[pc]; op, mode = row['name'], row['mode']
        if op in produces or op in ('ASL', 'LSR', 'ROL', 'ROR') and mode == 'acc':
            return True
        if op not in preserves:
            return False
        return bool(pred[pc]) and all(coherent(parent, seen | {pc}) for parent in pred[pc])

    def before(pc):
        return bool(pred[pc]) and all(coherent(parent, {pc}) for parent in pred[pc])

    writers = [pc for pc, name, address, mode in p['APU_sites'] if name == 'STA' and address < 0x4010 and before(pc)]
    cache = [pc for pc, row in code.items() if row['name'] == 'STA' and row['mode'] == 'zpg' and row['value'] == 0xf1]
    return dict(APU_sites=writers, cache_source_sites=cache, cache_all_coherent=all(before(pc) for pc in cache),
                proof='Backward all-predecessor source CFG. Stop true only at an A-derived NZ producer; unknown calls and non-A NZ producers stop false. Typed indirect targets are complete source table entries. Loops without a proved producer stop false.')


def assemble(body, imports):
    for _ in range(128):
        try:
            return Ry.D.assemble(Joint.declarations(imports) + body,
                {'RY_CORE': (0xc000, 0xc13), 'RY_LOAN': (0xcc13, 0x2cf), 'RY_DISPATCH': (0xcee2, 128)})
        except AssertionError as error:
            detail = error.args[0] if len(error.args) == 1 else None
            if not isinstance(detail, tuple) or len(detail) != 2 or not isinstance(detail[0], dict) or detail[0].get('op') not in Ry.Base.B.BRANCH:
                raise
            item, delta = detail; line = item['line']
            prefix = Joint.declarations(imports)
            source = (prefix + body).splitlines(); label = 'RyCyclesLong' + str(line)
            source[line-1] = Ry.Base.B.INVERSE[item['op']].lower() + ' ' + label + '\n jmp ' + item['operand'] + '\n' + label + ':'
            combined = '\n'.join(source) + '\n'
            assert combined.startswith(prefix)
            body = combined[len(prefix):]
    raise AssertionError('Bounded cycles branch relaxation')


@lru_cache(None)
def component():
    old = C.fast(); proof = nz_proof(old)
    core = old['source'].split('.segment "RY_LOAN"')[0]
    assert not any(row['name'] in ('TSX', 'TXS') for row in old['source_code'].values()), 'Original source must not inspect relocated caller SP'
    translated = []
    for pc, row in old['source_code'].items():
        if row['mode'] != 'zpg' or row['value'] - 0xf0 not in DIRECT:
            continue
        i = row['value'] - 0xf0
        before = ' %s $%02x ; source%04X' % (row['name'].lower(), 0xde + i, pc)
        after = ' %s $%04x ; source%04X' % (row['name'].lower(), 0x7400 + i, pc)
        core = C.V1.one(core, before, after); translated.append(pc)
    for i in DIRECT:
        for before in (' lda $%04x\n sta $%02x\n' % (0x7400+i, 0xde+i),
                       ' lda $%02x\n sta $%04x\n' % (0xde+i, 0x7400+i)):
            assert core.count(before) == 2, (i, before, core.count(before))
            core = core.replace(before, '')
    old_zero = ' sec\n sbc #$12\n sta $03\n jmp RyReadNative'
    new_zero = ''' sec
 sbc #$f0
 cmp #2
 bcc RyCyclesReadLocal
 cmp #4
 bcc RyCyclesReadPrivate
 cmp #8
 bcc RyCyclesReadLocal
RyCyclesReadPrivate:
 sta $03
 lda #$74
 sta $04
 jmp RyReadNative
RyCyclesReadLocal:
 clc
 adc #$de
 sta $03
 jmp RyReadNative'''
    core = C.V1.one(core, old_zero, new_zero)
    for pc in proof['APU_sites']:
        pattern = r'(?ms)^RyApu%04X:\n.*?^ rts\n' % pc
        match = re.search(pattern, core); assert match
        block = match.group(); assert block.count(' php\n') == block.count(' plp\n') == 1
        core = core[:match.start()] + block.replace(' php\n', '').replace(' plp\n', '') + core[match.end():]
    if proof['cache_all_coherent']:
        assert core.count(' jsr RyCacheHigh') == len(proof['cache_source_sites']) + 2
        core = C.V1.one(core, 'RyCacheHigh:\n php\n pha\n', 'RyCacheHigh:\n pha\n')
        core = C.V1.one(core, 'RyCacheRom:\n sta $04\n pla\n plp\n rts', 'RyCacheRom:\n sta $04\n pla\n rts')
    for pc, row in old['source_code'].items():
        if row['mode'] == 'iny' and row['value'] == 0xf6:
            core = C.V1.one(core, ' jsr RyReadF6 ; source%04X' % pc, ' jsr RyCyclesReadF6 ; source%04X' % pc)
    loan = Ry.LOAN.split(' ldx #13')[0]
    for i in reversed(BORROWED):
        loan += ' lda $%02x\n pha\n' % (0xde+i)
    loan += ' jsr RyHostDispatch\nJRyCoreReturn:\n'
    for i in range(14):
        loan += ' lda $%04x\n' % (0x7400+i) if i in DIRECT else ' lda $%02x\n' % (0xde+i)
        loan += ' sta JZpImage+%d\n' % i
        if i in BORROWED:
            loan += ' pla\n sta $%02x\n' % (0xde+i)
    loan += ' sec\n pla\n ldx #14\n rts\n'
    # Keep the generic reader unchanged at its published symbol. Only genuine
    # source F6 reads use this closed null-or-85DF..87EE fast entry.
    loan += '''RyCyclesReadF6:
 lda $e5
 bmi RyCyclesF6Rom
 ora $e4
 bne RyCyclesF6Slow
 tya
 and #$f0
 eor #$f0
 beq RyCyclesF6Slow
 lda #0
 rts
RyCyclesF6Rom:
 lda ($e4),y
 rts
RyCyclesF6Slow:
 jmp RyReadSlowF6
'''
    tail = Joint.WRITERS.split('JDispatch:', 1)[1].split('JSmb3Start:', 1)[0]
    tail = '.segment "RY_DISPATCH"\nRyHostDispatch:' + tail.replace('JCallHi', 'RyCallHi').replace('JCallLo', 'RyCallLo')
    for label, operator in (('Lo', '<'), ('Hi', '>')):
        tail += 'RyCall%s:\n.byte 0,0,0,0,0,0,%s(RyNativeInit-1),%s(RyNativePlay-1)\n' % (label, operator, operator)
    imports = {name: old['host_fields'][name] for name in ('JMode', 'JParam', 'CurrentBankC', 'JZpImage',
        'GuestNativeApu', 'GuestNativeDirty', 'GuestNativeEnable', 'GuestCombinedEnable', 'GuestMixMask')}
    body = core + loan + tail; p = assemble(body, imports)
    for name, value in old.items():
        p.setdefault(name, value)
    s = p['symbols']
    p.update(source=body, cycles_NZ_proof=proof, source_direct_cells=[0x7400+i for i in DIRECT],
             borrowed_native_ZP=[0xde+i for i in BORROWED], direct_source_sites=translated,
             APIs=dict(Init=s['RyNativeInit'], Play=s['RyNativePlay'], LoanBridge=s['RyLoanBridge'],
                       CoreReturn=s['JRyCoreReturn'], Dispatch=s['RyHostDispatch']))
    assert p['images']['RY_CORE'].endswith(old['source_head'] + old['source_tail'])
    assert len(p['images']['RY_CORE']) <= 0xc13 and len(p['images']['RY_LOAN']) <= 0x2cf
    assert p['data_images'] == old['data_images'] and p['sample_image'] == old['sample_image']
    return p


@lru_cache(None)
def program():
    p = dict(C.program()); ry = component(); symbols = dict(p['symbols'])
    symbols.update({name: value for name, value in ry['symbols'].items() if name.startswith('Ry') or name == 'JRyCoreReturn'})
    p.update(ry=ry, symbols=symbols)
    return p


def parent():
    return I.Sky.parent()


def base_image(raw):
    assert H(raw) == PARENT
    class MemoryROM:
        def read_bytes(self):
            return raw
    with patch.object(Joint, 'ROM', MemoryROM()):
        _, base, _ = I.images()
    assert H(base) == BASE_TRIAL
    return base


def compose(raw):
    base = base_image(raw); image = bytearray(base); p = component()
    for name, pc in (('RY_CORE', 0xc000), ('RY_LOAN', 0xcc13), ('RY_DISPATCH', 0xcee2)):
        blob = p['images'][name]; at = off(55, pc); image[at:at+len(blob)] = blob
    for bank in range(128):
        if bank != 55:
            at = off(bank, 0x8000); assert image[at:at+8192] == base[at:at+8192]
    assert image[:16] == base[:16] and image[1048592:] == base[1048592:]
    return bytes(image)


def funding():
    with patch.object(C.V1, 'program', program):
        return C.V1.funding.__wrapped__()


def inverse(image):
    raw = parent(); candidate = compose(raw); assert bytes(image) == candidate
    return raw
