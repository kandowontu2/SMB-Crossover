"""Native old6F37 value/read/array domain; no candidate or tag reservation."""
from hashlib import sha256
from pathlib import Path
import json
import re
import ast
import sys

from py65.devices.mpu6502 import MPU
import study_parodius_owner_tag_1203 as Inventory
from sonic_sms_relocated_core_1110 import expression

ROOT,T=Inventory.ROOT,Inventory.T
H=lambda b:sha256(b).hexdigest()


def cv1_bias(raw,bundle):
    source=ROOT/'build/generated/guest-audio/castlevania.inc'
    text=source.read_text();defs={k:int(v['val'],0)for k,v in bundle['syms'].items()}
    assert defs['RgAudioRam']==0x6f3d
    label=None;cursor=None;rows=[];heads=[]
    p=re.compile(r'^(STA|STX|STY|INC|DEC|ASL|LSR|ROL|ROR)\s+(RgAudioRam-\$[0-9a-f]+),([xy])$',re.I)
    for line in text.splitlines():
        s=line.split(';',1)[0].strip();m=re.fullmatch(r'(Cv[0-9a-f]+):',s)
        if m:
            label=m[1];cursor=T.W.location(bundle,label)if label in bundle['syms']else None
            continue
        if not label:continue
        ins=re.match(r'([a-z]{3})\b',s,re.I)
        if not ins:continue
        assert label in bundle['syms'],label
        at=cursor if cursor is not None else T.W.location(bundle,label)
        if(16<=at<len(raw)-3)and(at-16)//8192==27:
            op=raw[at];mn,mode=MPU.disassemble[op]
            if ins[1].upper()==mn:
                heads.append((label,at,T.SIZES[mode]))
                cursor=at+T.SIZES[mode]
            else:cursor=None
        m=p.fullmatch(s)
        if m:
            v=expression(m[2],defs);code=raw[at:at+3];mn,mode=MPU.disassemble[code[0]]
            assert(at-16)//8192==27 and mn==m[1].upper()and mode=='abx',(label,at,(at-16)//8192,mn,mode,s,code.hex())
            assert int.from_bytes(code[1:],'little')==v,(label,at,code.hex(),hex(v))
            rows.append(dict(label=label,offset=at,bank_offset=(at-16)%8192,operand=v,code=code.hex(),minimum_channelX=0x80,minimum_effective=v+0x80))
    assert len(rows)==52 and all(q['minimum_effective']>0x6f37 for q in rows)
    candidates=[q for q in json.loads(Inventory.OUT.read_text())['raw_writer_census']['indexed']if q['bank']==27 and 0x6e38<=q['operand']<=0x6f37]
    genuine={q['bank_offset']for q in rows};aliases=[];data=[]
    for q in candidates:
        if q['offset']in genuine:continue
        at=16+27*8192+q['offset']
        if q['offset']==3194:
            assert raw[at:at+3]==bytes.fromhex('99306f')
            for name,value,offset in(('Cv8a43',0x99,0),('Cv8a44',0x30,1),('Cv8a45',0x6f,2)):
                assert T.W.location(bundle,name)==at+offset
                assert name+':\n  .byte $'+f'{value:02x}' in text
            data.append(dict(raw=q,source_labels=['Cv8a43','Cv8a44','Cv8a45'],kind='LiteralCV1 musicdata, not aSTA6F30,Y instruction'))
            continue
        matches=[r for r in heads if r[1]<at and at+3<=r[1]+r[2]+2]
        aliases.append(dict(raw=q,possible_enclosing_source_heads=matches))
    def code(name,n):
        at=T.W.location(bundle,name);return raw[at:at+n]
    assert code('Cv83af',4)==bytes.fromhex('a280a000')
    assert code('Cv83b3',6)==bytes.fromhex('8e686f8c696f')
    assert code('Cv83be',8)==bytes.fromhex('ad686f186910c9e0')
    assert code('Cv83c8',1)==b'\xaa'
    assert code('Cv82cf',2)==bytes.fromhex('a280')and code('Cv8302',2)==bytes.fromhex('a290')
    assert code('Cv82af',5)==bytes.fromhex('8090a0b0c0')
    assert text.count('STX RgAudioRam+$2b')==1 and 'STA RgAudioRam+$2b'not in text
    return dict(passed=not aliases,rows=rows,remaining_raw_aliases=aliases,literal_music_data_aliases=data,
        actual_channel_values=[0x80,0x90,0xa0,0xb0,0xc0,0xd0],
        source_channel_seed='ActualCv83AF LDX80/LDY0; Cv83B3 STXCurrentChannel; Cv83BE adds10 andstopsatE0; sourcehasoneSTXCurrentChannel andallbiasedhandlerloadsrestoreit. Smallhardwareindex temporaries are restored beforechannelwrites; original callerX restored onlyatreturn.',
        bias_contract='OriginalCV1 channel state usesX80/90/A0/B0/C0/D0; validtable/voice dispatch precedesbiasedaccess. Savedsmall hardwareindex is restored tocurrentchannel beforebiasedstores. No arbitrarycallerX/privatehead contract.',
        source_SHA256=H(source.read_bytes()))


