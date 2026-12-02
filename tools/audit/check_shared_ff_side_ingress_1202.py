"""Independent source/alias review of the five FF-side V2 D9 extents.

No cartridge writer, CPU matrix, emulator, or artifact producer. This is an
ingress/funding supplement; complete callback and ISR equivalence is separate.
"""
from hashlib import sha256
from pathlib import Path
import re

import check_shared_ff_side_transport_1202 as F
import compose_shared_d9_side_admission_1130 as Previous

ROOT = Path(__file__).resolve().parents[2]
PARENT = '0cfac45ac9036a29206896dfd84d770e9d086dfd7d1d6edfe04bc1795986b003'
CANDIDATE = '23b3dd886dd4a71a3be9d473082fc47d7cdaeaadf52a948361cb20c168292c54'
ROWS = ((0xa968, 'a9d98d6c01a9aa4c23aa', 'c916f04ba9d94c6faaea'),
        (0xa9b7, 'eaeaea', '4c98aa'),
        (0xaa6a, 'a95e8d6c01a9a88d6d01a9cf4c5a01', 'a95e4c91a98d6c01a9aa4c23aaeaea'),
        (0xaa93, 'a9828d6c01a9a88d6d01a9cf4c5a01', 'a9824c91a9a92a8d6c01a9b44cd2aa'),
        (0xaacd, 'a9b18d6c01a9a88d6d01a9cf4c5a01', 'a9b14c91a98d6d01a9be4c78bceaea'))
H = lambda data: sha256(data).hexdigest()


