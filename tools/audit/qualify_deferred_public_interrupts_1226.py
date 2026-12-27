"""Actual public Load0/16/17 interrupt closure; stdout only, no Mesen.

No pass from the obsolete direct-private request fixtures is reused. Every
case enters PRG14's real Load prologue and retains its full transport frame.
Only stopped initialized menu2/menu8, busyNMI, scroll0/font7 are admitted.
"""
from pathlib import Path
import argparse
import json
import component_deferred_music_boot_1226 as C
import qualify_deferred_music_boot_1226 as Core
import qualify_deferred_music_interrupts_1226 as Mechanical
import qualify_jukebox_interrupts_1226 as Native
import component_deferred_game_1226 as Game
import compose_deferred_music_1226 as Composer


class Bus(Mechanical.Bus):
    def __init__(self, image, menu, *, phase=0, fault=None):
        self.public_menu = menu
        self.fault, self.fault_injected = fault, False
        self.scroll = [0, 0]
        super().__init__(image, phase=phase)
        self[0x7307], self[0x7c4] = menu, 0xa5
        self.maps[1], self[0x145] = 0x8e, 0x8e
        pages = (700, 701, 702, 703, 19, 113, 60, 55, 4, 5, 6, 7)
        self[0x73ee] = 1
        for index, page in enumerate(pages):
            self[0x147 + index] = page & 255
            self[0x73e0 + index] = 0x80 | (page >> 8)
        self.chr[:] = pages
        self[0x7e05], self[0x7d9e] = 0, 0
        self.counts.clear()
        self.clear()

    def __getitem__(self, at):
        value = super().__getitem__(at)
        if at == 0x2007 and self.fault == self.counts['data_reads']:
            self.fault_injected = True
            return value ^ 1
        return value

    def __setitem__(self, at, value):
        if not isinstance(at, int):
            return Native.Bus.__setitem__(self, at, value)
        if hasattr(self, 'counts') and 0x5120 <= at <= 0x5127:
            if self.chr[at - 0x5120] != self.upper * 256 + (value & 255):
                self.counts['sprite_CHR_changes'] += 1
        if hasattr(self, 'scroll') and at == 0x2005:
            self.scroll[self.toggle] = value & 255
        if at == 0x2001 and not value & 24 and hasattr(self, 'counts'):
            assert self.public_menu == 2, ('Unexpected visible-menu blank', self.point)
            self.counts['original_Mode2_blank_writes'] += 1
            return Native.Bus.__setitem__(self, at, value)
        return super().__setitem__(at, value)