def get(raw,bank,pc,n):
    at=16+bank*8192+(pc&8191);return raw[at:at+n]


def direct_and_readers(raw,bundle):
    expected={(5,0x184e),(10,0x22d),(38,0x86a),(99,0x575),(115,0x1d94),(122,14),(123,0x1816)}
    inv=Inventory.census(raw);assert {(q['bank'],q['offset'])for q in inv['direct']}==expected
    assert all(q['operand']==0x6f37 and q['op']=='STA'for q in inv['direct'])
    patterns=((5,0xb847,'ad0260c90690088d376f'),(10,0xa228,'a9ff8dda728d376f'),
      (38,0xc867,'20c5cb8d376f'),(99,0xa56d,'a9ff8dda728d7d728d376f'),
      (115,0xbd8b,'ad376fc9fbf015a9fb8d376f'),(122,0xa005,'ad376fc9fef012a9fe8d376f'),
      (123,0xb80d,'ad376fc9fcf015a9fc8d376f'))
    # Source-specific assertions below retain actual PCs. These patterns also
    # fail if a source label moves without updating its machine binding.
    spans=[]
    for bank,pc,encoded in patterns:
        code=bytes.fromhex(encoded);assert get(raw,bank,pc,len(code))==code,(bank,hex(pc),get(raw,bank,pc,len(code)).hex())
        spans.append(dict(bank=bank,PC=pc,hex=encoded))
    family=get(raw,38,0xcbc5,35)
    assert family==bytes.fromhex('ad0260c910f00e08c90d9007f00fc913a9032a2860a9f38d15514c79bd186de95f2860')
    tick=get(raw,38,0xc858,21)
    assert tick==bytes.fromhex('20c5cbcd376fd007ad0101297ff05420c5cb8d376f')
    codecs=get(raw,38,0xc1e0,52)
    assert codecs==bytes.fromhex('ad376fc907d026ad396fc939d01ca5dfc9b79016d008a5dec94c900eb019c9ba9015d006a5dec92c900dad376fc90db0034c56c9')
    reads=[]
    for bank in range(128):
        page=get(raw,bank,0xa000,8192)
        for i in range(8190):
            mn,mode=MPU.disassemble[page[i]]
            if mode=='abs'and page[i+1:i+3]==b'\x37\x6f'and mn not in Inventory.WRITES:
                reads.append((bank,i,mn))
    assert set(reads)=={(38,0x1e0,'LDA'),(38,0x20a,'LDA'),(38,0x85b,'CMP'),(115,0x1d8b,'LDA'),(122,5,'LDA'),(123,0x180d,'LDA')}
    table=T.W.location(bundle,'SoundTestHeroIds');heroes=raw[table:table+37]
    assert heroes==bytes((0,8,1,1,2,3,3,4,4,5,5,5,5,6,7,12,12,9,9,10,11,13,13,14,14,15,16,17,17,18,18,18,18,19,19,19,19))
    variants=T.W.location(bundle,'SoundTestVariantValue');values=raw[variants:variants+37]
    assert values==bytes((0,1,0,1,0,0,1,0,1,0,1,2,3,0,0,0,1,0,1,0,0,0,1,0,1,0,0,0,1,0,1,2,3,0,1,2,3))
    outs=set()
    for selected in range(256):
        for variant in(0,1):
            if selected==16:continue # Actual native-Mike nonlocal tail, FB.
            outs.add(selected if selected<13 else 13+variant if selected==13 else 6 if selected<19 else 7)
    assert outs==set(range(15))and 0xf0 not in outs
    select=(ROOT/'src/character_select.s').read_text()
    assert 'lda KbVariant\n  eor #1\n  sta KbVariant'in select
    return dict(passed=True,direct_writers=inv['direct'],machine_spans=spans,
        old_tag_superset=sorted(outs|set(heroes)|{0xfb,0xfc,0xfe,0xff}),proposed_F0_absent=True,
        source_family_machine=family.hex(),actual_direct_readers=reads,SoundTest_actual_37_ids=list(heroes),
        Kirby_variant_values=[0,1],SoundTest_actual_variant_values=list(values),
        reader_contracts=[
          'C38:C85B compares normalized current family against old tag. Any F0 mismatch takes Init; C867 repeats KbAudioFamily and C86A publishes its normalized value before C1E0/C20A codec dispatch.',
          'C38:C1E0 tests family==7 and codec stream window; C20A tests family>=13. Neither loads a table using the unnormalized tag; both are downstream of the actual Tick equality/init branch.',
          'Native Mike/Mac/Gradius compare FB/FC/FE before reinitializing. They never use XgAudioCharacter as an array offset.',
          'SoundTest input heroes are the exact37 source table rows, max19. Its writer publishes the temporary selected family; reset publishes FF. New-owner release before these old overwrites is an independent lifecycle gate.'],
        historical_unmounted_TMNT_FD_not_counted=True,
        exclusions=['Uninitialized/corrupt KirbyVariant is not a valid character/menu state. Cold zero plus native EOR1 and exact37 SoundTest variants establish0/1.',
          'This is the old native writer/reader domain, not proof that new-owner Pre or release hooks dominate old callbacks.'])


