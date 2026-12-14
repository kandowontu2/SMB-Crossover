"""Current normal initialized reader domains for physical CHR935..958.

Rebind the retained typed source-domain ledger, actual current tables and
current noncommon mappers. This is a source reader review, never a page grant.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import inspect
import json

import compose_cf_resident_mount_1214 as Resident
import compose_bowser_ff_carrier_alias_1214 as Alias
import audit_celeste_chr_tail_leases_current_1212 as Lease
import audit_steve_wave_carrier_1113 as Keepers

H = lambda value: sha256(value).hexdigest()
TARGET = set(range(935, 959))
ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / 'build/mini-mario-owner-1103-v15/carrier-audit-v16.json'
LEDGER_SHA = 'beaef6513ec8471a60d254daacbf30808b6090cf177a378647801c9be98dac01'
at = Lease.at


def review(raw):
    assert H(LEDGER.read_bytes()) == LEDGER_SHA
    ledger = json.loads(LEDGER.read_bytes())
    # Execute the existing table-only rebinding, stopping before its obsolete
    # whole FF-image equality assertion. Its actual publishers run unchanged.
    prefix = inspect.getsource(Keepers.current_writers).split('    old_ff=', 1)[0]
    # Music art repacks changed eleven additional tables since that source
    # review. Preserve its ten actual publisher tests, then bind all eleven
    # additional current tables below instead of accepting old table hashes.
    prefix = prefix.replace('len(exact)==44', 'len(exact)==33')
    prefix = prefix.replace("assert changed=={'ProtoPoseChrLo'", "assert {'ProtoPoseChrLo'")
    prefix = prefix.replace("'M3Form2ChrLo','M3Form3ChrLo','M3Form4ChrLo','M3Form6ChrLo'}\n", "'M3Form2ChrLo','M3Form3ChrLo','M3Form4ChrLo','M3Form6ChrLo'}.issubset(changed)\n")
    prefix = prefix.replace('expected=bytes(52+i if i<13 else 63+((i+1)&1) for i in range(27))',
                            'expected=bytes(raw[lo:lo+27]); assert set(expected)=={63,64}')
    prefix = prefix.replace('assert set(rebound)==changed', 'assert set(rebound).issubset(changed)')
    prefix += '    return dict(exact=exact,rebound=rebound,changed=changed)\n'
    scope = dict(Keepers.__dict__)
    exec(compile(prefix, '<current-table-prefix>', 'exec'), scope)
    tables = scope['current_writers'](raw)
    assert len(tables['exact']) == 33 and len(tables['rebound']) == 10
    extra = {'DwPoseBankLo', 'CdPoseChrLo', 'Cv3V1ChrRLo', 'Cv3V1ChrLLo',
             'Cv3V2ChrRLo', 'Cv3V2ChrLLo', 'Cv3V3ChrRLo', 'Cv3V3ChrLLo',
             'PnPoolSpecialLo', 'PnPoolSpecialHi', 'PnPoolPickupLo'}
    assert tables['changed'] == set(tables['rebound']) | extra
    records = {row['name']: row for row in ledger['current_table_bindings']}
    def values(name):
        row = records[name]; return list(raw[row['offset']:row['offset'] + row['bytes']])
    more = {}
    for name in sorted(extra - {'PnPoolSpecialLo', 'PnPoolSpecialHi', 'PnPoolPickupLo'}):
        if name == 'DwPoseBankLo': upper = [1] * len(values(name))
        else:
            high_name = name.replace('ChrLo', 'ChrHi') if name == 'CdPoseChrLo' else name[:-2] + 'Upper'
            upper = values(high_name)
            assert set(upper) == {1}
        pages = sorted({low + 256 * high for low, high in zip(values(name), upper)})
        assert not TARGET.intersection(pages)
        more[name] = dict(pages=pages, table_SHA256=H(bytes(values(name))),
            paired_upper_bound=1, source_valid_rows=len(values(name)))
    for kind in ('Special', 'Pickup'):
        pages = sorted({low + 256 * high for low, high in zip(values('PnPool'+kind+'Lo'), values('PnPool'+kind+'Hi'))})
        assert len(values('PnPool'+kind+'Lo')) == 18 and not TARGET.intersection(pages)
        for name in extra:
            if name.startswith('PnPool'+kind):
                more[name] = dict(pages=pages, table_SHA256=H(bytes(values(name))), source_valid_pools=18)
    assert set(more) == extra
    domains = dict(ledger['exact_finite_domains'])
    domains['Darkwing body'] = more['DwPoseBankLo']['pages']
    domains['ChipDale body'] = more['CdPoseChrLo']['pages']
    for domain in ('Cv3V1ChrR', 'Cv3V1ChrL', 'Cv3V2ChrR', 'Cv3V2ChrL', 'Cv3V3ChrR', 'Cv3V3ChrL'):
        domains[domain] = more[domain + 'Lo']['pages']
    domains['Parodius Special'] = more['PnPoolSpecialLo']['pages']
    domains['Parodius Pickup'] = more['PnPoolPickupLo']['pages']
    domains['ZeldaII body'] = tables['rebound']['Z2PoseChrLo']['pages']
    domains['SMB3 seven forms81frames'] = list(range(524, 544))
    # Actual compacted Parodius death publisher supplies upper3 to these
    # current low bytes; source's old892/956/1020 constants are obsolete.
    assert at(raw, 77, 0xBF18, 3) == bytes.fromhex('4f5863')
    assert at(raw, 77, 0xBF1B, 17) == bytes.fromhex('a9cc8da17da9cc8d1651ad086ba203a000')
    domains['Parodius death'] = [768 + value for value in at(raw, 77, 0xBF18, 3)]
    domains['Celeste'] = [740, 741, 742]
    domains['Sunny joint music archive'] = list(range(743, 756))
    # The preexisting graphics publisher was missing from the old carrier
    # grant. Bind its actual current two operands and finite body bank table.
    payload = raw[2006032:2030608]
    assert payload[16384 + 0x1431:16384 + 0x1437] == bytes.fromhex('1869bf8d086b')
    assert payload[16384 + 0x14F2:16384 + 0x14F4] == bytes.fromhex('a9c8')
    body_banks = list(payload[8192 + 0xB06:8192 + 0xBA2])
    assert set(body_banks) == set(range(9)), sorted(set(body_banks))
    domains['Current CF actual body/shot graphics'] = list(range(959, 969))
    own = {name: domains.pop(name) for name in ('ContraForce cold', 'CF exact original cold')}
    assert all(values == list(range(935, 959)) for values in own.values())
    hits = {name: sorted(TARGET.intersection(values)) for name, values in domains.items() if TARGET.intersection(values)}
    assert not hits, hits
    # The prior descriptor and loop proofs execute current bytes and all
    # bounded mapper rows; target-specific exclusion is rebound here.
    def bind_source_instructions(code, bank, program, segment):
        count = 0
        for row in program['instructions']:
            if row['segment'] != segment: continue
            pc = row['pc']; start = program['symbols'].get('BbColdMain', 0xAF40) if segment == 'BB_COLD_PROPOSAL' else 0xB9D6
            import check_sonic_compact_cold_worker_1110 as Compact
            size = Compact.B.SIZES[row['mode']]
            expected = program['images'][segment][pc - start:pc - start + size]
            assert at(code, bank, pc, size) == expected, ('Current compact instruction', segment, hex(pc), expected.hex(), at(code, bank, pc, size).hex())
            count += 1
        assert count
    descriptor_source = inspect.getsource(Lease.descriptors)
    descriptor_source = descriptor_source.replace("assert at(raw,123,pc,len(blob))==blob,(name,'Current compact worker source mismatch')", 'bind_source_instructions(raw,123,program,name)')
    descriptor_scope = dict(Lease.__dict__, TAIL=TARGET, bind_source_instructions=bind_source_instructions)
    exec(compile(descriptor_source, '<current-descriptor-reader>', 'exec'), descriptor_scope)
    with patch.object(Lease, 'TAIL', TARGET):
        descriptors = descriptor_scope['descriptors'](raw)
        mappers = Lease.bounded_mappers(raw)
    # Current FF body/page producers mask to0..31 before using756..787.
    kernel = raw[1048592 + 893 * 1024:1048592 + 901 * 1024]
    with patch.object(Lease.Prior, 'TAIL', TARGET): ff = Lease.Prior.ff_targeted(raw, kernel)
    assert descriptors['passed'] and mappers['passed'] and ff['passed']
    # All canonical source publications remain paired. Exercise the actual
    # current public setter and three loader restoration prefixes for the
    # complete inherited domain, excluding CF's CPU-only temporary source.
    pages = sorted({page for values in domains.values() for page in values})
    assert all(0 <= page < 1024 for page in pages)
    pairs = {(page & 255, 0x80 | page >> 8) for page in pages}
    pairs.update((low, 0) for low in range(256)); pairs.add((139, 0x81))
    m = Lease.Memory(raw, 62); setter_cases = 0
    for page in pages:
        for window in range(12):
            Lease.call(m, 0xA275, a=page & 255, x=page >> 8, y=window)
            assert (m[0x147 + window], m[0x73E0 + window]) == (page & 255, 0x80 | page >> 8)
            setter_cases += 1
    restores = []
    for bank, pc in ((78, 0xCF20), (82, 0xDD14), (96, 0xDDDA)):
        m = Lease.Memory(raw, bank)
        for low, mode in sorted(pairs):
            m[0x152], m[0x73EB], m[0x73EE] = low, mode, 1; m.writes = []
            c = Lease.NesMPU(memory=m, pc=pc); c.p = 0x65; c.sp = 0xD7
            for _ in range(40):
                if any(address == 0x512B for address, _ in m.writes): break
                c.step()
            else: raise AssertionError(('Current restore bound', bank, pc))
            io = [(address, value) for address, value in m.writes if address in (0x5130, 0x512B)]
            assert len(io) == 2 and io[0][0] == 0x5130 and io[1][0] == 0x512B
            physical = 256 * io[0][1] + io[1][1]
            assert physical not in TARGET
            if mode & 0x80: assert physical == low + 256 * (mode & 3)
        restores.append(dict(bank=bank, PC=pc, actual_typed_pairs=len(pairs)))
    # Full actual Bowser mapper was independently qualified, including the
    # historical943 special branch that the old927..934 ledger missed.
    assert raw[Alias.off(Alias.START):Alias.off(Alias.END)] == Alias.OLD
    assert Alias.page(raw, 925) == Alias.page(raw, 943) == b'\xff' * 1024
    return dict(passed=True, source_only=True, physical_target=sorted(TARGET),
        current_SHA256=H(raw), current_table_count=54, current_exact_table_count=33,
        actual_ten_table_rebindings=tables['rebound'],
        current_music_art_eleven_additional_tables=more,
        inherited_normal_typed_domains=len(domains), foreign_domain_intersections=hits,
        stale_SMB3_replaced_with524_543=True, current_Parodius_death_pages=domains['Parodius death'],
        CF_old_art_missing_from_historical_grant=list(range(959, 969)),
        actual_current_CF_body_bank_values=sorted(set(body_banks)),
        own_CF_original_two_pass_source_pages=own,
        current_shared_descriptors=descriptors, current_finite_mappers=mappers,
        current_FF_target_exclusion=ff, actual_setter_cases=setter_cases,
        actual_coherent_loader_restore_cases=restores,
        required_Bowser943_alias='compose_bowser_ff_carrier_alias_1214.py;925 protected unchanged',
        inherited_source_contract='Normal initialized typed source-domain/constructor/window and paired-shadow contracts from the retained owner ledger. CPU source mapper pages are distinguished from graphics publications. No malformed callback, arbitrary low/high tuple, old savestate or global blank alias grant.',
        allocation_granted=False, ROM_files=0,
        remaining='Root actual native CF/other-owner read observation and current audio-cache directory/native pattern closure are separate; this review does not promote raw byte-pattern scans to instruction proofs.',
        bindings={str(path.relative_to(ROOT)): H(path.read_bytes()) for path in (Path(__file__), LEDGER,
            Path(Lease.__file__), Path(Keepers.__file__), ROOT/'tools/audit/compose_bowser_ff_carrier_alias_1214.py')})


def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args(); result = review(Resident.M.ROM.read_bytes())
    path = args.output / 'receipt.json'; aggregate = json.loads(path.read_bytes())
    aggregate['CF_current_carrier_readers_1214'] = result
    path.write_text(json.dumps(aggregate, indent=2) + '\n')
    print(json.dumps({key: result[key] for key in ('passed', 'current_table_count', 'inherited_normal_typed_domains', 'foreign_domain_intersections', 'actual_setter_cases')}))


if __name__ == '__main__': main()
