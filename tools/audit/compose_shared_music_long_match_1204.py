"""Atomic C6 field0 codec/repack with dormant Chip source placement.

No ROM writer, installer, host/audio entry or RAM allocation. Source-only:
native/ISR/full-song/timing qualification and Chip integration remain gates.
"""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from py65.devices.mpu6502 import MPU
import study_music_storage_long_match_v2_1204 as Encoder
import compose_shared_lag_pair_1204 as Current
import component_chip_original_music_1203 as Chip
from sonic_sms_compact_cold_worker_1110 import assemble

ROOT=Encoder.ROOT
PARENT='c6dd7b4d91c5eb5b928efbcbfa92ec5c504931880c5490a8bed6c3e44194e4ba'
EVIDENCE_PARENT=Encoder.PARENT
PROOF=ROOT/'docs/qa/chip-music-shared-space-1204.json'
PROOF_SHA='82cfd3abadcada2d3f90bc04df0c881714b241e5d2415479e904562dbd919122'
CANDIDATE='99db39963d00c65cca4ae1a7cd33c6c694ac349a371b3f1a32c01ed5364a3b75'
QUALIFIED=False
H=lambda b:sha256(b).hexdigest()
off=lambda bank,pc:16+bank*8192+(pc&8191)
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
START,END=0xc0fc,0xcbc4
OLD_PREFIX=bytes.fromhex("3a393a393a3a3a3a3a272928322c2c2d2f31303133343536353737383807646667696c6d6e703a393a393a3a3a3a34073a3a2f2f2f2e34353534393939386f6f70704eda23b80c9e36816c00e48c2d66edfc1ac45f48a36894d6c0ad3a7d87000073ba8edd773ea8a34c4cdb33c55da8e32922b50cbec73a061c0937ed5c6ae6bdc0c8f4b1b6a1bba4acaeafb8a0b0a7b4a9bdb0b7a0abb7b5a8abacbda8b7a1ada0a0a1b9b4a1a8a7b0b1b7a1bba4acaeafb0a0b6b6b0a3aaa7bda1a7b2b4acb2b4b7bfa9ab488a48babd0201aabdfcc08d396fbd3ec185debd80c185df68aa68a5df60ad376fc907d026ad396fc939d01ca5dfc9b79016d008a5dec94c900eb019c9ba9015d006a5dec92c900dad376fc90db0034c56c94cf6c92003cbc9ffd0034c89c9c99590034cddcaaac908904ec935b00fbdb5c28d0c738d8272eeaa724c7bc24a4aa8b98fbba88ad9c0ba9006c8c8c8c8d0f5b9c1bac9fff0098d0c738d8272eeaa72b9c2ba8d0e738d8472eeac72b9c3ba8d0f738d8572eead72bc2bbab918bbc9fff0098d10738d8672eeae72b91abbc9fff01db919bbc9fff0098d12738d8872eeb072b91abb8d13738d8972eeb17218a90f8d207320ebec4c57ca383838383838383838383838393939393939393737373737373434343434343434343535353535353333333333eaeaeaeaeaeaeaeaeaeab0b4b8bcc0c4c8ccd0d3d7dbdfe3e7ebeff3f7fb0004080d1115191d22262a2e32363a3e42464a4e53575b5f64686c7074787c8185898d9195999da1a5a9adb1b6bbc0c5caced2d6dadfe3e7ebeff3f7fc0105090d11161a1e22262a2e32363b4044494d5155595d61666a6f73777c8084898e92969a9ea3a7acb0b4b8bcc0c4c9cdd1d5dadde1e6eaeff4f8fd02060a0e12171b2024292d32363a3d4144484c5054585c6064686c71767a7e83878c9095999da2a5a9adb1b6bbc0c4c9cdd1d5d9dde2e7ecf1f5faff03070b0f13171b2024282c3034373c3f43474c5054c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c5c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c6c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c8c8c8c8c8c8c8c8c8c8c8c8c8c8c8c8c8c8c8c8c80f00fe1f0f98fe1f150ffe1f200b011f0f08fe1ffe1d011f0c30211f0c34201f22221f0c31201f0c32201f0c30fe1ffe00b51ffe00b41f0f98221f0c33211f0c31211f0c35211f0b09fe1f00b904b91f2200381f0b00201f0b010c3a1f0e00241f0c33201f0c37211f0c35201f088e0b191f0c36201f0b01fe1f0c32211f0c34211f0c36211f200b021f0b01201f0880211f0e04241f0e03241f2200391f0b010c381f0c34231ffe00b21ffe00b31f0b000c3a1ffe00b81f0cb1fe1ffe00b61f0c38211f0b00fe1f0f18fe1f0c360e041ffe00b91f0880261f0b00271f04b52d1f0e08201f2100751f0800201f0800fe1f0c38201f0e0e201f0439281ffe00b11f0abe0b081f00f504331f007204f21f003004301f030904b41f0438221f0b01271f04723f1f0470261f0a1d0b091f2100731f0c32231f2200351f3200ba1f0438281f0cb3fe1f0a2e0b091f0a530b091ffe00b71f0c39211f04bafe1f04b1211f08810b021f0b003c1ffe00ba1f0b02411f0c392e1f0c31231f0432fe1f0b02201f2400bf1f0a3a0b0a1f0b000c371f08002a1f007a047a1f0c3a2e1f0437281f0b02291f0cb2fe1f0c33231f2100741f0a400b091f0b01231f00f304311f0b00291f0b013c1f007b047b1f0c35231f0b00381f08810b011f00f604341f2500b51f0434311f0433301f0b012a1f025303091f0e022e1f0afe0b081f04f43b1f0b013a1f21020b1f5604b41f0b003a1f0434221f079a088e1f0b002b1ffe00bf1f0b002a1f0c010e0b1f28281f04f2211f0ad50b081f0b005b1f070108811f0b010c361f2100f11f0c810e0a1f0c380e011f04bf371f0435281f7400f31f0e05201f02ce0a671f0b01481f039804f31f0cb4fe1f0a3a0b021f0435221f0799088e1f0b022a1f0436281f73331ffe00f41fba2c1f08002b1ffe1d021f21020d1f0800291f04f23f1f0437221f0cb1251f04f34f1f0b012b1f2102411f070008811f0474063a1f0438341f21020e1f02ab04b51f0798211f02fe03081f0afc321f065307091f0b02fe1f4c04931f06fc07091f3d3d1f04b5fe1f0b01381f0c38411f08810a1c1f0c340e041f0a7d0b091f2102401f08810ac41f2600731f4400bf1f2000781f2800371f0b02271f043208801f06e107001f0435062e1f027503a41f5400f21f063a070a1f06c407011f0c30251f0434281f21023e1f0439341f4f00741f3f00731f0880401f0a670b091f2500b61f0c00441f0439221f0c3a211f2100b51f365c1f0077047a1f23231f2f00b31f3700bf1f0aa60b0a1f2100711f2500b41f0a53321f20c5cbcd376fd007ad0101297ff05420c5cb8d376fa9008d3a6f8d3c6f8d1c738d21732026cba20f9d0c739d8272ca10f7a90f8d207320c5cb38e9068d1d730a0a0a38ed1d738d1d73a200ad0101297ff0064ab003e8d0fa8a186d1d738d1e732069caad77072901f0034c68caad01010d02012980f005a9038d3c6fad0201297ff045a2004ab003e8d0fa8a186d1d73aa8e1f73bd7ec020c2c14cfcc8eaeaeaeaeaeaeaa9008d3a6f8d21732026cb20eecaa90f8d2073a9018d3c6fad02012940f005a9048d3c6fad3c6fc902900cc904f008a90020ebec4c57caad207320ebecad3a6ff006ce3a6f4c57caad396f09808d15514ce0c1eaeaeaeaeaeaea2003cbc9fff02cc9fed0034c57cac91fd0034cbccac91cd0034c9fc9c92090034c86cac91dd05a2003cb38e9018d3a6f4c57caad3c6ff011c904f029a9028d3c6fa90020ebec4c57ca2026cbae1e73bd3fc020c2c14cb5c9eaeaeaeaeaeaea20e5ca4c4cc92026cbae1f73bdbdc020c2c14cd1c9eaeaeaeaeaeaea20e5ca4c4cc9aa2003cbe015d00b290f8d207320ebec4c56c99d0c739d8272feaa724c56c92003cbc9fff08cc9fef09ec9809049c98290034cddca8d24732003cb8d22732003cb8d2373a2004e23736e2273900c2003cb9d0c739d8272feaa72e8e010d0e7ad24732901d0034c57ca2003cb290f8d207320ebec4c57ca38e9018d3a6f4c57caa9008d01018d02018d05018d04018d0301602026cbae1e73bd00c020c2c14c7fcaeaeaeaeaeaeaea20e5caee386f6038e920a8ae2173e02090034cddcaa5de9d2273a5df9d4273ad396f9d6273ee2173b9f4c285deb9d2c385dfa9268d396f4c56c9eaeaeaae2173f01cca8e2173bd227385debd427385dfbd62738d396f8ad0de20e5ca30d9a9038d3c6f4c57caad396f09808d155160a20fa9009d0c739d8272a9019daa72a900ca10f06086ea84ebad2173d0062033cb4c1dcba000b1dee6ded003e6df3885e9a6eaa4eb090060a27486e4a90085e185e285e360a000a5e2d041a5e1d00920a4cb85e0a90885e1c6e146e0b00620a4cb4c90cb20a4cb85e720a4cb290785e88a4a4a4a18690385e2a5e3e5e785e5a5e4e5e8c974b00318690885e6b1e5aae6e5d00ce6e6a5e6c97cd004a97485e6c6e28a91e3e6e3d00ce6e4a5e4c97cd004a97485e48a60b1deaae6ded017e6dfa5dfc9c0d00fa9a085dfee396fad396f09808d15518a60")
assert len(OLD_PREFIX)==2760 and H(OLD_PREFIX)=='dcfafd3b20f1cf3babc86085c30d3a7570215a6f111d20c86fd0b96a8c69c709'
NATIVE_CALL=(126,0x9a0d,bytes.fromhex('4c58c8'))