def cold(raw,bundle):
    start=get(raw,127,0xe28f,173)
    assert start[:13]==bytes.fromhex('78d8a9108d0020a2ff8e17409a')
    assert bytes.fromhex('2066e08d6a01a9df8d6c01a9b58d6d01a9bf205a0158')in start
    assert bytes.fromhex('2036f0')in start
    assert start.index(bytes.fromhex('a9bf205a01'))<start.index(bytes.fromhex('58a9a5'))<start.index(bytes.fromhex('2036f0'))
    assert start.rfind(bytes.fromhex('8d0020'))>start.index(bytes.fromhex('2036f0'))
    boot=get(raw,63,0xb5df,20);assert boot==bytes.fromhex('a9008dff5fa9a68d6c01a9a18d6d01a98a4c5a01')
    init=get(raw,10,0xa1a6,142)
    assert init[-19:]==bytes.fromhex('a9008d7d728d81728d386fa9ff8dda728d376f8da57f60')[-19:] # Whole tail bound below.
    assert init.endswith(bytes.fromhex('a9008d7d728d81728d386fa9ff8dda728d376f8da57f60'))
    mapper=get(raw,127,0xe066,104)
    assert bytes.fromhex('a9008d1351')in mapper
    assert bytes.fromhex('a9be8d15512000a048a9818d155168')in mapper
    zero=get(raw,62,0xa000,26);assert zero[16:26]==bytes.fromhex('a900a20f9de05fca10fa')
    return dict(passed=True,actual_reset_vector=int.from_bytes(get(raw,127,0xfffc,2),'little'),
        Start_PC=0xe28f,Start_SHA256=H(start),RdsBoot_PC=0xb5df,RdsBoot_bank=63,RdsBoot_hex=boot.hex(),
        CrossoverInit_bank=10,CrossoverInit_PC=0xa1a6,CrossoverInit_SHA256=H(init),
        actual_tag_initialization='CrossoverInit A22D STA6F37 writes literalFF. Start calls RdsBoot→CrossoverInit before CLI, AudioInit, and final PPUCTRL NMI enable. No power-on SRAM zero is assumed.',
        native_RAM0_map='MapperInit E07F LDA0/STA5113 before the actual boot SFC.',
        MapperInit_hex=mapper.hex(),X5ColdInit_prefix=zero.hex(),
        Kirby_cold_base='Actual MapperInit mapsBE into A and JSRsA000 before returning to Start. BE:A010 loop clears5FE0..5FEF, including KbVariant5FE9. Later private init preserves these variant bytes; no old stale symbol-bank inference is used.',
        new_mirror_admission='The existing old E mirrors do not contain the F0 guard. Earliest new-mirror publication/PreAcquire and its preservation/reset ordering remain the independent new-owner lifecycle proof.')


