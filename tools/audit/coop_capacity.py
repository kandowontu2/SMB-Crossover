"""Read-only co-op capacity study; never writes a ROM or grants a range.

Run with python -B through run_bounded_build_v1.py, output build/coop-capacity,
max-files 1.  The report is stdout only.  The 128 KiB study is a proposed
cartridge configuration, not an allocation inside the installed 64 KiB ROM.
"""
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
ROM = Path.home() / 'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
MESEN_MMC5 = Path('C:/nes/mm23/ref/mesen2src/Core/NES/Mappers/Nintendo/MMC5.h')
H = lambda data: sha256(data).hexdigest()
OFF = lambda bank, pc: 16 + bank * 8192 + (pc & 8191)
CARRIER_PAGES = (990, 993, 1015, 1016, 1017, 1018)


def header(raw):
    h = raw[:16]
    assert h[:4] == b'NES\x1a' and h[7] & 12 == 8
    assert not h[6] & 4
    prg = (h[4] | ((h[9] & 15) << 8)) * 16384
    chr_ = (h[5] | ((h[9] >> 4) << 8)) * 8192
    wram = 64 << (h[10] & 15) if h[10] & 15 else 0
    assert len(raw) == 16 + prg + chr_
    assert (h[6] >> 4 | h[7] & 240 | (h[8] & 15) << 8) == 5
    return dict(hex=h.hex(), PRG_bytes=prg, CHR_bytes=chr_, WRAM_bytes=wram,
                physical_PRG_banks=prg // 8192, physical_CHR_pages=chr_ // 1024,
                existing_WRAM_banks=wram // 8192)


def expansion(raw):
    """Bind Mesen's real bank-selection source and check the address model.

    This does not instantiate or run Mesen.  It cannot establish the behavior
    of the installed emulator executable, a flashcart, or real cartridge.
    """
    h = header(raw)
    assert (h['PRG_bytes'], h['CHR_bytes'], h['WRAM_bytes']) == (1048576, 1048576, 65536)
    source = MESEN_MMC5.read_text()
    normalized = re.sub(r'\s+', '', source)
    assert 'if(IsNes20()&&(_workRamSize>=0x10000||_saveRamSize>=0x10000)){' in normalized
    assert 'bankNumber&=0x0F;' in normalized
    assert 'bankNumber&=0x7F;' in normalized
    assert 'size=_romInfo.Header.GetWorkRamSize();' in normalized
    assert 'return0x2000;' in normalized
    # Header describes RAM separately; no extra ROM payload bytes are needed.
    assert 64 << 11 == 131072
    cases = 0
    for selector in range(256):
        for low in (0, 1, 0x0fff, 0x1fff):
            physical = ((selector & 15) << 13) + low
            assert 0 <= physical < 131072
            if selector < 8:
                assert physical == (selector << 13) + low
            if 8 <= selector < 16:
                assert physical >= 65536
            cases += 1
    assert len({bank << 13 for bank in range(16)}) == 16
    return dict(source_file=str(MESEN_MMC5), source_SHA256=H(MESEN_MMC5.read_bytes()),
        source_lines=[86, 87, 88, 319, 323], source_model_cases=cases,
        proposed_header_byte10={'before':'0A', 'after':'0B'},
        proposed_total_WRAM_bytes=131072, additional_WRAM_bytes=65536,
        proposed_new_physical_banks=list(range(8, 16)),
        existing_physical_banks_preserved=list(range(8)),
        windows={'5113':'6000..7FFF', '5114_mode3':'8000..9FFF',
                 '5115_mode3':'A000..BFFF', '5116_mode3':'C000..DFFF'},
        E_window_RAM=False, PRG_ROM_growth_bytes=0, CHR_ROM_growth_bytes=0,
        evidence_URLs=[
            'https://www.nesdev.org/wiki/MMC5#PRG_bankswitching_($5113-$5117)',
            'https://www.nesdev.org/wiki/MMC5_pinout',
            'https://github.com/SourMesen/Mesen2/blob/master/Core/NES/Mappers/Nintendo/MMC5.h'],
        physical_N8_Pro_bank8_to15_qualified=False, ROM_mutated=False,
        requirements=[
            'First test all sixteen banks for independent write/readback, with bank0..7 preservation and aliases8/0 through15/7 as explicit negatives.',
            'Keep physical banks4..7 exclusively music; P2 native caches can use9..11 with explicit1..3 to9..11 publication translation.',
            'Provide a genuine NMI/IRQ mapping and selector handoff before using a P2 bank0 mirror at8; P1 audio must see its original RAM0/4..7 view.',
            'New code must be loaded from separately source-qualified storage; larger RAM alone supplies no new persistent ROM bytes.',
            'The local Mesen source proves a supported source path, not the installed binary or N8 Pro mapper implementation.'])


def bit_get(data, index, width):
    first = index * width
    return sum(((data[(first + j) >> 3] >> ((first + j) & 7)) & 1) << j
               for j in range(width))


def bit_set(data, index, width, value):
    assert 0 <= value < 1 << width
    first = index * width
    for j in range(width):
        k, shift = (first + j) >> 3, (first + j) & 7
        data[k] = (data[k] & ~(1 << shift)) | (((value >> j) & 1) << shift)


def packed_state():
    """Lossless representational proof, not a rewritten native reader proof."""
    rows = [
        ('MmSolidTerrain', 1, 1, 416, 52),
        ('MmCoinHits', 4, 14, 416, 208),
        ('MmBrickHealth', 6, 34, 416, 312),
        ('RgMeleeBlocks_ordinary', 1, 1, 416, 52),
    ]
    cases = 0
    for name, width, maximum, count, size in rows:
        assert count * width == size * 8
        data = bytearray((i * 73 + 37) & 255 for i in range(size))
        for index in range(count):
            original = int.from_bytes(data, 'little')
            mask = ((1 << width) - 1) << (index * width)
            for value in range(maximum + 1):
                bit_set(data, index, width, value)
                assert bit_get(data, index, width) == value
                assert int.from_bytes(data, 'little') & ~mask == original & ~mask
                cases += 1
    # The thrust path's16 exact-address bytes can occupy the52B compact map
    # only under the original mutually exclusive ordinary/thrust lifetime.
    # A vehicle's current parked33B context also fits, but arbitrary pairs
    # must stop borrowing a partner's melee map for that context.
    assert 16 <= 52 and 33 <= 52
    source_paths = []
    names = ('MmSolidTerrain', 'MmCoinHits', 'MmBrickHealth', 'RgMeleeBlocks')
    for path in sorted((ROOT / 'src').rglob('*')):
        if path.suffix not in ('.s', '.inc'):
            continue
        lines = path.read_text().splitlines()
        matches = [(n, line.strip()) for n, line in enumerate(lines, 1)
                   if any(re.search(r'\b' + name + r'\b', line.split(';', 1)[0]) for name in names)]
        if matches:
            source_paths.append(dict(path=path.relative_to(ROOT).as_posix(),
                                     SHA256=H(path.read_bytes()), lines=[n for n, _ in matches]))
    return dict(representation_cases=cases, source_symbol_reference_files=source_paths,
        single_map_rows=[dict(symbol=n, old_bytes=c, new_bytes=s, max_value=m,
                             width=w, saving=c-s) for n,w,m,c,s in rows],
        solid_and_coin_saving_bytes=572, plus_brick_saving_bytes=104,
        old_single_melee_bytes=416, proposed_two_melee_maps_bytes=104,
        two_melee_maps_net_saving_bytes=312,
        total_net_saving_after_two_melee_maps_bytes=988,
        independently_rewritten_native_readers=False,
        requirements=[
            'Bind installed parser clear loops and every direct/indirect consumer, including decoded private code; symbol references alone are not reader closure.',
            'Retain coin0..14 and health0..34 domains under actual initializers, all damage paths and parser resets; corrupt states are outside this proposed encoding.',
            'Keep terrain/coin/brick state shared world state, while attack receipts and melee maps are per actor.',
            'Preserve the sixteen-byte thrust-key overlay and relocate the current vehicle parked record away from a second actor melee map.',
            'No SRAM byte is released until all current readers, clears and pointer aliases use the compact representation.'])


def current_carriers(raw):
    """Rebind available inherited source checks; report failed gates literally."""
    import inventory_cold_storage_current_1215 as Old
    rows = [dict(page=p, bytes=1024,
                 SHA256=H(raw[1048592+p*1024:1048592+(p+1)*1024]))
            for p in CARRIER_PAGES]
    checks = {}
    for name, function in (('actor_tables', Old.current_tables),
                           ('cold_mappers', Old.high_tail_cold_mappers),
                           ('music', Old.high_tail_music)):
        try:
            result = function(raw)
            checks[name] = dict(passed=True, source_result_fields=sorted(result),
                                source_SHA256=H(Path(Old.__file__).read_bytes()))
        except Exception as error:
            checks[name] = dict(passed=False, reason=str(error)[:1200])
    return dict(conditional_CHR_source_bytes=6144, pages=rows, inherited_checks=checks,
        allocation_granted=False, executable_mount_granted=False,
        requirements=[
            'Close current music, actor, cold source and actual publisher reader domains before granting any of these six pages.',
            'Rebind through the current on-demand music and Madeline representations where inherited checks reject changed source.',
            'Use freshly verified copy/readback to proposed new WRAM12; preserve every existing boot and music prefix.',
            'A 6KiB CHR code packet is source storage only; it does not execute through PPU memory.'])


def study(raw=None):
    raw = ROM.read_bytes() if raw is None else bytes(raw)
    return dict(source_only=True, ROM_SHA256=H(raw), header=header(raw),
        MMC5_128KiB_WRAM=expansion(raw), permanent_RAM_packing=packed_state(),
        conditional_cold_packet=current_carriers(raw),
        no_ROM_files=True, no_emulator=True, no_allocation_or_installation=True,
        stale_capacity_exclusions=[
            'Metroid consolidation7242B already funds Bubble/Metal; old duplicate upper windows are occupied.',
            'Old same-codec2110B music release is superseded by later codecs, original driver replacements and source reuse.',
            'The4815B old score-tail difference is music-read exclusion only; its largest1698B span57:B0B8..<B75A intersects installed Excitebike. Thomas occupies42:A324 upward and114:BB9D upward.',
            'All PRG/CHR fill-byte scans and debug-link holes remain unallocated observations.'])


if __name__ == '__main__':
    print(json.dumps(study(), separators=(',', ':')))
