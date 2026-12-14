"""Current CF busy-NMI workspace/PPU audit; no emulator or ROM output.

The codec caller admits only Selected31, forced blank, negative NmiDisable,
SEI and the initialized current eight-bank music cache. Source graphs close
the native SFX/mixer and imported CF driver workspace; real NMI cases check
the surrounding dispatcher and mapper/PPU restoration at each C destination.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import argparse
import ast
import json

import study_cf_main_hot_lag_1214 as Profile
import check_shared_wwf_audio_native_writers_1203 as Native
import component_split_music_1214 as Split
import component_cf_music_1214 as Music

T, N = Profile.Main.T, Profile.Main.T.N
H = lambda data: sha256(data).hexdigest()
SIZES = dict(imp=1, acc=1, imm=2, zpg=2, zpx=2, zpy=2, inx=2, iny=2,
             rel=2, abs=3, abx=3, aby=3, ind=3)
MEMORY = {'LDA', 'LDX', 'LDY', 'STA', 'STX', 'STY', 'CMP', 'CPX', 'CPY',
          'AND', 'ORA', 'EOR', 'ADC', 'SBC', 'BIT', 'INC', 'DEC', 'ASL', 'LSR', 'ROL', 'ROR'}


def overlaps_zp(mode, operand):
    if mode in ('imm', 'imp', 'acc', 'rel'):
        return False
    if mode in ('zpx', 'zpy'):
        domain = range(256)
    elif mode in ('abx', 'aby'):
        domain = range(operand, operand + 256)
    else:
        domain = (operand,)
    return any(v < 0x2000 and 0x80 <= (v & 0x7FF) < 0x8A for v in domain)


def native_graph(raw):
    # Derive the actual current-opcode graph with Selected31. Retain the
    # current source-bound noise induction, rather than relabeling an old run.
    source = Path(Native.__file__).read_text()
    node = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == 'qualify')
    text = ast.get_source_segment(source, node)
    assert text.count('Mix.guard(raw,True)') == 1
    text = text.replace('Mix.guard(raw,True)', 'current_mixer_guard(raw)')
    old = "else 29 if mode=='abs'and v==0x6002 else None"
    assert text.count(old) == text.count('assert a==29 and decision is False') == 1
    text = text.replace(old, "else 31 if mode=='abs'and v==0x6002 else None")
    text = text.replace('assert a==29 and decision is False', 'assert a==31 and decision is False')
    text = text.replace('assert not unknown and not hits and not different', "assert not unknown and not hits and not different, (unknown, hits, different)")
    text = text.replace('assert len(heads)==1295 and len(stores)==331', 'assert len(heads)==1308 and len(stores)==324, (len(heads),len(stores))')
    node = ast.parse(text).body[0]
    ret = node.body[-1]
    ret.value.keywords.append(ast.keyword(arg='_heads', value=ast.Name(id='heads', ctx=ast.Load())))
    tree = ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[]))
    def current_mixer_guard(image):
        assert len(image) == 2097168 and image[:4] == b'NES\x1A'
        for at, old, new in Native.Mix.static_extents():
            # The original13-byte EA tail now contains the current DMC
            # owner-aware helper; it is outside the mixer/empty-SFX worker.
            length = 914 if len(new) == 927 else len(new)
            assert image[at:at + length] == new[:length]
            if len(new) == 927:
                assert image[at + 914:at + 927] == bytes.fromhex('08ae376fe0f0f0038d11402860')
    space = dict(vars(Native), current_mixer_guard=current_mixer_guard)
    exec(compile(tree, __file__ + '::current_native31', 'exec'), space)
    result = space['qualify'](raw)
    heads = result.pop('_heads')
    hits, indirect = [], []
    for pc, (op, mnemonic, mode, operand) in heads.items():
        if mnemonic not in MEMORY or mode in ('imm', 'imp', 'acc'):
            continue
        if mode in ('inx', 'iny', 'ind'):
            indirect.append((pc, mnemonic, mode, operand))
        elif overlaps_zp(mode, operand):
            hits.append((pc, mnemonic, mode, operand))
    assert not hits and not indirect, ('Native SFX/mix ZP closure', hits, indirect)
    return dict(passed=True, SelectedCharacter=31, heads=len(heads),
                code_graph_SHA256=result['code_graph_SHA256'], derived_AST_SHA256=H(ast.dump(tree).encode()),
                all_indexed_register_values=256, ZP80_89_read_or_write_heads=0,
                indirect_memory_heads=0, current_noise_induction=result['noise_counter_induction'])


def music_graph(raw):
    """Actual current decoded music instructions, including all23 dispatches."""
    a, c = Split.decode(raw, 308, 2)
    memory = a + c
    def get(pc, n=1):
        assert 0xA000 <= pc < 0xE000
        return memory[pc - 0xA000:pc - 0xA000 + n]
    # Bind the complete unique-low-byte dispatcher and all source dispatch
    # words; no limited observed command sequence substitutes for this edge.
    donor = Music.original()
    byte = lambda at: donor[0x10010 + at - 0x8000]
    targets = sorted({byte(at) | byte(at + 1) << 8 for lo, hi in ((0x8018, 0x8056), (0x8066, 0x8074)) for at in range(lo, hi, 2)})
    assert len(targets) == len({v & 255 for v in targets}) == 23
    expected = [255] * 256
    for i, target in enumerate(targets):
        expected[target & 255] = i
    assert get(0xD696, 256) == bytes(expected)
    dispatcher = bytes.fromhex('08488e4070ae3f6fbd96d6aabd96d78503bdadd78504ae407068286c0300')
    assert get(0xD678, len(dispatcher)) == dispatcher, get(0xD670, 40).hex()
    dispatch = tuple(get(0xD796 + i)[0] | get(0xD7AD + i)[0] << 8 for i in range(23))
    assert len(set(dispatch)) == 23 and all(0xA000 <= v < 0xE000 for v in dispatch)
    queue = [0xD87E, 0xD8AB, 0xD8D3, 0xD8EE, 0xDF00]
    heads, indirect, external = {}, [], set()
    from py65.devices.mpu6502 import MPU
    while queue:
        pc = queue.pop()
        if pc in heads:
            continue
        op = get(pc)[0]
        mn, mode = MPU.disassemble[op]
        assert mn not in ('???', 'BRK'), ('CF music graph', hex(pc), op)
        n = SIZES[mode]
        code = get(pc, n)
        v = int.from_bytes(code[1:], 'little') if n > 1 else None
        heads[pc] = mn, mode, v, code
        if mn in ('RTS', 'RTI'):
            continue
        if mn == 'JMP' and mode == 'ind':
            assert pc == 0xD693 and v == 3
            queue.extend(dispatch)
            continue
        if mn in ('JSR', 'JMP'):
            if 0xA000 <= v < 0xE000:
                queue.append(v)
            else:
                external.add((pc, v))
            if mn == 'JMP':
                continue
        if mode == 'rel':
            queue.append(pc + 2 + (v if v < 128 else v - 256))
        queue.append(pc + n)
    hits = []
    for pc, (mn, mode, v, code) in heads.items():
        if mn not in MEMORY or mode in ('imm', 'imp', 'acc'):
            continue
        if mode in ('inx', 'iny', 'ind'):
            indirect.append((pc, mn, mode, v))
        elif overlaps_zp(mode, v):
            hits.append((pc, mn, mode, v))
    assert not hits, ('CF music direct ZP closure', hits)
    assert all(mn == 'LDA' and mode == 'iny' and v == 3 for pc, mn, mode, v in indirect), indirect
    # Every indirect data reader is the source-page adapter emitted by the
    # component: its high byte is translated through immutable CF ROM page
    # tables, and $03/$04 are public-save/restored; no borrowed $80..$89 input.
    assert len(indirect) == 1, indirect
    assert external == {(0xDD06, 0xEC14), (0xDF73, 0x9A0C)}, external
    return dict(passed=True, raw_music_CHR_pages=[308, 319], A5_SHA256=H(a), C6_SHA256=H(c),
                heads=len(heads), all23_indirect_control_targets=dispatch,
                source_dispatch_table_bound=True, indirect_data_heads=indirect,
                ZP80_89_direct_memory_heads=0, native_writer_edges=sorted(external),
                private_state_projection=[0x6F3D, 0x7042], public_borrowed_ZP=[3, 4],
                graph_SHA256=H(b''.join(pc.to_bytes(2, 'little') + code for pc, (_, _, _, code) in sorted(heads.items()))))


class WatchBus(Profile.Bus64):
    def __init__(self, *args, **kwargs):
        self.nmi_watch = False
        self.nmi_point = None
        self.nmi_access = []
        super().__init__(*args, **kwargs)
    def record(self, kind, at, value):
        if not self.nmi_watch or not isinstance(at, int):
            return
        physical = None
        if 0x6000 <= at < 0x8000:
            physical = self.low_bank
        elif 0x8000 <= at <= 0xFFFF:
            tag = self.rawtags[(at - 0x8000) // 8192]
            if not tag & 128:
                physical = tag & 7
        if (at < 0x2000 and 0x80 <= (at & 0x7FF) < 0x8A) or (physical == 2 and (at & 8191) < 1280):
            self.nmi_access.append((kind, self.nmi_point, at, value, physical))
    def __getitem__(self, at):
        value = super().__getitem__(at)
        self.record('read', at, value)
        return value
    def __setitem__(self, at, value):
        self.record('write', at, value)
        return super().__setitem__(at, value)


def nmi_case(seed, destination, latch, queues):
    m = N.fork(seed)
    assert isinstance(m, WatchBus)
    N.put(m, NmiDisable=255, DisableScreenFlag=1)
    for name, value in queues.items():
        N.put(m, **{name:value})
    # Emulate the temporary codec loan, with genuine initialized music/native
    # queues still intact. No new map via $5113, and both A/C shadows truthful.
    borrowed = bytes((i * 37 + 29) & 255 for i in range(10))
    m[0x80:0x8A] = borrowed
    m.ram[2][:1280] = bytes((i * 19 + 23) & 255 for i in range(1280))
    m.ram[2][0x1FE0] = 0
    m[0x145] = 2
    m[0x5115] = 2
    m[0x7DA1] = destination
    m[0x5116] = destination
    m[0x5130] = 3
    m[0x512B] = 0xA7
    m.ppu_addr, m.toggle, m.buffer = 0xD37, latch, 0x65
    prefix = bytes(m.ram[2][:1280])
    actor = tuple(map(bytes, m.ram[1:4]))
    smc = T.peek(m, 0x15A, 0x17B)
    regs = tuple(m.rawtags), m.upper, tuple(m.chr_latches), m.ppu_addr, m.toggle, m.buffer
    T.clear(m)
    cpu = N.NesMPU(memory=m, pc=0x5B00)
    cpu.sp, cpu.a, cpu.x, cpu.y, cpu.p = 0xB6, 0x39, 0x57, 0xA3, 0x35
    before = T.regs(cpu)
    live = T.peek(m, 0x101 + cpu.sp, 0x200)
    minimum = cpu.sp
    heads = set()
    m.nmi_watch = True
    cpu.nmi()
    for steps in range(200000):
        if (cpu.pc, cpu.sp) == (0x5B00, 0xB6):
            break
        m.nmi_point = T.point(cpu)
        heads.add(m.nmi_point)
        minimum = min(minimum, cpu.sp)
        assert m[cpu.pc], ('CF busy NMI BRK', T.point(cpu))
        cpu.step()
    else:
        raise AssertionError(('CF busy NMI bound', T.point(cpu)))
    m.nmi_watch = False
    assert not m.nmi_access, ('Borrowed decoder storage read/write', m.nmi_access[:12])
    assert T.peek(m, 0x80, 0x8A) == borrowed
    assert bytes(m.ram[2][:1280]) == prefix and tuple(map(bytes, m.ram[1:4])) == actor
    assert T.regs(cpu) == before and T.peek(m, 0x101 + cpu.sp, 0x200) == live, ('NMI raw/live frame', before, T.regs(cpu))
    assert T.peek(m, 0x15A, 0x17B) == smc
    after = tuple(m.rawtags), m.upper, tuple(m.chr_latches), m.ppu_addr, m.toggle, m.buffer
    assert regs == after, ('NMI map/PPU stream state', regs, after)
    assert not m.blocked
    prohibited = [(at, value) for at, value in m.joint_io_writes if at in (0x2006, 0x2007, 0x5113, 0x512B, 0x5130)]
    assert not prohibited, ('NMI stream/low-map writes', prohibited)
    assert not any(at in (0x2002, 0x2007) for at, value in m.joint_reads), ('NMI PPU latch/buffer reads', m.joint_reads)
    return dict(destination=destination, address_write_latch=latch, cycles=cpu.processorCycles,
                instructions=steps, minimum_SP=minimum, borrowed_ZP_accesses=0,
                mounted_state_prefix_accesses=0, actor_WRAM_exact=True,
                raw_AXYP_SP_PC_live_stack_SMC_exact=True, maps_and_PPU_stream_exact=True), heads


def run(output):
    raw = T.ROM.read_bytes()
    q = dict(passed=False, input_SHA256=H(raw), source_only=True, Mesen=False, ROM_files=0,
             native=native_graph(raw), music=music_graph(raw), rows=[])
    path = output / 'receipt.json'
    aggregate = json.loads(path.read_bytes())
    aggregate['CF_decoder_busy_NMI_workspace'] = q
    def save():
        path.write_text(json.dumps(aggregate, separators=(',', ':')) + '\n')
    save()
    with T.context(), patch.object(T.W, 'ControllerBus', WatchBus), patch.object(T.B.Profile, 'normal_nmi', Profile.normal_nmi):
        for name in ('BURNS', 'SMITH', 'IRON', 'BEANS'):
            m = T.Q.P.start(raw, name)
            for _ in range(4):
                T.B.main_step(m, 192, Profile.Main.Calls())
            heads = set()
            cases = []
            patterns = ({}, {'Square1SoundQueue':1}, {'Square2SoundQueue':1}, {'NoiseSoundQueue':1},
                        {'NoiseSoundQueue':2}, {'Square1SoundQueue':128, 'Square2SoundQueue':32, 'NoiseSoundQueue':2},
                        {'GamePauseStatus':1}, {'PauseSoundQueue':2})
            for destination in (1, 2, 3):
                for latch in (0, 1):
                    for index, queues in enumerate(patterns):
                        case, visited = nmi_case(m, destination, latch, queues)
                        case['queue_case'] = index
                        heads.update(visited)
                        cases.append(case)
            q['rows'].append(dict(name=name, cases=cases, total_NMIs=len(cases), reached_heads=len(heads),
                                  minimum_SP=min(case['minimum_SP'] for case in cases)))
            save()
            print('CF_DECODER_NMI', name, len(cases), len(heads), q['rows'][-1]['minimum_SP'], flush=True)
    q['passed'] = True
    q['scope'] = 'Current initialized four-class busy NMI only, Selected31 and negativeNmiDisable/forcedblank/SEI cold caller. Exact PPU cursor/latch/buffer and ZP80..89/A2 prefix preserved for C1/C2/C3. Complete native SFX/mix and imported CF driver graphs complement actual vector cases; final mounted decoder cut/interleave belongs to root.'
    q['bindings'] = {Path(p).name:H(Path(p).read_bytes()) for p in (__file__, Profile.__file__, Native.__file__, Native.Noise.__file__, Music.__file__)}
    save()
    print('CF_DECODER_NMI_COMPLETE', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    run(parser.parse_args().output)