def run_load(image, banks, argument, menu, *, phase=0, restore_edge=None,
             status=0x71, stack_sp=None, probe_irq=True, fault=None, frame=None):
    assert argument in (0, 16, 17)
    assert argument == 0 or status & 1
    # Measured Load PHP SP: actual Game D4 and final A99 guard C8. The two return
    # bytes below stack_sp reproduce these exact public-entry depths.
    stack_sp = (0xd6 if menu == 2 else 0xca) if stack_sp is None else stack_sp
    original_c = (0xc6 if argument == 16 else 0xde) if menu == 2 else 0x8c
    return_pc = 0xa33c if menu == 2 else 0x16e
    if frame is not None:
        actual = frame['summary']
        assert actual['menu'] == menu and actual['SP'] == (0xd4 if menu == 2 else 0xc8), actual
        stack_sp, original_c, return_pc = actual['SP'] + 2, actual['C_window'], actual['return_PC']
    m = Bus(image, menu, phase=phase, fault=fault)
    # Keep initialized native RAM0..3; the prefix fixture poisons all owners.
    m.ram[4:8] = list(map(bytearray, banks[4:8]))
    m.maps[2], m[0x7da1] = original_c, original_c
    m[0x7c4], m[0x139], m[0x771] = 0xa5, 255, 0
    m[0x6002], m[0x73c9] = (4, 8) if argument == 16 else (23, 42)
    m[0x73f8] = int(argument == 16)
    m[0x73cc], m[0x73ca], m[0x73d0] = 0, 0, 0
    m[0:8] = [0x37, 0x49, 0x63, 0x85, 0x29, 0x4b, 0x6d, 0x8f]
    before_zp, before_chr = bytes(m[:8]), tuple(m.chr)
    entry_x, entry_y = 0x39, 0x67
    if frame is not None:
        m[0x100:0x200] = bytes.fromhex(actual['page1'])
        # Page1 includes CHR shadow globals below the native stack arena.
        # Retain their matching actual upper shadows and physical latches.
        for address in range(0x73e0, 0x73f0):
            m[address] = frame['memory'][address]
        m.chr[:] = frame['memory'].chr_latches
        m.upper = frame['memory'].upper
        m.last = 8 if frame['memory'].lastset else 0
        entry_x, entry_y = actual['AXYP'][1:3]
    else:
        m[0x101 + stack_sp:0x200] = bytes((index * 29 + 7) & 255 for index in range(255 - stack_sp))
    before_live = bytes(m[0x101 + stack_sp:0x200])
    before_chr = tuple(m.chr)
    c = Mechanical.CPU(memory=m, pc=0xa3e5)
    c.a, c.x, c.y, c.p, c.sp = argument, entry_x, entry_y, status, stack_sp
    c.stPushWord(return_pc - 1)
    minimum, events, heads, forced = c.sp, [], set(), False
    masked, unmasked, nested = 0, 0, 0
    for steps in range(10000000):
        if (c.pc, c.sp) == (return_pc, stack_sp):
            break
        m.clock = c.processorCycles
        tag = m.maps[(c.pc - 0x8000) // 8192] if c.pc >= 0x8000 else -1
        wanted_tag = 0xbe if restore_edge == 'A62' else 0x8e
        if (restore_edge and not forced and tag == wanted_tag
                and bytes(m[c.pc + i] for i in range(3)) == bytes.fromhex('8d0020')
                and c.a & 128 and not m.ppuctrl & 128):
            m.phase = (Native.VSTART + 40 - (c.processorCycles + 3) * 3) % Native.FRAME
            m.status_clear, m.nmi_line = -1, False
            forced = True
        m.edge()
        if m.pending:
            m.pending = False
            event = dict(point=[tag, c.pc], header=bytes(m.ram[4][0x1ff0:0x1ff4]).hex())
            event.update(Mechanical._vector(c, 'NMI'))
            minimum = min(minimum, event['minimum_SP'])
            nested += event['native_nested_IRQ_cuts']
            events.append(event)
            continue
        key = tag, c.pc, bool(c.p & c.INTERRUPT)
        scoped = ((tag == 0x8e and 0xa3e5 <= c.pc < 0xa55f) or
                  (tag == 0xbe and C.START <= c.pc < C.STOP) or
                  (tag == 4 and 0xd800 <= c.pc < 0xdc00) or
                  0x15a <= c.pc < 0x17b)
        if probe_irq and scoped and key not in heads:
            heads.add(key)
            if c.p & c.INTERRUPT:
                before = Native.regs(c)
                c.irq()
                assert Native.regs(c) == before
                masked += 1
            else:
                _, result = Mechanical.irq_fork(c)
                minimum = min(minimum, result['minimum_SP'])
                unmasked += 1
        c.step()
        minimum = min(minimum, c.sp)
    else:
        raise AssertionError(('Actual public Load bound', argument, menu, hex(c.pc), c.sp))
    expected_p = status if argument == 0 or fault else status & 254
    assert (c.a, c.x, c.y, c.sp) == (argument, entry_x, entry_y, stack_sp)
    assert c.p & 0xcf == expected_p & 0xcf
    assert bytes(m[:8]) == before_zp
    assert bytes(m[0x101 + stack_sp:0x200]) == before_live
    assert tuple(m.maps) == (0xfe, 0x8e, original_c, 0xff) and m.low == 0
    assert tuple(m.chr) == before_chr and not m.counts['sprite_CHR_changes']
    assert (m.ppuctrl, m.ppumask, m.scroll, m.toggle) == (0xa8, 0x1e, [0, 0], 0)
    assert not m.bad_access, ('Visible PPU access', argument, menu, m.bad_access)
    assert minimum > 0x7a
    assert not restore_edge or forced and events
    header = bytes(m.ram[4][0x1ff0:0x1ff4])
    if fault:
        assert m.fault_injected and header[1:3] != bytes.fromhex('590b')
        assert not m.counts['D900_entries']
        assert not m.counts['Sunny_host_entries'] and not m.counts['Zelda_host_entries']
    else:
        assert header[1:3] == bytes.fromhex('590b')
        assert header[3] in ((0x82, 0x83) if argument == 16 else (0x81, 0x83))
        if argument != 16:
            assert header[0] == 0x53
    return tuple(map(bytes, m.ram)), dict(argument=argument, menu=menu,
        entry_P=status, actual_Load_PHP_SP=stack_sp - 2,
        actual_Load_entry=0xa3e5, actual_return_PC=return_pc,
        genuine_outer_native_frame=frame is not None,
        actual_frame_page1_SHA256=C.H(bytes.fromhex(frame['summary']['page1'])) if frame else None,
        legacy0_control_uses_typed17_native_frame=argument == 0 and frame is not None,
        original_C=original_c, steps=steps, cycles=c.processorCycles, minimum_SP=minimum,
        fault_source_read=fault, failure_Carry_set=bool(c.p & 1) if fault and argument != 0 else None,
        header=header.hex(), masked_IRQ_heads=masked, native_unmasked_IRQ_returns=unmasked,
        actual_NMI_returns=events, native_nested_IRQ_cuts=nested,
        conditional_restore_edge=restore_edge, restore_edge_exercised=forced,
        counters=dict(m.counts), outside_vblank_PPU_accesses=0,
        caller_AXY_other_P_SP_live_stack_ZP00_07_maps_restored=True,
        every_interrupt_SMC_exact=True, sprite_CHR_changes=0, all12_CHR_pages_restored=True)


def qualify(image=None, *, menus=(2, 8)):
    paths = [Path(__file__), Path(C.__file__), Path(Core.__file__), Path(Mechanical.__file__),
             Path(Native.__file__), Path(Game.__file__), Path(C.__file__).with_name('component_music_owner_groups_1226.py')]
    paths.extend(Path(module.__file__) for module in (Composer, Composer.Confirm, Composer.Browser, Composer.LagNmi))
    sources = {p.name: C.H(p.read_bytes()) for p in paths}
    installed = (Path.home() / 'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    candidate, proposal = C.candidate(installed)
    image = Composer.build(installed)[0] if image is None else bytes(image)
    for row in proposal['records']:
        assert image[row['offset']:row['offset'] + len(row['after'])] == row['after']
    ready, reset = Core.execute(image)
    assert reset['cookie'] == C.PREFIX_READY.hex()
    banks = tuple(map(bytes, ready.ram))
    captures = Game.native_load_frames(installed, image)
    frames = {}
    for frame in captures:
        row = frame['summary']
        if row['target'] in (16, 17):
            frames.setdefault((row['menu'], row['target']), frame)
    assert set(frames) == {(2, 16), (2, 17), (8, 16), (8, 17)}
    rows, both = [], None
    for menu in menus:
        for argument in (0, 16, 17):
            state, row = run_load(image, banks, argument, menu,
                phase=Native.VSTART + 100, restore_edge='A62',
                status=frames[menu, argument or 17]['summary']['AXYP'][3],
                frame=frames[menu, argument or 17])
            rows.append(row)
            if argument == 17:
                both, zrow = run_load(image, state, 16, menu, restore_edge='A62', frame=frames[menu, 16])
                rows.append(zrow)
        for argument in (0, 16, 17):
            _, row = run_load(image, both, argument, menu,
                restore_edge=None if argument == 0 else 'Load', status=0x79,
                frame=frames[menu, argument or 17])
            rows.append(row)
        for argument in (0, 16, 17):
            _, row = run_load(image, banks, argument, menu,
                phase=Native.VSTART + 100, restore_edge='A62', fault=300,
                frame=frames[menu, argument or 17])
            rows.append(row)
    assert all(C.H(p.read_bytes()) == sources[p.name] for p in paths), 'Source changed during qualification'
    return dict(passed=True, source_only=True, Mesen=False, installed=False, files_written=0,
        tested_candidate_SHA256=C.H(image), installed_parent_SHA256=C.H(installed), sources=sources,
        public_Load_cases=rows, private_owner_direct_calls=0,
        actual_UI_LoadPHP_captures=len(captures),
        genuine_outer_frame_hashes={str(key): C.H(bytes.fromhex(frame['summary']['page1'])) for key, frame in frames.items()},
        actual_NMI_returns=sum(len(r['actual_NMI_returns']) for r in rows),
        actual_nested_IRQ_cuts=sum(r['native_nested_IRQ_cuts'] for r in rows),
        native_unmasked_IRQ_returns=sum(r['native_unmasked_IRQ_returns'] for r in rows),
        masked_IRQ_heads=sum(r['masked_IRQ_heads'] for r in rows),
        minimum_SP=min(r['minimum_SP'] for r in rows),
        scope='Actual public A3E5 with complete page1 and X/Y captured at real Game16/17 and guard16/17 LoadPHP, measured D4/C8 depths. Legacy0 ABI controls reuse the genuine17 ancestor frame with A0. Native NMI/IRQ/mapper/SMC/publisher instructions; stopped initialized Mode2/Mode8 busyNMI, zero scroll/font7, buffered-vblank and pending PPUCTRL edge. Each public return preserves all genuine ancestor bytes; foreground continuation/pixels/audio are separate.',
        limits='Instruction-level+3-cycle PPU approximation; no DMA/DMC stalls, odd-frame skip, NMI suppression race or full PPU v/t rendering model. No old direct-private request pass is reused.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--menu', type=int, choices=(2, 8))
    parser.add_argument('--compact', action='store_true')
    args = parser.parse_args()
    result = qualify(menus=(args.menu,) if args.menu else (2, 8))
    if args.compact:
        result['public_Load_cases'] = [{key: row[key] for key in (
            'argument', 'menu', 'actual_Load_PHP_SP', 'original_C', 'header',
            'minimum_SP', 'fault_source_read', 'failure_Carry_set',
            'masked_IRQ_heads', 'native_unmasked_IRQ_returns', 'native_nested_IRQ_cuts',
            'outside_vblank_PPU_accesses', 'every_interrupt_SMC_exact')}
            for row in result['public_Load_cases']]
    print(json.dumps(result, separators=(',', ':')), flush=True)