@lru_cache(None)
def authority():
    data=PROOF.read_bytes();assert H(data)==PROOF_SHA
    q=json.loads(data);assert q['passed']and q['conditional_source_capacity_qualified']
    assert q['parent_SHA256']==EVIDENCE_PARENT and not q['candidate_constructed']
    for name,digest in q['bindings'].items():
        p=Path(name);p=p if p.is_absolute()else ROOT/p
        assert H(p.read_bytes())==digest,('Changed capacity authority',name)
    v2path=ROOT/q['immutable_V2_roundtrip_reference']['path']
    assert H(v2path.read_bytes())==q['immutable_V2_roundtrip_reference']['SHA256']
    v2=json.loads(v2path.read_bytes());assert len(v2['records'])==66
    assert v2['new_compressed_bytes']==252988 and v2['codec']['escape_length_field']==0
    return q,v2


def original_music(start,end):
    out=bytearray()
    while start<end:
        bank=(start-16)//8192;inside=(start-16)&8191
        if 39<=bank<=58:path=ROOT/f'audio/expanded/playlist-{bank-39:02x}.bin'
        elif 100<=bank<=115:path=ROOT/f'audio/full-roster/full-{bank-100:02x}.bin'
        elif bank==7:
            blob=(ROOT/'audio/expanded/scrooge-intro.bin').read_bytes()+(ROOT/'audio/expanded/scrooge-loop.bin').read_bytes()
            path=None
        else:raise AssertionError(('Unowned music source',bank,start,end))
        if path is not None:blob=path.read_bytes()
        n=min(end-start,len(blob)-inside);assert n>0,(bank,inside,end-start)
        out.extend(blob[inside:inside+n]);start+=n
    return bytes(out)


