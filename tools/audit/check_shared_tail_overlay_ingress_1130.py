"""Reproducible current ownership/ingress proof for four tail overlays.

Supporting source for the shared naked-tail checker. No artifact or ROM writes.
"""
def qualify_overlay_ingress(raw):
    """Current source/ingress proof for four overlays; no old DBG ranges."""
    import ast, hashlib, json, re
    from pathlib import Path
    import prince_cold_header_compact_1130 as Header
    import compose_dkjr_public_side_forward_1123 as DK
    import compose_prince_side_current_1123 as Prince
    import compose_donkey_side_early_1123 as Early
    import compose_dkjr_side_epoch_fast_1123 as Fast
    H=lambda value:hashlib.sha256(value).hexdigest()
    off=lambda tag,pc:16+(tag&127)*8192+(pc&8191)
    M=DK.M
    sources=[]
    head=Path('tools/reference/getsu_native_head_direct_1110.s')
    text='\n'.join(line for line in head.read_text().splitlines()
                   if not line.strip().startswith('.res '))
    p=M.assemble(text,{'HEAD':(0xbfb0,80)})
    code=p['images']['HEAD'].ljust(80,b'\xea')
    assert raw[off(0xd9,0xbfb0):off(0xd9,0xbfb0)+80]==code
    assert p['symbols']['GfHeadEntry']==0xbfb0 and code[0x35:0x38]==bytes.fromhex('4c5d01')
    sources.append(head)
    tank=Path('tools/reference/mario_tank_graft_1101_v5.inc')
    recipe=Path('tools/audit/prepare_mario_tank_graft_1101_v5.py')
    text=tank.read_text()
    text=text[text.index('.segment "MT_MENU_RESOLVE"'):text.index('.segment "MT_DRAW_GATE"')]
    macro=re.search(r'\.macro MtV4FarTail Target,RawBank\n(.*?)\.endmacro',
                    recipe.read_text(),re.S).group(1)
    expanded=re.sub(r'\bRawBank\b','MaaReservation_BANK',
                    re.sub(r'\bTarget\b','MaaReservation',macro))
    text=text.replace('MtV4FarTail MaaReservation,MaaReservation_BANK',expanded)
    pre=('SelectedCharacter=$6002\nMarioVariant=$730a\nPlayerStatus=$075b\n'
         'SafecallA_SMC=$0169\nFarcallJmpTarget_SMC=$016b\nFarCallCommon=$015a\n'
         'MaaReservation=$b92a\nMaaReservation_BANK=$c2\n')
    p=M.assemble(pre+text,{'MT_MENU_RESOLVE':(0xb97b,43)})
    assert p['symbols']['MtReservationV5']==0xb97b
    assert raw[off(0xc2,0xb97b):off(0xc2,0xb97b)+43]==p['images']['MT_MENU_RESOLVE']
    sources.extend((tank,recipe))
    p=DK.program()
    index=p['symbols']['Source']-0xbea2
    source=p['images']['SIDE'][index:index+17]
    assert source==bytes.fromhex('6828a9588d6c01a9bc8d6d01a9d94c5a01')
    assert raw[off(0xa1,0xbed8):off(0xa1,0xbed8)+17]==source
    for bank,pc,old,new in Prince.side_edits():
        if pc==0xbfe1:
            new=bytearray(new)
            new[0xbffa-pc:0xbffa-pc+2]=bytes.fromhex('f0b9')
            assert raw[off(bank,pc):off(bank,pc)+len(new)]==new
    for bank,pc,old,new in Early.edits():
        assert raw[off(bank,pc):off(bank,pc)+len(new)]==new
    p=Fast.program()
    assert raw[off(33,Fast.START):off(33,Fast.START)+44]==p['images']['FAST']
    sources.extend(Path(m.__file__)for m in(DK,Prince,Early,Fast))
    mini=Path('tools/audit/build_mini_empty_draw.py')
    patches={}
    for node in ast.walk(ast.parse(mini.read_text())):
        if (isinstance(node,ast.Call)and isinstance(node.func,ast.Name)
            and node.func.id=='patch'and len(node.args)==4
            and isinstance(node.args[0],ast.Constant)and node.args[0].value==93):
            pc=ast.literal_eval(node.args[1])
            value=node.args[3]
            if (isinstance(value,ast.Call)and isinstance(value.func,ast.Attribute)
                and value.func.attr=='fromhex'):
                patches[pc]=bytes.fromhex(ast.literal_eval(value.args[0]))
    for pc in(0xaff0,0xbff8,0xaff3):
        assert raw[off(93,pc):off(93,pc)+len(patches[pc])]==patches[pc]
    assert patches[0xaff3]==bytes.fromhex('8d6d01a9f48d6c01a9944c5a01')
    sources.append(mini)

    # These genuine image streams explain both false A1:B2C7 JMP BEF3 and
    # the raw F0/08 branch at BEA1. They end precisely at the side entry.
    bill=Path('src/bill_flare_lifetime.inc')
    alltext=bill.read_text()
    for number in range(24,27):
        block=alltext.split(f'BillFlareLate{number}:\n',1)[1].split('.popseg',1)[0]
        block=block.split(f'BillFlareLate{number+1}:',1)[0]
        values=[]
        for line in block.splitlines():
            line=line.strip()
            if line.startswith('.byte'):
                values.extend(int(v.strip(),0)for v in line[6:].split(','))
        values=bytes(values)
        assert len(values)==1024
        at=off(33,0xb2a2+(number-24)*1024)
        assert raw[at:at+1024]==values
    sources.append(bill)

    spans=[(0xdd,0xafa7,0xb000),(0xd9,0xbfb0,0xc000),
           (0xc2,0xb97b,0xb9a6),(0xa1,0xbea2,0xbf00)]
    expected_far={
        0xdd:[(1,0x1969,0xafa7)],
        0xd9:[(119,0x1116,0xbfb0),(120,0x1116,0xbfb0),
              (125,0x1116,0xbfb0),(127,0x1116,0xbfb0)],
        0xc2:[(127,0x00d5,0xb97b)],0xa1:[(126,0x10ee,0xbea2)]}
    expected_near={
        0xdd:[(93,0x1ffd,0x4c,0xaff3),(127,0x158e,0x6c,0xafd9)],
        0xd9:[(126,0x040a,0x20,0xbfdf),(126,0x05cd,0x4c,0xbff7),
              (126,0x1057,0x4c,0xbfe2),(126,0x108b,0x20,0xbfdd),
              (127,0x10c6,0x20,0xbfb4)],
        0xc2:[],0xa1:[(33,0x12c7,0x4c,0xbef3),(33,0x1fa1,0x4c,0xbee9),
                       (33,0x1ffc,0x4c,0xbed8),(127,0x06ff,0x20,0xbead)]}
    expected_triples={
        0xdd:[(74,0x1824,'b9afdd')],
        0xd9:[(70,0x07f2,'e0bfd9'),(70,0x1bea,'e0bfd9')],
        0xc2:[],0xa1:[]}
    chunks=Header.extract(raw)[0]
    summaries=[]
    for tag,lo,hi in spans:
        far,near,triples=[],[],[]
        for bank in range(128):
            q=raw[16+bank*8192:16+(bank+1)*8192]
            for i in range(8190):
                target=q[i+1]|q[i+2]<<8
                if (bank in(tag&127,126,127)and q[i]in(0x20,0x4c,0x6c)
                    and lo<=target<hi):
                    near.append((bank,i,q[i],target))
                if q[i+2]==tag and lo<=int.from_bytes(q[i:i+2],'little')<hi:
                    triples.append((bank,i,q[i:i+3].hex()))
            for i in range(8180):
                if (q[i]==q[i+5]==q[i+10]==0xa9 and
                    q[i+2:i+5]==bytes.fromhex('8d6c01')and
                    q[i+7:i+10]==bytes.fromhex('8d6d01')and q[i+11]==tag):
                    target=q[i+1]|q[i+6]<<8
                    if lo<=target<hi:far.append((bank,i,target))
        assert far==expected_far[tag]and near==expected_near[tag]
        assert triples==expected_triples[tag]
        public=raw[off(79,0xa000):off(79,0xa000)+8192]
        for row in range(144):
            ix=public[0x1975+row]
            target=public[0x18e5+row]|public[0x1a05+ix]<<8
            assert not(public[0x1a33+ix]==tag and lo<=target<hi)
        for q in chunks:
            for i in range(len(q)-2):
                assert not(q[i+2]==tag and lo<=int.from_bytes(q[i:i+2],'little')<hi)
        summaries.append(dict(tag=tag,span=[lo,hi],native_far=far,
                              near_raw_patterns=near,literal_triples=triples,
                              public144_extra_entries=0,private4_tagged_literals=0))

    # Typed-map checks for the apparent fixed-bank aliases; these select
    # other A banks and therefore do not enter the corresponding overlays.
    assert raw[off(127,0xe6f7):off(127,0xe6f7)+11]==bytes.fromhex('a9828d45018d155120adbe')
    assert raw[off(127,0xf0c1):off(127,0xf0c1)+8]==bytes.fromhex('a9878d155120b4bf')
    assert raw[off(9,0xbfe2):off(9,0xbfe2)+2]==bytes.fromhex('a001')
    assert raw[off(2,0xbfdd):off(2,0xbfdd)+4]==bytes.fromhex('8a995160')
    assert raw[off(89,0xbfad):off(89,0xbfad)+3]==bytes.fromhex('4c46bf')
    assert raw[off(66,0xb978):off(66,0xb978)+3]==bytes.fromhex('4c5a01')
    # No direct absolute application reader uses any changed 3-byte tail.
    reader_ops={0xad,0xae,0xac,0x2c,0x6d,0x2d,0x0d,0x4d,0xed,0xcd,0xec,0xcc}
    for tag,pc in((0xdd,0xaffd),(0xd9,0xbfe5),(0xc2,0xb9a3),(0xa1,0xbee6)):
        for bank in(tag&127,126,127):
            q=raw[16+bank*8192:16+(bank+1)*8192]
            for i in range(8190):
                assert not(q[i]in reader_ops and pc<=int.from_bytes(q[i+1:i+3],'little')<=pc+2)
    sources.extend(Path(p)for p in(
        'tools/audit/arthur_joint_generation_proposal_v1.s',
        'tools/audit/arthur_cache_loader.s','src/megaman_weapons.s',
        'src/bill_native_rare.s','src/level_tiles.s',
        'tools/reference/mega_giant_mario_late_draw_1110.s'))
    return dict(passed=True,parent_SHA256=H(raw),source_reconstructed=[
        'DD Mini tail13B plus AFF0/BFF8 exact','D9 Getsu head80B exact',
        'C2 Tank reservation43B exact','A1 Source17B + Prince31B + DK44B and Donkey edges exact'],
        ingresses=summaries,old_DBG_ranges_used=False,
        source_SHA256={str(p):H(p.read_bytes())for p in sources},
        alias_classification=[
            'A1 B2C7/BEA1 patterns are exact Bill stream bytes, ending before BEA2.',
            'DD AFB9 literal starts SMB2 LDA DDAF,Y, not a bank-tag vector.',
            'D9 BFE0 literals are Arthur op/operand overlaps accessing RAM2 after explicit bank2 map.',
            'FF:F58E indirect-JMP bytes are in DPCM data, not a callable procedure.',
            'Fixed 840A,85CD,9057,908B,F0C6 and E6FF aliases use their typed other-A-bank contracts.'],
        scope='Source ownership and admitted entry/reader closure, not arbitrary indirect-pointer or standalone stack qualification.',
        outputs=0)


qualify = qualify_overlay_ingress

