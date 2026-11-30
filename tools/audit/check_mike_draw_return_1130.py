"""Strict source-CPU proof for Mike's one-byte draw return correction.

No ROM copy or emulator is produced. The sole optional output is one compact
aggregate receipt, under the bounded runner's explicitly allocated root.
"""
import argparse
from collections import Counter, deque
from contextlib import contextmanager
import json
from pathlib import Path
from unittest.mock import patch

import compose_mike_draw_return_1130 as C
import compose_shared_pointer_delta_1130 as Renderer
import profile_current_cpu_pages_1130 as P

N, W, B = P.N, P.W, P.B
ORIGINAL_MPU = N.NesMPU
ROOT = Path(__file__).resolve().parents[2]
KIL = frozenset((0x02,0x12,0x22,0x32,0x42,0x52,0x62,0x72,0x92,0xB2,0xD2,0xF2))
HISTORICAL = ROOT/'tools/audit/compose_steve_shatterhand_1111.py'
REFERENCE = ROOT/'tools/reference/jay_silius_stock_draw_dispatch_1111.s'
STACK = bytes((37*i+11)&255 for i in range(256))


def peek(memory, lo, hi):
    return bytes(list.__getitem__(memory, slice(lo, hi)))


def point(cpu):
    return (cpu.memory.rawtags[(cpu.pc-0x8000)//8192] if cpu.pc >= 0x8000 else -1, cpu.pc)


class FirstBad(AssertionError):
    def __init__(self, report):
        super().__init__(report)
        self.report = report


class Strict(ORIGINAL_MPU):
    """Trap before an unsupported/KIL instruction can become a py65 no-op."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.recent = deque(maxlen=24)

    def step(self):
        memory, pc = self.memory, self.pc
        opcode = memory[pc]
        tag = memory.rawtags[(pc-0x8000)//8192] if pc >= 0x8000 else -1
        ret = None
        if opcode == 0x60:
            ret = memory[0x100+((self.sp+1)&255)] | memory[0x100+((self.sp+2)&255)] << 8
        row = [tag, pc, self.sp, opcode, self.a, self.x, self.y, self.p, ret]
        if opcode in KIL or self.disassemble[opcode][0] == '???':
            raise FirstBad(dict(bad=row, previous=list(self.recent),
                SMC=peek(memory,0x15A,0x17B).hex(),
                live_stack=peek(memory,0x101+self.sp,0x200).hex(),
                owner=memory[0x6002], variant=memory[0x730B]&0x60,
                engine=memory[15], maps=list(memory.rawtags),
                trapped_before_execution=True))
        self.recent.append(row)
        return super().step()


@contextmanager
def strict_opcodes():
    """Temporarily trap unsupported/KIL opcodes in the existing source model."""
    with patch.object(N,'NesMPU',Strict):
        yield Strict


def negatives(raw):
    base = Renderer.inverse(raw)
    assert C.H(base) == 'b96c8832f0565e52fb11c137d6ff07072ffca289979ce8a599ca1ac3f22f091f'
    rows = []
    for label, image in (('b96',base),('f74',raw)):
        try:
            with strict_opcodes():
                P.start(image,'MIKE JONES')
        except FirstBad as error:
            row = error.report
        else:
            raise AssertionError(('Missing genuine Mike KIL negative',label))
        assert row['bad'][:4] == [0xE2,0xB001,0xE0,0x02]
        prior = row['previous'][-1]
        assert prior[:4] == [0xE2,0xAA94,0xDE,0x60] and prior[-1] == 0xB000
        assert row['owner'] == 16 and row['variant'] == 0 and row['engine'] == 8
        assert [r[1] for r in row['previous'][-13:]] == [
            0xAA62,0xAA63,0xAA64,0xAA67,0xAA69,0xAA91,
            0xAAB1,0xAAB4,0xAAB9,0xAABC,0xAABE,0xAB55,0xAA94]
        row.update(label=label,ROM_SHA256=C.H(image))
        rows.append(row)
        print('MIKE_BAD_FLOW '+json.dumps(row,separators=(',',':')),flush=True)
    assert rows[0]['bad'] == rows[1]['bad'] and rows[0]['previous'] == rows[1]['previous']
    return dict(passed=True,retained_expected_failures=rows,
        cause='AA69 BEQ AA91 skips PLA/PLP; AA94 RTS consumes saved A00/PB0 and targets B001 KIL',
        no_claim_that_unknown_opcodes_are_safe=True)


def bench(code):
    memory = bytearray(65536)
    memory[C.ENTRY:C.ENTRY+len(code)] = code
    return ORIGINAL_MPU(memory=memory)


def gate(cpu, variant, flags, sp, a, x, y, stop):
    memory = cpu.memory
    memory[0x100:0x200] = STACK
    memory[0x730B] = variant
    cpu.pc,cpu.sp,cpu.a,cpu.x,cpu.y,cpu.p = C.ENTRY,sp,a,x,y,flags
    cpu.processorCycles = 0
    path = []
    for _ in range(12):
        if cpu.pc == stop:
            return ((cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp),bytes(memory[0x100:0x200]),
                    cpu.processorCycles,tuple(path))
        opcode = memory[cpu.pc]
        assert opcode not in KIL and cpu.disassemble[opcode][0] != '???'
        assert opcode in (0x08,0x48,0xAD,0x29,0xC9,0xF0,0xD0,0x68,0x28)
        path.append(cpu.pc)
        cpu.step()
    raise AssertionError(('Pure gate bound',hex(cpu.pc),stop))


def domains(raw,image):
    bad = raw[C.off(C.ENTRY):C.off(C.ENTRY)+len(C.CONTEXT)]
    good = image[C.off(C.ENTRY):C.off(C.ENTRY)+len(C.CONTEXT)]
    reference = bytearray(bad)
    reference[0xAA67-C.ENTRY:0xAA6D-C.ENTRY] = bytes.fromhex('2960c920d022')
    cpus = tuple(map(bench,(bad,good,reference)))
    counts = Counter()
    def case(variant,flags,sp,a=0xA5,x=0x77,y=0xCC):
        zero = not variant&0x60
        left = cpus[2] if zero else cpus[0]
        stop = C.HUD_ENTRY if zero else 0xAA6B
        before = gate(left,variant,flags,sp,a,x,y,stop)
        after = gate(cpus[1],variant,flags,sp,a,x,y,stop)
        assert before[:2] == after[:2],(variant,flags,sp,'AXYP/SP and all page1')
        assert after[0][4] == (sp if zero else (sp-2)&255)
        if zero:
            assert after[0] == (a,x,y,flags|0x30,sp)
            assert after[3] == (0xAA62,0xAA63,0xAA64,0xAA67,0xAA69,0xAA8F,0xAA90)
            assert before[2]-after[2] == 2
            counts['zero_Mike_original_reference_pairs'] += 1
            # PHP/PHA use only stack cells at SP and SP-1. Real caller
            # frames have room for both pushes; those live bytes are exact.
            if sp >= 2:
                assert after[1][sp+1:] == STACK[sp+1:]
                counts['nonwrapped_original_live_stack_exact'] += 1
        else:
            assert before[2:] == after[2:]
            assert after[3] == (0xAA62,0xAA63,0xAA64,0xAA67,0xAA69)
            counts['nonzero_unchanged_prefix_pairs'] += 1
        counts['pairs'] += 1
    for variant in range(256):
        for flags in range(256):
            case(variant,flags,0xD0)
    first = counts['pairs']
    for sp in range(256):
        for flags in range(256):
            for variant in (0,0x20,0x40,0x60):
                case(variant,flags,sp)
    second = counts['pairs']-first
    for variant in range(256):
        for flags in (0,1,0xCF,0xFF):
            for sp in (0x40,0xD0,0xFD):
                for a,x,y in ((0,0,0),(1,0xFF,0x80),(0x80,0x7F,1),(0xFF,0x55,0xAA)):
                    case(variant,flags,sp,a,x,y)
    assert raw[C.off(0xAA6B):C.off(0xAA95)] == image[C.off(0xAA6B):C.off(0xAA95)]
    assert raw[C.off(C.HUD):C.off(0xAB66)] == image[C.off(C.HUD):C.off(0xAB66)]
    return dict(passed=True,counts=dict(counts),all_256_variants_x_all_256_P=first,
        all_256_SP_x_all_256_P_x_four_mask_classes=second,
        additional_AXY_boundary_pairs=counts['pairs']-first-second,
        zero_path_reference='Original AND60/CMP20/BNE22 reaches PLA/PLP then same JSR AAB1',
        nonzero_contract='Branch remains untaken; identical prefix state/cycles/path and byte-exact suffix/callee',
        restored_P='All input flag bytes; PHP/PLP normalizes B/U to1 identically to original reference',
        live_stack='Every paired full page1 exact; original caller live bytes unchanged for nonwrapped SP>=2. SP0/1 wrap is paired exact, not a valid live-caller preservation claim.',
        no_new_RAM_or_mapper_or_peripheral_operation=True)


def profiles(image):
    rows = []
    with strict_opcodes():
        for name in ('MIKE JONES','JAY MCCRAY','STEVE HERMANN'):
            memory = P.start(image,name)
            costs = [B.main_step(memory,pad,P.E.Cold()) for pad in (0,0,0,1,1,1,128,0,0)]
            assert N.get(memory,'GameEngineSubroutine') == 8
            row = dict(name=name,actual_cold_menu_Start=True,updates=len(costs),
                pads=[0,0,0,1,1,1,128,0,0],Main_NMI_cycles=costs,
                x=N.get(memory,'Player_X_Position'),y=N.get(memory,'Player_Y_Position'),
                owner=memory[0x6002],variant=memory[0x730B]&0x60,unsupported_opcodes=0)
            rows.append(row)
            print('MIKE_CORRECTED_MAIN '+json.dumps(row,separators=(',',':')),flush=True)
    assert sum(row['updates'] for row in rows) == 27
    return dict(passed=True,rows=rows,classes=3,corrected_Main=27,
        strict_pre_step_unknown_and_KIL_trap=True,
        scope='Actual source cold/menu/Start and Main with normal NMI; native gameplay/cadence is root-owned')


def ownership(raw,image):
    old = HISTORICAL.read_text(encoding='utf-8')
    source = REFERENCE.read_text(encoding='utf-8')
    assert "draw_gate = bytes.fromhex('2960f026eaea')" in old
    assert "code(raw, 98, 0xaa67, 6) == bytes.fromhex('2960c920d022')" in old
    assert 'DrawCallReturn:\n pla\n plp\n' in source
    assert ' cmp #$20\n bne DrawCallReturn\n' in source
    assert [i for i,(a,b) in enumerate(zip(raw,image)) if a != b] == [C.OFFSET]
    assert len(raw) == len(image) and raw[1048592:] == image[1048592:]
    assert C.BRANCH+2+raw[C.OFFSET] == C.HUD_ENTRY
    assert C.BRANCH+2+image[C.OFFSET] == C.RESTORE
    assert raw[C.off(C.RESTORE):C.off(C.RESTORE)+2] == bytes.fromhex('6828')
    return dict(passed=True,changed_bytes=1,file_offset=C.OFFSET,
        old_target=C.HUD_ENTRY,new_target=C.RESTORE,restore_bytes='6828',
        original_reference_gate='2960c920d022',historical_bad_gate='2960f026eaea',
        corrected_gate='2960f024eaea',historical_recipe_preserved=True,
        CHR_all_exact=True,source_capacity_RAM_assets_headers_cookies_unchanged=True,
        strict_source_preimage_guard=True,extents=C.static_extents(image))


def bindings():
    import sys
    modules = (C,P,Renderer,N,W,B,P.E,P.O,P.Current,P.Current.Cadence,
               P.Current.Cadence.Previous,sys.modules[ORIGINAL_MPU.__module__])
    paths = {Path(module.__file__).resolve() for module in modules}
    paths.update((Path(__file__).resolve(),HISTORICAL,REFERENCE))
    return {path.relative_to(ROOT).as_posix():C.H(path.read_bytes()) for path in sorted(paths)}


def qualify(raw):
    assert C.H(raw) == C.PARENT
    image = C.compose(raw)
    assert C.H(image) == C.CANDIDATE and C.inverse(image,expected_parent=raw) == raw
    result = dict(passed=False,parent_SHA256=C.H(raw),candidate_SHA256=C.H(image),
                  source_CPU_only=True,Mesen=False,no_ROM_copy=True)
    result['ownership'] = ownership(raw,image)
    result['negative_first_bad_flow'] = negatives(raw)
    result['variant_flag_stack_domain'] = domains(raw,image)
    print('MIKE_GATE_DOMAIN_PASS '+json.dumps(result['variant_flag_stack_domain']['counts']),flush=True)
    result['actual_cold_Main'] = profiles(image)
    result.update(passed=True,exact_inverse=True,bindings=bindings(),
        scope='One-byte return correction with strict source opcode trap. No native/emulator/campaign claim.')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent',type=Path,default=Path(r'C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'))
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    assert out == ROOT/'build/mike-draw-return-1130'
    assert not out.exists() or not list(out.iterdir())
    result = qualify(args.parent.read_bytes())
    out.mkdir(parents=True,exist_ok=True)
    receipt = out/'receipt.json'
    receipt.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print('MIKE_DRAW_RETURN_QUALIFIED '+json.dumps(dict(passed=True,
        parent_SHA256=result['parent_SHA256'],candidate_SHA256=result['candidate_SHA256'],
        receipt_SHA256=C.H(receipt.read_bytes()),bindings=result['bindings'],
        gate_counts=result['variant_flag_stack_domain']['counts'])),flush=True)


if __name__ == '__main__':
    main()
