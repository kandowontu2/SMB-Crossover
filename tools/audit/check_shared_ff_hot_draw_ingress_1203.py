"""Current118B HotDraw source/ingress/table-reader review; no CPU replay.

Uses the historical decoder only as a byte-listing function, never its old
ROM/dependency recipe. The two old residual bytes are admitted only after
the current table-index domain and outside-reader census are checked.
"""
from hashlib import sha256
from pathlib import Path
import re

from py65.devices.mpu6502 import MPU
import compose_shared_ff_hot_draw_1203 as C
import check_shared_draw118_independent_1115 as Decode
import check_shared_tail_residency_1130 as Residency
import prince_cold_header_compact_1130 as Private

ROOT=Path(__file__).resolve().parents[2]
H=lambda q:sha256(q).hexdigest()
COMPOSER='7f036c024b7b7c7f56b63dcedbc1a5aa645f628139c3a0f55afdd26b0a4ad851'
FIXED=(119,120,125,126,127)
inside=lambda t:C.START<=t<C.END
get=lambda raw,bank,pc,n:bytes(raw[C.off(bank,pc):C.off(bank,pc)+n])


def indices(code,pick):
    """Overapproximate every byte input; branch predicates narrow A/X sets."""
    todo=[(C.START,frozenset(range(256)),frozenset(range(256)),None,None)]
    found=set();paths=0
    while todo:
        pc,a,x,z,c=todo.pop()
        if pc==pick:found.update(x);paths+=1;continue
        i=pc-C.START;op,mode=MPU.disassemble[code[i]]
        size=1 if mode in('imp','acc')else 2 if mode in('imm','rel','zpg')else 3
        value=code[i+1]if size==2 else int.from_bytes(code[i+1:i+3],'little')if size==3 else None
        if op=='LDA':a=frozenset((value,))if mode=='imm'else frozenset(range(256));z=('a',0)
        elif op=='LDX':assert mode=='imm';x=frozenset((value,));z=('x',0)
        elif op=='CMP':assert mode=='imm';z=('a',value);c=('a',value)
        elif op=='AND':assert mode=='imm';a=frozenset(q&value for q in a);z=('a',0)
        elif op=='TAX':x=a;z=('x',0)
        elif op=='TXA':a=x;z=('a',0)
        elif op=='TYA':a=frozenset(range(256));z=('a',0)
        elif op in('INX','DEX'):x=frozenset((q+(1 if op=='INX'else-1))&255 for q in x);z=('x',0)
        elif op in('PHP','PHA'):pass
        elif op in('BEQ','BNE','BCC','BCS'):
            origin=c if op in('BCC','BCS')else z;assert origin is not None
            reg,compare=origin;values=a if reg=='a'else x
            predicate=(lambda q:q>=compare)if op in('BCC','BCS')else(lambda q:q==compare)
            take=op in('BEQ','BCS');target=pc+2+(value-256 if value&128 else value)
            for destination,truth in((target,take),(pc+2,not take)):
                narrowed=frozenset(q for q in values if predicate(q)==truth)
                if narrowed:todo.append((destination,narrowed if reg=='a'else a,narrowed if reg=='x'else x,z,c))
            continue
        else:raise AssertionError(('Unexpected classifier opcode',pc,op,mode))
        todo.append((pc+size,a,x,z,c))
    return sorted(found),paths


