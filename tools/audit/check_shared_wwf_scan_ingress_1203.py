"""Read-only complete WWF LateCore reflow/reader and outer-frame review.

This supplements the produced-tag range theorem. It does not qualify the
candidate's callback or interrupt continuations, and admits no fabricated raw
Core call, arbitrary mapper, corrupt pointer or dynamically invented entry.
No image or generated receipt is written.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from py65.devices.mpu6502 import MPU
import compose_shared_wwf_scan_used_1203 as C
import check_shared_wwf_oam_writer_domains_1202 as Imported
import check_shared_tail_residency_1130 as Residency

ROOT=Path(__file__).resolve().parents[2]
H=lambda q:sha256(q).hexdigest()
READS={'abs','abx','aby','ind'}
BRANCH={0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0}
inside=lambda pc:C.START<=pc<C.END
off=lambda bank,pc:16+(bank&127)*8192+(pc&8191)


def get(raw,bank,pc,n):
    at=off(bank,pc);return bytes(raw[at:at+n])


def packet_census(parts):
    result={}
    for name,q,base in zip(('A1','C2','A3'),parts[:3],(0xa000,0xc000,0xc000)):
        near=[];words=[];reads=[];indexed=[];relative=[]
        for i in range(len(q)-2):
            if name=='C2'and inside(base+i):continue
            target=q[i+1]|q[i+2]<<8;op,mode=MPU.disassemble[q[i]]
            if inside(target):
                if q[i]in(0x20,0x4c,0x6c):near.append((base+i,q[i],target))
                elif mode in READS:reads.append((base+i,q[i],target))
            if inside(q[i]|q[i+1]<<8):words.append(base+i)
            if mode in('abx','aby')and target<C.END and target+255>=C.START:
                indexed.append((base+i,q[i],target))
            if q[i]in BRANCH:
                target=base+i+2+(q[i+1]-256 if q[i+1]&128 else q[i+1])
                if inside(target):relative.append((base+i,q[i],target))
        result[name]=dict(near=near,word_offsets=words,absolute_like=reads,
                          indexed_full256_overlap=indexed,relative=relative)
    assert result['A1']==dict(near=[],word_offsets=[0xa40e],
        absolute_like=[(0xa40d,0xae,0xdfbf)],indexed_full256_overlap=[],relative=[])
    assert result['A3']==dict(near=[],word_offsets=[],absolute_like=[],indexed_full256_overlap=[],relative=[])
    assert result['C2']==dict(near=[],word_offsets=[],absolute_like=[],relative=[],
        indexed_full256_overlap=[(0xdec4,0x9d,0xde9c),(0xdecd,0xbd,0xde9c),
                                 (0xdee6,0x9d,0xde9c),(0xdf03,0xb9,0xdf1c)])
    q=parts[1]
    for pc,code in ((0xdec0,'a900a2239d9cdeca10fa60'),
        (0xdecb,'a217bd9cde9d8705ca10f760'),(0xdee1,'a217bd87059d9cde'),
        (0xdefd,'bd87052903a8b91cdf'),(0xdf1c,'01020408')):
        value=bytes.fromhex(code);assert q[pc&8191:(pc&8191)+len(value)]==value
    assert 0xde9c+35<C.START and 0xdf1c+3<C.START
    return result


def core_boundaries(code):
    sizes={'imp':1,'acc':1,'imm':2,'zpg':2,'zpx':2,'zpy':2,'inx':2,'iny':2,
           'rel':2,'abs':3,'abx':3,'aby':3,'ind':3}
    heads={};offset=0
    while offset<len(code):
        op,mode=MPU.disassemble[code[offset]];assert op!='???',(offset,code[offset])
        size=sizes[mode];heads[C.START+offset]=(op,mode,size)
        offset+=size
    assert offset==C.END-C.START
    branches=[];calls=[]
    for pc,(op,mode,size)in heads.items():
        i=pc-C.START
        if mode=='rel':
            target=pc+2+(code[i+1]-256 if code[i+1]&128 else code[i+1])
            assert target in heads,(pc,target);branches.append((pc,target))
        if op=='JSR':calls.append((pc,int.from_bytes(code[i+1:i+3],'little')))
    assert [target for pc,target in calls]==[0xdecb,0xbbad,0xbc06]
    assert not any(op=='JMP'for op,mode,size in heads.values())
    return dict(instruction_heads=len(heads),relative_edges=branches,unchanged_leaf_calls=calls)


def qualify(raw,candidate=None):
    raw=bytes(raw);assert H(raw)==C.PARENT
    image=C.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    assert C.inverse(image,raw)==raw
    parts=C.Prior.packet(raw);assert tuple(map(H,parts))==C.PACKETS
    assert parts[1][C.START&8191:C.END&8191]==C.Prior.program()[0]
    census=packet_census(parts)
    flow=core_boundaries(C.program()['code'])
    restore_attributes=parts[1][0x1ecb:0x1ed7]
    # Exact leaf is LDX23; LDA DE9C,X; STA0587,X; DEX/BPL; RTS.
    assert restore_attributes==bytes.fromhex('a217bd9cde9d8705ca10f760')
    palette=(ROOT/'tools/reference/wwf_hogan_palette_v4.s').read_text()
    leaf=palette.split('WfP1RestoreAttributes:\n',1)[1].split('WfP1Early:',1)[0]
    assert leaf.strip()=='ldx #23\n:lda WfP1SavedAttributes,x\n sta SprObject_SprAttrib,x\n dex\n bpl :-\n rts'
    assert 0xde9c+23==0xdeb3<0xdeb7
    # The only A1 lookalike crosses JMP(BFAE)'s operand and the following
    # sixteen-word imported audio command table. It is not LDX DFBF.
    built=[];assemble=Imported.Asm.assemble
    def capture(*args,**kwargs):
        result=assemble(*args,**kwargs);built.append(result);return result
    with patch.object(Imported.Asm,'assemble',capture):audio=Imported.qualify_imported(raw)
    assert len(built)==1
    assert any(i['pc']==0xa40c and i['op']=='JMP'and i['mode']=='ind'
               and i['operand']==0xbfae for i in built[0]['instructions'])
    assert built[0]['symbols']['WfAudio_E5E9']==0xa40f
    assert not any(i['pc']==0xa40d for i in built[0]['instructions'])
    # Other word-shaped values are in the immutable metadata/body data
    # packets, not executable/table-to-code entries of the selected code.
    data_words={name:sum(inside(int.from_bytes(q[i:i+2],'little'))
        for i in range(len(q)-1))for name,q in zip(('metadata','bodies'),parts[3:])}
    assert data_words=={'metadata':0,'bodies':50}
    native=[]
    for bank in(96,119,120,125,126,127):
        q=get(raw,bank,0xa000,8192)
        for i in range(8190):
            op,mode=MPU.disassemble[q[i]];target=q[i+1]|q[i+2]<<8
            if mode in READS and inside(target):native.append((bank,i,q[i],target))
    expected=[(96,0x1a40,0x20,0xdf20),(96,0x1e28,0xbd,0xdf7a),
        (96,0x1f11,0xbd,0xdf92),(96,0x1f16,0xbd,0xdf93),
        (96,0x1f26,0x20,0xdf62),(96,0x1f58,0x20,0xdf62),(96,0x1f5b,0x4c,0xdf29)]
    assert native==expected
    assert get(raw,96,0xba34,18)==bytes.fromhex('2079a9900dad29ddc9a7d0062020df4c41b9')
    loader=(ROOT/'tools/reference/wwf_roster_cold_v1.s').read_text()
    meta=loader.split('WfLoadRosterMeta:\n',1)[1].split('WfMetaSource:',1)[0]
    assert loader.split('WfLoadRosterMeta:',1)[0].endswith('.segment "WF_ROM_C"\n')
    assert 'sta CurrentBank\n sta $5115' in meta
    assert 'sta CurrentBankC'not in meta and '$5116'not in meta
    # All remaining native E0 references execute in its own C96 alias:
    # CHR-source table DF7A and loader DF29/DF62/DF92/DF93. The loader maps
    # only A2 for its destination, so these do not see selected C2 code.
    far=[];public=[]
    for bank in range(128):
        q=get(raw,bank,0xa000,8192)
        for i in range(8176):
            if(q[i]==q[i+5]==q[i+10]==0xa9 and q[i+2:i+5]==bytes.fromhex('8d6c01')
               and q[i+7:i+10]==bytes.fromhex('8d6d01')and q[i+11]==2
               and inside((q[i+1]|q[i+6]<<8)|0x2000)):
                far.append((bank,i))
    p=get(raw,79,0xa000,8192)
    for row in range(144):
        index=p[0x1975+row];target=p[0x18e5+row]|p[0x1a05+index]<<8
        if p[0x1a33+index]==2 and inside(target|0x2000):public.append(row)
    assert not far and not public
    # The source copier reads changed CHR pages by the authenticated loader;
    # RDA's 224 descriptors address native PRG pages, never this CHR packet.
    cookie_views=[]
    for kind,count,bt,ht in Residency.RDA_TABLES:
        for row in range(count):
            for at in range(C.Prior.COOKIE_AT,C.Prior.COOKIE_AT+96):
                if(raw[bt+row]&127==(at-16)//8192 and
                   raw[ht+row]&31==((at-16)&8191)>>8):cookie_views.append((kind,row,at))
    assert not cookie_views
    # Outer SaveRuntime captures original P/A/X/Y before Core. The retained
    # BA43 JMP restores every saved field before Y/X/A/P are popped. No new
    # internal Y or transient status is a public return value.
    save=get(raw,96,0xba08,66);restore=get(raw,96,0xb941,46)
    assert save[:6]==bytes.fromhex('08488a489848')
    assert get(raw,96,0xba40,6)==bytes.fromhex('2020df4c41b9')
    assert restore[-7:]==bytes.fromhex('68a868aa682860')
    paths=(__file__,C.__file__,Imported.__file__,Residency.__file__,
        ROOT/'tools/reference/wwf_hogan_palette_v4.s',ROOT/'tools/reference/wwf_hogan_runtime_v13.s',
        ROOT/'tools/reference/wwf_roster_cold_v1.s',ROOT/'tools/reference/wwf_first_hogan_owner_v2.s')
    return dict(passed=True,source_CPU_only=True,Mesen=False,output_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),full_reflow=[C.START,C.END],
        packet_census=census,new_internal_control=flow,
        packet_index_bounds={'Acquire':35,'SaveRestoreAttributes':23,'Bits':3},
        RestoreAttributes_leaf=dict(bytes=restore_attributes.hex(),read_range=[0xde9c,0xdeb3],
            write_range=[0x587,0x59e],calls=[],Visible_DEB7_read=False,
            consequence='Moving Visible=0 before this leaf cannot affect any leaf read/output, including arbitrary stale Visible values.'),
        imported_audio_instruction_heads=audio['instructions'],A1_word_alias='JMP(BFAE) operand followed by command data atA40F',
        immutable_asset_word_patterns=data_words,native_numeric_C_aliases=native,
        RAM2_canonical_far_entries=far,public144_entries=public,RDA224_cookie_views=cookie_views,
        outer_saved_frame=dict(save_SHA256=H(save),restore_SHA256=H(restore),
            Core_call=0xba40,return_PC=0xba43,restoration='Original Y/X/A/P pop before RTS; no Core A/Y/P consumer'),
        IRQ_NMI_continuations_qualified_here=False,
        limits='Initialized authenticated WWF packet and declared source callers. Not arbitrary raw Core/SMC/pointer invocation. Reordered Visible/Epoch publication and intermediate ISR/private footer lifetimes require the separate callback/interrupt proof.',
        bindings={str(Path(p).resolve().relative_to(ROOT)).replace('\\','/'):H(Path(p).read_bytes())for p in paths})


qualify_ingress=qualify
