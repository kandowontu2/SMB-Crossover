"""Measure only the deferred NrSide prefix on exact current 61357.

The three constant-byte trial is deliberately unconditional and is tested ONLY
on the admitted raw set. It is not an installable optimization or a generic
SelectedCharacter shortcut. The owning CF:B6E0 entry and its complete state
are the comparison boundary; all owning/retirement work remains downstream.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import check_legacy_ui_weapon_dispatch_1130 as Q

PARENT = '61357f1e5ba59f6ec2fe34ebb1e4d0e59d774bd4966971826104bd562a6d9dab'
CF_ENTRY = (0xCF, 0xB6E0)
CF_PREFIX = bytes.fromhex('8d6a01089848a00e4c40b8')
# Current D9 owns 15/19/34 before this foreign arm. FC additionally owns
# raw41 through A716->A8C7; all low/default and positive groups stay intact.
EXCLUDED = (20, 21, 23, 26, 34, 41)
ADMITTED = tuple(v for v in range(20, 256) if v not in EXCLUDED)
FIRST_SCOPE = tuple(v for v in range(27, 256) if v not in (34, 41))
SEEDS = ((0, 0x20, 0, 0, 0),
         (0x55, 0x69, 7, 14, 32),
         (255, 0xE1, 255, 255, 255),
         (0x81, 0x25, 5, 9, 0))
OPERANDS = ((0xBC6D, 0xD9, 0xE0),
            (0xBC72, 0xAA, 0xB6),
            (0xBC77, 0xFC, 0xCF))
TRANSPORT_WRITES = {0x145, 0x162, 0x16A, 0x16C, 0x16D, 0x179, 0x5115}


def H(raw):
    return sha256(raw).hexdigest()


def off(tag, pc):
    return 16 + (tag & 127) * 8192 + (pc & 8191)


def _prototype(raw):
    """Private in-memory admitted-case experiment; never persist this image."""
    out = bytearray(raw)
    for pc, old, new in OPERANDS:
        at = off(0xD9, pc)
        assert raw[at] == old, ('Current D9 dispatch operand', hex(pc))
        out[at] = new
    return bytes(out)


def _entry(memory, owner, seed):
    N = Q.N
    argument, flags, x, y, family_flags = seed
    N.put(memory, SelectedCharacter=owner, CurrentBank=129, CurrentBankC=156,
          CrossoverBehaviorVersion=1)
    memory.raw_page(1, 129)
    memory.raw_page(2, 156)
    memory.raw_page(3, 255)
    memory[0x5FE5] = family_flags
    memory[0x16A] = argument
    memory[0x16C:0x16E] = (0xBC58).to_bytes(2, 'little')
    memory.writes.clear()
    memory.ram_writes.clear()
    memory.ppu_log.clear()
    cpu = N.NesMPU(memory=memory, pc=0x15A)
    cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = 0xD9, x, y, flags, 224
    cpu.stPushWord(0x5AFF)
    for _ in range(1000):
        tag = memory.rawtags[(cpu.pc-0x8000)//8192] if cpu.pc >= 0x8000 else -1
        if (tag, cpu.pc) == CF_ENTRY:
            return cpu
        assert memory[cpu.pc], ('Prefix BRK', owner, hex(cpu.pc), memory.rawtags)
        cpu.step()
    raise AssertionError(('CF entry bound', owner, hex(cpu.pc), memory.rawtags))


def _state(cpu):
    m = cpu.memory
    # Never invoke peripheral-aware __getitem__ while taking observations.
    get = lambda at: list.__getitem__(m, at)
    before = _peripherals(m)
    result = ((cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp, cpu.pc),
              bytes(get(slice(0x101+cpu.sp, 0x200))),
              bytes(get(slice(0x15A, 0x17B))),
              bytes(get(slice(0, 0x100))), bytes(get(slice(0x200, 0x8000))),
              tuple(bytes(bank) for bank in m.ram), tuple(m.rawtags),
              (get(0x145), get(0x5115), m.rawtags[1]),
              _peripherals(m))
    assert before == _peripherals(m), 'Snapshot must not consume PPU/controller reads'
    return result


def _peripherals(m):
    return (m.ppu_addr, m.toggle, m.buffer, m.ppuctrl, m.ppu_reads,
            m.lastset, m.upper, tuple(m.chr_latches), bytes(m.vram),
            tuple(m.ppu_log), getattr(m, 'controller_pad', None),
            tuple(getattr(m, 'serial_index', ())))


def compare_admitted(parent, image, owners=ADMITTED):
    """Reuse for a future guarded D9 image; only admitted CF-entry cases.

    This does not test rejected owners, cold retirement bodies, IRQ/NMI,
    standalone ancestry, or native cadence. Those belong to its composer.
    """
    assert H(parent) == PARENT, 'Exclude previously delivered A509/tail savings'
    owners = tuple(owners)
    assert owners and set(owners) <= set(ADMITTED)
    at = off(*CF_ENTRY)
    assert parent[at:at+len(CF_PREFIX)] == CF_PREFIX
    assert image[at:at+len(CF_PREFIX)] == CF_PREFIX
    bundle = Q.W.Symbols.bundle()
    with patch.object(Q.N, 'Bus', Q.W.ControllerBus):
        pair = [Q.seed(raw, bundle) for raw in (parent, image)]
    for m in pair:
        m.controller_pad, m.serial_index = 0xA5, [2, 4]
        m.ppu_addr, m.toggle, m.buffer, m.ppuctrl = 0x2345, 1, 0xA7, 0x84
    costs, first_costs, cases = Counter(), Counter(), 0
    for owner in owners:
        for seed in SEEDS:
            cpus = [_entry(m, owner, seed) for m in pair]
            assert _state(cpus[0]) == _state(cpus[1]), ('CF entry state', owner, seed)
            for cpu in cpus:
                m = cpu.memory
                # No owning state is written by this prefix. In particular,
                # previous-owner and retirement fields are not bypassed here.
                application = [(a,v) for a,v in m.writes
                               if a not in TRANSPORT_WRITES and not 0x100 <= a < 0x200]
                assert not application, ('Prefix application write', owner, application)
                assert not m.ram_writes
            delta = cpus[1].processorCycles - cpus[0].processorCycles
            costs[delta] += 1
            if owner in FIRST_SCOPE:
                first_costs[delta] += 1
            cases += 1
    return dict(cases=cases, raw_values=len(owners), cycle_delta_hist=dict(costs),
                first_scope_cycle_delta_hist=dict(first_costs),
                CF_entry=[0xCF,0xB6E0], boundary_before_owning_handler=True,
                AXYP_SP_live_page1_all33SMC_native_scratch_WRAM_maps_exact=True,
                CurrentBank145_hardware5115_and_PPU_controller_properties_exact=True,
                snapshots_use_backing_memory_and_are_nonintrusive=True,
                no_application_or_private_WRAM_writes_before_CF=True,
                private_seed_not_used_as_owning_header_admission=True)


def qualify(raw):
    """Reproduce the 920 paired-prefix cases; no artifact/ROM writer."""
    assert H(raw) == PARENT
    image = _prototype(raw)
    cpu = compare_admitted(raw, image)
    assert cpu['cases'] == 920 and cpu['raw_values'] == 230
    assert cpu['cycle_delta_hist'] == {-164: 8, -165: 4, -152: 908}
    assert cpu['first_scope_cycle_delta_hist'] == {-152: 908}
    return dict(
        passed=True, parent_SHA256=H(raw), source_SHA256=H(Path(__file__).read_bytes()),
        in_memory_admitted_experiment_SHA256=H(image), CPU=cpu,
        selector_facts=dict(FC_classifier='A1CC', current_side_caller='AADF',
            rare='22/24/25 or >=27; low2/10 and9+5FE5bit5 also rare but preserved',
            positive_groups=[20,21,23,26], upstream_D9_owners=[15,19,34],
            special_raw41='A716 to A8C7; preserve owning FC path',
            low_default='DA:AE79, including real raw4/73F8/engine8 behavior; preserve'),
        proposed_initial_scope='After existing D9 owners: raw>=27 and raw!=41',
        gross_initial_saving_per_probe=152, gross_initial_four_per_Main=608,
        unassembled_guard_options=[
            dict(extra_owned_bytes=22, total_selector_bytes=38,
                 net_cycles_per_admitted_probe=141, four_per_Main=564,
                 legacy_extra_cycles_per_probe=5, raw41_extra_cycles_per_probe=9),
            dict(extra_owned_bytes=24, total_selector_bytes=40,
                 net_cycles_per_admitted_probe=144, four_per_Main=576)],
        explicit_limits=[
            'The unconditional three-byte experiment is not installable or a guarded implementation.',
            'Only the admitted set reaches the compared owning CF entry.',
            'All low/default owners, positive family groups and raw41 require their original paths.',
            'No owning/previous-owner/retirement function was replaced or executed by this prefix proof.',
            'A future funded guard requires rejected-path, all-ingress and interrupt qualification.',
            'Cycle figures are source-CPU prefix savings, not a native cadence claim.'],
        runtime_installed=False, ROM_written=False, outputs=0)

