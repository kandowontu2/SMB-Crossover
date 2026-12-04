"""Current C38 decoder entry/data ownership for the field0 reflow.

Fresh raw candidates are classified by actual instruction heads, source data
and admitted bank views. This is not arbitrary mapper/pointer injection proof.
No CPU cases, ROM writer or independent output artifact.
"""
import json
from pathlib import Path
import re

from py65.devices.mpu6502 import MPU
import compose_shared_music_long_match_1204 as C
import check_shared_tail_residency_1130 as R
import prince_cold_header_compact_1130 as Private

ROOT=C.ROOT
START,END=0xc858,0xcb76
FIXED=(43,119,120,125,126,127)
get=lambda raw,b,p,n:raw[C.off(b,p):C.off(b,p)+n]


def parent():
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    if C.H(raw)==C.PARENT:return raw
    import compose_shared_sonic_point_read_1204 as Sonic
    assert C.H(raw)==Sonic.CANDIDATE and Sonic.PARENT==C.PARENT
    return Sonic.inverse(raw)


def source_bytes(text):
    out=bytearray()
    for line in text.splitlines():
        code=line.split(';',1)[0].strip()
        if code.startswith('.byte'):
            out.extend(int(q.strip().replace('$','0x'),0)for q in code[5:].split(','))
    return bytes(out)


def macro_graph(raw):
    _,v2=C.authority()
    proof=C.Encoder.macro_funding(raw,v2['records'])
    assert proof['transitively_reachable']==221
    p=C.program()
    assert len(p['macro_records_old'])==222
    assert proof['sole_unreached_macro']['id']==248
    # Index bounds are encoded by the bytecode grammar: IDs32..253, excluding
    # 254 frame and255 terminal. Actual transitive graph excludes248 as well.
    assert 'cmp #$fe' in (ROOT/'src/expanded_audio.s').read_text().lower()
    return proof


def census(raw):
    near=[];read=[];relative=[];far=[];tagged=[]
    for bank in(38,*FIXED):
        q=get(raw,bank,0xa000,8192)
        base=0xc000 if bank==38 else 0x8000 if bank==126 else 0xe000
        for i in range(8190):
            pc=base+i;op,mode=MPU.disassemble[q[i]];v=q[i+1]|q[i+2]<<8
            if q[i]in(0x20,0x4c,0x6c)and START<=v<END:near.append((bank,pc,q[i],v))
            if mode in('abs','abx','aby','ind')and op not in('JSR','JMP')and v<END and v+(255 if mode in('abx','aby')else 0)>=START:
                read.append((bank,pc,op,mode,v))
            if bank==38 and mode=='rel'and not START<=pc<END:
                target=pc+2+(q[i+1]-256 if q[i+1]&128 else q[i+1])
                if START<=target<END:relative.append((pc,target))
    # Current canonical FarCallCommon publisher, including raw CHR source.
    domains=[('PRG',raw[16:1048592]),('CHR',raw[1048592:])]
    domains += [(f'Private{i}',bytes(q))for i,q in enumerate(Private.extract(raw)[0])]
    prefix=bytes.fromhex('8d6c01a9')
    for name,q in domains:
        for i in range(len(q)-14):
            if(q[i]==q[i+5]==q[i+10]==0xa9 and q[i+2:i+6]==prefix
               and q[i+7:i+10]==bytes.fromhex('8d6d01')and q[i+11]==0xa6
               and START<=q[i+1]+256*q[i+6]<END):far.append((name,i))
    for bank in range(128):
        q=get(raw,bank,0xa000,8192)
        for i in range(8190):
            if q[i+2]==0xa6 and START<=q[i]|q[i+1]<<8<END:tagged.append((bank,0xa000+i))
    return near,read,relative,far,tagged