def old_music(start,end):
    out=bytearray(original_music(start,end))
    storage=Encoder.V1.Current.Data.Storage
    for at,before,after,name in storage.plan()[1]:
        if at<off(39,0xa000):continue
        a=max(start,at);z=min(end,at+len(after))
        if a<z:out[a-start:z-start]=after[a-at:z-at]
    at=off(57,0xb74c);after=ground_source()
    a=max(start,at);z=min(end,at+len(after))
    if a<z:out[a-start:z-start]=after[a-at:z-at]
    return bytes(out)


@lru_cache(None)
def ground_source():
    """Rebuild the delivered735+369 ground transform from original1132B."""
    import prove_native_audio_frame_token_1110_v1 as Ground
    import check_shared_empty_sfx_mix_1202 as T
    original=original_music(off(57,0xb74c),off(57,0xb74c)+1132)
    raw=bytearray(off(57,0xb74c)+1132)
    raw[off(57,0xb74c):]=original
    raw[off(38,START):off(38,END)]=OLD_PREFIX
    unique=[(OLD_PREFIX[i],OLD_PREFIX[66+i],OLD_PREFIX[132+i])for i in range(66)]
    tables=[[None]*63 for _ in range(4)]
    for record in Encoder.V1.Current.Data.Storage.proposal()['records']:
        for use in record['uses']:
            tables[use['table']][(use['family']-6)*7+use['role']]=unique[record['id']]
    assert all(all(row is not None for row in table)for table in tables)
    bundle=dict(T.W.Symbols.bundle(),raw=bytes(raw))
    data,proof=Ground.ground_loop(bundle,tables)
    assert len(data)==1104 and proof['packed_token_bytes']==735
    return bytes(data)