def declared_data(raw,bundle):
    """Current literal data, not a disassembly of purported instructions."""
    paths=('src/bill_flare_lifetime.inc','src/rogue_dawn_audio_pages_v3.s',
      'src/smb2_roster_audio_native.inc','src/level_tiles.s','src/kirby_art.inc',
      'src/tmnt_art.inc','src/tmnt_projectiles.s','src/smb2_roster_audio_data.inc',
      'build/generated/guest-audio/contra.inc','build/generated/guest-audio/castlevania.inc')
    coverage={};runs=[];defs={n:int(s['val'],0)for n,s in bundle['syms'].items()}
    short={}
    for name in bundle['syms']:short.setdefault(name.rsplit('::',1)[-1],[]).append(name)
    for name in paths:
        p=ROOT/name
        if not p.exists():continue
        label=None;data=bytearray();line0=0
        def flush():
            nonlocal data,label
            if not data:return
            names=short.get(label,())
            for full in set(names):
                if not data:break
                try:at=T.W.location(bundle,full)
                except(KeyError,ValueError,AssertionError):continue
                if at>=16 and raw[at:at+len(data)]==data:
                    runs.append(dict(path=name,label=full,offset=at,bytes=len(data),SHA256=H(data)))
                    for i in range(len(data)):coverage[at+i]=(name,full)
            data=bytearray()
        def value(token):
            token=token.strip()
            if token.startswith(('<','>')):
                q=expression(token[1:],defs)
                return(q&255)if token[0]=='<'else(q>>8)&255
            if token.startswith('$'):return int(token[1:],16)
            if token.startswith('%'):return int(token[1:],2)
            if token.isdigit():return int(token)
            return expression(token,defs)
        for ln,line in enumerate(p.read_text().splitlines(),1):
            s=line.split(';',1)[0].strip()
            lab=re.match(r'^([\w:]+):\s*(.*)$',s)
            if lab:flush();label=lab[1];line0=ln;s=lab[2]
            m=re.match(r'\.(byte|word|addr)\s+(.+)$',s,re.I)
            if m:
                try:part=b''.join(value(t).to_bytes(1 if m[1].lower()=='byte'else 2,'little')for t in m[2].split(','))
                except(ValueError,OverflowError,KeyError,AssertionError,SyntaxError):flush();label=None;continue
                data.extend(part)
            elif s and not re.match(r'^(?:\w+\s*=|\.assert)',s):flush();label=None
        flush()
    # Actual immutable incbin banks; no code overlay outside the source prefix
    # is classified as data. A changed prefix must fail exact comparison.
    for bank in(*range(39,59),*range(100,116)):
        name=f'audio/expanded/playlist-{bank-39:02x}.bin'if bank<59 else f'audio/full-roster/full-{bank-100:02x}.bin'
        p=ROOT/name
        if not p.exists():continue
        data=p.read_bytes();at=16+8192*bank
        # Bank57 has an owned code overlay later in its old full8K asset.
        n=0
        while n<len(data)and at+n<len(raw)and raw[at+n]==data[n]:n+=1
        if n:
            runs.append(dict(path=name,offset=at,bytes=n,SHA256=H(data[:n]),kind='Exact immutable incbin prefix'))
            for i in range(n):coverage[at+i]=(name,'incbin exact prefix')
    # Four source256-byte tables are genuine data despite code-like bytes.
    for label,path,count in(('MTileBotRight','src/screen_render.s',256),
       ('SophiaReleasedFriction::ProductMid','src/megaman_physics.s',256)):
        at=T.W.location(bundle,label);data=raw[at:at+count]
        if 'ProductMid'in label:
            # Classify the exact256-byte multiplication table at its scoped
            # linked label; a raw RMW lookalike is not an executable head.
            factors=[k for k in range(65536)if data==bytes(((i*k)>>8)&255 for i in range(256))]
            assert len(factors)==1,(label,factors)
        else:factors=[]
        runs.append(dict(path=path,label=label,offset=at,bytes=count,SHA256=H(data),multiply_factor=factors))
        for i in range(count):coverage[at+i]=(path,label)
    return coverage,runs


def indexed_native(raw,bundle):
    rows=[q for q in Inventory.census(raw)['indexed']if q['operand']<0x7000]
    coverage,data=declared_data(raw,bundle);classified=[];unresolved=[]
    defs={n:int(s['val'],0)for n,s in bundle['syms'].items()}
    drops={defs[n]for n in('InvDropKind','InvDropX','InvDropPage','InvDropY','InvDropVY','InvDropVYMid','InvDropVYHi','InvDropFraction','InvDropFractionHi','InvDropAge','InvDropAgeHi')}
    lsr={defs[n]:bound for n,bound in(('LsrFrozenPose',5),('LsrIntervalTimer',5),('LsrFrameTimer',4))}
    # Exact source-array operands/owned native code domains. XgShotAim has10
    # slots; actor stop arrays have6/5; drops4. These are source ABI bounds.
    aliases={(10,0x56b):(0xa56a,'a51e','LDA Player_State operand followed by BNE'),
             (36,0x148c):(0xb48b,'4e9968','LSR Sophia target low followed by ROR high')}
    for q in rows:
        key=q['bank'],q['offset'];at=16+q['bank']*8192+q['offset'];base=q['operand'];why=None;limit=None
        if at in coverage:
            why='Exact declared immutable data';extra=dict(data_sources=sorted(set(coverage[at+i]for i in range(3)if at+i in coverage)),raw_opcode_itself_declared_data=True)
        elif key in aliases:
            pc,enc,meaning=aliases[key];assert get(raw,q['bank'],pc,len(bytes.fromhex(enc)))==bytes.fromhex(enc)
            why='Actual instruction-operand alias';extra=dict(real_PC=pc,real_hex=enc,meaning=meaning)
        elif q['bank']==27:
            if base<0x6f00:why='CV1 biased initialized channel store';limit=0xd0;extra=dict(minimum_X=0x80,minimum_effective=base+0x80,maximum_effective=base+0xd0)
        elif base in lsr and q['op']=='STA'and q['bank']in(0,1,6,59,61,62,84,121):
            limit=lsr[base];why='Native typed enemy stop/freeze array';extra=dict(maximum_index=limit,maximum_effective=base+limit)
        elif base==defs['XgShotAim']and q['op']=='STA'and q['bank']in(37,67):
            limit=9;why='Native ten-slot projectile array';extra=dict(maximum_index=9,maximum_effective=base+9)
        elif base in drops and q['bank']in(59,61,79,95,121)and q['op']in('STA','INC','DEC'):
            limit=3;why='Native four-slot drop array';extra=dict(maximum_index=3,maximum_effective=base+3)
        if why:
            assert not(base<=0x6f37<=base+(limit or 0))or 'CV1'in why or 'alias'in why or 'data'in why
            classified.append(dict(raw=q,classification=why,**extra))
        else:unresolved.append(q)
    return dict(passed=not unresolved,native_rows=len(rows),classified=classified,unresolved=unresolved,
      current_declared_data=[d for d in data if any(d['offset']<=16+q['bank']*8192+q['offset']<d['offset']+d['bytes']for q in rows)],
      array_contracts={'enemy':'Current native Enemy0..5; LsrFrameTimer stores retain CPX5/BCS guard. Timers/pose use Enemy0..5 and declared6-byte arrays.',
        'projectile':'ExpandedWeapons loops9..0 and FindShotSlot starts9. DwFreeShot returns one of those ten source slots. RgSlot restores the published slot; no arbitrary raw inner-function index.',
        'drop':'InventoryUpdateDrops/RdHzUpdateDrops startX3 and restore InvDropSlot before each update. RlClear startsX3. RdUiToggle startsX3. RemainingDropMade inherits the allocated0..3 drop slot.',
        'CV1':'Separate cv1_bias proof retains actual source channel seeds80..D0 and data alias; no raw negative-biased operand is treated as a literal low state address.'},
      scope='Actual current native source families and initialized typed indices. RAM0 banked aliases, opaque private providers, and indirect pointer stores are independent complements.')


