"""Current CHR331 source readers and noncooperative decoder return checks.

Read-only ROM inputs; one small receipt. This grants no storage or installation.
Run with -B through run_bounded_build_v1.py, --max-files 1.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse
import json
import traceback

import audit_cf_current_music_readers_1214 as Music
import inventory_cold_storage_current_1215 as Inventory
import study_music_fetch_1215 as Fetch
import study_jay_pending_portrait_1215 as Portrait
import audit_mega_giant_chr_candidates_1110_v1 as Special

ROOT = Path(__file__).resolve().parents[2]
ROM = Path.home() / 'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
PIN = 'a1464b5bae60663f3bf586fcfa0691d82fd3ecd8f875912a82cfcf556789e8f1'
CANDIDATE = 'add518b7b18a04b9e4af09075c17fd3dd62f101132db8b63be350c3d903e7f9a'
CHR = 1048592
H = lambda value: sha256(value).hexdigest()


def at(raw, bank, pc, size):
    start = 16 + bank * 8192 + (pc & 8191)
    return raw[start:start + size]


def music(raw):
    # Exact inverse of the installed fetch instruction change, followed by
    # the qualified placement-only inverse. Neither changes a page directory.
    prior = Fetch.restore(raw)
    with patch.object(Inventory, 'POSSIBLE_RETIRED', {331}):
        result = Inventory.high_tail_music(prior)
    generic = result['generic']
    domains = dict(generic['chained_domains'], **generic['fixed_suffix_domains'],
                   **generic['legacy_source_domains'])
    assert not any(331 in values for values in domains.values())
    assert raw[Fetch.AT:Fetch.AT + len(Fetch.reader()[1])] == Fetch.reader()[1]
    return dict(passed=True, target=331, current_fetch_source=[493, Fetch.AT - CHR - 493 * 1024],
        current_fetch_bytes=len(Fetch.reader()[1]), current_hook=[14, 0xA2EC, 660],
        immutable_extension=[493, 512, 512], source_bound_chained_headers=generic['source_bound_chained_headers'],
        source_domains=domains, fixed_extent_decodes={name:dict(bytes_consumed=row['bytes_consumed'],
            pages=row['physical_pages']) for name, row in generic['actual_fixed_suffix_and_linear_extent_decodes'].items()},
        Sunny_bootstrap=[62, 0xA154, result['sunny']['bytes']],
        exact_current_fetch_and_placement_preimages=True, intersections=[],
        scope='Current initialized music directories, all162 immutable chained headers and fixed stream endpoints; exact source-bound normalization only.')


def metadata_and_fonts(raw):
    # The source audit is intentionally distinct from an obsolete complete
    # compact-worker reassembly (AF40 now starts A002 rather than A902).
    assert at(raw, 123, 0xAF40, 2) == bytes.fromhex('a002')
    roots = [(65, 0xA7DC), (123, 0xAFD2), (123, 0xBF93), (123, 0xAFE5),
             (123, 0xB9F9), (123, 0xAFCB), (123, 0xAFFA), (65, 0xA721), (84, 0xBEF8)]
    descriptors = []
    for bank, pc in roots:
        count = at(raw, bank, pc, 1)[0]
        assert 0 < count <= 9
        blob = at(raw, bank, pc, 3 + 2 * count)
        pages = [int.from_bytes(blob[3 + 2 * i:5 + 2 * i], 'little') for i in range(count)]
        descriptors.append(dict(bank=bank, PC=pc, hex=blob.hex(), pages=pages))
    hits = [row for row in descriptors if 331 in row['pages']]
    assert hits == [dict(bank=65, PC=0xA721, hex='02010173014b01', pages=[371, 331])]
    assert at(raw, 123, 0xB9D6, 19) == bytes.fromhex('a5050a186904a8b1068d305188b1068d2351a0')
    tables = {}
    for name, bank, low, high, count in [('Sh9',65,0xAA66,0xAA6F,9),
            ('Metal12',34,0xBDE2,0xBDEE,12), ('Thomas16',85,0xB8E0,None,16),
            ('WWF16',96,0xDF7A,None,16)]:
        upper = at(raw, bank, high, count) if high else bytes([1 if name == 'Thomas16' else 2]) * count
        pages = [lo + 256 * hi for lo, hi in zip(at(raw, bank, low, count), upper)]
        assert 331 not in pages
        tables[name] = pages
    b = dict(Inventory.Actors.Keepers.Host.W.Symbols.bundle(), raw=raw)
    special = Special.compiled_readers(b)
    special_lows = {low for row in special.values() for low in row['actual_mmc5_outputs']}
    assert 75 not in special_lows
    assert 331 not in {low + 256 * high for low in special_lows for high in range(4)}
    # All nine native literal HUD-low writes retain their owner locations.
    sites = {(o // 8192, 0xA000 + o % 8192) for o in range(1048574)
             if raw[16 + o:19 + o] in (bytes.fromhex('8d9f7d'), bytes.fromhex('8e9f7d'), bytes.fromhex('8c9f7d'))}
    assert sites == {(59,0xA914),(77,0xA84A),(77,0xA91D),(77,0xBD3D),(77,0xBFB1),
                     (90,0xA93C),(116,0xAB2D),(116,0xAB7B),(116,0xACF4)}
    assert at(raw,59,0xA90F,8) == bytes.fromhex('a888b9dab78d9f7d')
    assert at(raw,59,0xB7DA,8) == bytes(range(236,244))
    for bank, pc, low, upper in [(77,0xA848,138,1),(77,0xA91B,138,1),(90,0xA93A,33,2)]:
        assert at(raw,bank,pc,10) == bytes((0xA9,low,0x8D,0x9F,0x7D,0xA9,upper,0x8D,0xED,0x73))
    for bank, pc in [(77,0xBD37),(77,0xBFAB),(116,0xAB75),(116,0xACEE)]:
        assert at(raw,bank,pc,9) == bytes.fromhex('adea5f18698b8d9f7d')
    assert at(raw,116,0xAB26,10) == bytes.fromhex('e000f0034cfbcb8e9f7d')
    # Low75 is required for331 regardless of every possible upper latch.
    hud_lows = {0,33,138,139,140,141,142,*range(236,244)}
    assert 75 not in hud_lows
    return dict(passed=True, current_compact_AF40=at(raw,123,0xAF40,2).hex(),
        obsolete_worker_full_identity_rejected=True, immutable_descriptors=descriptors,
        CHR331_shared_bootstrap_reader=hits[0], bounded_other_mapper_tables=tables,
        native_special_low_producers=special, native_special_excludes331_for_all4_upper_latches=True,
        native_HUD_low_writer_sites=sorted(sites),
        native_HUD_low_domain=sorted(hud_lows),
        scope='Immutable source descriptors/tables and existing typed special/HUD constructor contracts. Dynamic DK copied descriptor and foreign arbitrary tuples are not newly qualified.',
        CHR331_semantics='Shared worker stages all1024 bytes into RAM2 D000; Jay packet source table subsequently loads331 and332 and the copy-tail jumps D000. These are executable staging, not font-tile readers.')


def noncooperative(raw):
    current = Portrait.current
    pending = current.pending
    source = pending.Inputs.S
    image = Portrait.compose(raw)
    assert H(image) == CANDIDATE
    original = raw[CHR + 331 * 1024:CHR + 331 * 1024 + 257]
    code, _ = Portrait.font.font.kernel()
    labels = pending.program()[1]
    gate = labels['NoYield'] - 8
    assert image[CHR + 331 * 1024:CHR + 331 * 1024 + 257] == code.ljust(257,b'\xea')
    assert image[CHR + 331 * 1024 + 257:CHR + 333 * 1024] == raw[CHR + 331 * 1024 + 257:CHR + 333 * 1024]
    expected = current.reference()[2]['decoded']
    BaseCPU, BaseBus = source.CPU, source.Bus
    rows = []
    for name, flag in [('JAY MCCRAY',0x76E),('STEVE HERMANN',0x757)]:
        snapshots = []
        for use_new in (False, True):
            observations = dict(font_entries=0, quota_gate_calls=0, Yield_entries=0)
            models = []
            class Bus(BaseBus):
                overlay = False
                def note(self, address, kind):
                    if isinstance(address,int) and address in getattr(self,'watch',{}):
                        assert kind == 'write', ('Live transport read',hex(address),self.trace_point)
                        self.first_access[address] = [kind,*self.trace_point]
                        del self.watch[address]
                def __getitem__(self, address):
                    self.note(address,'read')
                    if (isinstance(address,int) and self.overlay and not use_new and
                            0xD000 <= address < 0xD101 and self.rawtags[2] == 2):
                        return original[address - 0xD000]
                    return super().__getitem__(address)
                def __setitem__(self, address, value):
                    self.note(address,'write')
                    return super().__setitem__(address,value)
            class CPU(BaseCPU):
                def step(self):
                    m = self.memory
                    if not isinstance(m,Bus):
                        return super().step()
                    m.trace_point = [m.rawtags[(self.pc-0x8000)//8192] if self.pc >= 0x8000 else 0,self.pc]
                    if m.jay_active and self.pc == 0xD000 and m.rawtags[2] == 2:
                        assert m.ram[1][0x1FCB] == 0
                        m.overlay = True
                        observations['font_entries'] += 1
                    if m.overlay and m.jay_active and self.pc == gate and m.rawtags[1] == 1:
                        assert m.ram[1][0x1FCB] == 0
                        observations['quota_gate_calls'] += 1
                    if self.pc == labels['Yield'] and m.rawtags[1] == 1:
                        observations['Yield_entries'] += 1
                    if m.jay_active and self.pc == 0xB8E6 and m.rawtags[1] == 1:
                        observations['return'] = dict(registers=[self.a,self.x,self.y,self.p,self.sp],
                            scratch=bytes(m.ram[2][0x38:0x3D]).hex(), ZP=bytes(m[3:10]).hex(),
                            live_stack=bytes(m[0x101+self.sp:0x200]).hex(),
                            output=H(bytes(m.ram[3][:2240])), transport=bytes(m[0x15A:0x17B]).hex())
                        m.overlay = False
                        if use_new:
                            before = bytes.fromhex(snapshots[0]['return']['transport'])
                            after = bytes.fromhex(observations['return']['transport'])
                            m.watch = {0x15A+i:None for i,(a,b) in enumerate(zip(before,after)) if a != b}
                            m.first_access = {}
                            models.append(m)
                    return super().step()
            with patch.object(source,'CPU',CPU), patch.object(source,'Bus',Bus):
                result = pending.early(image,name,{flag:1},expected=expected)
            assert not result['pending'] and observations['font_entries'] == 1
            assert observations['Yield_entries'] == 0
            assert observations['quota_gate_calls'] == (20 if use_new else 0), observations
            if use_new:
                assert len(models) == 1 and not models[0].watch
                observations['first_transport_access'] = models[0].first_access
            snapshots.append(observations)
        before, after = [row['return'] for row in snapshots]
        changes = {key: [before[key],after[key]] for key in before if before[key] != after[key]}
        assert not {key for key in changes if key != 'transport'}, changes
        rows.append(dict(name=name, injected_source_skip_flag=flag, font_entries=1,
            new_quota_gate_calls=20, all_gate_entries_bfcb_zero=True, Yield_entries=0,
            exact_AXYP_SP=True, flags=before['registers'][3], exact_live_stack_ZP_scratch=True,
            font_SHA256=before['output'], return_transport_differences=changes.get('transport',[]),
            changed_transport_first_access=snapshots[1]['first_transport_access']))
    return dict(passed=True, private_candidate_SHA256=H(image), kernel_bytes=len(code), cases=rows,
        replaced_font_half_open=[CHR+331*1024,CHR+331*1024+257],
        original_font_prefix_SHA256=H(original), replacement_font_prefix_SHA256=H(code.ljust(257,b'\xea')),
        packed_source_and_bootstrap_D25E_and_CHR332_exact=True,
        scope='Two actual source start/constructor paths with source-injected skip-header flags, baseline executable overlay after verified staging. No native controller, IRQ/NMI, corruption or failure equivalence claim.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    raw = ROM.read_bytes()
    assert H(raw) == PIN
    result = dict(passed=False,source_only=True,native_qualified=False,installable=False,
                  installed_parent_SHA256=H(raw),ROM_files=0,Mesen=False,allocation_granted=False)
    try:
        result['music'] = music(raw)
        print('Music source domains exclude331',flush=True)
        result['metadata_and_fonts'] = metadata_and_fonts(raw)
        print('Metadata/special/font source review completed',flush=True)
        result['noncooperative'] = noncooperative(raw)
        result['passed'] = True
        result['remaining'] = ['Malformed input, copy/readback faults and failure ABI', 'IRQ/NMI and warm/foreign/repeated-life qualification',
            'Visible FIFO transport, native rendering/timing and final delivery checks']
    except BaseException as error:
        result['failure'] = dict(error=repr(error),traceback=traceback.format_exc())
        raise
    finally:
        assert ROM.read_bytes() == raw
        result['source_SHA256'] = {Path(path).name:H(Path(path).read_bytes()) for path in
            [__file__,Music.__file__,Inventory.__file__,Fetch.__file__,Portrait.__file__,
             Portrait.font.__file__,Portrait.font.font.__file__,Portrait.current.__file__]}
        args.output.mkdir(parents=True,exist_ok=True)
        (args.output/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
        print('JAY_FONT_NONACTOR_READERS',result['passed'],flush=True)


if __name__ == '__main__':
    main()