def listing(code,start):
    out=[];p=0
    while p<len(code):
        mn,mode=MPU.disassemble[code[p]];n=SIZES[mode]
        assert mn not in('???','BRK')and p+n<=len(code),(hex(start+p),code[p])
        v=int.from_bytes(code[p+1:p+n],'little')if n>1 else None
        out.append(dict(pc=start+p,op=mn,mode=mode,operand=v,code=code[p:p+n]))
        p+=n
    return out


def asm_operand(row,moved):
    mn,mode,v=row['op'],row['mode'],row['operand']
    if mode in('imp','acc'):return ''if mode=='imp'else'a'
    if mode=='rel':
        target=row['pc']+2+(v if v<128 else v-256)
        return f'L{target:04X}'
    if mn in('JSR','JMP')and mode=='abs'and v in moved:return f'L{v:04X}'
    if mode=='imm':return '#$%02x'%v
    if mode in('iny','inx','ind'):
        return '($%02x),y'%v if mode=='iny'else '($%02x,x)'%v if mode=='inx'else '($%04x)'%v
    text=('$%02x'%v)if mode in('zpg','zpx','zpy')else('$%04x'%v)
    return text+(',x'if mode in('zpx','abx')else',y'if mode in('zpy','aby')else'')


def frame_heads(blob,start):
    first=listing(blob[:next(i+1 for i,x in enumerate(blob)if x==0x60)],start)
    second=first[-1]['pc']+1
    todo=[start,second];heads={}
    while todo:
        pc=todo.pop()
        if not start<=pc<start+len(blob)or pc in heads:continue
        i=pc-start;mn,mode=MPU.disassemble[blob[i]];n=SIZES[mode]
        assert mn not in('???','BRK')and i+n<=len(blob),(hex(pc),mn)
        code=blob[i:i+n];v=int.from_bytes(code[1:],'little')if n>1 else None
        heads[pc]=dict(pc=pc,op=mn,mode=mode,operand=v,code=code)
        if mn in('RTS','RTI'):continue
        if mn=='JMP':
            assert mode=='abs';todo.append(v);continue
        if mode=='rel':todo.append(pc+2+(v if v<128 else v-256))
        if mn=='JSR':todo.append(v)
        todo.append(pc+n)
    return heads,(start,second)