def table_review(program):
    rows=[]
    for kind,code,symbols,count in(('old',program['old'],program['old_symbols'],9),
                                     ('new',program['new'],program['new_symbols'],10)):
        domain,paths=indices(code,symbols['Pick'])
        assert domain==list(range(12,12+count))
        listing=Decode.listing(code,C.START,[C.START]);loads=[]
        for row in listing:
            b=bytes.fromhex(row['bytes'])
            if b[0]==0xbd:
                base=int.from_bytes(b[1:],'little');loads.append((row['pc'],base))
        tables=[symbols[name]for name in('TargetLo','TargetHi','TargetBank')]
        assert [base+12 for _,base in loads]==tables
        assert all(base+max(domain)==table+count-1 for (_,base),table in zip(loads,tables))
        assert tables[2]+count==C.START+(116 if kind=='old'else 117)
        rows.append(dict(kind=kind,possible_X=domain,abstract_paths=paths,
            reader_PC_and_base=loads,table_starts=tables,table_entries=count,
            last_effective_address=max(base+max(domain)for _,base in loads)))
    assert program['old'][116:]==bytes.fromhex('d9fc')
    assert rows[0]['last_effective_address']==0xb517
    assert rows[1]['last_effective_address']==0xb518 and program['new'][-1]==0xea
    listing=Decode.listing(program['new'],C.START,[C.START])
    assert not any(MPU.disassemble[bytes.fromhex(q['bytes'])[0]][0]in('LDY','TAY','INY','DEY')for q in listing)
    assert program['targets'][2]==(0xd7,0xb026)
    return dict(passed=True,rows=rows,old_unread_residual=[0xb518,0xb519],
        old_residual_bytes='d9fc',new_FF_bank_byte=0xb518,new_unread_pad=0xb519,
        new_Y_register_writers=[],raw33_row_retained=[0xd7,0xb026],FF_row=[0xbe,0xb406])


def bytes_of_source(source):
    result=bytearray()
    for line in source.splitlines():
        code=line.split(';',1)[0].strip()
        if code.startswith('.byte'):
            result.extend(int(q.strip().replace('$','0x'),0)for q in code[5:].split(','))
    return bytes(result)


def c_aliases(raw,bundle):
    rows=[]
    for bank in range(128):
        q=get(raw,bank,0xa000,8192)
        for i in range(8190):
            t=q[i+1]|q[i+2]<<8
            if q[i]in(0x20,0x4c,0x6c)and C.START+8192<=t<C.END+8192:rows.append((bank,0xa000+i,q[i],t))
    assert {bank for bank,pc,op,target in rows}=={21,22,36,40,41,55,56,57,60,95,97,101,110,118}
    assets={40:'audio/expanded/playlist-01.bin',41:'audio/expanded/playlist-02.bin',
        55:'audio/expanded/playlist-10.bin',56:'audio/expanded/playlist-11.bin',
        57:'audio/expanded/playlist-12.bin',101:'audio/full-roster/full-01.bin',110:'audio/full-roster/full-0a.bin'}
    asset_spans=[]
    for bank,path in assets.items():
        source=(ROOT/path).read_bytes();length=0x174d if bank==57 else 8192
        assert get(raw,bank,0xa000,length)==source[:length],(bank,path)
        assert all(pc-0xa000+3<=length for b,pc,op,target in rows if b==bank)
        asset_spans.append(dict(bank=bank,source=path,bytes=length,SHA256=H(source[:length])))
    orbit=(ROOT/'src/bill_flare_lifetime.inc').read_text().split('.segment "BILL_ORBIT_4"',1)[1].split('.popseg',1)[0]
    data=bytes_of_source(orbit);at=C.off(21,0xcf8a)
    assert len(data)==4096 and raw[at:at+len(data)]==data
    assert at<=C.off(21,0xb6c7)<at+len(data)
    assert get(raw,22,0xbc83,7)==bytes.fromhex('c919d04cadd47f')
    assert C.T.W.address(bundle,'SophiaRatioSelect')==0xd4b6
    assert C.T.W.location(bundle,'SophiaRatioSelect')==C.off(36,0xd4b6)
    assert get(raw,36,0xcbf9,3)==bytes.fromhex('4cb6d4')
    sophia=(ROOT/'src/sophia_math.s').read_text()
    assert '.segment "XG_SOPHIA_GFX"'in sophia and 'jmp ::SophiaRatioSelect'in sophia
    # Current A294 is the high operand byte of INC RgShotAge,X. The old
    # symbol snapshot's nearby weapon-table positions are not current code.
    assert C.T.W.address(bundle,'RgShotAge')==0x6cd9
    assert C.T.W.address(bundle,'SsHitTimer')==0x7dd4
    assert get(raw,60,0xa292,6)==bytes.fromhex('fed96cbdd47d')
    weapons=(ROOT/'src/remaining_weapons.s').read_text()
    assert 'Active:\n  inc RgShotAge,x'in weapons
    assert get(raw,95,0xa03b,5)==bytes.fromhex('2920d0d4a9')
    # Native E1's relocated audio calls its own C97 code, not C66. Its
    # virtual source reader changes only A; C97 remains the executing view.
    assert C.T.W.address(bundle,'RdaUpperStart')==0xc480
    assert C.T.W.location(bundle,'RdaUpperStart')==C.off(97,0xc480)
    rda=(ROOT/'src/rogue_dawn_audio_reader_v6.s').read_text()
    assert '.segment "ROGUE_AUDIO_DRIVER_C97"'in rda and '$5116'not in rda
    assert get(raw,118,0xbfe4,6)==bytes.fromhex('201fb64cbbd4')
    s2=(ROOT/'src/smb2_roster_render.s').read_text()
    assert 'lda #80|$80\n sta CurrentBankC\n sta $5116'in s2
    assert C.T.W.address(bundle,'S2MenuNameC')==0xd4bb
    assert C.T.W.location(bundle,'S2MenuNameC')==C.off(80,0xd4bb)
    doki=(ROOT/'tools/reference/doki_current_draw_v1.s').read_text()
    assert 'jsr S2GraphicsBank\n jmp S2MenuNameC'in doki
    return dict(passed=True,control_aliases=rows,
        classifications={'21':'Exact4096B Bill orbit data','22':'BNE displacement4C followed by LDA7FD4',
            '36':'JMP SophiaRatioSelect within executing own C36 segment',
            '40/41/55/56/57/101/110':'Exact immutable source music assets',
            '60':'High operand6C of actualINC6CD9,X then LDA7DD4,X','95':'AND#20 then BNE displacementD4',
            '97':'Same C97 relocated audio source, A-only virtual source mapping',
            '118':'S2GraphicsBank maps C80 before S2MenuNameC'},asset_paths=list(assets.values()),
        exact_music_views=asset_spans,exact_orbit4_view=dict(at=at,bytes=len(data),SHA256=H(data)),
        bank57_note='Only unchanged source stream prefix0..174C is used for the two aliases; the later current overlay is not called music/data by this review.')