def qualify(raw,candidate=None):
    raw=bytes(raw);assert C.H(raw)==C.PARENT
    image=C.compose(raw)if candidate is None else bytes(candidate)
    assert C.inverse(image)==raw and C.H(image)==C.CANDIDATE
    p=C.program();near,reads,relative,far,tagged=census(raw)
    assert not relative and not far
    heads={q['pc']:q for q in C.listing(p['old_code'],START)}
    frame,_=C.frame_heads(p['old_frame'],0xc1c2)
    family={q['pc']:q for q in C.listing(get(raw,38,0xcbc4,0xcbe8-0xcbc4),0xcbc4)}
    assert not any(q['mode']in('abs','abx','aby','ind')and q['op']not in('JSR','JMP')
        and q['operand']<END and q['operand']+(255 if q['mode']in('abx','aby')else 0)>=START
        for q in list(heads.values())+list(frame.values())+list(family.values()))
    external=[r for r in near if not(r[0]==38 and START<=r[1]<0xcbc4)]
    assert external==[(38,0xc211,0x4c,0xc956),(38,0xc214,0x4c,0xc9f6),
        (38,0xc217,0x20,0xcb03),(38,0xc21e,0x4c,0xc989),(38,0xc225,0x4c,0xcadd),
        (38,0xc2ba,0x4c,0xca57),(38,0xdaea,0x20,0xca62),(43,0xfa34,0x4c,0xc900),
        (126,0x806b,0x4c,0xc999),(126,0x8ef6,0x20,0xca99),(126,0x9a0d,0x4c,0xc858)]
    assert [r[1]for r in external[:6]]==[r['PC']for r in p['frame_edits']]
    # Complete genuine local code targets are instruction heads and are all
    # independently relinked by the unchanged instruction-identity protocol.
    assert all(t in heads for b,pc,op,t in near if b==38 and pc in heads)
    assert get(raw,126,0x8ef5,5)==bytes.fromhex('692099ca00')
    assert get(raw,126,0x806b,3)==bytes.fromhex('4c99c9')
    assert get(raw,116,0xc999,1)==b'\xb0'
    cfg=(ROOT/'smb1base-mmc5-expanded.cfg').read_text().replace(' ','')
    assert 'NMI_VRAM_FAST:load=X5_NEW_74' in cfg
    assert 'XG_AUDIO:load=XG_AUDIO_MEM' in cfg and 'BILL_ORBIT_2:load=XG_AUDIO_MEM' in cfg
    assert 'jmp FastNmiVramCopy' in (ROOT/'src/reset.s').read_text()
    orbit=source_bytes((ROOT/'src/bill_flare_lifetime.inc').read_text().split('.segment "BILL_ORBIT_2"',1)[1].split('.popseg',1)[0])
    assert len(orbit)==5120 and get(raw,38,0xcbe8,5120)==orbit
    plo=C.Encoder.V1.Current.Data.new_streams()['PENTAROU','loop'][0]
    assert len(plo)==1471 and get(raw,43,0xf838,len(plo))==plo
    # Every apparent reader from C38 is either an operand or one of these
    # immutable tables; every genuine head has already been excluded above.
    for b,pc,op,mode,v in reads:
        if b!=38:continue
        if 0xcbe8<=pc<0xdfe8:continue
        if pc<0xc1c2:assert pc==0xc17c;continue
        mapping=frame if pc<0xc2f4 else heads if pc<0xcbc4 else family
        assert pc not in mapping,(pc,op,mode,v)
    fixed_heads={
        0x833c:'de7d07',0x83f5:'201985',0x850a:'9dbc05',0x87f8:'9d7d07',
        0x905c:'adee5f',0x92a8:'adae68',0x9922:'b00d',
        0x9a30:'ed5906',0x9a43:'f95906',0x9c3a:'4c439d'}
    containing={0x833d:0x833c,0x83f6:0x83f5,0x850b:0x850a,0x87f9:0x87f8,
        0x905d:0x905c,0x92a9:0x92a8,0x9923:0x9922,0x9a31:0x9a30,
        0x9a44:0x9a43,0x9c3c:0x9c3a}
    for pc,enc in fixed_heads.items():assert get(raw,126,pc,len(bytes.fromhex(enc)))==bytes.fromhex(enc)
    for b in FIXED:
        if b==126:continue
        assert get(raw,b,0xe85b,8)==bytes.fromhex('a20b9dde6bca10fa')
        assert get(raw,b,0xf107,3)==bytes.fromhex('4c01b9')
        assert get(raw,b,0xfe3d,3)==bytes.fromhex('4cbcbc')
    # FD:FAF7..FB8A is the CV3 manager overlay, not Bass sample data.
    # The apparent EOR C971,X starts inside LDA Cv3DmcPriority=$715D.
    assert get(raw,125,0xfb29,5)==bytes.fromhex('ad5d71c905')
    assert 'lda Cv3DmcPriority\n cmp #5' in (ROOT/'src/cv3_dmc_complete.s').read_text()
    sample_path=ROOT.parent/'mario in kid icarus/vendor/smb2/src/music/dpcm-samples.asm'
    samples={};label=None
    for line in sample_path.read_text().splitlines():
        code=line.split(';',1)[0].strip()
        if re.match(r'^DPCMSampleData_[A-Za-z0-9_]+:$',code):label=code[:-1];samples[label]=bytearray()
        if label and code.startswith('.db '):samples[label].extend(int(q.strip().replace('$','0x'),0)for q in code[4:].split(','))
    window=get(raw,119,0xfdcf,24)
    origins=[(name,bytes(blob).find(window))for name,blob in samples.items()if window in blob]
    assert len(origins)==1,('Actual SMB2 DPCM read-like bytes',origins)
    extra={(43,0xf8cf),(119,0xfdd7),(125,0xfb2a)}
    for b,pc,op,mode,v in reads:
        if b==38:continue
        if b==126:assert pc in containing;continue
        assert (b,pc)in extra or pc in(0xe85e,0xf109,0xfe3f),(b,hex(pc),op,v)
    expected_tagged=[(1,0xb599),(6,0xa665),(36,0xb11a),(53,0xa2c9),(63,0xa617),
        (65,0xa6ef),(102,0xb20f),(102,0xbc5d),(108,0xaccd),(115,0xa6c2),(124,0xa6b8)]
    assert tagged==expected_tagged
    assert get(raw,1,0xb50c,256)==bytes(((i*56210)>>8)&255 for i in range(256))
    assert get(raw,6,0xa665,3)==bytes.fromhex('20cba6')
    assert get(raw,63,0xa617,3)==bytes.fromhex('4cc9a6')
    assert get(raw,65,0xc6ed,7)==bytes.fromhex('bd1801c9a6d014')
    assert get(raw,124,0xa6b8,3)==bytes.fromhex('b9c9a6')
    for b in(53,102,108):assert get(raw,b,0xa000,8192)==C.old_music(C.off(b,0xa000),C.off(b,0xa000)+8192)
    # The last full-roster source asset is only405B; the following live bytes
    # are Mike's native driver. This is its same-A-bank JMP, not a far tag.
    assert get(raw,115,0xa6c2,3)==bytes.fromhex('4ccaa6')
    assert 'StNativeFromFamily:' in (ROOT/'src/mike_native_music.s').read_text()
    sophia=(ROOT/'src/sophia_math.s').read_text()
    assert 'QuarterLo:' in sophia and 'QuarterHi:' in sophia
    # This tagged triple sits in the exact 512-entry quarter-square high table,
    # not an executable pointer. Arbitrary8-bit indexed readers remain in it.
    table=bytes(((i*i)//4>>8)&255 for i in range(512))
    assert get(raw,36,0xd161,512)==table
    assert get(raw,36,0xcf61,512)==bytes(((i*i)//4)&255 for i in range(512))
    assert 0xcf61<=0xd11a<0xd161
    pub=get(raw,79,0xa000,8192);public=[]
    for row in range(144):
        ix=pub[0x1975+row]
        if pub[0x1a33+ix]==0xa6:public.append(row)
    assert not public
    rda=[(kind,i)for kind,n,bo,ho in R.RDA_TABLES for i in range(n)if raw[bo+i]&127==38]
    assert not rda
    chunks=Private.extract(raw)[0]
    assert not any(q[i+2]==0xa6 and START<=q[i]|q[i+1]<<8<END for q in chunks for i in range(len(q)-2))
    proof=macro_graph(raw)
    paths=[Path(__file__),Path(C.__file__),Path(C.Encoder.__file__),Path(R.__file__),Path(Private.__file__),sample_path,
        ROOT/'src/expanded_audio.s',ROOT/'src/expanded_music.inc',ROOT/'src/megaman_physics.s',ROOT/'src/sophia_math.s',
        ROOT/'src/reset.s',ROOT/'src/roster_weapons.s',ROOT/'src/bill_flare_lifetime.inc',ROOT/'src/mike_native_music.s',ROOT/'smb1base-mmc5-expanded.cfg',
        ROOT/'src/cv3_dmc_complete.s',Path(C.Encoder.V1.Current.Data.__file__)]
    return dict(passed=True,parent_SHA256=C.PARENT,candidate_SHA256=C.H(image),
        source_ownership_only=True,CPU_cases=0,output_files=0,Mesen=False,
        moved_original_code=[START,END],all_raw_near=near,external_candidates=external,
        direct_source_entries='Six actual C38 frameworker operands and FE9A0D tail. Remaining external raw patterns are exact Bill/Pentarou data, C116 video transfer or SetupJumpCoin operand.',
        external_relative=[],canonical_far_PRG_CHR_decodedPrivate=[],public144=[],RDA224_views_of_C38=[],
        indexed_and_absolute_reader_candidates=reads,all_reader_candidates_classified=True,
        tagged_word_candidates=tagged,macro_graph=proof,SMB2_DPCM_source_origin=origins,
        preserved_current_C38_borrower=dict(Bill_orbit=[0xcbe8,0xdfe8],bytes=5120,SHA256=C.H(orbit)),
        data_pointer_contract='Initialized audio pointers come from66 registered roots or recursively validated221 macros. Bill late arrays are named1024B chunks CBE8..DFE8 with actual0..255 subarray indices. No RDA38 page exists. E publisher domain is inherited from delivered parent (119/120/125/127 and Parodius43), never physical38; this candidate changes no E publisher or data provider.',
        scope='Initialized registered source APIs, coherent ART/C/E maps and valid source music/pose/array indices. No invented rawnear entry, arbitrary data-as-code, malformed stream, corrupt pointer/SMC or synthesized mapper target theorem. CPU/ISR/future-retired-stack behavior is a separate gate.',
        bindings={str(p.resolve().relative_to(ROOT)).replace('\\','/')if p.resolve().is_relative_to(ROOT)else str(p.resolve()):C.H(p.read_bytes())for p in paths})


if __name__=='__main__':
    q=qualify(parent())
    print(json.dumps(q,separators=(',',':')))