@lru_cache(None)
def program():
    authority()
    old_rows=OLD_PREFIX[:198];frame=OLD_PREFIX[198:504]
    macro=OLD_PREFIX[504:1884];old_code=OLD_PREFIX[1884:]
    assert len(frame)==306 and len(macro)==1380 and len(old_code)==876
    pointers=[a|b<<8 for a,b in zip(macro[:222],macro[222:444])]
    assert pointers==sorted(set(pointers))and pointers[0]==0xc4b0
    records=[macro[a-0xc2f4:z-0xc2f4]for a,z in zip(pointers,pointers[1:]+[0xc858])]
    assert len(records)==222 and records[216]==bytes.fromhex('2f00b31f')
    text=(ROOT/'src/expanded_music.inc').read_text()
    for i,record in enumerate(records,32):
        part=text.split(f'XgMacro{i}:\n',1)[1].split('\nXgMacro',1)[0].split('.popseg',1)[0]
        actual=bytes(int(q.strip().replace('$','0x'),0)for line in part.splitlines()
                     if line.strip().startswith('.byte')for q in line.strip()[5:].split(','))
        assert actual==record,('Macro source identity',i)
    packed=b''.join(q for i,q in enumerate(records)if i!=216);assert len(packed)==932
    new_ptr=[p-4 if i>216 else 0xc83e if i==216 else p for i,p in enumerate(pointers)]
    assert new_ptr==sorted(set(new_ptr))and macro[0xc83e-0xc2f4]==0x1f
    macro_new=bytes(p&255 for p in new_ptr)+bytes(p>>8 for p in new_ptr)+packed
    assert len(macro_new)==1376
    rows=listing(old_code,0xc858);moved={r['pc']for r in rows}
    assert next(r for r in rows if r['pc']==0xcb75)['code']==b'\x18'
    assert not any(r['mode']=='rel'and r['pc']+2+int.from_bytes(r['code'][1:],'little',signed=True)==0xcb75 for r in rows)
    lines=['.segment "CODE"']
    for row in rows:
        pc=row['pc']
        if pc==0xcb62:lines+=[' bne Field0Known',' jsr $cba4','Field0Known:']
        lines.append(f'L{pc:04X}:')
        if pc==0xcb75:continue
        lines.append(' '+row['op'].lower()+' '+asm_operand(row,moved))
    source='\n'.join(lines)+'\n'
    p=assemble(source,{'CODE':(0xc854,880)})
    code=p['images']['CODE'];assert len(code)==880
    mapping={r['pc']:p['symbols'][f"L{r['pc']:04X}"]for r in rows}
    assert mapping[0xc858]==0xc854 and mapping[0xcb03]==0xcaff
    assert mapping[0xcb26]==0xcb22 and mapping[0xcb33]==0xcb2f
    assert mapping[0xcb1d]==0xcb19 and mapping[0xcb76]==0xcb76
    assert code[0xcb76-0xc854:]==old_code[0xcb76-0xc858:]
    assert code[0xcb19-0xc854:0xcb19-0xc854+2]==bytes.fromhex('85e9')
    heads,seeds=frame_heads(frame,0xc1c2);new_frame=bytearray(frame);edits=[]
    for pc,row in sorted(heads.items()):
        v=row['operand']
        if row['op']in('JSR','JMP')and row['mode']=='abs'and v in mapping:
            i=pc-0xc1c2;new=mapping[v]
            assert frame[i+1:i+3]==v.to_bytes(2,'little')
            new_frame[i+1:i+3]=new.to_bytes(2,'little')
            edits.append(dict(PC=pc,before=v,after=new))
        elif row['mode']in('abs','abx','aby'):
            assert not 0xc858<=v<0xcbc4,('Unexpected frame data reader',row)
    assert edits
    return dict(old_table=old_rows,old_frame=frame,new_frame=bytes(new_frame),
        old_macros=macro,new_macros=macro_new,old_code=old_code,new_code=code,
        source=source,instructions=p['instructions'],mapping=mapping,
        frame_edits=edits,frame_entries=seeds,macro_pointers_old=pointers,
        macro_pointers_new=new_ptr,macro_records_old=records,retired_macro=248,
        native_before=NATIVE_CALL[2],native_after=b'\x4c'+mapping[0xc858].to_bytes(2,'little'))


