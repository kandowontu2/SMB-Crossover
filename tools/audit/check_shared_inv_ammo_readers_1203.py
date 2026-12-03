"""Read-only reachable-reader audit for the complete 192-byte ammo table.

This is a source/caller-domain supplement, not an arbitrary pointer or direct
InventoryWeaponCost API theorem. Getter callback/ISR tests own mutable-field
preservation and all new code's live/dead stack lifetime.
"""
from hashlib import sha256
from pathlib import Path
import check_shared_inv_ammo_stack_funding_1203 as Stack
import compose_shared_wwf_oam_tag_current_1203 as WWF
import check_shared_tail_residency_1130 as Residency
import prince_cold_header_compact_1130 as Header

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
off=lambda bank,pc:16+(bank&127)*8192+(pc&8191)


def qualify(raw,candidate=None):
    raw=bytes(raw)
    assert H(raw) in (Stack.PARENT,WWF.CANDIDATE)
    base=WWF.inverse(raw,expected_parent=Stack.PARENT) if H(raw)==WWF.CANDIDATE else raw
    assert H(base)==Stack.PARENT
    trial=Stack.prototype(base)[0] if candidate is None else bytes(candidate)
    table=base[off(59,0xae4e):off(59,0xaf0e)]
    assert table==Stack.Previous.source_table() and len(table)==192
    assert H(table)=='ace1c3a706abb7e33f5d0c480affd657d9d687d11d55309416626720b7568680'
    code,_=Stack.program()
    assert trial[off(59,0xae4e):off(59,0xaeae)]==code
    for pc in (0xa2dd,0xa855):
        assert base[off(59,pc):off(59,pc)+3]==bytes.fromhex('bd4eae')
        assert trial[off(59,pc):off(59,pc)+3]==bytes.fromhex('204eae')
    assert base[off(59,0xa29e):off(59,0xa2a5)]==bytes.fromhex('20bda2bd8ead60')
    assert trial[off(59,0xa29e):off(59,0xa2a5)]==bytes.fromhex('20bda2bd8ead60')
    assert base[off(59,0xa2bd):off(59,0xa2d0)]==bytes.fromhex('8d8f7dad02600a0a0a0a186d8f7daa8e907d60')
    # Current source names and actual machine bytes establish the input row.
    remaining=(ROOT/'src/remaining_weapons.s').read_text()
    inventory=(ROOT/'src/inventory.s').read_text()
    assert remaining.count('farcall InventoryWeaponCost')==1
    assert remaining.count('jsr FireOwned')==2
    assert remaining.count('farcall RemainingWeapons::FireOwned')==1
    assert inventory.count('lda InvCosts,x')==1
    assert inventory.count('lda InvAmmoIndex,x')==2
    assert remaining.count('lda #2\n  sta AvItem')==3
    assert 'lda #1\n  sta AvItem\n  lda #3\n  jne Fire' in remaining
    assert base[off(6,0xae03):off(6,0xae03)+15]==bytes.fromhex('a99e8d6c01a9a28d6d01a9bb205a01')
    assert base[off(61,0xb12d):off(61,0xb12d)+15]==bytes.fromhex('a9cd8d6c01a9ad8d6d01a986205a01')
    assert base[off(6,0xabd8):off(6,0xabdb)]==bytes.fromhex('20cdad')
    assert base[off(6,0xacb3):off(6,0xacb6)]==bytes.fromhex('20cdad')
    calls=[];fire=[]
    for bank in range(128):
        q=base[off(bank,0xa000):off(bank,0xa000)+8192]
        for i in range(8178):
            if q[i:i+15]==bytes.fromhex('a99e8d6c01a9a28d6d01a9bb205a01'):calls.append((bank,0xa000+i))
            if q[i:i+15]==bytes.fromhex('a9cd8d6c01a9ad8d6d01a986205a01'):fire.append((bank,0xa000+i))
    assert calls==[(6,0xae03)] and fire==[(61,0xb12d)]
    public=base[off(79,0xa000):off(79,0xa000)+8192]
    for row in range(144):
        index=public[0x1975+row]
        assert public[0x1a33+index] not in (0xbb,0x86)
    for chunk in Header.extract(base)[0]:
        for target,tag in ((0xa29e,0xbb),(0xadcd,0x86)):
            assert target.to_bytes(2,'little')+bytes((tag,)) not in chunk
            setup=bytes((0xa9,target&255,0x8d,0x6c,1,0xa9,target>>8,0x8d,0x6d,1,0xa9,tag))
            assert setup not in chunk
    for _,count,bo,ho in Residency.RDA_TABLES:
        assert all(base[bo+i]&127!=59 for i in range(count))
    # Byte-wise reader census, including indexed bases up to255 bytes below
    # the table. False opcodes are closed against their real boundaries.
    direct=[];indexed=[]
    rd=(0xad,0xae,0xac,0x2c,0xcd,0xec,0xcc,0x6d,0x2d,0x0d,0x4d,0xed,0x8d,0x8e,0x8c)
    ix=(0xbd,0xb9,0xbc,0xbe,0xdd,0xd9,0x1d,0x19,0x3d,0x39,0x5d,0x59,0x7d,0x79,0xfd,0xf9,0x9d,0x99)
    for bank in (59,119,120,125,126,127):
        q=base[off(bank,0xa000):off(bank,0xa000)+8192]
        origin=0xa000 if bank==59 else 0x8000 if bank==126 else 0xe000
        for i in range(8190):
            t=q[i+1]|q[i+2]<<8
            if q[i] in rd and 0xae4e<=t<0xaf0e:direct.append((bank,origin+i,q[i],t))
            if q[i] in ix and t<0xaf0e and t+255>=0xae4e:indexed.append((bank,origin+i,q[i],t))
    assert direct==[(59,0xa515,0x8e,0xae7d),(120,0xf53b,0xec,0xaed5)]
    expected={59:[0xa038,0xa2a1,0xa2a6,0xa2dd,0xa40c,0xa6e4,0xa73e,0xa855,0xa864,0xb489,0xbda9],
              119:[0xe3fb,0xfe02],120:[0xe3fb,0xf1d0,0xfe02],125:[0xe3fb,0xfb44,0xfe02],
              126:[0x8d29],127:[0xe3fb,0xfe02]}
    assert [(b,p) for b,p,op,t in indexed]==[(b,p) for b,pcs in expected.items() for p in pcs]
    boundaries={0xa037:'8c1d60',0xa514:'ee8e7d',0xa2a5:'20bda2',0xa40a:'ae917d',
        0xa6e3:'8d997d',0xa73d:'4c59a7',0xa862:'8d9b7d',0xb488:'4c9db4',0xbda7:'4cabbd'}
    for pc,data in boundaries.items():assert base[off(59,pc):off(59,pc)+3]==bytes.fromhex(data)
    for bank in (119,120,125,127):assert base[off(bank,0xe3fa):off(bank,0xe3fa)+3]==bytes.fromhex('205df0')
    assert base[off(125,0xfb43):off(125,0xfb43)+3]==bytes.fromhex('8e5d71')
    assert base[off(126,0x8d28):off(126,0x8d28)+3]==bytes.fromhex('4c1981')
    # The three initially suspicious tagged triples are actual named data,
    # not pointers whose value happens to include tag BB.
    assert base[off(79,0xbfa1):off(79,0xbfad)]==bytes.fromhex('b4bdb8a8b3aebbc5f986c5f9')
    router=(ROOT/'tools/audit/prepare_excitebike_router_1101_v1.py').read_text()
    assert "lab['ExCallbackHi']==0xbfa1" in router and "lab['ExCallbackBank']==0xbfa7" in router
    assert base[off(83,0xd742):off(83,0xd745)]==bytes.fromhex('c8aebb')
    assert '$a0,$97,$c8,$ae,$bb,$50,$50,$50' in (ROOT/'src/rogue_dawn_audio_pages_v3.s').read_text()
    rows=[dict(owner=2,item=2,index=34),dict(owner=4,item=1,index=65),
          dict(owner=4,item=2,index=66),dict(owner=11,item=2,index=178)]
    assert all(((r['owner']<<4)+r['item'])&255==r['index']<192 for r in rows)
    paths=(__file__,Stack.__file__,Stack.Previous.__file__,WWF.__file__,Residency.__file__,Header.__file__,
        ROOT/'src/inventory.s',ROOT/'src/inventory_data.inc',ROOT/'src/inventory_legacy_leaf.s',
        ROOT/'src/remaining_weapons.s',ROOT/'src/roster_weapons.s',ROOT/'src/sound_test.s',
        ROOT/'src/rogue_dawn_audio_pages_v3.s',ROOT/'tools/audit/prepare_excitebike_router_1101_v1.py')
    return dict(passed=True,read_only_source_audit=True,parent_SHA256=H(raw),
        strict_recovered_a400_SHA256=H(base),candidate_SHA256=H(trial),
        entire_old_table_half_open=[0xae4e,0xaf0e],old_table_SHA256=H(table),
        genuine_A_window_readers=['BB:A2A1 LDA AD8E,X','BB:A2DD LDA AE4E,X','BB:A855 LDA AE4E,X'],
        bytewise_absolute_and_indexed_candidates=dict(direct=direct,indexed=indexed),
        false_reader_domains=['Current exact instruction-operand boundaries listed in helper.',
            'FixedFE02 is DPCM payload; physical120F1D0/F53B lie in sourceS2_DMC_E120 payload, not executable CPU paths.'],
        reachable_cost_rows=rows,InventoryHas_does_not_supply_bounds=True,
        caller='Only actual FireOwned paths: Samus, Sophia homing, Link bomb/arrow.',
        foreground_lifetime='InventoryHas/LegacyItemLeaf, CountType and FindSlot do not store AvItem or SelectedCharacter before Cost.',
        publication_contract='Existing SoundTest NMI publication restores SelectedCharacter; primary callbacks/ISR must compare entire SRAM including7F72 and6002.',
        public144_private4_RDA224_additional_entries=[],
        tagged_data_aliases=['79:1CD9 TAX followed by UI high-byte data','79:1FA5 adjacent ExCallbackHi/Bank arrays','83:1742 RdaPage136 literalC8AEBB'],
        exclusions=['Arbitrary corrupted SMC/indirect pointers or fabricated direct InventoryWeaponCost arguments.',
            'Arbitrary C/E mappings of physical59; source inventory execution/reads are the admitted A-window domain.',
            'This helper is not an all-audio AvItem writer or getter stack-lifetime theorem.'],
        source_SHA256={Path(p).resolve().relative_to(ROOT).as_posix():H(Path(p).read_bytes()) for p in paths})
