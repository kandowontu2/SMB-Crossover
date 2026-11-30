"""Reproduce the 49-site E-window/RDA audit over exact current 0b731.

This is an admitted-source-path residency audit, not a proof for arbitrary
indirect pointer corruption or dynamically synthesized mapper stores.
It does not qualify naked-tail stack ancestry or change any cartridge bytes.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

import compose_shared_dmc_funding_1130 as Funding

SITE_TEXT = """
D6:A7AF CE:B979 DD:A679 CE:BB46 DD:AD0F BF:AD3B CE:B830 C2:B355
CD:A2FE DA:ADE0 CD:AB18 DD:AFFD C2:B27A D9:BFE5 D9:BF43 FC:A613
E0:A7DF DA:AD23 D9:AB0F C2:B477 C2:B9A3 CF:B8B5 CE:B91B DF:A020
FC:AD84 CE:B9DB DD:A426 E0:A865 DA:AC0F D9:AC92 81:A323 C2:B41A
C8:AA8D 94:BD5B C2:B55B 84:BFC8 CE:BC39 C1:ADD5 BE:B925 D1:BC4B
D7:B0F3 A1:BEE6 D9:BC79 D6:A799 DD:A0EA C2:B3BF C2:B2E4 C2:B4FA BE:B3E2
"""
D_ENTRY = {'DD:AD0F', 'D9:BFE5', 'FC:A613', 'C2:B477',
           'CF:B8B5', 'C2:B41A', 'D7:B0F3', 'C2:B4FA'}
SITES = [(int(t, 16), int(p, 16), 0x15D if text in D_ENTRY else 0x15A)
         for text in SITE_TEXT.split() for t, p in [text.split(':')]]
E_STORES = [
    (74, 0x1B83), (74, 0x1B93), (74, 0x1BD1), (74, 0x1C0B), (74, 0x1E8C),
    (119, 0x00A3), (119, 0x1EF5), (120, 0x00A3), (120, 0x1EF5),
    (125, 0x00A3), (125, 0x1B61), (125, 0x1EF5),
    (127, 0x00A3), (127, 0x1EF5)]
INDEXED_ALIASES = [
    (1, 0x1540, 0x5075, 0x99), (43, 0x099A, 0x50FA, 0x99),
    (44, 0x06CD, 0x50FA, 0x99), (49, 0x01F7, 0x5108, 0x99),
    (49, 0x06A3, 0x503B, 0x9D), (56, 0x0752, 0x5077, 0x9D),
    (101, 0x04EE, 0x50BF, 0x9D), (102, 0x1631, 0x5050, 0x9D),
    (107, 0x1333, 0x505D, 0x9D)]
RDA_TABLES = [('lower', 192, 0x7DBB7, 0x7DC77),
              ('upper', 32, 0x7DE4F, 0x7DE6F)]


def off(bank, pc):
    return Funding.off(bank & 127, pc)


def static_audit(raw):
    import prince_cold_header_compact_1130 as Header
    assert len(SITES) == 49
    operands = []
    for tag, pc, target in SITES:
        at = off(tag, pc)
        assert raw[at:at+3] == bytes([0x4C, target & 255, target >> 8])
        operands.extend((tag & 127, (pc+d) & 8191) for d in (1, 2))
    descriptors = []
    for kind, count, bo, ho in RDA_TABLES:
        for i in range(count):
            bank, high = raw[bo+i] & 127, raw[ho+i]
            assert 0xA0 <= high <= 0xBF
            descriptors.append((kind, i, bank, high))
    overlaps = [(bank, byte, kind, i, high)
                for bank, byte in operands
                for kind, i, dbank, high in descriptors
                if bank == dbank and byte >> 8 == high & 31]
    assert not overlaps
    for bank in Funding.ALIASES:
        for pc in range(0xFE15, 0xFE40):
            assert not any(b == bank and ((pc & 8191) >> 8) == (high & 31)
                           for _, _, b, high in descriptors)

    direct, all_operands, indexed = [], [], []
    for bank in range(128):
        q = raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            addr = q[i+1] | q[i+2] << 8
            if addr == 0x5117:
                all_operands.append((bank, i, q[i]))
                if q[i] in (0x8D, 0x8E, 0x8C):
                    direct.append((bank, i))
            if q[i] in (0x9D, 0x99) and 0x5018 <= addr <= 0x5117:
                indexed.append((bank, i, addr, q[i]))
    assert direct == E_STORES
    assert all_operands == sorted(
        [(bank, at, 0x8D) for bank, at in E_STORES] + [(105, 0x164B, 0xC0)])
    assert indexed == INDEXED_ALIASES
    # The only indexed alias outside a music blob is a complete, exact
    # immutable multiplier table, not executable instructions.
    at = off(1, 0xB50C)
    assert raw[at:at+256] == bytes(((i*56210) >> 8) & 255 for i in range(256))
    for bank, at in E_STORES:
        context = raw[16+bank*8192+at-2:16+bank*8192+at+3]
        if (bank, at) != (74, 0x1B93):
            assert context == bytes.fromhex('a9fd8d1751') if (bank, at) == (125, 0x1B61) else context == bytes.fromhex('a9ff8d1751')
        else:
            assert raw[off(74, 0xBB8E):off(74, 0xBB98)] == bytes.fromhex('ad7f6f09808d1751297f')
    assert raw[off(74, 0xBC71):off(74, 0xBC79)] == bytes((120,120,120,119,120,120,119,119))
    near_expected = {
        0xBB6E: [0xB18E,0xB493,0xB4B9,0xB4BE,0xB5A1,0xB5A6,0xB5D9,0xBBA6],
        0xBBA3: [0xB259,0xB25E,0xB46F,0xB474,0xB5DE],
        0xBB5D: [0xB4A9]}
    q = raw[off(74, 0xA000):off(74, 0xA000)+8192]
    for target, wanted in near_expected.items():
        actual = [0xA000+i for i in range(8190)
                  if q[i] in (0x20,0x4C) and int.from_bytes(q[i+1:i+3],'little') == target]
        assert actual == wanted
    assert raw[off(74,0xB4BC):off(74,0xB4C1)] == bytes.fromhex('a91f206ebb')
    assert raw[off(74,0xB49A):off(74,0xB4A0)] == bytes.fromhex('a000c84a90fc')

    chunks = Header.extract(raw)[0]
    for q in chunks:
        for i in range(len(q)-2):
            addr = q[i+1] | q[i+2] << 8
            assert not (q[i] in (0x8D,0x8E,0x8C) and addr == 0x5117)
            assert not (q[i] in (0x9D,0x99) and 0x5018 <= addr <= 0x5117)
    return dict(
        sites=[dict(tag=tag,pc=pc,original_target=target) for tag,pc,target in SITES],
        changed_operand_bytes=98, bytewise_RDA_overlaps=overlaps,
        page_crossing_site='CD:A2FE includes changed byte CD:A300',
        RDA_descriptors=224, RDA_high_bytes=sorted({h for _,_,_,h in descriptors}),
        funding_and_helper_full_FE15_FE40_excluded_in_all4_E_aliases=True,
        actual_E_stores=E_STORES,
        writer_domains=dict(reset='FF before SFC copy/use',CV3_manager='FD',
                            CV3_and_SMB2_stop='FF',SMB2_start='PendingBank|80 after fresh lookup'),
        SMB2_sample_bank_table=[120,120,120,119,120,120,119,119],
        SMB2_typed_helpers_near_callers=near_expected,
        extra_nonwriter_5117_operand=[105,0x164B,'opaque X5_FULL_MUSIC_05 data'],
        indexed_aliases=INDEXED_ALIASES,
        indexed_alias_classification='8 immutable XG/X5 music blobs; 1 exact Samus ProductMid256',
        decoded_chunks_SHA256=[Funding.H(q) for q in chunks],
        decoded_chunks_no_direct_or_indexed_E_writer=True,
        RDA_maps_A_only='actual C97:C410 reader STA CurrentBank/5115; no 5117',
        existing_shared_PendingBank_foreign_aliases_not_assumed_immutable=True)


def source_cpu(raw):
    import check_legacy_ui_weapon_dispatch_1130 as Q
    import check_shared_resolver_tail_1130 as Shared
    N, W = Q.N, Q.W
    bundle = W.Symbols.bundle()
    memory = Q.seed(raw, bundle)
    rows, cuts, seen = Counter(), [], set()
    for mask in range(1, 256):
        N.put(memory, SelectedCharacter=25, RgAudioCharacter=25, GuestAudioCharacter=25,
              CurrentBank=202, CurrentBankC=245, BassDmcActive=0, Cv3DmcPriority=0,
              GuestCombinedEnable=15, GameEngineSubroutine=8)
        memory.raw_page(1,202)
        memory.raw_page(2,245)
        memory.raw_page(3,255)
        memory[0x6F7F], memory[0x6F7E], memory[0x6F81], memory[0x4015] = 255,0,15,15
        cpu = N.NesMPU(memory=memory,pc=0xB497)
        cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp = mask,7,253,0x61,224
        cpu.stPushWord(0x5AFF)
        for _ in range(300):
            if cpu.pc == 0x5B00:
                break
            if cpu.pc in (0xBB65,0xB4AC,0xB4AE,0xB4B1,0xB4B4,0xB4B7,
                          0xB4B9,0xB4BC,0xB4BE,0xBB6E,0xBB93):
                key=(cpu.pc,cpu.y,memory[0x6F7F],tuple(memory.rawtags))
                if key not in seen:
                    seen.add(key)
                    cuts.append(Shared.clone(cpu))
            assert memory[cpu.pc],('Source BRK',hex(cpu.pc),memory.rawtags)
            cpu.step()
        else:
            raise AssertionError('Source bitmap bound')
        assert 1 <= cpu.y <= 8 and memory.rawtags[3] in (247,248)
        assert memory[0x6F7F] in (119,120)
        rows[memory.rawtags[3]] += 1
    vectors, changes = Counter(), Counter()
    for sample in cuts:
        for kind in ('nmi','irq'):
            cpu = Shared.clone(sample)
            previous, stop = cpu.memory[0x6F7F], (cpu.pc,cpu.sp)
            getattr(cpu,kind)()
            for _ in range(200000):
                if (cpu.pc,cpu.sp) == stop:
                    break
                assert cpu.memory[cpu.pc]
                cpu.step()
            else:
                raise AssertionError('ISR source bound')
            assert cpu.memory[0x6F7F] in (119,120)
            assert cpu.memory.rawtags[3] in (247,248,253,255)
            changes[kind] += int(cpu.memory[0x6F7F] != previous)
            vectors[kind] += 1
    return dict(nonzero_request_masks=255, resulting_E_tags=dict(rows), Y_range=[1,8],
                stale_PendingBank255_overwritten_before_every_start=True,
                captured_contexts=len(cuts), vectors=dict(vectors),
                original_ISR_changes_between_valid_sample_banks=dict(changes),
                PendingBank_and_E_remain_in_admitted_domains=True,
                symbol_snapshot_ROM_SHA256=Funding.H(bundle['raw']))


def qualify(raw):
    assert Funding.H(raw) == Funding.PARENT, 'Exact0b731 audit; requalify a changed source graph'
    static, cpu = static_audit(raw), source_cpu(raw)
    paths = [
        Path(__file__), Path(Funding.__file__),
        Path('tools/audit/check_shared_dmc_funding_1130.py'),
        Path('tools/audit/check_legacy_ui_weapon_dispatch_1130.py'),
        Path('tools/audit/check_shared_resolver_tail_1130.py'),
        Path('tools/audit/check_hogan_current_bounded_v1.py'),
        Path('src/mmc5.s'),Path('src/reset.s'),Path('src/cv3_dmc_complete.s'),
        Path('src/cv3_dmc_owner.inc'),Path('src/smb2_roster_audio.s'),
        Path('src/smb2_roster_audio_native.inc'),Path('src/smb2_roster_audio_writers.inc'),
        Path('src/smb2_roster_audio_host_v8.s'),Path('src/smb2_roster_common_audio_v9.s'),
        Path('src/rogue_dawn_audio_reader_v6.s'),Path('src/megaman_physics.s')]
    root = Path(__file__).resolve().parents[2]
    bindings = {str(p.resolve().relative_to(root)).replace('\\','/'):Funding.H(p.read_bytes())
                for p in paths}
    funding_receipt = Path('build/shared-dmc-funding-1130/receipt.json')
    assert Funding.H(funding_receipt.read_bytes()) == 'c727f8ab242fa6885d6cc74022c5361dd0de5f00d099153deac4e75b0e127e06'
    return dict(
        passed=True,parent_SHA256=Funding.H(raw),source_SHA256=bindings,
        funding_receipt_SHA256=Funding.H(funding_receipt.read_bytes()),
        site_set_SHA256=Funding.H(json.dumps(SITES,separators=(',',':')).encode()),
        static=static,CPU=cpu,
        residency_conclusion='No E-residency cull among49 under the admitted initialized source paths',
        admitted_E_physical_banks=[119,120,125,127],
        assumptions_and_limits=[
            'Reset selects E127 before copied SFC code is used.',
            'Normal source buffer/history/block pointers retain their initialized bounds.',
            'The store census is direct/indexed byte-operand closure, not arbitrary indirect-write proof.',
            'Decoded chunk census does not rule out arbitrary self-modification or corrupted pointers.',
            'Opaque music/table byte aliases are classified by existing source ownership, not treated as code.',
            'No claim that shared PendingBank is globally immutable; fresh typed lookup dominates its start.',
            'Naked-frame ancestry, standalone entry safety and waveform equivalence belong to the tail component.',
            'Future mapper writers, new executable payloads or changed ownership require requalification.'],
        no_ROM_mutation=True,ROM_copies=0,Mesen=False,files_written=1)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    proof=qualify(args.parent.read_bytes())
    args.output.mkdir(parents=True,exist_ok=True)
    receipt=args.output/'receipt.json'
    receipt.write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(dict(passed=True,parent_SHA256=proof['parent_SHA256'],
                         source_SHA256=proof['source_SHA256'],
                         changed_operand_bytes=proof['static']['changed_operand_bytes'],
                         RDA_overlaps=proof['static']['bytewise_RDA_overlaps'],CPU=proof['CPU'],
                         receipt_SHA256=Funding.H(receipt.read_bytes()),files_written=1),
                     separators=(',',':')),flush=True)


if __name__ == '__main__':
    main()