def e_domain(raw):
    direct=[];indexed=[]
    for bank in range(128):
        q=get(raw,bank,0xa000,8192)
        for i in range(8190):
            at=q[i+1]|q[i+2]<<8
            if at==0x5117 and q[i]in(0x8d,0x8e,0x8c):direct.append((bank,i))
            if q[i]in(0x9d,0x99)and 0x5018<=at<=0x5117:indexed.append((bank,i,at,q[i]))
    assert direct==Residency.E_STORES and indexed==Residency.INDEXED_ALIASES
    for bank,i in direct:
        code=get(raw,bank,0xa000+i-2,5)
        if(bank,i)==(74,0x1b93):
            assert get(raw,74,0xbb8e,10)==bytes.fromhex('ad7f6f09808d1751297f')
        else:assert code==bytes.fromhex('a9fd8d1751'if(bank,i)==(125,0x1b61)else'a9ff8d1751')
    assert get(raw,74,0xbc71,8)==bytes((120,120,120,119,120,120,119,119))
    assert get(raw,74,0xb49a,6)==bytes.fromhex('a000c84a90fc')
    for target,expected in {
        0xbb6e:[0xb18e,0xb493,0xb4b9,0xb4be,0xb5a1,0xb5a6,0xb5d9,0xbba6],
        0xbba3:[0xb259,0xb25e,0xb46f,0xb474,0xb5de],0xbb5d:[0xb4a9]}.items():
        q=get(raw,74,0xa000,8192)
        assert [0xa000+i for i in range(8190)if q[i]in(0x20,0x4c)
                and int.from_bytes(q[i+1:i+3],'little')==target]==expected
    assert get(raw,1,0xb50c,256)==bytes(((i*56210)>>8)&255 for i in range(256))
    assets={43:'audio/expanded/playlist-04.bin',44:'audio/expanded/playlist-05.bin',
        49:'audio/expanded/playlist-0a.bin',56:'audio/expanded/playlist-11.bin',
        101:'audio/full-roster/full-01.bin',102:'audio/full-roster/full-02.bin',
        107:'audio/full-roster/full-07.bin'}
    for bank,path in assets.items():assert get(raw,bank,0xa000,8192)==(ROOT/path).read_bytes()
    return dict(passed=True,current_native_writer_census=direct,indexed_data_aliases=indexed,
        admitted_E_physical_banks=[119,120,125,127],changed_physical66_not_an_E_view=True,
        publishers='FF reset/stop; FD CV3 manager; fresh SMB2 mask lookup119/120 before PendingBank publication. All current writers and helper ingress remain exact.',
        scope='Retained initialized source residency/noncorrupt pointer and nonnested ISR contract; no arbitrary synthesized mapper-store theorem.',
        asset_paths=list(assets.values()))


