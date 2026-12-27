"""Finite native-NMI funding/reader controls; stdout only, no Mesen."""
from pathlib import Path
import json
import component_lag_menu_irq_1226 as L
import compose_deferred_music_1226 as R
import qualify_jukebox_interrupts_1226 as N
import qualify_deferred_music_interrupts_1226 as M


def base_machine(image, bank=127, menu=8):
    m = N.Bus(image)
    m.maps[3] = 0x80 | bank
    m[0x7307], m[0x771], m[0x6002] = menu, 0, 0
    m[0x73cc], m[0x73ca], m[0x73d0] = 0, 0, 0
    m[0x743], m[0x742], m[0x775] = 0, 0, 0
    m.clear()
    return m


def vector(image, bank, menu, busy, disabled, skipped):
    m = base_machine(image, bank, menu)
    m[0x139], m[0x775], m[0x13a] = busy, disabled, skipped
    c = N.machine(m, 0x5b00, sp=0xc8)
    before = N.regs(c)
    live, smc = bytes(m[0x1c9:0x200]), bytes(m[0x15a:0x17b])
    c.nmi()
    audio, entry_cycles, minimum = [], [], c.sp
    for steps in range(300000):
        if (c.pc, c.sp) == (0x5b00, 0xc8):
            break
        if c.pc == 0xf05d:
            audio.append((c.p & 1, m[0x13a]))
            entry_cycles.append(c.processorCycles)
        c.step()
        minimum = min(minimum, c.sp)
    else:
        raise AssertionError(('Full stopped NMI bound', bank, menu, busy, hex(c.pc)))
    assert N.regs(c) == before
    assert bytes(m[0x1c9:0x200]) == live
    assert bytes(m[0x15a:0x17b]) == smc
    assert m[0x13a] == (skipped + bool(busy)) & 255
    return m, dict(cycles=c.processorCycles, minimum_SP=minimum, audio=audio, audio_entry_cycles=entry_cycles)


def effective_io(m, *, disable_menu_irq=False):
    result, current_a = [], 0xe2
    for address, value in m.IO:
        if address == 0x5204:
            value = 0 if disable_menu_irq else value & 128
        if address == 0x5115:
            if value == current_a:
                continue
            current_a = value
        result.append((address, value))
    return result


def full_nmis(parent, image):
    cases, minimum = 0, 255
    for bank in L.BANKS:
        for menu in range(9):
            for busy in (0, 255):
                for disabled in (0, 1):
                    old, a = vector(parent, bank, menu, busy, disabled, 255)
                    new, b = vector(image, bank, menu, busy, disabled, 255)
                    assert N._persistent(old, 0xc8) == N._persistent(new, 0xc8), (bank, menu, busy, disabled, 'state')
                    assert effective_io(old, disable_menu_irq=bool(menu == 8 and busy and not disabled)) == effective_io(new), (bank, menu, busy, disabled, 'IO')
                    prefix_delta = 6 if busy and not disabled else 0
                    # Revised lag high-byte rejection skips seven cycles of
                    # the regular-pair check in the two PRG63 wrapper aliases.
                    wrapper_delta = -7 if busy and bank in (119, 120) else 0
                    assert b['cycles'] - a['cycles'] == (prefix_delta + wrapper_delta if busy else -1), (bank, menu, busy, disabled, a, b)
                    assert b['audio_entry_cycles'][0] - a['audio_entry_cycles'][0] == prefix_delta
                    assert a['audio'] == b['audio'], (bank, menu, 'audio carry/counter')
                    minimum = min(minimum, a['minimum_SP'], b['minimum_SP'])
                    cases += 1
    for skipped in range(256):
        for disabled in (0, 1):
            old, a = vector(parent, 127, 8, 255, disabled, skipped)
            new, b = vector(image, 127, 8, 255, disabled, skipped)
            assert old[0x13a] == new[0x13a] and a['audio'] == b['audio']
    return dict(passed=True, full_old_new_NMI_pairs=cases + 512,
                seven_aliases=True, normal_menus=list(range(9)), minimum_SP=minimum,
                real_flags_AXY_live_stack_SMC_maps_persistent_state=True,
                counter_all256_values_both_DisableScreen_branches=True,
                AudioUpdate_entry_carry_and_counter_identical=True,
                regular_RTI_cycles_delta=-1, lag_screen_on_RTI_delta_other_aliases=6,
                lag_screen_on_RTI_delta_E119_E120=-1,
                lag_screen_off_RTI_delta_other_aliases=0,
                lag_screen_off_RTI_delta_E119_E120=-7,
                effective_ordered_IO_identical_except_Mode8_lag_IRQ_disable=True)


def return_readers(image):
    accepted = {0xe400, 0xe37b}
    cases = 0
    for bank, start, _, _ in L.AUTHENTICATORS:
        m = N.Bus(image)
        m.maps[1 if bank == 63 else 2] = 0x80 | bank
        c = N.machine(m, start, sp=0xd7)
        for saved in range(65536):
            c.pc, c.sp, c.p, c.a, c.x = start, 0xd7, 0x31, 0, 0
            low = 0x1d9 if bank == 63 else 0x1da
            m[low], m[low + 1] = saved & 255, saved >> 8
            for steps in range(30):
                if c.pc in ((0xb620, 0xb626) if bank == 63 else (0xdde1, 0xdeba)):
                    break
                c.step()
            else:
                raise AssertionError(('Reader bound', bank, saved))
            admitted = c.pc == (0xb620 if bank == 63 else 0xdde1)
            assert admitted == (saved in accepted), (bank, saved, admitted)
            cases += 1
    return dict(passed=True, actual_current_reader_cases=cases,
                accepted_saved_PCs=sorted(accepted), old_pairs_rejected=True,
                no_extra_acceptance=True)