def packet_complement(raw,bundle):
    import compose_shared_wwf_oam_tag_skip_1202 as WWF
    import compose_shared_sonic_snapshot_activation_1202 as Sonic
    import prince_cold_header_compact_1130 as Prince
    import compose_shared_ff_body_decode_1203 as FF
    chunks,layout,cookie,used=Prince.extract(raw)
    packets=[('WWF-audio',WWF.packet(raw)[0]),('WWF-C2',WWF.packet(raw)[1]),('WWF-A3',WWF.packet(raw)[2]),
      ('Sonic-kernel',Sonic.kernel(raw)),('FF-kernel',FF.kernel(raw))]
    packets +=[(f'Prince-role{i}',q)for i,q in enumerate(chunks)]
    result=[]
    for name,page in packets:
        hits=[]
        for i in range(len(page)-2):
            mn,mode=MPU.disassemble[page[i]];v=int.from_bytes(page[i+1:i+3],'little')
            if mn in Inventory.WRITES and((mode=='abs'and v==0x6f37)or(mode in('abx','aby')and v<=0x6f37<=v+255)):
                hits.append((i,mn,mode,v))
        result.append(dict(provider=name,bytes=len(page),SHA256=H(page),raw_native_writer_hits=hits))
    expected={'WWF-A3':[(i,'INC','abx',0x6eb4)for i in(4118,4182,4230,4278,4326,4374)],
      'Prince-role1':[(2719,'DEC','abx',0x6eb7),(2771,'DEC','abx',0x6e70)]}
    for row in result:assert row['raw_native_writer_hits']==expected.get(row['provider'],[]),row
    # All six WWF false opcodes are the low byte of a published script
    # directory word. Preserve the actual source and current address identity.
    path=ROOT/'build/wwf-hogan-natural-source-v15/joint/data.s';source=path.read_text();words=[]
    a3=WWF.packet(raw)[2]
    for pc,i in zip((0xf038,0xf078,0xf0a8,0xf0d8,0xf108,0xf138),(4118,4182,4230,4278,4326,4374)):
        label=f'WfScript_{pc:04X}'
        assert label+':\n.word WfScript_F520'in source
        assert T.W.address(bundle,label)==0xa000+i
        assert a3[i:i+2]==T.W.address(bundle,'WfScript_F520').to_bytes(2,'little')==bytes.fromhex('feb4')
        words.append(dict(label=label,offset=i,word_target=T.W.address(bundle,'WfScript_F520'),source='Declared .word directory, not a native INC instruction'))
    # Current Prince role1 includes both pose data and later code. Classify
    # the two exact candidates by complete bounded pose records, not by the
    # misleading whole-role name "metadata".
    meta=chunks[1];records=[]
    for frame in range(239):
        tag=int.from_bytes(meta[2*frame:2*frame+2],'little')
        if tag==0xffff:continue
        start=tag&0x3fff;assert 478<=start<len(meta)
        header=meta[start];n=header&15;pages=(header>>4)&3;assert 0<n<=13 and 1<=pages<=3
        end=start+2+pages
        if tag&0xc000==0x4000:
            control=meta[end];k=control&0x7f;assert k<=n
            end+=3+3*k+(n-k+(n-k+1)//2 if control&0x80 else 2*(n-k))
        elif not tag&0x8000:end+=3*n
        elif tag&0x4000:end+=2+n+(n+1)//2
        else:end+=2+2*n
        assert start<end<=len(meta)
        records.append(dict(frame=frame,tag=tag,start=start,end_exclusive=end))
    covered={off:[r for r in records if r['start']<=off<r['end_exclusive']]for off in(2719,2771)}
    assert len(records)==204 and all(covered.values())
    return dict(passed=True,current_private_providers=result,WWF_script_directory_words=words,
      WWF_data_source_SHA256=H(path.read_bytes()),Prince_pose_records=len(records),Prince_exact_data_candidates=covered,
      Prince_cookie=cookie.hex(),Prince_current_directory=[list(r)for r in layout],
      authority='Actual current packets are read from their owned page providers; Prince47-page carrier is authenticated and decoded only in memory. Every native6F37 direct/full255-indexed pattern is either absent or an exact typed data record. This is not an indirect-pointer exclusion or an all-chunks-are-data assertion.',
      provider_sources={str(Path(m.__file__).resolve()):H(Path(m.__file__).read_bytes())for m in(WWF,Sonic,Prince,FF)},
      additional_sources={str(path.resolve()):H(path.read_bytes()),
        str((ROOT/'tools/audit/prepare_prince_climb_funded_1109_v1.py').resolve()):H((ROOT/'tools/audit/prepare_prince_climb_funded_1109_v1.py').read_bytes()),
        str((ROOT/'tools/audit/check_prince_run_support_funding_1110.py').resolve()):H((ROOT/'tools/audit/check_prince_run_support_funding_1110.py').read_bytes())})


def indirect_destinations(raw,bundle):
    """Declared initialized destinations; an arbitrary raw pointer is no API."""
    rows=[];sources={};allowed={'R6','M0','R0','XgLzPosition','InitializeMemoryRAMLo','ptr'}
    for path in sorted((*list((ROOT/'src').rglob('*.s')),*list((ROOT/'src').rglob('*.inc')))):
        local=[]
        for ln,line in enumerate(path.read_text().splitlines(),1):
            s=line.split(';',1)[0]
            m=re.search(r'(?:^|:)\s*sta\s+\((\w+)\)\s*,\s*y\s*$',s,re.I)
            if not m:continue
            assert m[1]in allowed,(path,ln,m[1]);local.append(dict(path=path.relative_to(ROOT).as_posix(),line=ln,pointer=m[1],source=line.strip()))
        if local:rows+=local;sources[str(path.resolve())]=H(path.read_bytes())
    assert len(rows)==35,(len(rows),rows)
    defs={n:int(s['val'],0)for n,s in bundle['syms'].items()}
    ranges=[]
    for a,b in(('MegaManRamStart','MegaManRamEnd'),('InventoryRamStart','InventoryRamEnd'),('RosterRamStart','RosterRamEnd')):
        lo,hi=defs[a],defs[b];assert not lo<=0x6f37<hi
        ranges.append(dict(start_symbol=a,end_symbol=b,start=lo,end_exclusive=hi))
    for name,count in(('MmBrickHealth',416),('MmCoinHits',416),('MmCoinStartLo',416),('MmCoinStartHi',416),('MmSolidTerrain',416),('RgMeleeBlocks',416)):
        lo=defs[name];assert not lo<=0x6f37<lo+count
        ranges.append(dict(symbol=name,start=lo,end_exclusive=lo+count))
    expected=bytes.fromhex('a9068503a96c8504a900a0009103e603d002e604a604e06fd0f2a603e037d0eca9088dbd6ea93c')
    code=get(raw,10,0xb4af,len(expected))
    assert code==expected,(code.hex(),expected.hex())
    # Sole native packed-decoder destination is history; source and actual
    # wrap code are bound. Copy sources never become a write destination.
    assert bytes.fromhex('a27486e4')in get(raw,38,0xcb20,0x15)
    assert bytes.fromhex('a5e4c97cd004a97485e4')in get(raw,38,0xcb90,0x18)
    assert bytes.fromhex('91e3e6e3')in get(raw,38,0xcb80,0x18)
    l=T.W.location(bundle,'SoundTestVariantLo');h=T.W.location(bundle,'SoundTestVariantHi')
    pointers=[raw[l+i]|raw[h+i]<<8 for i in range(37)]
    table_source=(ROOT/'src/sound_test_tables.inc').read_text()
    names=re.search(r'^SoundTestVariantLo: \.byte (.+)$',table_source,re.M)[1].split(',')
    expected_ptrs=[0 if n=='0'else T.W.address(bundle,n.removeprefix('<'))for n in names]
    assert pointers==expected_ptrs and 0x6f37 not in pointers
    assert pointers[21:23]==[0x5fe9]*2
    # The two textual bhop stores are an unused source macro, not emitted
    # opaque driver code. All emitted driver data writes are direct/indexed.
    bhop=(ROOT/'src/music_drivers/bhop.s').read_text()
    assert bhop.count('sadd16_ptr_y')==1
    generated=[]
    for p in sorted((ROOT/'build/generated/guest-audio').glob('*.inc')):
        hits=[ln for ln,s in enumerate(p.read_text().splitlines(),1)if re.search(r'(?:^|:)\s*sta\s+\(',s.split(';',1)[0],re.I)]
        assert not hits,(p,hits)
        generated.append(dict(path=p.relative_to(ROOT).as_posix(),SHA256=H(p.read_bytes()),indirect_STA=0))
    return dict(passed=True,native_source_indirect_STA_census=rows,actual_source_store_lines=35,
      current_destination_ranges=ranges,RosterClearState_actual_prefix_and_loop=code.hex(),
      SoundTest_37_variant_destinations=pointers,SoundTest_variant_field_names=names,LZ_history_half_open=[0x7400,0x7c00],
      generated_native_music_sources=generated,
      contracts=[
        'R6 native block-buffer producers address Block_Buffer_1/2 (0300/03D0), with original initialized row/column bounds. M0 block-map translations address only the declared416-byte health/coin/solid/melee arrays listed here.',
        'R0 whole-state initialization stops at the exclusive declared end. In particular RosterClearState stops when pointer==6F37 and does not store through it.',
        'SoundTest sets R0/R1 from its exact37-row variant table, Y0; restores only that preceding saved pointer/value. Zero pointer rows are skipped. Both actual source stores are covered, no arbitrary saved UI pointer injection.',
        'ExpandedAudio history starts7400 and wraps high7C back74. Its sole indirect STA uses current position E3, Y0. It cannot synthesize6F00+Y.',
        'The existing private actor/runtime copy APIs write authenticated physicalRAM1/2/3 or their declared native render/scratch ranges. Source state/ART pointers and live bank restores are initialized typed inputs, not arbitrary CPU6000 destination APIs. Banked RAM0 alias exclusion is the separately bound publisher proof.'],
      source_SHA256=sources,
      exclusions=['Forged raw destination pointers, corrupt saved variant pointers, malformed private payloads, and execution of data bytes as instructions are outside the initialized source ABI.'],
      bhop_macro_not_instantiated=True)


def qualify_native(raw):
    assert H(raw)==Inventory.PARENT
    bundle=T.W.Symbols.bundle()
    stages={name:fn(raw,bundle)for name,fn in(('CV1_bias',cv1_bias),('direct_values_readers',direct_and_readers),
      ('cold_initialization',cold),('indexed_native',indexed_native),('private_provider_native_store_patterns',packet_complement),
      ('initialized_indirect_destinations',indirect_destinations))}
    assert all(q['passed']for q in stages.values())
    bindings={str(Path(__file__).resolve()):H(Path(__file__).read_bytes()),str(Path(Inventory.__file__).resolve()):H(Path(Inventory.__file__).read_bytes())}
    fixed=('src/characters.s','src/expanded_audio.s','src/gradius_audio.s','src/mac_native_music.s','src/mike_native_music.s',
      'src/sound_test.s','src/sound_test_tables.inc','src/character_select.s','src/roster.s','src/mmc5.s','src/reset.s',
      'src/megaman_audio.s','src/samus_audio.s','src/rogue_dawn_audio_scheduler_hooks_v5.s','src/expanded_weapons.s',
      'src/darkwing_weapons.s','src/inventory_drops.s','src/lsr_effects.s','src/easy_link_order.s','src/cv3_combat.s',
      'src/samus_ice_hit.s','src/rogue_dawn_host_weapons.s','src/rogue_dawn_host_hazards_drops_v1.s','src/roll_core.s',
      'src/remaining_weapons.s','src/game.s','src/object.s','src/sprite_render.s',
      'build/generated/guest-audio/castlevania.inc','tools/reference/native_audio_frame_token_1110_v1.s')
    for p in fixed:
        f=ROOT/p;assert f.exists(),p;bindings[str(f.resolve())]=H(f.read_bytes())
    for row in stages['indexed_native']['current_declared_data']:
        f=ROOT/row['path'];bindings[str(f.resolve())]=H(f.read_bytes())
    for q in stages.values():
        for key in('provider_sources','additional_sources','source_SHA256'):
            if isinstance(q.get(key),dict):bindings.update(q[key])
    for q in stages['initialized_indirect_destinations']['generated_native_music_sources']:
        bindings[str((ROOT/q['path']).resolve())]=q['SHA256']
    for module in tuple(sys.modules.values()):
        p=getattr(module,'__file__',None)
        if not p:continue
        p=Path(p).resolve()
        if p.suffix=='.py'and(p.is_relative_to(ROOT)or module.__name__.startswith('py65')):
            bindings[str(p)]=H(p.read_bytes())
    # These exact compact symbol/segment inputs are already retained local
    # inputs. No historical tree or proof graph is rehydrated by this checker.
    for stem in('build/kirby-approach-owner-1101-v3/candidate','build/bub-menu-candidate-1102-v2/combined-event','build/thomas-current-candidate-1102-v3/candidate'):
        for suffix in('.nes','.dbg'):
            p=ROOT/(stem+suffix);bindings[str(p.resolve())]=H(p.read_bytes())
    assert all(H(Path(p).read_bytes())==h for p,h in bindings.items())
    return dict(passed=True,source_CPU_only=True,CPU_cases=0,Mesen=False,parent_SHA256=H(raw),proposed_full_owner_tag=0xf0,
      native_old_tag_domain_complete=True,stages=stages,bindings=bindings,
      runtime_changes=False,RAM_reserved=False,new_owner_publication_qualified=False,
      scope='Current initialized old native music/menu/world families and coherent typed actor/pointer/live-frame APIs. Native6000 aliasfield6F37 has no old F0 producer; old consumers normalize or equality-test the tag before using their own state. This component is conditional on the separate actual RAM0 A/C/8 publisher exclusion and the new-owner E/publication/release lifecycle.',
      exclusions=['No arbitrary RAM corruption, stale foreign/preinitialization save state, forged bank/SFC/private interior or uninitialized pointer API. No newF0 lifecycle or universal all-RAM equivalence claim.'])


def seal(raw):
    native=qualify_native(raw)
    old_bytes=Inventory.OUT.read_bytes();old=json.loads(old_bytes)
    assert H(old_bytes)=='f46970b165d863df8dca0eb1b3798f1a4ba19f24bf196b28ae3abf08ee06bb99'
    assert old['passed']is False and old['parent_SHA256']==Inventory.PARENT
    source=ROOT/'tools/audit/check_parodius_ram0_publishers_1204.py'
    assert H(source.read_bytes()).startswith('208e3401')
    candidates=(ROOT/'docs/qa/parodius-ram0-publishers-source-1204.json',ROOT/'build/parodius-ram0-publishers-source-1204/receipt.json')
    path=next((p for p in candidates if p.exists()and H(p.read_bytes())=='55fd20d23ff1a4dc98b4a42ed7f8e3575fc16dddb0b98ad91421446de7ffa083'),None)
    assert path is not None,'Exact frozen peer RAM0 publisher complement'
    aliases=json.loads(path.read_text());assert aliases['passed']and aliases['initialized_RAM0_8_A_C_aliases_excluded']
    bindings=dict(native['bindings'])
    for p,h in aliases['bindings'].items():
        p=str((ROOT/p).resolve());assert H(Path(p).read_bytes())==h
        assert p not in bindings or bindings[p]==h;bindings[p]=h
    bindings[str(path.resolve())]=H(path.read_bytes())
    result=dict(passed=True,source_CPU_only=True,CPU_cases=0,Mesen=False,ROM_copies=0,output_files=1,
      parent_SHA256=Inventory.PARENT,proposed_full_owner_tag=0xf0,field_native_CPU=0x6f37,
      physical_RAM_bank=0,physical_offset=0xf37,old_full_tag_F0_exclusive_under_initialized_source_ABI=True,
      old_raw_inventory_receipt_SHA256=H(old_bytes),retained_original_raw_inventory=old,
      native_domain=native,banked_RAM0_alias_complement=aliases,bindings=bindings,
      new_owner_lifecycle_or_runtime_qualified=False,RAM_reserved=False,runtime_changes=False,
      scope='Old current initialized native/menu/music/world writer and consumer domain only, plus actual registered mapper/public/private/RDA aliases. Alloldvalid tags excludeF0. Dedicated coldFF initialization precedes oldaudio/NMI; newPreAcquire/E persistence/release/reset dominance remains the separate new-owner integration gate.',
      exclusions=['No corrupt/uninitialized field or pointer, forged mapper/SFC/private interior, malformed packet, partial initialization or stale foreign save-state theorem.',
        'No historical unmounted TMNT FD writer is invented. Actual current TMNT uses the normalized family7/Rygar placeholder.',
        'No standalone newF0 runtime, E mirror publication or newfield allocation is approved by this old-domain proof.'])
    assert all(H(Path(p).read_bytes())==h for p,h in bindings.items())
    Inventory.OUT.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
    return result


if __name__=='__main__':
    raw=Inventory.ROM.read_bytes();assert H(raw)==Inventory.PARENT
    q=seal(raw)if'--seal'in sys.argv else qualify_native(raw)
    print(json.dumps(dict(passed=q['passed'],native_stages=6,source_SHA256=H(Path(__file__).read_bytes()),bindings=len(q['bindings']),
      receipt_SHA256=H(Inventory.OUT.read_bytes())if'--seal'in sys.argv else None),separators=(',',':')),flush=True)
