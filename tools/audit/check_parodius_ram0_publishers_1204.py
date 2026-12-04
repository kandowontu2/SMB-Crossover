"""Read-only initialized MMC5 RAM0-view complement for the owner-tag audit.

This is a source-API bank-provenance proof, not an arbitrary mapper-input
validator. A caller may not manufacture an SFC bank byte, enter a data byte as
code, corrupt a saved bank, or resume a foreign/pre-initialization save state.
No mapper, ROM or RAM is written by this checker.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import ctypes
import json
import os
import re

import prince_cold_header_compact_1130 as Private
import check_shared_tail_residency_1130 as Residency

ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PARENT='b278486be532090feee6920b094e021a90a78b06692aff19e1d443d375f01cd8'
OUT=ROOT/'build/parodius-ram0-publishers-source-1204/receipt.json'
H=lambda b:sha256(b).hexdigest()
get=lambda r,b,p,n:r[16+b*8192+(p&8191):16+b*8192+(p&8191)+n]


def pin(raw,bank,pc,hexcode):
    q=bytes.fromhex(hexcode)
    assert get(raw,bank,pc,len(q))==q,(bank,hex(pc),'Current publisher bytes')
    return dict(physical_bank=bank,PC=pc,bytes=q.hex(),SHA256=H(q))


def source_data(raw,path,label,at):
    text=(ROOT/path).read_text().split(label+':',1)[1]
    text=re.split(r'(?m)^\w+:|^\.(?:popseg|segment)',text)[0]
    values=[]
    for line in text.splitlines():
        s=line.split(';',1)[0].strip()
        if not s:continue
        assert s.startswith('.byte '),(path,label,s)
        for token in s[6:].split(','):
            token=token.strip()
            values.append(int(token[1:],16)if token.startswith('$')else int(token))
    blob=bytes(values)
    assert blob and raw[at:at+len(blob)]==blob,(path,label)
    return dict(path=path,label=label,start=at,bytes=len(blob),SHA256=H(blob))


def boot_and_8(raw):
    rows=[]
    for b in range(128):
        q=get(raw,b,0xa000,8192)
        for i in range(8190):
            if q[i]in(0x8d,0x8e,0x8c,0xee,0xce)and int.from_bytes(q[i+1:i+3],'little')in(0x5100,0x5113,0x5114):
                rows.append((b,i,q[i],int.from_bytes(q[i+1:i+3],'little')))
    expected=[(32,0x1bf1,0x8e,0x5113),(45,0x9c8,0xee,0x5100)]
    expected += [(b,i,0x8d,p)for b in(119,120,125,127)
                 for i,p in((0x68,0x5100),(0x7f,0x5113),(0x9e,0x5114))]
    assert rows==sorted(expected),rows
    boot=[]
    for b in(119,120,125,127):
        boot += [pin(raw,b,0xe066,'a9038d00518d0151'),
                 pin(raw,b,0xe07d,'a9008d13518d10508d1550'),
                 pin(raw,b,0xe09c,'a9fe8d1451')]
    art=source_data(raw,'src/bill_flare_lifetime.inc','BillFlareLate5',268968)
    at=16+32*8192+0x1bf1
    assert art['start']<=at<art['start']+art['bytes']
    music=ROOT/'audio/expanded/playlist-06.bin';blob=music.read_bytes()
    assert len(blob)==8192 and get(raw,45,0xa000,8192)==blob
    mmc=(ROOT/'src/mmc5.s').read_text()
    assert 'MMC5_PRG_ROM = %10000000'in mmc
    assert 'lda #0\n  sta MMC5_PRG_BANK_6'in mmc
    assert 'BankPRG8 #.bank(LOWCODE)'in mmc
    return dict(passed=True,raw_candidates=rows,actual_boot=boot,
        data_lookalikes=[art,dict(path=music.relative_to(ROOT).as_posix(),bytes=8192,SHA256=H(blob))],
        actual_PRG_mode=3,fixed_6000_physical_RAM_bank=0,initialized_8000_raw_ROM_tag=254,
        source_claim='The only actual mode/6000/8000 publishers are these reset heads. The STX5113 and INC5100 byte patterns are authenticated literal data, not executable ingresses.')


def registers_and_calls(raw):
    """Fresh raw-candidate census; nonliteral cases have explicit source roles."""
    specialA={
      (28,0xba00):'Restore7171, saved CurrentBank at native music entry',
      (78,0xaea2):'R6 loader loop1..3; initialized1, INC after completed source page groups',
      (82,0xbc8f):'5DCF loader bank1..3; initialized1, INC after completed source groups',
      (94,0xbfe5):'TSX/LDA0104,X retrieves the original live far frame saved A bank',
      (96,0xbd3a):'R6 loader loop1..3, same initialized bounded source copy',
      (97,0xa431):'RDA table: negative rawROM tag direct, positive tag goes OR80 veneer',
      (127,0xb0d3):'Old audio saved-A restore, PLA precedes the common STA5115/RTS'}
    for b in(119,120,125,127):
        specialA[b,0xa400]='LDA0145: interrupted native CurrentBank restore after AudioUpdate'
        specialA[b,0xa766]='C2Cold entry returns original saved A-map; immediate C2 bracket'
        specialA[b,0xbe35]='Native cold bridge return: PLP leaves the saved typed A value intact'
    specialC={
      (29,0xbb2f):'Common STA7DA1/STA5116 map helper: initialized raw2/3 or live saved-C input; preceding bytes are data',
      (62,0xac23):'TSX LDA0105,X: native Fw checker restores original live saved C',
      (62,0xbff8):'Common original-C restore tail; A came from the immediately preceding PLA',
      (63,0xae83):'Y=old CurrentC, S2 CD25 saves/restores Y, then STY7DA1/STY5116',
      (65,0xac5b):'X=old CurrentC before C2 read, LDA C800 leaves X unchanged, STX restores it',
      (74,0xbb0d):'Restore6F80: S2 source saved CurrentBankC before literal F5 map',
      (77,0xbfde):'Common restore tail after PLA/STA7DA1 from the live Pn frame',
      (84,0xbee8):'STA5116 tail of map helper; only raw2/3 or restored CurrentC inputs',
      (85,0xb0aa):'Only entry B087 is after LDA3/STA7DA1; both CPX41 alternatives branch B0B3',
      (85,0xb63e):'R5 source copy loop0..15; A=(X>>3)^3 yields exactly3 or2',
      (96,0xbfd0):'WWF initialized C65 body ART bank table DBA4 indexed valid role0..5',
      (126,0xa0c5):'Fixed map helper A input: immediate typed tag, saved typed bank, or ROM roster table'}
    result=[]
    for port,special in((0x5115,specialA),(0x5116,specialC)):
        rows=[];counts=Counter()
        for b in range(128):
            q=get(raw,b,0xa000,8192)
            for i in range(8190):
                if q[i]not in(0x8d,0x8e,0x8c,0xee,0xce)or q[i+1:i+3]!=port.to_bytes(2,'little'):continue
                p=q[max(0,i-16):i];kind=None;tag=None
                if q[i]==0x8d and(p.endswith(b'\x68')or any(p.endswith(b'\x68'+z)for z in(bytes.fromhex('8d4501'),bytes.fromhex('8da17d')))):kind='live_CPU_stack_restore'
                elif q[i]==0x8d and any(p.endswith(bytes.fromhex(z))for z in('0980','09808d4501','09808da17d')):kind='explicit_OR80_ROM'
                else:
                    for op in({0x8d:(0xa9,),0x8e:(0xa2,),0x8c:(0xa0,)}.get(q[i],())):
                        tails={0x8d:('8d4501','8da17d'),0x8e:('8e4501','8ea17d'),0x8c:('8c4501','8ca17d')}[q[i]]
                        for tail in(b'',*map(bytes.fromhex,tails)):
                            if len(p)>=2+len(tail)and p[-(2+len(tail))]==op and(not tail or p.endswith(tail)):
                                kind='literal';tag=p[-(1+len(tail))];break
                        if kind:break
                key=(b,0xa000+i)
                if kind is None:
                    assert key in special,('Unclassified scalar bank publisher',hex(port),key,p.hex())
                    kind='source_typed_variable';role=special[key]
                else:role=kind
                if tag is not None:assert tag&128 or tag&3,('Literal RAM0 alias',key,tag)
                counts[kind]+=1
                rows.append(dict(bank=b,PC=0xa000+i,opcode=q[i],prior16=p.hex(),kind=kind,tag=tag,source_role=role))
        assert { (r['bank'],r['PC'])for r in rows if r['kind']=='source_typed_variable'}==set(special)
        assert len(rows)==(171 if port==0x5115 else 310)
        result.append(dict(port=port,rows=rows,counts=dict(counts),
            address_convention='PC is A-normalized physicalbank offset for raw census; this does not assert execution inA. Source role determines actualA/C/E entry.'))
    return result


def fixed_helpers(raw):
    special={
      (84,0xb485):'Entry maps raw2 first; paired code view is CurrentC XOR1, hence2/3.',
      (94,0xb29c):'LDX3/TXA immediately before common map helper.',
      (96,0xa242):'LDY3/TYA immediately before common map helper.',
      (96,0xbced):'LDA3/STA7DA1 followed by direct hardware-only map tail80C5.'}
    for b in(119,120,125,127):special[b,0xbe29]='715F is saved CurrentC from the same live DMC reset bracket.'
    calls=[]
    for b in range(128):
        q=get(raw,b,0xa000,8192)
        for i in range(8190):
            target=int.from_bytes(q[i+1:i+3],'little')
            if q[i]not in(0x20,0x4c)or target not in(0x80c2,0x80c5):continue
            p=q[max(0,i-14):i];tag=None
            if p[-2:-1]==b'\xa9':
                tag=p[-1];assert tag&128 or tag&3;kind='immediate'
            elif p.endswith(b'\x68'):kind='live_stack_restore'
            elif p[-3:]in(bytes.fromhex('ada17d'),bytes.fromhex('ad4501')):kind='typed_shadow_restore'
            else:
                assert(b,0xa000+i)in special,(b,i,target,p.hex())
                kind=special[b,0xa000+i]
            calls.append(dict(bank=b,normalized_PC=0xa000+i,target=target,prior14=p.hex(),tag=tag,provenance=kind))
    assert len(calls)==47
    at=8208;template=raw[at:at+33]
    assert template[:7]==bytes.fromhex('8d6201ad450148')
    assert template[9:12]==bytes.fromhex('8d4501') and template[12:15]==bytes.fromhex('8d1551')
    assert template[-10:-2]==bytes.fromhex('688d45018d1551a9') and template[-1]==0x60
    current,currentC,clear=0x145,0x7da1,0x131+6
    assert clear<=current<0x15a and current==0x145 and currentC==0x7da1
    reset=(ROOT/'src/reset.s').read_text();memory=(ROOT/'src/memory.s').read_text()
    assert 'StackClear = DigitModifier+6'in memory
    assert 'cpy #<StackClear'in reset and 'bcs SkipByte'in reset
    assert reset.index('jsr InitializeMemory')<reset.index('jsr MapperInit')<reset.index('jsr AudioInit')
    return dict(passed=True,near_80C2_80C5_calls=calls,
        hardware_C_map_helper=pin(raw,126,0x80c2,'8da17d8d165160'),
        current_33B_SFC_template=dict(file=at,bytes=template.hex(),SHA256=H(template)),
        initialization=dict(StackClear=clear,CurrentBank=current,CurrentBankC=currentC,
            memory_clear='Ordinary InitializeMemory preserves CurrentBank because it is above StackClear; CurrentC is SRAM outside its native0000..07FF clear. Cold MapperInit occurs after the initial native clear and before initialized Audio APIs.'))


def indexed_store_aliases(raw):
    # The actual generated MMC5 code uses absolute register stores. All
    # conservative STA abs,X/Y patterns which could hit these ports are
    # immutable source data. No source-owned mapper gets a free X/Y range.
    expected=[(1,0xb540,0x99,0x5075),(43,0xa99a,0x99,0x50fa),(44,0xa6cd,0x99,0x50fa),
      (49,0xa1f7,0x99,0x5108),(49,0xa6a3,0x9d,0x503b),(56,0xa752,0x9d,0x5077),
      (101,0xa4ee,0x9d,0x50bf),(102,0xb631,0x9d,0x5050),(107,0xb333,0x9d,0x505d)]
    found=[]
    for b in range(128):
        q=get(raw,b,0xa000,8192)
        for i in range(8190):
            base=int.from_bytes(q[i+1:i+3],'little')
            if q[i]in(0x9d,0x99)and 0x5014<=base<=0x5116:found.append((b,0xa000+i,q[i],base))
    assert found==expected,found
    multiplier=bytes(((i*56210)>>8)&255 for i in range(256))
    assert get(raw,1,0xb50c,256)==multiplier
    assets=[]
    for bank in sorted({row[0]for row in expected}-{1}):
        path=ROOT/(f'audio/expanded/playlist-{bank-39:02x}.bin'if bank<100 else f'audio/full-roster/full-{bank-100:02x}.bin')
        q=path.read_bytes();assert len(q)==8192 and get(raw,bank,0xa000,8192)==q
        assets.append(dict(path=path.relative_to(ROOT).as_posix(),SHA256=H(q)))
    return dict(passed=True,conservative_STA_indexed_candidates=found,
        immutable_multiplier_table=dict(bank=1,PC=0xb50c,bytes=256,SHA256=H(multiplier)),immutable_music_assets=assets,
        indirect_contract='Existing initialized native copy/PPU/ART/audio and private actor pointers address their declared nativeRAM/SRAM/ROM/PPU domains. They are not an API for synthesizing mapper-register destinations; imported mapper operations use translated typed publishers above. Arbitrary destination-pointer injection is excluded.')


def source_payload_publishers(raw):
    q=raw[1048592:];rows=[]
    special={380388:'Private common C-map tail: source calls raw2/3 or restore live saved C, not a raw arbitrary-A API.',
             968221:'CF TargetBankC2EE is published by the dominating checked service resolver as raw3 or ROM88.'}
    for i in range(len(q)-2):
        port=int.from_bytes(q[i+1:i+3],'little')
        if q[i]not in(0x8d,0x8e,0x8c,0xee,0xce)or port not in(0x5100,0x5113,0x5114,0x5115,0x5116):continue
        assert port in(0x5115,0x5116) and q[i]==0x8d,('Unexpected private mapper/mode store',i,port,q[i])
        p=q[max(0,i-16):i];tag=None;kind=None
        if p.endswith(b'\x68')or any(p.endswith(b'\x68'+z)for z in(bytes.fromhex('8d4501'),bytes.fromhex('8da17d'))):kind='live_saved_bank_restore'
        else:
            for tail in(b'',bytes.fromhex('8d4501'),bytes.fromhex('8da17d')):
                if len(p)>=2+len(tail)and p[-(2+len(tail))]==0xa9 and(not tail or p.endswith(tail)):
                    tag=p[-(1+len(tail))];assert tag&128 or tag&3;kind='literal';break
        if kind is None:
            assert i in special,('Unclassified current CHR source mapper',i,p.hex())
            kind=special[i]
        rows.append(dict(CHR_offset=i,port=port,prior16=p.hex(),kind=kind,tag=tag))
    assert len(rows)==24
    # Current nativeCF checked Target stores exactly these two bank choices;
    # the sourcecode8 death arm isROM88, never rawRAM0. Byte-match the real
    # shipped worker; do not execute an arbitrary injected C2EE value.
    producer=bytes.fromhex('a003e008d002a0888ceec260')
    hits=[];pos=0
    while(pos:=q.find(producer,pos))>=0:hits.append(pos);pos+=1
    assert len(hits)==1,hits
    source=(ROOT/'tools/audit/compose_shared_cf_service_index_1130.py').read_text()
    assert 'ldy #3\n cpx #8\n bne PublishBank\n ldy #$88\nPublishBank:\n sty $c2ee'in source
    return dict(passed=True,raw_CHR_source_mapper_candidates=rows,
        mode_6000_8000_mapper_writes_in_CHR=0,
        CF_target_bank_producer=dict(CHR_offset=hits[0],bytes=producer.hex(),possible_tags=[3,0x88]),
        decoded_Prince_roles='Separately checked: no direct mode/5113/5114/5115/5116 writers in any of the four decoded current roles.',
        source_payload_contract='Authenticated current loaders map private work/code banks1/2/3. Loaded code inherits its canonical source-call bank/frame inputs; internal naked map helpers are not public arbitrary-bank APIs.')


def typed_dynamic_guards(raw):
    guards=[
      pin(raw,85,0xb082,'a9038da17d4caab0'),
      pin(raw,85,0xb09a,'e0289021e029adffc8900eadf0c3b0098d16514cf0b8'),
      pin(raw,85,0xb633,'a6058a4a4a4a49038da17d8d1651'),
      pin(raw,85,0xb64a,'a9008503'),
      pin(raw,78,0xae93,'a90085058503a9018506a5068d45018d1551'),
      pin(raw,82,0xbc7f,'a9008dce5da9018dcf5dadcf5d8d45018d1551'),
      pin(raw,96,0xbd2b,'a90085038505a9018506a5068d45018d1551'),
      pin(raw,5,0xbfe4,'a2038ea17d8e1651ade0dfc9aad008cae001d0ee'),
      pin(raw,63,0xae72,'aca17da9d08da17d8d16512025cd8ca17d8c1651'),
      pin(raw,65,0xac4a,'aea17da9028da17d8d1651ad00c88ea17d8e1651'),
      pin(raw,74,0xbaf0,'ada17d8d806fa9f58da17d8d165120ebb92080b12064baad806f8da17d8d1651')]
    # Typed variable SFC bank tables: valid public/profile indices, not a
    # fabricated target/tag pair. Positive low tags are the native RAM1 code.
    tables=[]
    for b,pc,n,why in((60,0xa127,2,'SpecialWeapons two target rows'),
       (70,0xab50,36,'QwService CPY36 bound'),(78,0xbaa0,6,'Rl service six rows'),
       (86,0xa77f,6,'Mini/legacy source selected row0..5'),
       (93,0xa740,3,'Lm UI source three rows')):
        q=get(raw,b,pc,n);assert all(v&128 or v&3 for v in q),(b,hex(pc),q.hex())
        tables.append(dict(bank=b,PC=pc,bytes=q.hex(),role=why))
    # WfColdBody first maps native C65, then reads its six body ART tags.
    # This is neither the E0 A-view numeric alias nor private RAM2 DBA4.
    guards.append(pin(raw,96,0xbfa6,'a9c18da17d8d1651ade85f2907aa'))
    art=get(raw,65,0xdba4,6);assert art==bytes.fromhex('c1c7c7c7c7c1')
    tables.append(dict(physical_ROM_bank=65,CPU=0xdba4,bytes=art.hex(),role='WWF initialized six role ART tags'))
    at=1032409;art=raw[at:at+18]
    assert len(art)==18 and all(v&128 for v in art)
    tables.append(dict(name='DwResidentGraphicsBanks',bytes=art.hex(),start=at))
    return dict(passed=True,guards=guards,tables=tables,
        loop_provenance=['A-bank R6 starts1; completed page-group copies advance to2/3 and stop before4.',
            'The C-bank header reset loops start3, decrement and test1 before repeating: maps3,2 only.',
            'D5 source R5 copy loop0..15 uses (R5>>3)^3, hence C tag3/2.',
            'X/Y/live-frame/SRAM bank restores inherit the previously admitted typed bank, not an arbitrary caller byte.'],
        saved_bank_contract='CurrentBank/CurrentBankC and their live saved copies begin at ROM boot values and are only replaced by these typed publications. ISR and foreground restore their own saved view. A corrupted saved bank or forged raw bank-helper input is outside the original initialized ABI.')


def callable_domains(raw):
    chunks,layout,cookie,used=Private.extract(raw)
    domains=[('native_PRG',raw[16:1048592]),('CHR_source',raw[1048592:])]
    domains += [(f'decoded_Prince_role{i}',q)for i,q in enumerate(chunks)]
    rows=[]
    for name,q in domains:
        forbidden=[]
        for value in range(0,128,4):
            for suffix in('205a01','4c5a01','205d01','4c5d01','4c2cfe','20c280','4cc280','20c580','4cc580'):
                pat=bytes((0xa9,value))+bytes.fromhex(suffix);pos=0
                while(pos:=q.find(pat,pos))>=0:forbidden.append((pos,value,suffix));pos+=1
        assert not forbidden,(name,forbidden)
        rows.append(dict(domain=name,bytes=len(q),SHA256=H(q),literal_RAM0_SFC_or_map_entries=[]))
    q=get(raw,79,0xa000,8192);public=[]
    for i in range(144):
        ix=q[0x1975+i];tag=q[0x1a33+ix];target=q[0x18e5+i]|q[0x1a05+ix]<<8
        assert tag&128
        public.append((i,ix,tag,target))
    rda=[]
    for name,n,bo,ho in Residency.RDA_TABLES:
        for i in range(n):
            tag,high=raw[bo+i],raw[ho+i];assert 0xaf<=high<=0xbf
            rda.append((name,i,tag,high))
    assert len(rda)==224
    read=pin(raw,97,0xc410,'a5e9c9a0b02ea5230a0a0a0a0a1865e938e980aabd67bc85e9bda7bb103b8d45018d1551a000b1e88d5170a9be8d45018d155160e9a0aabd5fbe85e9bd3fbeb0db')
    veneer=pin(raw,97,0xc469,'09808d45018d1551a00049dad0062005b74c38c44c00bf')
    # Private source roles have no direct mapper store at all. Their SFC
    # arguments use the same nonzero-RAM/ROM bank vocabulary above.
    for q in chunks:
        assert not any(q[i]in(0x8d,0x8e,0x8c,0xee,0xce)and int.from_bytes(q[i+1:i+3],'little')in(0x5100,0x5113,0x5114,0x5115,0x5116)for i in range(len(q)-2))
    return dict(passed=True,domains=rows,public144=public,public_all_ROM=True,
        RDA224=rda,RDA_actual_reader=read,RDA_positive_ID_ROM_veneer=veneer,
        private_directory=dict(rows=[list(x)for x in layout],cookie=cookie.hex(),used=used,
            loader='Authenticated current47CHR-page bootstrap and four decoded source-role directories; no new decompressed files.',
            role_SHA256=list(map(H,chunks)),direct_mapper_writes=0),
        predicate='This32KiB PRG-RAM cartridge has four8KiB physical banks: bit7clear and(raw&3)==0 aliases RAM0. Raw42 is RAM2, not ROM42; low RDA IDs are OR80 before mapping.')


def qualify(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    assert raw[:16]==bytes.fromhex('4e45531a408051080000090000000000')
    boot=boot_and_8(raw)
    scalar=registers_and_calls(raw)
    helpers=fixed_helpers(raw)
    indexed=indexed_store_aliases(raw)
    payload=source_payload_publishers(raw)
    dynamic=typed_dynamic_guards(raw)
    callable=callable_domains(raw)
    paths=[Path(__file__),Path(Private.__file__),Path(Residency.__file__),
        ROOT/'src/mmc5.s',ROOT/'src/reset.s',ROOT/'src/expanded_audio.s',ROOT/'src/music_drivers/audio.s',
        ROOT/'src/rogue_dawn_audio_reader_v6.s',ROOT/'src/rogue_dawn_audio_pages_v3.s',
        ROOT/'src/rogue_dawn_audio_upper_map_v4.inc',ROOT/'src/bill_flare_lifetime.inc',
        ROOT/'audio/expanded/playlist-06.bin',ROOT/'tools/reference/wwf_roster_cold_v1.s',
        ROOT/'tools/reference/dkjr_sonic_dispatch_1123.s',ROOT/'src/player_outlines.s',
        ROOT/'smb1base-mmc5-expanded.cfg',ROOT/'src/memory.s',ROOT/'src/characters.s',
        ROOT/'tools/audit/compose_shared_wwf_oam_tag_skip_1202.py',
        ROOT/'tools/audit/compose_shared_cf_service_index_1130.py']
    paths += [ROOT/r['path']for r in indexed['immutable_music_assets']]
    bindings={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths}
    return dict(passed=True,source_CPU_only=True,Mesen=False,parent_SHA256=PARENT,
        initialized_RAM0_8_A_C_aliases_excluded=True,aliases=[0x8f37,0xaf37,0xcf37],
        cartridge_header=raw[:16].hex(),PRG_RAM_bytes=32768,physical_RAM_banks=4,
        current_literal_layout=dict(BillFlareLate5_file=268968,SMC33_template_file=8208,
            resident_ART_table_file=1032409,StackClear=0x137,CurrentBank=0x145,CurrentBankC=0x7da1,
            scope='Exact current offsets and independently authenticated source/data/code bytes; no historical ROM/dependency graph load.'),
        boot_and_fixed8=boot,scalar_mapper_candidates=scalar,fixed_helper_calls=helpers,
        indexed_mapper_lookalikes=indexed,current_private_source_publishers=payload,dynamic_typed_provenance=dynamic,
        callable_and_RDA_domains=callable,bindings=bindings,
        induction='Reset fixes5113 toRAM0 and5114 toROMFE in mode3. Initialized A/C views are ROM-tagged or privateRAM1/2/3. Typed SFC/table/helper/loader publications preserve that set; matched live saved-bank restores preserve the prior set. Therefore physicalRAM0offset0F37 has no admitted8/A/C alias.',
        scope='Current initialized registered native/public144/private actor/music/RDA and coherent ART-bank APIs, their normal/busyNMI/IRQ continuations, and noncorrupt live bank/frame state. This is a publisher-domain complement to the separate native6F37 indexed/direct writer audit.',
        exclusions=['Forged raw BankPRG/SFC tags, arbitrary corrupted pointers or saved mapper fields, executing data/interior opcode lookalikes, malformed private/ROM payloads, and stale foreign/preinitialization savestates.'],
        runtime_changes=False,RAM_reservation=False,ROM_files_written=0)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stdout-only',action='store_true');args=ap.parse_args()
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    result=qualify(ROM.read_bytes())
    if not args.stdout_only:
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(result,indent=2)+'\n')
    print('RAM0_PUBLISHERS',json.dumps(dict(passed=result['passed'],RAM0_aliases_excluded=result['initialized_RAM0_8_A_C_aliases_excluded'],
        scalar_candidates=[len(x['rows'])for x in result['scalar_mapper_candidates']],public=144,RDA=224,
        source_SHA256=H(Path(__file__).read_bytes()),output=None if args.stdout_only else OUT.relative_to(ROOT).as_posix()),separators=(',',':')),flush=True)


if __name__=='__main__':main()