@lru_cache(None)
def plan():
    q,v2=authority();p=program();places=q['layout']['all66_proposed_records']
    assert len(places)==66
    rows=[];table=bytearray(p['old_table'])
    for identity,(record,placement)in enumerate(zip(v2['records'],places)):
        assert identity==record['id']==placement['id']
        begin,end=record['old_file_half_open'];old=old_music(begin,end)
        assert H(old)==record['old_SHA256'],identity
        parsed,meta=Encoder.V1.Old.parse(old,0,record['codec'])
        assert parsed.pos==len(old)and H(parsed.output)==record['decoded_SHA256']
        encoded,escapes,three=Encoder.repack(bytes(parsed.output))
        assert len(encoded)==record['new_bytes']and H(encoded)==record['encoded_SHA256']
        at,z=placement['file_half_open'];assert z-at==len(encoded)
        bank=(at-16)//8192;pc=0xa000+((at-16)&8191)
        table[identity]=bank;table[66+identity]=pc&255;table[132+identity]=pc>>8
        rows.append(dict(id=identity,offset=at,before=old_music(at,z),after=encoded,
            role=f'LegacyRecord{identity}',old_root=(record['old_physical_bank'],int(record['old_CPU'],16)),
            new_root=(bank,pc),decoded_SHA256=record['decoded_SHA256'],
            decoded_bytes=record['decoded_bytes'],escaped=escapes,escaped_length3=three))
    prefix=bytes(table)+p['new_frame']+p['new_macros']+p['new_code'];assert len(prefix)==len(OLD_PREFIX)
    rows.append(dict(offset=off(38,START),before=OLD_PREFIX,after=prefix,role='Codec66MacroAtomicEnvelope'))
    rows.append(dict(offset=off(*NATIVE_CALL[:2]),before=p['native_before'],after=p['native_after'],role='NativeTickCaller'))
    chip_doc=json.loads((ROOT/'docs/qa/chip-dale-original-music-component-1203.json').read_bytes())
    core=Chip.Core.program()
    for name,blob in core['images'].items():
        assert H(blob)==chip_doc['code'][name]['SHA256']
        pc=Chip.Core.LAYOUT[name][0];bank=100 if pc<0xc000 else 101
        at=off(bank,pc);rows.append(dict(offset=at,before=old_music(at,at+len(blob)),after=blob,role='Dormant_'+name))
    source_plan=json.loads((ROOT/'reference/new-roster-audio/playlist-plan.json').read_bytes())['chip']
    source=(ROOT/source_plan['source']).read_bytes();assert H(source)==Chip.Core.SOURCE_SHA
    for bank,pc,a,z in((100,0xa300,0x180,0x1e80),(101,0xc000,0x1e80,len(source))):
        blob=source[a:z];at=off(bank,pc)
        rows.append(dict(offset=at,before=old_music(at,at+len(blob)),after=blob,role='Dormant_OriginalChipData'))
    rows.sort(key=lambda r:r['offset'])
    assert all(len(r['before'])==len(r['after'])for r in rows)
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:])), 'Overlapping objects'
    return tuple(rows)


def authenticate_current(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    old=Current.inverse(raw);assert H(old)==EVIDENCE_PARENT
    for r in plan():
        at=r['offset'];n=len(r['before'])
        assert raw[at:at+n]==old[at:at+n]==r['before'],('Current owned source identity',r['role'],at)
    return old


def compose(raw):
    raw=bytes(raw);authenticate_current(raw);image=bytearray(raw)
    for r in plan():
        at=r['offset'];image[at:at+len(r['after'])]=r['after']
    image=bytes(image)
    if CANDIDATE is not None:assert H(image)==CANDIDATE
    return image


def inverse(image,expected_parent=PARENT):
    image=bytes(image);raw=bytearray(image)
    for r in plan():
        at=r['offset'];assert image[at:at+len(r['after'])]==r['after'],('Changed candidate object',r['role'])
        raw[at:at+len(r['before'])]=r['before']
    raw=bytes(raw);assert H(raw)==PARENT==expected_parent
    return raw


def static_extents(raw=None):
    if raw is not None:authenticate_current(raw)
    return[(r['offset'],r['before'],r['after'])for r in plan()]


def describe(raw):
    image=compose(raw);assert inverse(image)==bytes(raw);p=program()
    return dict(parent_SHA256=PARENT,evidence_parent_SHA256=EVIDENCE_PARENT,candidate_SHA256=H(image),
        source_only=True,qualified=False,Mesen=False,ROM_files=0,driver_entry_mounted=False,new_RAM_bytes=0,
        codec='Field0:2byte length4..34;3byte length3 or35..255;distance1..2048.',
        all66_atomic=True,Macro248_retired=True,E9_store_retained=True,CBC4_and_all_later_C38_bytes_literal=True,
        actual_code_mapping={f'{a:04X}':f'{z:04X}'for a,z in p['mapping'].items()},
        frame_operand_retargets=p['frame_edits'],native_tick_before=p['native_before'].hex(),
        native_tick_after=p['native_after'].hex(),
        extents=[dict(role=r['role'],offset=r['offset'],bytes=len(r['after']),before_SHA256=H(r['before']),after_SHA256=H(r['after']))for r in plan()],
        changed_bytes=sum(a!=b for a,b in zip(bytes(raw),image)),
        outstanding=['Moved ingress/data-reader closure','Decoder/Byte/macro ABI/lifetime',
            'Actual Tick/NMI/music performance','Interrupt and future-stack qualification',
            'Native acceptance; dormant Chip host/state/APU integration remains unmounted.'])