def qualify(raw,candidate=None):
    raw=bytes(raw);assert H(raw)==C.PARENT
    assert H(Path(C.__file__).read_bytes())==COMPOSER
    image=C.compose(raw);program=C.program();bundle=C.T.W.Symbols.bundle()
    if candidate is not None:assert bytes(candidate)==image
    assert C.inverse(image,raw)==raw
    assert C.T.W.address(bundle,'HotNewCharacterDraw')==C.START
    assert C.T.W.location(bundle,'HotNewCharacterDraw')==C.off(66,C.START)
    assert C.T.W.address(bundle,'ThSharedDrawHot')==C.END
    at=C.off(66,C.START);assert raw[at:at+118]==program['old']
    tables=table_review(program);q=get(raw,66,0xa000,8192)
    words=[0xa000+i for i in range(8191)if inside(int.from_bytes(q[i:i+2],'little'))]
    assert words==[0xaabd,0xab01,0xb456,0xb480,0xb4e0,0xb4e6,0xb4ec,0xb536,
        0xb54a,0xb598,0xb84e,0xbc9a,0xbcfb,0xbd5f]
    near=[];relative=[];indexed=[];far=[];public=[];tagged=[];fixed=[];ce=[]
    for bank in range(128):
        chunk=get(raw,bank,0xa000,8192)
        for i in range(8190):
            pc=0xa000+i;t=chunk[i+1]|chunk[i+2]<<8;op,mode=MPU.disassemble[chunk[i]]
            if bank in(66,*FIXED)and chunk[i]in(0x20,0x4c,0x6c)and inside(t):near.append((bank,pc,chunk[i],t))
            if bank==66 and chunk[i]in(16,48,80,112,144,176,208,240):
                d=pc+2+(chunk[i+1]-256 if chunk[i+1]&128 else chunk[i+1])
                if inside(d)and not inside(pc):relative.append((pc,d))
            if bank==66 and mode in('abx','aby')and t<C.END and t+255>=C.START:indexed.append((pc,t))
            if bank in FIXED and mode in('abs','abx','aby','ind')and inside(t):fixed.append((bank,i,chunk[i],t))
            if bank in(66,*FIXED)and mode in('abs','abx','aby','ind')and C.START+8192<=t<C.END+8192:ce.append((bank,i,chunk[i],t))
            if chunk[i+2]==0xc2 and inside(chunk[i]|chunk[i+1]<<8):tagged.append((bank,pc))
        for i in range(8176):
            if(chunk[i]==chunk[i+5]==chunk[i+10]==0xa9 and chunk[i+2:i+5]==bytes.fromhex('8d6c01')
               and chunk[i+7:i+10]==bytes.fromhex('8d6d01')and chunk[i+11]==0xc2
               and inside(chunk[i+1]|chunk[i+6]<<8)):far.append((bank,0xa000+i))
    assert near==[(66,0xb549,0x4c,C.START)]and not relative and not far and not ce
    assert fixed==[(126,0xeb4,0x0d,0xb506)]
    assert get(raw,126,0x8eb0,8)==bytes.fromhex('9d0b069d0d06b565')
    assert indexed==[(0xb3ff,0xb41d),(0xb405,0xb426),(0xb40b,0xb42f),
        (0xb4df,0xb4f1),(0xb4e5,0xb4fa),(0xb4eb,0xb503),(0xbcf0,0xb3bd),(0xbcfa,0xb4bd)]
    assert 0xb42f+20<C.START
    assert get(raw,66,0xbcf8,13)==bytes.fromhex('4ca1bdbdb404c911f0034ca1bd')
    assert get(raw,66,0xbcee,8)==bytes.fromhex('4ca1bdbdb304c93f')
    assert tagged==[(92,0xbcf9)]
    upper=(ROOT/'src/rogue_dawn_audio_upper_raw_v4.s').read_text()
    page=upper.split('; Original49 page14\n',1)[1].split('; Original49 page',1)[0]
    data=bytes_of_source(page);assert len(data)==256 and get(raw,92,0xbc00,256)==data
    assert data[0xf9:0xfc]==bytes.fromhex('eab4c2')
    pub=get(raw,79,0xa000,8192)
    for row in range(144):
        ix=pub[0x1975+row];target=pub[0x18e5+row]|pub[0x1a05+ix]<<8
        if pub[0x1a33+ix]==0xc2 and inside(target):public.append(row)
    assert not public
    chunks=Private.extract(raw)[0]
    assert not any(chunk[i+2]==0xc2 and inside(chunk[i]|chunk[i+1]<<8)
                   for chunk in chunks for i in range(len(chunk)-2))
    rda=[]
    for kind,n,bo,ho in Residency.RDA_TABLES:
        for row in range(n):
            if raw[bo+row]&127==66 and raw[ho+row]&31 in(20,21):rda.append((kind,row))
    assert not rda
    aliases=c_aliases(raw,bundle);e=e_domain(raw)
    # Whole other banks/CHR/tail remain exactly unchanged, including every
    # existing owning/public authentication path and raw33's D7 special row.
    assert raw[:at]==image[:at]and raw[at+118:]==image[at+118:]
    paths=(__file__,C.__file__,Decode.__file__,Residency.__file__,Private.__file__,C.SOURCE,
        'src/hot_render_gate.s','tools/reference/thomas_hot_render_1031_v3.s',
        'src/sophia_math.s','src/remaining_weapons.s','src/little_mac_combat.s',
        'src/ryu_source_head.s','src/rogue_dawn_audio_reader_v6.s',
        'src/rogue_dawn_audio_reader_native_v6.inc','src/rogue_dawn_audio_upper_raw_v4.s',
        'src/smb2_roster_render.s','tools/reference/doki_current_draw_v1.s',
        'src/expanded_music.inc','src/bill_flare_lifetime.inc','src/smb2_roster_audio.s',
        'src/smb2_roster_audio_native.inc','src/cv3_dmc_complete.s','src/reset.s',
        *aliases['asset_paths'],*e['asset_paths'])
    return dict(passed=True,source_CPU_only=True,Mesen=False,output_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),full_owned_frontend=[C.START,C.END],
        current_source_used=116,current_residual_owned=2,new_used=117,table_bounds=tables,
        same_bank_word_patterns=words,preserved_near_entry=near,external_relative=[],
        indexed_overlap_leads=indexed,protected_HotGraphics_maximum=0xb443,
        public144_private4_canonical_far_interiors=[],RDA224_changed_pages=[],
        fixed_operand_alias=fixed,C_window=aliases,E_window=e,
        tagged_literal_data=dict(bank=92,PC=0xbcf9,source_page=20,SHA256=H(data)),
        unchanged_ThShared108_SHA256=H(raw[at+118:at+226]),
        full_BE_FC_D7_and_all_other_ROM_bytes_exact=True,
        scope='Current source-owned coherent mapper/entry graph; same-address other-family C code and declared music/pixel/virtual-ROM data are not interpreted as frontend entries. Normal nonwrapped SFC ABI retained. No arbitrary corrupt/dynamically invented code pointer or mapper state theorem. Full callback/retired-stack/IRQ-NMI behavior belongs to the primary checker.',
        bindings={str(Path(p).resolve().relative_to(ROOT)).replace('\\','/'):H(Path(p).read_bytes())for p in paths})


qualify_ingress=qualify
