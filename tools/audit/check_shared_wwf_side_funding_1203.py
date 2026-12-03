"""Independent current D9 source/lease/entry review, not a CPU matrix.

Only admitted source-owned code/data/mapper paths are covered. Runtime
callback, owning rejection, interrupt and new-worker ABI proofs are separate.
No file, cartridge or emulator writer is provided.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import check_shared_ff_side_transport_1202 as Census
import compose_shared_wwf_side_forward_1203 as C

ROOT=Path(__file__).resolve().parents[2]
PARENT='701c113fd0238b54e9607d5da9fa7aae7a9f29cb8b9f8aafc82115cd8e58b94f'
H=lambda value:sha256(value).hexdigest()


def qualify(raw,candidate=None):
    raw=bytes(raw);assert H(raw)==PARENT
    get=lambda bank,pc,n:raw[16+(bank&127)*8192+(pc&8191):16+(bank&127)*8192+(pc&8191)+n]
    assert tuple(sorted(C.BEFORE))==(0xA504,0xA976,0xA9CB,0xAAE7)
    image=C.transform(raw)
    if candidate is not None:assert image==bytes(candidate)
    ranges=[(pc,pc+len(bytes.fromhex(old)))for pc,old in sorted(C.BEFORE.items())]
    assert ranges==[(0xA504,0xA51F),(0xA976,0xA985),(0xA9CB,0xA9D6),(0xAAE7,0xAAF6)]
    with patch.object(Census,'ROWS',[(pc,old,'')for pc,old in sorted(C.BEFORE.items())]):
        census=Census.ingress_census(raw)
    assert census['near_patterns']==[(89,0x91A,0x4C,0xA9CB)]
    assert census['relative_patterns']==[(0xA583,0xD0,0xA50A),(0xA588,0xD0,0xA50F)]
    assert get(89,0xA581,3)==bytes.fromhex('bd31d0')
    assert get(89,0xA586,3)==bytes.fromhex('bd3dd0')
    assert census['read_patterns']==[(89,0x1EFD,0xBD,0xAAED)]
    assert get(89,0xBEFC,5)==bytes.fromhex('a5bdedaa68')
    assert not census['native_SFC_patterns'] and not census['public144_targets']
    assert not census['private_tagged_patterns'] and not census['RDA224_whole_D9_descriptors']

    # Old Draw is genuinely orphaned in its own source scope; current weapon
    # and health paths name the two baked renderers instead. The preceding
    # Done path has an RTS, so there is no fallthrough into the27-byte lease.
    draw=(ROOT/'src/tmnt_draw.s').read_text().split('.proc TnDraw\n',1)[1].split('.endproc',1)[0]
    assert draw.count('Draw:')==1 and '\n jsr Draw\n'not in draw and '\n jmp Draw\n'not in draw
    assert 'jsr TnPrimaryRender'in draw and 'jsr TnHealthRender'in draw
    assert 'farcall TnDrawEquipment\n rts\nDraw:'in draw
    assert get(89,0xA503,1)==b'\x60'
    assert get(89,0xA504,27)==bytes.fromhex(C.BEFORE[0xA504])
    assert get(89,0xA973,3)==get(89,0xAAE4,3)==bytes.fromhex('8d6a01')
    assert get(89,0xA94D,13)==bytes.fromhex('8d6c01a9ac8d6d01a9d74c5a01')
    assert get(89,0xA991,13)==bytes.fromhex('8d6c01a9a88d6d01a9cf4c5a01')
    # No main/return-word change is used to retire Draw. The two live tails
    # retain their original first LDA, exact saved A, C/V and final NZ.
    assert image[C.off(0xD9,0xA976):C.off(0xD9,0xA97A)]==bytes.fromhex('a99ed0d3')
    assert image[C.off(0xD9,0xAAE7):C.off(0xD9,0xAAEC)]==bytes.fromhex('a9d14c91a9')

    # Full8-bit indexed reach, not merely the baseoperand, is considered.
    # The possible A-window aliases all sit inside these unchanged real
    # instruction operands. No indexed reader enters an owned D9 lease.
    containing=[(89,0xA29E,'d05d'),(89,0xBCF9,'4c72bd'),(89,0xBEFC,'a5bd'),
        (119,0xE9CC,'8df96b'),(119,0xF078,'20b9b3'),
        (120,0xE9CC,'8df96b'),(120,0xF078,'20b9b3'),
        (125,0xE9CC,'8df96b'),(125,0xF078,'20b9b3'),
        (127,0xE9CC,'8df96b'),(127,0xF078,'20b9b3'),
        (126,0x80A3,'203da0'),(126,0x8571,'9dbc05'),(126,0x866C,'b5be'),
        (126,0x875D,'8d5907'),(126,0x89D3,'b019'),(126,0x8C15,'95bd'),
        (126,0x8E66,'aebe05'),(126,0x8F34,'acbe05'),(126,0x929D,'ee5906'),
        (126,0x9C2F,'d03d'),(126,0x9EDD,'8dd906'),(126,0x9F7C,'995906')]
    for bank,pc,encoded in containing:assert get(bank,pc,len(bytes.fromhex(encoded)))==bytes.fromhex(encoded)
    ops={0xBD,0xB9,0xBE,0xBC,0x1D,0x19,0x3D,0x39,0x5D,0x59,
         0x7D,0x79,0xDD,0xD9,0xFD,0xF9,0x9D,0x99}
    indexed=[]
    for bank in (89,119,120,125,126,127):
        q=get(bank,0xA000,8192)
        for i in range(8190):
            base=q[i+1]|q[i+2]<<8
            if q[i]in ops and 0xA000<=base<0xC000 and any(base<hi and base+255>=lo for lo,hi in ranges):
                indexed.append((bank,i,q[i],base))
                covered=any(b==bank and (pc&8191)<i<(pc&8191)+len(bytes.fromhex(enc))
                            for b,pc,enc in containing)
                assert covered or (bank,i)in((120,0x1682),(125,0x1146)),('Unclassified indexed reach',bank,i,base)
    assert len(indexed)==25
    # The two remaining raw indexed opcodes are DPCM data, not code. Bind
    # actual current CV3event72 bytes, without extracting old inputs.
    assert H(get(125,0xF140,0x441))=='c1b646c36508ad4d134078c8184fea7bd632f50127c5f2af6550e89097cbda01'
    assert H((ROOT/'tools/audit/cv3_dmc_complete_native_v1.py').read_bytes())=='0e5303ed758e383f37e9f78dc4ff800266c5a523cb2a25df4ba9c503ff1e7870'
    assert H((ROOT/'tools/audit/cv3_dmc_complete_layout_v1.py').read_bytes())=='31dd031653771ab66facc11e3aa0eba5b5fe533d193babcb908462b47d08c2d3'
    assert 'all_callable_bytes_outside_F140_FE10_exact=True'in(ROOT/'tools/prepare_smb2_roster_audio_v1.py').read_text()

    # Native tagged triples are encoded music or operands, not bank vectors.
    music=((39,'audio/expanded/playlist-00.bin'),(53,'audio/expanded/playlist-0e.bin'),
           (44,'audio/expanded/playlist-05.bin'),(55,'audio/expanded/playlist-10.bin'),
           (109,'audio/full-roster/full-09.bin'))
    for bank,path in music:
        blob=(ROOT/path).read_bytes()
        assert get(bank,0xA000,len(blob))==blob
    assert get(18,0xA1D4,4)==bytes.fromhex('a9d2a9d9')
    assert get(116,0xCDDC,5)==bytes.fromhex('4c60cea9d9')
    # Bank95 A-window MAC_ROSTER_CORE compares its own sprite tables.
    for pc in (0xA3D3,0xA3D8,0xA3E4,0xA3E9,0xA3FA,0xA3FF,0xA40B,0xA410):
        assert get(95,pc,1)==b'\xd9' and 0xA500<=int.from_bytes(get(95,pc+1,2),'little')<0xA600
    flare=(ROOT/'src/bill_flare_lifetime.inc').read_text().split('BillFlareLate14:\n',1)[1].split('BillFlareLate15:',1)[0]
    values=bytes(int(v.strip())for line in flare.splitlines()if '.byte'in line
                 for v in line.split('.byte',1)[1].split(','))
    assert get(38,0xD7E8,len(values))==values
    # Other genuine numeric C calls execute in their explicitly owned C bank.
    assert get(7,0xB605,5)==bytes.fromhex('b96c7ec920') # LDA FirebarPartY,Y / CMP32; JMP-indirect alias is the operand
    assert get(38,0xC907,3)==bytes.fromhex('20eeca') # same A6 XG_AUDIO ClearImage
    assert get(38,0xC9C7,3)==bytes.fromhex('4cd1c9') # same A6 XG_AUDIO continuation
    assert get(85,0xCEA6,3)==bytes.fromhex('202ace') # same D5 DpGameCombat Primary
    # Two E508 calls are inside the unchanged fixed E domain, never D9.
    assert get(59,0xBBF7,3)==get(59,0xBC0D,3)==bytes.fromhex('2008e5')
    # Existing E-window source invariant is unchanged: all14 genuine stores
    # are the reset/CV3/SMB2 publishers, whose typed values are119/120/125/127.
    # Thus numeric E508/EAEA aliases can never designate physicalD9.
    stores=[]
    for bank in range(128):
        page=get(bank,0xA000,8192)
        stores.extend((bank,i)for i in range(8190)if page[i:i+3]==bytes.fromhex('8d1751'))
    assert stores==Census.Residency.E_STORES

    # Prince packet's numeric near operands execute in its copied A-window
    # RAM3 core. There is no bank-qualified D9 operand or directory target.
    parts,rows,_,_=Census.Header.extract(raw)
    assert rows[0][1]==0xA000
    assert census['private_near_patterns']==[(0,1200,'4c1ba5'),(0,2225,'4c7aa9'),
        (0,2247,'4c7aa9'),(0,3025,'4cf2aa'),(0,3634,'20edaa')]

    # Independent BC58 ingress lemma for the new 01FA marker observation.
    with patch.object(Census,'ROWS',[(0xBC58,'00','')]):entry=Census.ingress_census(raw)
    assert not any(entry[k]for k in ('near_patterns','relative_patterns','read_patterns',
        'tagged_patterns','public144_targets','private_near_patterns','private_tagged_patterns'))
    assert not any(entry['C_E_aliases'].values())
    assert entry['native_SFC_patterns']==[(33,0x1FB9,0xBC58)]
    assert get(33,0xBFB9,15)==bytes.fromhex('a9588d6c01a9bc8d6d01a9d94c2cfe')
    assert get(89,0xBC58,1)==b'\x08'
    paths=['src/tmnt_draw.s','src/tmnt_dispatch.s','src/tmnt_primary_render.s',
        'src/tmnt_health_render.s','src/tmnt_head_ceiling.inc','src/world_firebars.s',
        'src/expanded_audio.s','src/bill_flare_lifetime.inc','src/expanded_music.inc',
        'tools/audit/compose_shared_wwf_side_forward_1203.py',
        'tools/audit/compose_shared_a1_admission_1130.py',
        'tools/audit/check_shared_ff_side_transport_1202.py',
        'tools/audit/prince_cold_header_compact_1130.py',
        'tools/audit/check_shared_tail_residency_1130.py',
        'tools/audit/cv3_dmc_complete_native_v1.py','tools/audit/cv3_dmc_complete_layout_v1.py',
        'tools/prepare_smb2_roster_audio_v1.py']+[p for _,p in music]
    return dict(passed=True,source_CPU_only=True,Mesen=False,output_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),ranges=ranges,
        source_owned_orphan_Draw_bytes=27,active_portrait_Box_extra_cycles=3,
        Primary_Health_Reset_not_modified=True,
        funder_ABI='Portrait/Box retain saved inputA before the lease, identical target/return stack/SMC and C/V/finalNZ; only taken BNE or JMP adds3cycles. No Draw return word is changed.',
        BC58_entry='Only A1:BFB9 canonical SFC tail; no near entry/public/private alternate. Nonwrapped genuine outer call+saved bank+JSR016B frame gives SP<=FA; retained PHP makes01FA live. Actual ISR preservation remains primary/CF obligation.',
        census=census,BC58_census=entry,indexed_full_255_byte_reach=indexed,
        indexed_containing_instruction_bindings=containing,
        current_CV3_event72_data_SHA256='c1b646c36508ad4d134078c8184fea7bd632f50127c5f2af6550e89097cbda01',
        retained_E_writer_heads=stores,
        asset_and_mapper_aliases_source_classified=True,
        bindings={p:H((ROOT/p).read_bytes())for p in paths},
        limits=['No duplicate ABI/Main/interrupt matrices.',
            'Source-valid initialized tables, canonical SFC and mapper restoration; not arbitrary corrupted pointers or synthetic near-entry SP.',
            'New routing/roster/header rejection/stack-liveness and candidate interrupt equivalence belong to primary and CF.'])


qualify_funding=qualify