def qualify(raw, candidate=None):
    raw = bytes(raw)
    assert H(raw) == PARENT
    image = bytearray(raw)
    for pc, old, new in ROWS:
        at = F.off(89, pc)
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        assert len(old) == len(new) and raw[at:at+len(old)] == old
        image[at:at+len(old)] = new
    image = bytes(image)
    assert H(image) == CANDIDATE
    if candidate is not None:
        assert bytes(candidate) == image
    assert tuple(F.ROWS) == ROWS
    get = lambda bank, pc, n: raw[F.off(bank, pc):F.off(bank, pc)+n]
    for bank in (62, 124):
        at = F.off(bank, 0xa000)
        assert raw[at:at+8192] == image[at:at+8192]

    # Exact original source routines contain no interior labels in the three
    # reclaimed tails. Their public and following native labels stay fixed.
    source = (ROOT/'src/tmnt_dispatch.s').read_text()
    for name, foreign in (('TnPickupDispatch', 'CdPickupDispatch'),
                          ('TnBodyDispatch', 'CdBodyDispatch'),
                          ('TnAdderDispatch', 'CdAdderDispatch')):
        body = source.split('.proc '+name+'\n', 1)[1].split('.endproc', 1)[0]
        assert body.count('farcall '+foreign+',jmp') == 1
    assert get(89, 0xa991, 13) == bytes.fromhex('8d6c01a9a88d6d01a9cf4c5a01')
    # A9B7..B9 is the three-byte ljust padding after the old eight-byte
    # EligibleLow worker; its preceding JMP makes fallthrough impossible.
    previous = {at: new for at, old, new in Previous.static_extents()}
    old_tail = previous[F.off(89, 0xa9ab)]
    assert len(old_tail) == 15 and old_tail[4:12] == get(89, 0xa9af, 8)
    assert old_tail[12:] == get(89, 0xa9b7, 3) == b'\xea'*3
    assert get(89, 0xa9af, 8) == bytes.fromhex('a9e08d6c014c6fbc')

    census = F.ingress_census(raw)
    assert not census['near_patterns'] and not census['native_SFC_patterns']
    assert census['relative_patterns'] == [(0xa914, 0x90, 0xa968), (0xa918, 0xf0, 0xa968)]
    assert not census['public144_targets'] and not census['private_tagged_patterns']
    assert not census['RDA224_whole_D9_descriptors']
    assert census['private_near_patterns'] == [(0, 1226, '4c70a9'), (0, 3106, '209daa')]
    parts, rows, _, _ = F.Header.extract(raw)
    assert rows[0][1] == 0xa000 and H(parts[0]) == '82cdbd9b7da92e75726505ce5eee8a6a14ebbfae62e44c26e2a2bf7afe2ac502'
    # These are same-window calls in the copied Prince RAM3 core, not a D9
    # bank-qualified dispatch. A near JMP/JSR does not change the A mapping.
    assert census['read_patterns'] == [(120, 0x169d, 0x6d, 0xaad7), (120, 0x172c, 0x6d, 0xa96b)]
    assert all(0x1140 <= i and i+3 <= 0x1e11 for _, i, _, _ in census['read_patterns'])
    # Both raw reads are in the source-declared SMB2 DPCM data window.
    assert 'all_callable_bytes_outside_F140_FE10_exact=True' in (ROOT/'tools/prepare_smb2_roster_audio_v1.py').read_text()
    # Bound the entire possible 8-bit-index reach in the D9 executing page,
    # including numeric C-window bases. Both leads start inside operands.
    indexed = []
    page = get(89,0xa000,8192)
    for i in range(8190):
        if page[i] not in (0xbd,0xb9,0xbe,0xbc,0x1d,0x19,0x3d,0x39,0x5d,0x59,
                           0x7d,0x79,0xdd,0xd9,0xfd,0xf9,0x9d,0x99): continue
        base = page[i+1] | page[i+2]<<8
        if base >= 0xa000 and any((base&8191)<(hi&8191) and
                (base&8191)+255 >= (lo&8191) for lo,hi in census['ranges']):
            indexed.append((i,page[i],base))
    assert indexed == [(0x125,0x59,0xc95c),(0x1c8f,0xf9,0xc9aa)]
    assert get(89,0xa124,3) == bytes.fromhex('9d595c')
    assert get(89,0xbc8e,3) == bytes.fromhex('4cf9aa')

    # Every numeric C/E control lead except one full music-bank datum is an
    # operand of the explicitly bound real instruction below.
    containing = ((3, 0xb6a0, 'bd20b7'), (6, 0xa424, '7d9d6c'),
        (10, 0xaba9, '9d206b'), (22, 0xafcf, 'ad206c'), (22, 0xb099, 'ad206c'),
        (23, 0xa0a6, '8d6c6f'), (25, 0xbb45, 'bdc56c'), (67, 0xa402, 'ad206f'),
        (67, 0xa40d, 'ad206f'), (81, 0xb3f9, 'ad206f'), (121, 0xb833, '4c20b9'),
        (126, 0xaef5, '6920'), (59, 0xb48b, 'ad656c'), (124, 0xa1f4, '2920'))
    all_aliases = [r for group in census['C_E_aliases'].values() for r in group]
    for bank, offset, op, target in all_aliases:
        if bank == 108:
            assert offset == 0x1c3a
            assert get(108, 0xa000, 8192) == (ROOT/'audio/full-roster/full-08.bin').read_bytes()
        else:
            choices = [(pc, bytes.fromhex(code)) for b, pc, code in containing
                       if b == bank and pc < 0xa000+offset < pc+len(bytes.fromhex(code))]
            assert len(choices) == 1, (bank, offset)
            pc, code = choices[0]
            assert get(bank, pc, len(code)) == code
    assert len(all_aliases) == 15
    assert census['tagged_patterns'] == [(1,2661,'d976aa'),(8,4624,'d96ca9'),
        (10,4257,'d9d4aa'),(18,511,'d2aad9'),(24,7558,'6ba9d9'),
        (60,3039,'d96ca9'),(65,2138,'d978aa'),(84,4960,'6aa9d9'),(84,5000,'69a9d9')]
    # Native same-A comparisons, STA/LDA operand overlaps, Samus art bytes,
    # Metroid music and the exact CV3 signed-orb table are not tagged entries.
    assert get(1,0xaa62,6) == bytes.fromhex('ad5a05d976aa')
    assert get(10,0xb09b,9) == bytes.fromhex('9838e9eaa8b9d9d4aa')
    assert get(8,0xb20f,5) == bytes.fromhex('9dd96ca915')
    assert get(60,0xabde,5) == bytes.fromhex('9dd96ca901')
    assert get(24,0xbd84,7) == bytes.fromhex('8d066ba9d98d07')
    assert get(65,0xa857,6) == bytes.fromhex('b9e0dfd978aa')
    prefix = []
    for line in (ROOT/'build/generated/guest-audio/metroid5.inc').read_text().splitlines():
        if '.word' in line: break
        if '.byte' in line: prefix.extend(int(v,16) for v in re.findall(r'\$([0-9a-fA-F]{2})',line))
    assert get(18,0xa000,len(prefix)) == bytes(prefix) and len(prefix) == 4892
    orb = bytes(int(v.strip().replace('$','0x'),0) for line in (ROOT/'src/cv3_orb_tables.inc').read_text().splitlines()
                if line.strip().startswith('.byte') for v in line.strip()[6:].split(','))
    assert get(84,0xb344,len(orb)) == orb

    # Selected22's original A1CC dispatch deterministically reaches its
    # callsite key: JSR AADF pushes AAE1 and SEC/SBC preserves C=1. The
    # byte-sum is E1+AA+1=8C. No public key/checksum entry is retargeted.
    assert get(124,0xaadf,3) == bytes.fromhex('20cca1')
    assert get(124,0xa1cc,22) == bytes.fromhex('ad0260c9149012c91bb00b38e914a8b9fba13002a860')
    key = bytes.fromhex('8aa8babd01017d0201a20ec98cf00748291faa4cc6a94c16a7')
    assert get(124,0xa4fb,len(key)) == key
    assert (0xe1+0xaa+1)&255 == 0x8c
    assert get(62,0xb42a,3) == bytes.fromhex('4cd6b4')

    paths = ('tools/audit/check_shared_ff_side_ingress_1202.py',
        'tools/audit/check_shared_ff_side_transport_1202.py',
        'tools/audit/compose_shared_d9_side_admission_1130.py',
        'tools/audit/prince_cold_header_compact_1130.py',
        'tools/audit/check_shared_tail_residency_1130.py',
        'src/tmnt_dispatch.s','src/tmnt_probe_gates.s','src/new_roster_dispatch.s',
        'src/samus_weapons.s','src/final_fantasy_core.s','tools/audit/ff_wram_loader_v3.s',
        'src/cv3_orb_tables.inc','smb1base-mmc5-expanded.cfg',
        'build/generated/guest-audio/metroid5.inc','audio/full-roster/full-08.bin',
        'tools/prepare_smb2_roster_audio_v1.py')
    return dict(passed=True,source_CPU_only=True,Mesen=False,output_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),extents=[[pc,len(bytes.fromhex(old))] for pc,old,_ in ROWS],
        unchanged_full_FC_and_BE=True,unchanged_public_key_and_FF_B42A=True,
        deterministic_old_callsite_key='AADF JSR A1CC: AAE1, C1 -> key8C',
        no_external_native_public_or_tagged_private_ingress=True,
        A9B7_padding_source_recipe_bound=True,funder_entry_A_and_P_contract='LDA low; JMP unchanged A991; +3 cycles each. Full ABI matrix is external.',
        same_window_Prince_RAM3_numeric_calls=census['private_near_patterns'],
        D9_indexed_possible_255B_reach_operand_aliases=indexed,
        numeric_C_E_aliases_are_operands_or_exact_music=True,RDA224_D9_pages=[],
        census=census,bindings={p:H((ROOT/p).read_bytes()) for p in paths},
        limits=['No duplicate Main/callback/ISR or funding ABI matrices.',
                'Actual source-owned call/table/mapper domain; no arbitrary corrupted pointers.',
                'Complete backend, interrupt, and removed-frame liveness belongs to the owning checker.'])


qualify_ingress = qualify