def static_lifetimes(image):
    root = Path(__file__).resolve().parents[2]
    files = ('character_select.s', 'sound_test.s', 'cheats.s', 'cheats_four.s', 'characters.s', 'game.s')
    hashes = {name: L.H((root / 'src' / name).read_bytes()) for name in files}
    read_ops = (0xad, 0xae, 0xac, 0xbd, 0xb9, 0xbe, 0xbc, 0xcd, 0xdd, 0xd9, 0x2c)
    readers = []
    for bank in range(128):
        page = image[16 + bank * 8192:16 + (bank + 1) * 8192]
        readers.extend((bank, 0x8000 + index, page[index]) for index in range(8190)
            if page[index] in read_ops and page[index + 1:index + 3] == b'\x3a\x01')
    assert readers == [(126, 0x82b7, 0xad), (126, 0x82bf, 0xcd), (126, 0x82c9, 0xad)]
    assert image[L.off(126, 0x85a5):L.off(126, 0x85b2)] == bytes.fromhex('ad0260d006ad0a73c902603860')
    assert image[L.off(126, 0x8000):L.off(126, 0x8000) + 12] == bytes.fromhex('488a482c0452ad380129010a')
    return dict(passed=True, normal_menu_domain=list(range(9)), authored_producer_sources=hashes,
        direct_NmiSkipped_readers=readers,
        counter_lifetime='Foreground Main directly reads013A; both screen branches increment once before CHR/Audio. Nested busy-NMI increments commute modulo256 at instruction boundaries, and Main cannot run inside an ISR.',
        Carry_lifetime='85A5 CMP2 or SEC kills incoming C before returning. Literal IRQ8000 has no carry reader before ASL800B kills C; RTI restores interrupted P.',
        indirect_reader_limit='Actual returning AudioUpdate paths have separate reviewer proof; direct-reader inventory alone is not an arbitrary-indirect-reader exclusion.')


def tail_irq(image):
    cases, cuts, minimum = 0, 0, 255
    for status in range(256):
        for stack in (0x99, 0xc8, 0xd4):
            m = M.Bus(image, phase=N.VSTART)
            m.maps[:] = (0xfe, 0xe2, 0xe2, 0xff)
            m[0x145], m[0x7da1] = 0xe2, 0xe2
            c = N.machine(m, 0xe401, a=0xe2, p=status, sp=stack)
            before = N.regs(c)
            live, smc = bytes(m[0x101 + stack:0x200]), bytes(m[0x15a:0x17b])
            for pc in (0xe401, 0xe402, 0xe403):
                assert c.pc == pc
                if not c.p & c.INTERRUPT:
                    _, proof = M.irq_fork(c)
                    minimum = min(minimum, proof['minimum_SP'])
                    cuts += 1
                else:
                    old = N.regs(c)
                    c.irq()
                    assert N.regs(c) == old
                if pc != 0xe403:
                    c.step()
            assert (c.a, c.x, c.y, c.sp) == before[:3] + (stack,)
            assert c.p & 0x4d == status & 0x4d
            assert c.p & 0x82 == 0x80
            assert bytes(m[0x101 + stack:0x200]) == live
            assert bytes(m[0x15a:0x17b]) == smc
            assert tuple(m.maps) == (0xfe, 0xe2, 0xe2, 0xff)
            cases += 1
    return dict(passed=True, actual_PHA_PLA_status_SP_cases=cases,
                native_pending_IRQ_returns=cuts, minimum_SP=minimum,
                final_A_X_Y_N_Z_C_V_I_D_live_stack_SMC_maps_exact=True)


def qualify():
    installed = (Path.home() / 'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    image, _, _ = R.build(installed)
    records, _ = L.plan(installed)
    parent = L.apply(image, records, inverse=True)
    check, plan = L.candidate(parent)
    assert check == image
    return dict(passed=True, source_only=True, installed=False, Mesen=False, files_written=0,
        candidate_SHA256=L.H(image), parent_SHA256=L.H(parent), source_SHA256=L.H(Path(__file__).read_bytes()),
        component_source_SHA256=plan['source_SHA256'], records=len(plan['records']),
        IRQ8000_literal=plan['IRQ8000_literal'], exact_inverse=plan['exact_inverse'],
        predicate='LDA7/CMP7307/ROR bit7 is1 for initialized menu0..7,0 for8; independent of borrowed OperMode.',
        full_native_NMIs=full_nmis(parent, image), authenticators=return_readers(image),
        PHA_PLA_IRQ=tail_irq(image), static_lifetimes=static_lifetimes(image),
        limit='Stopped native Mario tuple; all-driver AudioUpdate return closure has separate reviewer proof. Source peripheral model does not qualify native raster/HUD/audio or delivery.')


if __name__ == '__main__':
    print(json.dumps(qualify(), separators=(',', ':')), flush=True)
